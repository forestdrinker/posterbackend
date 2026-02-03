"""
Task management API routes.
"""
import asyncio
from typing import Optional
from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import TaskStatus, TaskType
from app.services.task import task_service
from app.services.task_executor import task_executor
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse, TaskList, TaskProgress
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/", response_model=TaskList, summary="Get task list")
async def list_tasks(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    customer_id: Optional[int] = Query(None, description="Filter by customer ID"),
    status: Optional[TaskStatus] = Query(None, description="Filter by status"),
    task_type: Optional[TaskType] = Query(None, description="Filter by task type"),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of tasks.
    
    - **customer_id**: Filter by customer
    - **status**: Filter by status (pending/running/succeeded/failed/cancelled)
    - **task_type**: Filter by type (common/exclusive)
    """
    return task_service.search(
        db,
        customer_id=customer_id,
        status=status,
        task_type=task_type,
        page=page,
        page_size=page_size
    )


@router.get("/stats", summary="Get task statistics")
async def get_task_stats(
    customer_id: Optional[int] = Query(None, description="Filter by customer ID"),
    db: Session = Depends(get_db)
):
    """
    Get task count by status.
    """
    stats = task_service.get_stats(db, customer_id)
    return {"success": True, "data": stats}


@router.get("/{task_id}", response_model=TaskResponse, summary="Get task detail")
async def get_task(task_id: int, db: Session = Depends(get_db)):
    """Get task by ID."""
    task = task_service.get(db, task_id)
    if not task:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Task not found", resource="Task", resource_id=task_id)
    return task


@router.get("/{task_id}/progress", response_model=TaskProgress, summary="Get task progress")
async def get_task_progress(task_id: int, db: Session = Depends(get_db)):
    """
    Get task progress information.
    
    Returns current status, progress percentage, completed/failed counts.
    """
    return task_service.get_progress(db, task_id)


@router.post("/", response_model=TaskResponse, status_code=201, summary="Create task")
async def create_task(
    data: TaskCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Create a new generation task.
    
    The task will be queued and executed asynchronously.
    
    **Parameters:**
    - **customer_id**: Customer ID
    - **template_id**: Template to use for generation
    - **material_ids**: Dict of material IDs to use
      - Example: `{"logo": 1, "case": 2, "background": 3}`
    - **quantity**: Number of items to generate (1-100)
    - **task_type**: `common` or `exclusive`
    - **user_ids**: Required for exclusive type, list of target user IDs
    
    **Response:** Task object with status "pending"
    
    Poll `/api/tasks/{id}/progress` to check execution progress.
    """
    # Create task in database
    task = task_service.create_task(db, obj_in=data)
    
    # Queue async execution using run_in_executor pattern
    # Queue async execution
    background_tasks.add_task(task_executor.execute_task, task.id)
    
    return task


@router.post("/{task_id}/cancel", response_model=TaskResponse, summary="Cancel task")
async def cancel_task(task_id: int, db: Session = Depends(get_db)):
    """
    Cancel a pending or running task.
    
    - Pending tasks will be marked as cancelled immediately
    - Running tasks will be marked for cancellation (may complete current item)
    """
    return task_service.cancel_task(db, task_id=task_id)


@router.post("/{task_id}/retry", response_model=TaskResponse, summary="Retry failed task")
async def retry_task(
    task_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Retry a failed task.
    
    Resets the task status to pending and re-queues for execution.
    """
    task = task_service.get(db, task_id)
    if not task:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Task not found", resource="Task", resource_id=task_id)
    
    if task.status != TaskStatus.FAILED:
        from app.exceptions import BusinessError
        raise BusinessError(
            message="Can only retry failed tasks",
            code="INVALID_STATUS",
            details={"current_status": task.status.value}
        )
    
    # Reset task state
    task.status = TaskStatus.PENDING
    task.progress = 0
    task.completed_count = 0
    task.failed_count = 0
    task.retry_count = 0
    task.error_message = None
    task.started_at = None
    task.completed_at = None
    db.commit()
    db.refresh(task)
    
    # Queue async execution
    # Queue async execution
    background_tasks.add_task(task_executor.execute_task, task.id)
    
    return task
