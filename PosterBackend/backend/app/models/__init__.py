"""
Models package - exports all models for easy import.
"""
from app.models.base import Base, TimestampMixin
from app.models.customer import Customer
from app.models.user import User
from app.models.material import Material, MaterialType, MaterialScope
from app.models.template import Template
from app.models.task import Task, TaskStatus, TaskType
from app.models.product import Product, ApprovalStatus, ProductType
from app.models.config import SystemConfig

__all__ = [
    # Base
    "Base",
    "TimestampMixin",
    # Models
    "Customer",
    "User",
    "Material",
    "Template",
    "Task",
    "Product",
    "SystemConfig",
    # Enums
    "MaterialType",
    "MaterialScope",
    "TaskStatus",
    "ApprovalStatus",
]
