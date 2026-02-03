"""
Task executor service - integrates existing generation code.
"""
import os
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session

from app.models import Task, TaskStatus, TaskType, Product, Material, Template, Customer
from app.database import SessionLocal
from app.utils.logger import logger


# Output directory for generated files
OUTPUT_DIR = "../uploads/outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)


class TaskExecutor:
    """
    Task executor that wraps existing generation code.
    
    Provides async execution with progress tracking and retry logic.
    """
    
    MAX_RETRIES = 3
    
    def __init__(self):
        # Lazy import to avoid circular dependencies
        self._coze = None
        self._banana_client = None
    
    @property
    def coze(self):
        """Lazy load Coze client."""
        if self._coze is None:
            from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth
            from app.config import settings
            self._coze = Coze(auth=TokenAuth(token=settings.COZE_API_TOKEN), base_url=COZE_CN_BASE_URL)
        return self._coze
    
    @property
    def banana_client(self):
        """Lazy load Banana client."""
        if self._banana_client is None:
            from app.services.nanobanana_api import NanoBananaAPI
            from app.config import settings
            self._banana_client = NanoBananaAPI(api_key=settings.BANANA_API_KEY, host=settings.BANANA_HOST)
        return self._banana_client
    
    async def execute_task(self, task_id: int) -> None:
        """
        Execute a task asynchronously.
        
        Args:
            task_id: Task ID to execute
        """
        db = SessionLocal()
        try:
            task = db.query(Task).filter(Task.id == task_id).first()
            if not task:
                logger.error(f"Task {task_id} not found")
                return
            
            # Update status to running
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.utcnow()
            db.commit()
            
            logger.info(f"Starting task {task_id}: {task.title or 'Untitled'}")
            
            # Get template and materials
            template = db.query(Template).filter(Template.id == task.template_id).first() if task.template_id else None
            
            # Execute based on quantity
            for i in range(task.quantity):
                if task.status == TaskStatus.CANCELLED:
                    break
                
                success = await self._execute_single(db, task, template, i)
                
                if success:
                    task.completed_count += 1
                else:
                    task.failed_count += 1
                
                # Update progress
                task.progress = int((i + 1) / task.quantity * 100)
                db.commit()
            
            # Final status
            if task.status != TaskStatus.CANCELLED:
                if task.failed_count == 0:
                    task.status = TaskStatus.SUCCEEDED
                elif task.completed_count > 0:
                    task.status = TaskStatus.SUCCEEDED  # Partial success
                else:
                    task.status = TaskStatus.FAILED
            
            task.completed_at = datetime.utcnow()
            task.progress = 100
            db.commit()
            
            logger.info(f"Task {task_id} completed: {task.completed_count}/{task.quantity} succeeded")
            
        except Exception as e:
            logger.error(f"Task {task_id} failed: {str(e)}")
            task = db.query(Task).filter(Task.id == task_id).first()
            if task:
                task.status = TaskStatus.FAILED
                task.error_message = str(e)
                task.completed_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()
    
    async def _execute_single(
        self,
        db: Session,
        task: Task,
        template: Optional[Template],
        index: int
    ) -> bool:
        """
        Execute a single generation item with retry logic.
        
        Returns:
            True if successful, False otherwise
        """
        from app.config import settings
        
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                # Build inputs from task params and materials
                inputs = self._build_inputs(db, task, template, index)
                
                # Generate background if needed
                if template and template.background_type == "ai_generate":
                    bg_url = await self._generate_background(inputs, template)
                    if bg_url:
                        inputs["backpic"] = bg_url
                
                # Run Coze workflow
                result = await self._run_coze_workflow(inputs)
                
                # Extract output URL
                output_url = self._find_output_url(result)
                
                if output_url:
                    # Download and save file
                    filename = f"task{task.id}_{index + 1}.png"
                    file_path = os.path.join(OUTPUT_DIR, filename)
                    await self._download_file(output_url, file_path)
                    
                    # Determine product type
                    from app.models.product import ProductType
                    product_type = ProductType.UNIVERSAL
                    if task.task_type == TaskType.EXCLUSIVE:
                        product_type = ProductType.PERSONALIZED

                    # Create product record
                    product = Product(
                        user_id=task.user_id,
                        customer_id=task.customer_id,
                        task_id=task.id,
                        title=f"{task.title or 'Generated'} #{index + 1}",
                        product_type=product_type,
                        file_url=f"/uploads/outputs/{filename}",
                        source_url=output_url,
                        approval_status="pending"  # Explicitly set pending
                    )
                    db.add(product)
                    db.commit()
                    
                    return True
                
                raise RuntimeError("No output URL in result")
                
            except Exception as e:
                logger.warning(f"Task {task.id} item {index} attempt {attempt} failed: {e}")
                task.retry_count += 1
                if attempt < self.MAX_RETRIES:
                    await asyncio.sleep(attempt * 2.0)
        
        # All retries failed
        task.error_message = f"Item {index} failed after {self.MAX_RETRIES} attempts"
        return False
    
    def _build_inputs(
        self,
        db: Session,
        task: Task,
        template: Optional[Template],
        index: int
    ) -> Dict[str, Any]:
        """Build input parameters for generation."""
        inputs = task.input_params.copy() if task.input_params else {}
        
        # Add materials
        if task.material_ids:
            for key, material_id in task.material_ids.items():
                material = db.query(Material).filter(Material.id == material_id).first()
                if material:
                    if material.file_url:
                        inputs[key] = material.file_url
                    elif material.content:
                        inputs[key] = material.content
        
        # Add template config
        if template and template.elements_config:
            inputs["template_config"] = template.elements_config
        
        return inputs
    
    async def _generate_background(
        self,
        inputs: Dict[str, Any],
        template: Template
    ) -> Optional[str]:
        """Generate background using Banana API."""
        from app.config import settings
        
        try:
            # Build prompt from template
            prompt = template.prompt_template or template.background_value or ""
            
            # Replace placeholders
            for key, value in inputs.items():
                if isinstance(value, str):
                    prompt = prompt.replace(f"{{{key}}}", value)
            
            logger.info(f"Generating background with Banana API...")
            
            result = self.banana_client.draw(
                prompt=prompt,
                model=settings.BANANA_DEFAULT_MODEL,
                aspect_ratio="9:16",
                image_size=settings.BANANA_DEFAULT_IMAGE_SIZE,
                use_stream=True
            )
            
            if result.get("status") == "succeeded" and result.get("results"):
                return result["results"][0].get("url")
            
            return None
            
        except Exception as e:
            logger.error(f"Background generation failed: {e}")
            return None
    
    async def _run_coze_workflow(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Run Coze workflow with inputs."""
        from app.config import settings
        
        # Upload local files if needed
        for key in ["logo", "pic", "case"]:
            if key in inputs and inputs[key]:
                inputs[key] = self._upload_file_if_needed(inputs[key])
        
        resp = self.coze.workflows.runs.create(
            workflow_id=settings.COZE_WORKFLOW_ID,
            parameters=inputs,
        )
        
        return resp.model_dump() if hasattr(resp, "model_dump") else resp
    
    def _upload_file_if_needed(self, file_path: str) -> Any:
        """Upload local file to Coze if needed."""
        if file_path.startswith("http://") or file_path.startswith("https://"):
            return file_path
        if os.path.exists(file_path):
            try:
                file_obj = self.coze.files.upload(file=open(file_path, "rb"))
                return {"type": "image", "file_id": file_obj.id}
            except Exception as e:
                logger.error(f"Upload failed for {file_path}: {e}")
        return file_path
    
    def _find_output_url(self, result: Dict[str, Any]) -> Optional[str]:
        """Extract output URL from Coze workflow result."""
        import json
        
        # Try parsing data field
        if isinstance(result, dict) and "data" in result and isinstance(result["data"], str):
            try:
                parsed_data = json.loads(result["data"])
                for key in ["output", "halfput", "result"]:
                    if key in parsed_data:
                        val = parsed_data[key]
                        if isinstance(val, str) and val.startswith("http"):
                            return val
            except:
                pass
        
        # Try common paths
        for path in [
            ("output",), ("halfput",),
            ("data", "output"), ("data", "halfput"),
            ("data", "outputs", "output"), ("data", "result", "output")
        ]:
            cur = result
            ok = True
            for k in path:
                if isinstance(cur, dict) and k in cur:
                    cur = cur[k]
                else:
                    ok = False
                    break
            if ok and isinstance(cur, str) and cur.startswith("http"):
                return cur
        
        return None
    
    async def _download_file(self, url: str, path: str) -> None:
        """Download file from URL."""
        import aiohttp
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, ssl=False) as resp:
                    if resp.status == 200:
                        with open(path, "wb") as f:
                            f.write(await resp.read())
                        logger.info(f"Downloaded: {path}")
        except Exception as e:
            logger.error(f"Download failed for {path}: {e}")
            raise


# Singleton instance
task_executor = TaskExecutor()
