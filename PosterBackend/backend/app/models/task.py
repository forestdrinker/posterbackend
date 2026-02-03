"""
Task model for tracking generation jobs.
"""
import enum
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import String, ForeignKey, Text, Enum, Integer, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.product import Product
    from app.models.customer import Customer
    from app.models.template import Template


class TaskStatus(str, enum.Enum):
    """Task status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskType(str, enum.Enum):
    """Task type enumeration."""
    COMMON = "common"           # Common materials for all users
    EXCLUSIVE = "exclusive"     # Exclusive materials for specific users


class Task(Base, TimestampMixin):
    """
    Task model - records generation jobs.
    
    Tracks who generated what, when, with what parameters.
    """
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Relations
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    template_id: Mapped[Optional[int]] = mapped_column(ForeignKey("templates.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Task info
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, comment="Task title")
    task_type: Mapped[TaskType] = mapped_column(
        Enum(TaskType), default=TaskType.COMMON, nullable=False, index=True, comment="Task type"
    )
    
    # Input configuration
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False, comment="Number to generate")
    material_ids: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Material IDs used")
    target_user_ids: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Target users for exclusive")
    input_params: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Additional input parameters")
    
    # Execution state
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False, index=True, comment="Task status"
    )
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Progress 0-100")
    completed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Completed items")
    failed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Failed items")
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False, comment="Retry attempts")
    
    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Error message if failed")
    error_details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Detailed error info")
    
    # External references
    external_task_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True, comment="External API task ID")
    
    # Timing
    started_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, comment="When execution started")
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, comment="When execution completed")
    
    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", backref="tasks")
    template: Mapped[Optional["Template"]] = relationship("Template", backref="tasks")
    user: Mapped[Optional["User"]] = relationship("User", back_populates="tasks")
    products: Mapped[List["Product"]] = relationship("Product", back_populates="task", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, type={self.task_type.value}, status={self.status.value})>"
