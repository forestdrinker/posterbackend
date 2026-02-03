"""
Task business logic service.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.services.base import CRUDBase
from app.models import Task, TaskStatus, TaskType, Customer, Template
from app.schemas.task import TaskCreate, TaskUpdate
from app.exceptions import NotFoundError, BusinessError, ValidationError


class TaskService(CRUDBase[Task, TaskCreate, TaskUpdate]):
    """
    Task service with business logic.
    """
    
    def search(
        self,
        db: Session,
        *,
        customer_id: Optional[int] = None,
        status: Optional[TaskStatus] = None,
        task_type: Optional[TaskType] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        Search tasks with filters.
        """
        query = db.query(Task)
        
        if customer_id:
            query = query.filter(Task.customer_id == customer_id)
        
        if status:
            query = query.filter(Task.status == status)
        
        if task_type:
            query = query.filter(Task.task_type == task_type)
        
        # Order by created_at desc (newest first)
        query = query.order_by(Task.created_at.desc())
        
        total = query.count()
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages
        }
    
    def create_task(self, db: Session, *, obj_in: TaskCreate) -> Task:
        """
        Create a new task.
        """
        # Validate customer exists
        customer = db.query(Customer).filter(Customer.id == obj_in.customer_id).first()
        if not customer:
            raise NotFoundError(message="Customer not found", resource="Customer", resource_id=obj_in.customer_id)
        
        # Validate template exists
        if obj_in.template_id:
            template = db.query(Template).filter(Template.id == obj_in.template_id).first()
            if not template:
                raise NotFoundError(message="Template not found", resource="Template", resource_id=obj_in.template_id)
        
        # Validate exclusive type requires user_ids
        if obj_in.task_type == TaskType.EXCLUSIVE and not obj_in.user_ids:
            raise ValidationError(message="user_ids required for exclusive task type", field="user_ids")
        
        # Create task
        task = Task(
            customer_id=obj_in.customer_id,
            template_id=obj_in.template_id,
            title=obj_in.title,
            task_type=obj_in.task_type,
            quantity=obj_in.quantity,
            material_ids=obj_in.material_ids,
            target_user_ids={"user_ids": obj_in.user_ids} if obj_in.user_ids else None,
            input_params=obj_in.input_params,
            status=TaskStatus.PENDING,
            progress=0,
            completed_count=0,
            failed_count=0
        )
        
        db.add(task)
        db.commit()
        db.refresh(task)
        
        return task
    
    def get_progress(self, db: Session, task_id: int) -> Dict[str, Any]:
        """
        Get task progress information.
        """
        task = self.get(db, task_id)
        if not task:
            raise NotFoundError(message="Task not found", resource="Task", resource_id=task_id)
        
        return {
            "id": task.id,
            "status": task.status,
            "progress": task.progress,
            "quantity": task.quantity,
            "completed_count": task.completed_count,
            "failed_count": task.failed_count,
            "error_message": task.error_message,
            "started_at": task.started_at,
            "completed_at": task.completed_at
        }
    
    def cancel_task(self, db: Session, *, task_id: int) -> Task:
        """
        Cancel a pending or running task.
        """
        task = self.get(db, task_id)
        if not task:
            raise NotFoundError(message="Task not found", resource="Task", resource_id=task_id)
        
        if task.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
            raise BusinessError(
                message="Can only cancel pending or running tasks",
                code="INVALID_STATUS",
                details={"current_status": task.status.value}
            )
        
        task.status = TaskStatus.CANCELLED
        task.completed_at = datetime.utcnow()
        db.commit()
        db.refresh(task)
        
        return task
    
    def update_status(
        self,
        db: Session,
        *,
        task_id: int,
        status: TaskStatus,
        progress: Optional[int] = None,
        error_message: Optional[str] = None
    ) -> Task:
        """
        Update task status (used by executor).
        """
        task = self.get(db, task_id)
        if not task:
            raise NotFoundError(message="Task not found", resource="Task", resource_id=task_id)
        
        task.status = status
        if progress is not None:
            task.progress = progress
        if error_message:
            task.error_message = error_message
        
        if status == TaskStatus.RUNNING and not task.started_at:
            task.started_at = datetime.utcnow()
        elif status in [TaskStatus.SUCCEEDED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
            task.completed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(task)
        
        return task
    
    def get_stats(self, db: Session, customer_id: Optional[int] = None) -> Dict[str, int]:
        """
        Get task statistics by status.
        """
        query = db.query(Task.status, func.count(Task.id))
        
        if customer_id:
            query = query.filter(Task.customer_id == customer_id)
        
        query = query.group_by(Task.status)
        
        stats = {status.value: 0 for status in TaskStatus}
        for status, count in query.all():
            stats[status.value] = count
        
        return stats


# Service instance
task_service = TaskService(Task)
