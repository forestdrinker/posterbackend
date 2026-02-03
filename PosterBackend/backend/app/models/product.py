"""
Product model for generated outputs with approval workflow.
"""
import enum
from datetime import datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, ForeignKey, Text, Enum, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.task import Task
    from app.models.customer import Customer


class ApprovalStatus(str, enum.Enum):
    """Approval status enumeration."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ProductType(str, enum.Enum):
    """Product type enumeration."""
    UNIVERSAL = "universal"       # For all users
    PERSONALIZED = "personalized" # For specific user


class Product(Base, TimestampMixin):
    """
    Product model - generated final outputs.
    
    Contains approval workflow and file management.
    """
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Relations
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id: Mapped[Optional[int]] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Product info
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, comment="Product title")
    product_type: Mapped[ProductType] = mapped_column(
        Enum(ProductType), default=ProductType.UNIVERSAL, nullable=False, index=True, comment="Product type"
    )
    
    # File info
    file_url: Mapped[str] = mapped_column(String(500), nullable=False, comment="Product file URL")
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Local file path")
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Thumbnail URL")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Original source URL")
    
    # Approval workflow
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False, index=True, comment="Approval status"
    )
    review_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Review comment")
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="Reviewer name")
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, comment="Review timestamp")
    
    # Extra data
    extra_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Additional metadata")
    
    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", backref="products")
    task: Mapped[Optional["Task"]] = relationship("Task", back_populates="products")
    user: Mapped[Optional["User"]] = relationship("User", back_populates="products")

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, type={self.product_type.value}, status={self.approval_status.value})>"
