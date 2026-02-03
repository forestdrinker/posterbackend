"""
Customer business logic service.
"""
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from app.services.base import CRUDBase
from app.models import Customer, User, Material, Template
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.exceptions import NotFoundError, DuplicateError, BusinessError


class CustomerService(CRUDBase[Customer, CustomerCreate, CustomerUpdate]):
    """
    Customer service with business logic.
    """
    
    def get_by_code(self, db: Session, code: str) -> Optional[Customer]:
        """Get customer by code."""
        return db.query(Customer).filter(Customer.code == code.lower()).first()
    
    def search(
        self,
        db: Session,
        *,
        keyword: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        active_only: bool = True
    ) -> Dict[str, Any]:
        """
        Search customers by keyword (name or code).
        
        Args:
            db: Database session
            keyword: Search keyword (matches name or code)
            page: Page number
            page_size: Items per page
            active_only: Filter active customers only
            
        Returns:
            Paginated customer list
        """
        query = db.query(Customer)
        
        if active_only:
            query = query.filter(Customer.is_active == True)
        
        if keyword:
            search_pattern = f"%{keyword}%"
            query = query.filter(
                or_(
                    Customer.name.ilike(search_pattern),
                    Customer.code.ilike(search_pattern)
                )
            )
        
        # Order by created_at desc
        query = query.order_by(Customer.created_at.desc())
        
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
    
    def get_with_stats(self, db: Session, customer_id: int) -> Dict[str, Any]:
        """
        Get customer with related statistics.
        
        Args:
            db: Database session
            customer_id: Customer ID
            
        Returns:
            Customer data with user_count, material_count, template_count
            
        Raises:
            NotFoundError: If customer not found
        """
        customer = self.get(db, customer_id)
        if not customer:
            raise NotFoundError(message="客户不存在", resource="Customer", resource_id=customer_id)
        
        # Count related records
        user_count = db.query(func.count(User.id)).filter(
            User.customer_id == customer_id,
            User.is_active == True
        ).scalar() or 0
        
        material_count = db.query(func.count(Material.id)).filter(
            Material.customer_id == customer_id,
            Material.is_active == True
        ).scalar() or 0
        
        template_count = db.query(func.count(Template.id)).filter(
            Template.customer_id == customer_id,
            Template.is_active == True
        ).scalar() or 0
        
        return {
            "id": customer.id,
            "name": customer.name,
            "code": customer.code,
            "logo_url": customer.logo_url,
            "description": customer.description,
            "is_active": customer.is_active,
            "created_at": customer.created_at,
            "updated_at": customer.updated_at,
            "user_count": user_count,
            "material_count": material_count,
            "template_count": template_count
        }
    
    def create_customer(
        self, db: Session, *, obj_in: CustomerCreate
    ) -> Customer:
        """
        Create a new customer with validation.
        
        Args:
            db: Database session
            obj_in: Customer creation data
            
        Returns:
            Created customer
            
        Raises:
            DuplicateError: If code already exists
        """
        # Check if code already exists
        existing = self.get_by_code(db, obj_in.code)
        if existing:
            raise DuplicateError(
                message="客户编码已存在",
                field="code",
                value=obj_in.code
            )
        
        return self.create(db, obj_in=obj_in)
    
    def update_customer(
        self, db: Session, *, customer_id: int, obj_in: CustomerUpdate
    ) -> Customer:
        """
        Update customer with validation.
        
        Args:
            db: Database session
            customer_id: Customer ID
            obj_in: Update data
            
        Returns:
            Updated customer
            
        Raises:
            NotFoundError: If customer not found
        """
        customer = self.get(db, customer_id)
        if not customer:
            raise NotFoundError(message="客户不存在", resource="Customer", resource_id=customer_id)
        
        return self.update(db, db_obj=customer, obj_in=obj_in)
    
    def delete_customer(
        self, db: Session, *, customer_id: int, force: bool = False
    ) -> Customer:
        """
        Delete customer with relation check.
        
        Args:
            db: Database session
            customer_id: Customer ID
            force: If True, ignore relation check and soft delete anyway
            
        Returns:
            Deleted customer
            
        Raises:
            NotFoundError: If customer not found
            BusinessError: If customer has related data and force=False
        """
        customer = self.get(db, customer_id)
        if not customer:
            raise NotFoundError(message="客户不存在", resource="Customer", resource_id=customer_id)
        
        # Check for related data
        if not force:
            user_count = db.query(func.count(User.id)).filter(
                User.customer_id == customer_id
            ).scalar() or 0
            
            material_count = db.query(func.count(Material.id)).filter(
                Material.customer_id == customer_id
            ).scalar() or 0
            
            template_count = db.query(func.count(Template.id)).filter(
                Template.customer_id == customer_id
            ).scalar() or 0
            
            if user_count > 0 or material_count > 0 or template_count > 0:
                raise BusinessError(
                    message="无法删除：该客户下存在关联数据",
                    code="HAS_RELATIONS",
                    details={
                        "user_count": user_count,
                        "material_count": material_count,
                        "template_count": template_count
                    }
                )
        
        # Soft delete
        return self.delete(db, id=customer_id, soft=True)


# Service instance
customer_service = CustomerService(Customer)
