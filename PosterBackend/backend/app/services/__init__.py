"""
Services package - exports all services for easy import.
"""
from app.services.base import CRUDBase
from app.services.crud import (
    CustomerService, UserService, MaterialService, 
    TemplateService, TaskService, ProductService, ConfigService,
    customer_service, user_service, material_service,
    template_service, task_service, product_service, config_service
)

__all__ = [
    # Base class
    "CRUDBase",
    # Service classes
    "CustomerService",
    "UserService",
    "MaterialService",
    "TemplateService",
    "TaskService",
    "ProductService",
    "ConfigService",
    # Service instances
    "customer_service",
    "user_service",
    "material_service",
    "template_service",
    "task_service",
    "product_service",
    "config_service",
]
