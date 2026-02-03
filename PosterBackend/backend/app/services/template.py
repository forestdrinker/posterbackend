"""
Template business logic service.
"""
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.services.base import CRUDBase
from app.models import Template, Customer
from app.schemas.template import TemplateCreate, TemplateUpdate
from app.exceptions import NotFoundError, DuplicateError, BusinessError


class TemplateService(CRUDBase[Template, TemplateCreate, TemplateUpdate]):
    """
    Template service with business logic.
    """
    
    def get_by_code(self, db: Session, code: str, customer_id: int) -> Optional[Template]:
        """Get template by code within a customer."""
        return db.query(Template).filter(
            Template.code == code.lower(),
            Template.customer_id == customer_id
        ).first()
    
    def search(
        self,
        db: Session,
        *,
        customer_id: Optional[int] = None,
        keyword: Optional[str] = None,
        active_only: bool = True,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        Search templates with filters.
        """
        query = db.query(Template)
        
        if active_only:
            query = query.filter(Template.is_active == True)
        
        if customer_id:
            query = query.filter(Template.customer_id == customer_id)
        
        if keyword:
            pattern = f"%{keyword}%"
            query = query.filter(
                (Template.name.ilike(pattern)) |
                (Template.code.ilike(pattern)) |
                (Template.description.ilike(pattern))
            )
        
        # Default templates first, then by name
        query = query.order_by(Template.is_default.desc(), Template.name)
        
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
    
    def create_template(self, db: Session, *, obj_in: TemplateCreate) -> Template:
        """
        Create template with validation.
        """
        # Verify customer exists
        customer = db.query(Customer).filter(Customer.id == obj_in.customer_id).first()
        if not customer:
            raise NotFoundError(message="Customer not found", resource="Customer", resource_id=obj_in.customer_id)
        
        # Check code uniqueness within customer
        existing = self.get_by_code(db, obj_in.code, obj_in.customer_id)
        if existing:
            raise DuplicateError(message="Template code already exists for this customer", field="code", value=obj_in.code)
        
        # If setting as default, unset other defaults
        if obj_in.is_default:
            self._unset_defaults(db, obj_in.customer_id)
        
        # Create template
        template = Template(
            customer_id=obj_in.customer_id,
            name=obj_in.name,
            code=obj_in.code.lower(),
            description=obj_in.description,
            width=obj_in.width,
            height=obj_in.height,
            background_type=obj_in.background_type,
            background_value=obj_in.background_value,
            elements_config=obj_in.elements_config,
            prompt_template=obj_in.prompt_template,
            workflow_id=obj_in.workflow_id,
            is_default=obj_in.is_default,
            is_active=True
        )
        
        db.add(template)
        db.commit()
        db.refresh(template)
        
        return template
    
    def update_template(
        self, db: Session, *, template_id: int, obj_in: TemplateUpdate
    ) -> Template:
        """
        Update template with validation.
        """
        template = self.get(db, template_id)
        if not template:
            raise NotFoundError(message="Template not found", resource="Template", resource_id=template_id)
        
        # If setting as default, unset other defaults
        if obj_in.is_default is True and not template.is_default:
            self._unset_defaults(db, template.customer_id)
        
        return self.update(db, db_obj=template, obj_in=obj_in)
    
    def copy_template(
        self,
        db: Session,
        *,
        template_id: int,
        new_name: str,
        new_code: str,
        target_customer_id: Optional[int] = None
    ) -> Template:
        """
        Create a copy of an existing template.
        """
        # Get source template
        source = self.get(db, template_id)
        if not source:
            raise NotFoundError(message="Source template not found", resource="Template", resource_id=template_id)
        
        # Determine target customer
        customer_id = target_customer_id or source.customer_id
        
        # Verify target customer exists
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise NotFoundError(message="Target customer not found", resource="Customer", resource_id=customer_id)
        
        # Check code uniqueness
        existing = self.get_by_code(db, new_code, customer_id)
        if existing:
            raise DuplicateError(message="Template code already exists", field="code", value=new_code)
        
        # Create copy
        new_template = Template(
            customer_id=customer_id,
            name=new_name,
            code=new_code.lower(),
            description=source.description,
            width=source.width,
            height=source.height,
            background_type=source.background_type,
            background_value=source.background_value,
            elements_config=source.elements_config.copy() if source.elements_config else None,
            prompt_template=source.prompt_template,
            workflow_id=source.workflow_id,
            preview_url=None,  # Don't copy preview
            is_default=False,
            is_active=True
        )
        
        db.add(new_template)
        db.commit()
        db.refresh(new_template)
        
        return new_template
    
    def set_default(self, db: Session, *, template_id: int) -> Template:
        """
        Set a template as the default for its customer.
        """
        template = self.get(db, template_id)
        if not template:
            raise NotFoundError(message="Template not found", resource="Template", resource_id=template_id)
        
        # Unset other defaults
        self._unset_defaults(db, template.customer_id)
        
        # Set this as default
        template.is_default = True
        db.commit()
        db.refresh(template)
        
        return template
    
    def get_default(self, db: Session, customer_id: int) -> Optional[Template]:
        """
        Get the default template for a customer.
        """
        return db.query(Template).filter(
            Template.customer_id == customer_id,
            Template.is_default == True,
            Template.is_active == True
        ).first()
    
    def get_preview(self, db: Session, template_id: int) -> Dict[str, Any]:
        """
        Get template preview configuration.
        """
        template = self.get(db, template_id)
        if not template:
            raise NotFoundError(message="Template not found", resource="Template", resource_id=template_id)
        
        return {
            "id": template.id,
            "name": template.name,
            "code": template.code,
            "customer_id": template.customer_id,
            "dimensions": {
                "width": template.width,
                "height": template.height
            },
            "background": {
                "type": template.background_type,
                "value": template.background_value
            },
            "elements": template.elements_config,
            "ai_config": {
                "prompt_template": template.prompt_template,
                "workflow_id": template.workflow_id
            } if template.prompt_template or template.workflow_id else None
        }
    
    def delete_template(self, db: Session, *, template_id: int) -> Template:
        """
        Delete template (soft delete).
        """
        template = self.get(db, template_id)
        if not template:
            raise NotFoundError(message="Template not found", resource="Template", resource_id=template_id)
        
        return self.delete(db, id=template_id, soft=True)
    
    def _unset_defaults(self, db: Session, customer_id: int) -> None:
        """Unset all default flags for a customer's templates."""
        db.query(Template).filter(
            Template.customer_id == customer_id,
            Template.is_default == True
        ).update({"is_default": False})


# Service instance
template_service = TemplateService(Template)
