"""
Concrete service implementations using CRUDBase.
"""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.services.base import CRUDBase
from app.models import (
    Customer, User, Material, Template, Task, Product, SystemConfig
)
from app.schemas import (
    CustomerCreate, CustomerUpdate,
    UserCreate, UserUpdate,
    MaterialCreate, MaterialUpdate,
    TemplateCreate, TemplateUpdate,
    TaskCreate, TaskUpdate,
    ProductCreate, ProductUpdate, ReviewRequest,
    ConfigCreate, ConfigUpdate
)


class CustomerService(CRUDBase[Customer, CustomerCreate, CustomerUpdate]):
    """Customer service with additional methods."""
    
    def get_by_code(self, db: Session, code: str) -> Optional[Customer]:
        """Get customer by code."""
        return self.get_by_field(db, "code", code)


class UserService(CRUDBase[User, UserCreate, UserUpdate]):
    """User service with additional methods."""
    
    def get_by_phone(self, db: Session, phone: str) -> Optional[User]:
        """Get user by phone number."""
        return self.get_by_field(db, "phone", phone)
    
    def get_by_customer(
        self, db: Session, customer_id: int, *, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """Get users by customer ID."""
        return self.get_multi(db, page=page, page_size=page_size, filters={"customer_id": customer_id})


class MaterialService(CRUDBase[Material, MaterialCreate, MaterialUpdate]):
    """Material service with additional methods."""
    
    def get_by_customer_and_type(
        self,
        db: Session,
        customer_id: int,
        material_type: str,
        *,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """Get materials by customer and type."""
        return self.get_multi(
            db, 
            page=page, 
            page_size=page_size, 
            filters={"customer_id": customer_id, "type": material_type}
        )
    
    def get_common_materials(
        self, db: Session, customer_id: int, *, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """Get common (non-exclusive) materials for a customer."""
        from app.models import MaterialScope
        return self.get_multi(
            db,
            page=page,
            page_size=page_size,
            filters={"customer_id": customer_id, "scope": MaterialScope.COMMON}
        )


class TemplateService(CRUDBase[Template, TemplateCreate, TemplateUpdate]):
    """Template service with additional methods."""
    
    def get_by_code(self, db: Session, code: str) -> Optional[Template]:
        """Get template by code."""
        return self.get_by_field(db, "code", code)


class TaskService(CRUDBase[Task, TaskCreate, TaskUpdate]):
    """Task service with additional methods."""
    
    def get_by_user(
        self, db: Session, user_id: int, *, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """Get tasks by user ID."""
        return self.get_multi(
            db, 
            page=page, 
            page_size=page_size, 
            filters={"user_id": user_id},
            active_only=False  # Tasks don't have is_active
        )
    
    def cancel(self, db: Session, task: Task) -> Task:
        """Cancel a pending or running task."""
        from app.models import TaskStatus
        if task.status in [TaskStatus.PENDING, TaskStatus.RUNNING]:
            task.status = TaskStatus.CANCELLED
            db.commit()
            db.refresh(task)
        return task


class ProductService(CRUDBase[Product, ProductCreate, ProductUpdate]):
    """Product service with additional methods."""
    
    def get_pending_approval(
        self, db: Session, *, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """Get products pending approval."""
        from app.models import ApprovalStatus
        return self.get_multi(
            db,
            page=page,
            page_size=page_size,
            filters={"approval_status": ApprovalStatus.PENDING},
            active_only=False
        )
    
    def approve(
        self, db: Session, product: Product, review: ReviewRequest
    ) -> Product:
        """Approve or reject a product."""
        from app.models import ApprovalStatus
        product.approval_status = ApprovalStatus.APPROVED if review.action == "approve" else ApprovalStatus.REJECTED
        product.review_comment = review.comment
        product.reviewed_by = review.reviewer
        db.commit()
        db.refresh(product)
        return product


class ConfigService(CRUDBase[SystemConfig, ConfigCreate, ConfigUpdate]):
    """SystemConfig service with additional methods."""
    
    def get_by_key(self, db: Session, key: str) -> Optional[SystemConfig]:
        """Get config by key."""
        return self.get_by_field(db, "key", key)
    
    def get_by_group(
        self, db: Session, group: str, *, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """Get configs by group."""
        return self.get_multi(db, page=page, page_size=page_size, filters={"group": group})
    
    def get_value(self, db: Session, key: str, default: str = "") -> str:
        """Get config value by key, return default if not found."""
        config = self.get_by_key(db, key)
        return config.value if config and config.value else default


# Service instances for easy import
customer_service = CustomerService(Customer)
user_service = UserService(User)
material_service = MaterialService(Material)
template_service = TemplateService(Template)
task_service = TaskService(Task)
product_service = ProductService(Product)
config_service = ConfigService(SystemConfig)
