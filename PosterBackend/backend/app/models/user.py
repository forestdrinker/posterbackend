"""
User model with personalized information.
"""
from typing import List, Optional, Dict, Any, TYPE_CHECKING
from sqlalchemy import String, Boolean, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.material import Material
    from app.models.task import Task
    from app.models.product import Product


class User(Base, TimestampMixin):
    """
    User model - each customer's users.
    
    Contains personalized info like phone, wechat, QR code for generating exclusive materials.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Basic info
    name: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="User name")
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True, comment="Phone number")
    wechat: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="WeChat ID")
    
    # Personalized materials
    qrcode_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Personal QR code image URL")
    qrcode_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Local QR code file path")
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Avatar URL")
    
    # Extra customizable fields
    extra_info: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True, comment="Additional custom fields")
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True, comment="Is active")
    
    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="users")
    exclusive_materials: Mapped[List["Material"]] = relationship(
        "Material", back_populates="exclusive_user", 
        foreign_keys="Material.exclusive_user_id"
    )
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="user", cascade="all, delete-orphan")
    products: Mapped[List["Product"]] = relationship("Product", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, name='{self.name}', customer_id={self.customer_id})>"
