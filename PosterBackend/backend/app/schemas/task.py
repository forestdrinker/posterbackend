"""
Task schemas for API validation and serialization.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from app.models.task import TaskStatus, TaskType


class TaskCreate(BaseModel):
    """Create task request."""
    customer_id: int = Field(..., description="Customer ID")
    template_id: int = Field(..., description="Template ID to use")
    material_ids: Optional[Dict[str, Any]] = Field(
        None, 
        description="Material IDs: {logo: id, case: id, background: id, ...}"
    )
    quantity: int = Field(1, ge=1, le=100, description="Number of items to generate")
    task_type: TaskType = Field(TaskType.COMMON, description="Task type: common or exclusive")
    user_ids: Optional[List[int]] = Field(
        None, 
        description="Target user IDs (required for exclusive type)"
    )
    title: Optional[str] = Field(None, max_length=200, description="Task title")
    input_params: Optional[Dict[str, Any]] = Field(
        None, 
        description="Additional parameters for generation"
    )


class TaskUpdate(BaseModel):
    """Update task request (limited fields)."""
    title: Optional[str] = Field(None, max_length=200)
    input_params: Optional[Dict[str, Any]] = None


class TaskResponse(BaseModel):
    """Task response."""
    id: int
    customer_id: int
    template_id: Optional[int] = None
    user_id: Optional[int] = None
    title: Optional[str] = None
    task_type: TaskType
    quantity: int
    material_ids: Optional[Dict[str, Any]] = None
    target_user_ids: Optional[Dict[str, Any]] = None
    input_params: Optional[Dict[str, Any]] = None
    status: TaskStatus
    progress: int
    completed_count: int
    failed_count: int
    retry_count: int
    error_message: Optional[str] = None
    external_task_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskBrief(BaseModel):
    """Brief task info for lists."""
    id: int
    title: Optional[str] = None
    task_type: TaskType
    status: TaskStatus
    progress: int
    quantity: int
    completed_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class TaskList(BaseModel):
    """Paginated task list."""
    items: List[TaskResponse]
    total: int
    page: int
    page_size: int
    pages: int


class TaskProgress(BaseModel):
    """Task progress response."""
    id: int
    status: TaskStatus
    progress: int
    quantity: int
    completed_count: int
    failed_count: int
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class TaskExecutionResult(BaseModel):
    """Result from task execution."""
    success: bool
    product_id: Optional[int] = None
    file_url: Optional[str] = None
    error: Optional[str] = None
