"""
Material business logic service.
"""
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.services.base import CRUDBase
from app.services.file import file_service
from app.models import Material, MaterialType, MaterialScope, Customer, Task, Product
from app.schemas.material import MaterialCreate, MaterialUpdate
from app.exceptions import NotFoundError, BusinessError, ValidationError


class MaterialService(CRUDBase[Material, MaterialCreate, MaterialUpdate]):
    """
    Material service with business logic.
    """
    
    def get_customer_code(self, db: Session, customer_id: int) -> str:
        """Get customer code by ID."""
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise NotFoundError(message="客户不存在", resource="Customer", resource_id=customer_id)
        return customer.code
    
    def search(
        self,
        db: Session,
        *,
        customer_id: Optional[int] = None,
        material_type: Optional[MaterialType] = None,
        scope: Optional[MaterialScope] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        Search materials with filters.
        
        Args:
            db: Database session
            customer_id: Filter by customer
            material_type: Filter by type
            scope: Filter by scope
            keyword: Search in name/tags
            page: Page number
            page_size: Items per page
            
        Returns:
            Paginated material list
        """
        query = db.query(Material).filter(Material.is_active == True)
        
        if customer_id:
            query = query.filter(Material.customer_id == customer_id)
        
        if material_type:
            query = query.filter(Material.type == material_type)
        
        if scope:
            query = query.filter(Material.scope == scope)
        
        if keyword:
            search_pattern = f"%{keyword}%"
            query = query.filter(
                (Material.name.ilike(search_pattern)) |
                (Material.tags.ilike(search_pattern))
            )
        
        # Order by created_at desc
        query = query.order_by(Material.created_at.desc())
        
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
    
    def create_from_upload(
        self,
        db: Session,
        *,
        customer_id: int,
        material_type: MaterialType,
        name: str,
        file_url: str,
        scope: MaterialScope = MaterialScope.COMMON,
        exclusive_user_id: Optional[int] = None,
        tags: Optional[str] = None,
        description: Optional[str] = None,
        content: Optional[str] = None
    ) -> Material:
        """
        Create material record from uploaded file.
        
        Args:
            db: Database session
            customer_id: Customer ID
            material_type: Material type
            name: Material name
            file_url: URL of uploaded file
            scope: Material scope
            exclusive_user_id: User ID if exclusive
            tags: Comma-separated tags
            description: Description
            content: Text content (for copywriting)
            
        Returns:
            Created material
        """
        # Validate customer exists
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise NotFoundError(message="客户不存在", resource="Customer", resource_id=customer_id)
        
        # Create material
        material = Material(
            customer_id=customer_id,
            name=name,
            type=material_type,
            scope=scope,
            exclusive_user_id=exclusive_user_id,
            file_url=file_url,
            content=content,
            tags=tags,
            description=description,
            is_active=True
        )
        
        db.add(material)
        db.commit()
        db.refresh(material)
        
        return material
    
    def create_copywriting(
        self,
        db: Session,
        *,
        customer_id: int,
        name: str,
        content: str,
        scope: MaterialScope = MaterialScope.COMMON,
        exclusive_user_id: Optional[int] = None,
        tags: Optional[str] = None
    ) -> Material:
        """
        Create copywriting material (text only, no file).
        
        Args:
            db: Database session
            customer_id: Customer ID
            name: Material name
            content: Text content
            scope: Material scope
            exclusive_user_id: User ID if exclusive
            tags: Comma-separated tags
            
        Returns:
            Created material
        """
        return self.create_from_upload(
            db,
            customer_id=customer_id,
            material_type=MaterialType.COPYWRITING,
            name=name,
            file_url=None,
            scope=scope,
            exclusive_user_id=exclusive_user_id,
            content=content,
            tags=tags
        )
    
    def update_material(
        self, db: Session, *, material_id: int, obj_in: MaterialUpdate
    ) -> Material:
        """
        Update material with validation.
        """
        material = self.get(db, material_id)
        if not material:
            raise NotFoundError(message="素材不存在", resource="Material", resource_id=material_id)
        
        return self.update(db, db_obj=material, obj_in=obj_in)
    
    def check_material_in_use(self, db: Session, material_id: int) -> Dict[str, int]:
        """
        Check if material is referenced by tasks or products.
        
        Returns:
            Dict with task_count and product_count
        """
        # Note: This would need proper foreign key references in Task/Product
        # For now, we'll assume materials can be deleted freely
        # You can add actual checks when Task/Product have material references
        return {"task_count": 0, "product_count": 0}
    
    def delete_material(
        self, db: Session, *, material_id: int, delete_file: bool = True
    ) -> Material:
        """
        Delete material and optionally its file.
        
        Args:
            db: Database session
            material_id: Material ID
            delete_file: Whether to delete the physical file
            
        Returns:
            Deleted material
            
        Raises:
            NotFoundError: If material not found
        """
        material = self.get(db, material_id)
        if not material:
            raise NotFoundError(message="素材不存在", resource="Material", resource_id=material_id)
        
        # Delete file if exists
        if delete_file and material.file_url:
            file_service.delete_file(material.file_url)
        
        # Hard delete from database
        db.delete(material)
        db.commit()
        
        return material
    
    def batch_delete(
        self, db: Session, *, material_ids: List[int], delete_files: bool = True
    ) -> int:
        """
        Batch delete materials.
        
        Args:
            db: Database session
            material_ids: List of material IDs to delete
            delete_files: Whether to delete physical files
            
        Returns:
            Number of deleted materials
        """
        deleted_count = 0
        
        for material_id in material_ids:
            try:
                self.delete_material(db, material_id=material_id, delete_file=delete_files)
                deleted_count += 1
            except NotFoundError:
                continue
        
        return deleted_count
    
    def batch_update_type(
        self,
        db: Session,
        *,
        material_ids: List[int],
        new_type: MaterialType
    ) -> int:
        """
        Batch update material type.
        
        Args:
            db: Database session
            material_ids: List of material IDs
            new_type: New material type
            
        Returns:
            Number of updated materials
        """
        updated_count = 0
        
        for material_id in material_ids:
            material = self.get(db, material_id)
            if material:
                # Move file if exists
                if material.file_url:
                    customer_code = self.get_customer_code(db, material.customer_id)
                    new_url = file_service.move_file(
                        material.file_url,
                        customer_code,
                        new_type.value
                    )
                    if new_url:
                        material.file_url = new_url
                
                material.type = new_type
                updated_count += 1
        
        db.commit()
        return updated_count
    
    def get_stats_by_customer(self, db: Session, customer_id: int) -> Dict[str, int]:
        """
        Get material statistics by type for a customer.
        
        Args:
            db: Database session
            customer_id: Customer ID
            
        Returns:
            Dict of type:count pairs
        """
        stats = {}
        
        for mt in MaterialType:
            count = db.query(func.count(Material.id)).filter(
                Material.customer_id == customer_id,
                Material.type == mt,
                Material.is_active == True
            ).scalar() or 0
            stats[mt.value] = count
        
        return stats


# Service instance
material_service = MaterialService(Material)
