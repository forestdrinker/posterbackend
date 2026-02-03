"""
Customer model for multi-tenant isolation.
"""
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.material import Material
    from app.models.template import Template


class Customer(Base, TimestampMixin):
    """
    客户表 - 支持多客户隔离
    例如: "东方红"、"三头六臂" 等独立客户
    """
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True, comment="客户名称")
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True, comment="客户编码")
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="客户Logo URL")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="客户描述")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="是否启用")
    
    # Relationships
    users: Mapped[List["User"]] = relationship("User", back_populates="customer", cascade="all, delete-orphan")
    materials: Mapped[List["Material"]] = relationship("Material", back_populates="customer", cascade="all, delete-orphan")
    templates: Mapped[List["Template"]] = relationship("Template", back_populates="customer", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Customer(id={self.id}, name='{self.name}', code='{self.code}')>"
