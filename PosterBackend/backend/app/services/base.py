"""
Generic CRUD service base class.
Reduces repetitive code for common database operations.
"""
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc

from app.models.base import Base

# Type variables for generic CRUD
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class CRUDBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """
    Generic CRUD base class with common database operations.
    
    Usage:
        class CustomerService(CRUDBase[Customer, CustomerCreate, CustomerUpdate]):
            pass
        
        customer_service = CustomerService(Customer)
    """
    
    def __init__(self, model: Type[ModelType]):
        """
        Initialize CRUD service with model class.
        
        Args:
            model: SQLAlchemy model class
        """
        self.model = model
    
    def get(self, db: Session, id: int) -> Optional[ModelType]:
        """
        Get a single record by ID.
        
        Args:
            db: Database session
            id: Record ID
            
        Returns:
            Model instance or None if not found
        """
        return db.query(self.model).filter(self.model.id == id).first()
    
    def get_by_field(
        self, db: Session, field: str, value: Any
    ) -> Optional[ModelType]:
        """
        Get a single record by a specific field.
        
        Args:
            db: Database session
            field: Field name to filter by
            value: Value to match
            
        Returns:
            Model instance or None if not found
        """
        return db.query(self.model).filter(
            getattr(self.model, field) == value
        ).first()
    
    def get_multi(
        self,
        db: Session,
        *,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
        order_desc: bool = False,
        active_only: bool = True
    ) -> Dict[str, Any]:
        """
        Get multiple records with pagination and filtering.
        
        Args:
            db: Database session
            page: Page number (1-indexed)
            page_size: Number of records per page
            filters: Dictionary of field:value pairs to filter by
            order_by: Field name to order by
            order_desc: If True, order descending
            active_only: If True and model has is_active field, filter active only
            
        Returns:
            Dictionary with items, total, page, page_size, pages
        """
        query = db.query(self.model)
        
        # Apply active filter if model has is_active field
        if active_only and hasattr(self.model, 'is_active'):
            query = query.filter(self.model.is_active == True)
        
        # Apply filters
        if filters:
            for field, value in filters.items():
                if value is not None and hasattr(self.model, field):
                    query = query.filter(getattr(self.model, field) == value)
        
        # Apply ordering
        if order_by and hasattr(self.model, order_by):
            order_col = getattr(self.model, order_by)
            query = query.order_by(desc(order_col) if order_desc else asc(order_col))
        elif hasattr(self.model, 'created_at'):
            # Default: order by created_at desc
            query = query.order_by(desc(self.model.created_at))
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        # Calculate pages
        pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages
        }
    
    def create(
        self, db: Session, *, obj_in: Union[CreateSchemaType, Dict[str, Any]]
    ) -> ModelType:
        """
        Create a new record.
        
        Args:
            db: Database session
            obj_in: Pydantic schema or dictionary with creation data
            
        Returns:
            Created model instance
        """
        if isinstance(obj_in, dict):
            create_data = obj_in
        else:
            create_data = obj_in.model_dump()
        
        db_obj = self.model(**create_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def update(
        self,
        db: Session,
        *,
        db_obj: ModelType,
        obj_in: Union[UpdateSchemaType, Dict[str, Any]]
    ) -> ModelType:
        """
        Update an existing record.
        
        Args:
            db: Database session
            db_obj: Existing model instance
            obj_in: Pydantic schema or dictionary with update data
            
        Returns:
            Updated model instance
        """
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj
    
    def delete(self, db: Session, *, id: int, soft: bool = True) -> Optional[ModelType]:
        """
        Delete a record.
        
        Args:
            db: Database session
            id: Record ID
            soft: If True and model has is_active, perform soft delete
            
        Returns:
            Deleted model instance or None if not found
        """
        obj = db.query(self.model).filter(self.model.id == id).first()
        if not obj:
            return None
        
        if soft and hasattr(obj, 'is_active'):
            obj.is_active = False
            db.commit()
            db.refresh(obj)
        else:
            db.delete(obj)
            db.commit()
        
        return obj
    
    def exists(self, db: Session, id: int) -> bool:
        """
        Check if a record exists.
        
        Args:
            db: Database session
            id: Record ID
            
        Returns:
            True if record exists, False otherwise
        """
        return db.query(self.model).filter(self.model.id == id).first() is not None
    
    def count(
        self, db: Session, *, filters: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Count records matching filters.
        
        Args:
            db: Database session
            filters: Dictionary of field:value pairs to filter by
            
        Returns:
            Number of matching records
        """
        query = db.query(self.model)
        
        if filters:
            for field, value in filters.items():
                if value is not None and hasattr(self.model, field):
                    query = query.filter(getattr(self.model, field) == value)
        
        return query.count()
