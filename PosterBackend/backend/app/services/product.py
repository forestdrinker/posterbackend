"""
Product business logic service.
"""
import os
from datetime import datetime, date
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date

from app.services.base import CRUDBase
from app.models import Product, ApprovalStatus, ProductType, Customer
from app.schemas.product import ProductCreate, ProductUpdate
from app.exceptions import NotFoundError, BusinessError, ValidationError
from app.utils.logger import logger


class ProductService(CRUDBase[Product, ProductCreate, ProductUpdate]):
    """
    Product service with business logic.
    """
    
    def search(
        self,
        db: Session,
        *,
        customer_id: Optional[int] = None,
        user_id: Optional[int] = None,
        task_id: Optional[int] = None,
        status: Optional[ApprovalStatus] = None,
        product_type: Optional[ProductType] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        Search products with filters.
        """
        query = db.query(Product)
        
        if customer_id:
            query = query.filter(Product.customer_id == customer_id)
        
        if user_id:
            query = query.filter(Product.user_id == user_id)
        
        if task_id:
            query = query.filter(Product.task_id == task_id)
        
        if status:
            query = query.filter(Product.approval_status == status)
        
        if product_type:
            query = query.filter(Product.product_type == product_type)
        
        if date_from:
            query = query.filter(cast(Product.created_at, Date) >= date_from)
        
        if date_to:
            query = query.filter(cast(Product.created_at, Date) <= date_to)
        
        # Order by created_at desc (newest first)
        query = query.order_by(Product.created_at.desc())
        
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
    
    def create_product(self, db: Session, *, obj_in: ProductCreate) -> Product:
        """
        Create a new product.
        """
        # Verify customer exists
        customer = db.query(Customer).filter(Customer.id == obj_in.customer_id).first()
        if not customer:
            raise NotFoundError(message="Customer not found", resource="Customer", resource_id=obj_in.customer_id)
        
        product = Product(
            customer_id=obj_in.customer_id,
            task_id=obj_in.task_id,
            user_id=obj_in.user_id,
            title=obj_in.title,
            product_type=obj_in.product_type,
            file_url=obj_in.file_url,
            file_path=obj_in.file_path,
            thumbnail_url=obj_in.thumbnail_url,
            source_url=obj_in.source_url,
            extra_data=obj_in.extra_data,
            approval_status=ApprovalStatus.PENDING
        )
        
        db.add(product)
        db.commit()
        db.refresh(product)
        
        return product
    
    def review_product(
        self,
        db: Session,
        *,
        product_id: int,
        action: str,
        comment: Optional[str] = None,
        reviewer: Optional[str] = None
    ) -> Product:
        """
        Review a product (approve or reject).
        """
        product = self.get(db, product_id)
        if not product:
            raise NotFoundError(message="Product not found", resource="Product", resource_id=product_id)
        
        # Validate action
        action = action.lower()
        if action not in ["approve", "reject"]:
            raise ValidationError(message="Action must be 'approve' or 'reject'", field="action")
        
        # Update status
        product.approval_status = ApprovalStatus.APPROVED if action == "approve" else ApprovalStatus.REJECTED
        product.review_comment = comment
        product.reviewed_by = reviewer
        product.reviewed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(product)
        
        logger.info(f"Product {product_id} {action}d by {reviewer or 'unknown'}")
        
        return product
    
    def batch_review(
        self,
        db: Session,
        *,
        ids: List[int],
        action: str,
        comment: Optional[str] = None,
        reviewer: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Batch review multiple products.
        """
        action = action.lower()
        if action not in ["approve", "reject"]:
            raise ValidationError(message="Action must be 'approve' or 'reject'", field="action")
        
        new_status = ApprovalStatus.APPROVED if action == "approve" else ApprovalStatus.REJECTED
        now = datetime.utcnow()
        
        success_count = 0
        failed_ids = []
        
        for product_id in ids:
            product = self.get(db, product_id)
            if product:
                product.approval_status = new_status
                product.review_comment = comment
                product.reviewed_by = reviewer
                product.reviewed_at = now
                success_count += 1
            else:
                failed_ids.append(product_id)
        
        db.commit()
        
        logger.info(f"Batch {action}: {success_count} succeeded, {len(failed_ids)} failed")
        
        return {
            "success_count": success_count,
            "failed_count": len(failed_ids),
            "failed_ids": failed_ids
        }
    
    def delete_product(self, db: Session, *, product_id: int, delete_file: bool = True) -> None:
        """
        Delete a product and optionally its file.
        """
        product = self.get(db, product_id)
        if not product:
            raise NotFoundError(message="Product not found", resource="Product", resource_id=product_id)
        
        # Delete file if requested
        if delete_file and product.file_path:
            try:
                if os.path.exists(product.file_path):
                    os.remove(product.file_path)
                    logger.info(f"Deleted file: {product.file_path}")
            except Exception as e:
                logger.warning(f"Failed to delete file {product.file_path}: {e}")
        
        # Delete from database
        db.delete(product)
        db.commit()
        
        logger.info(f"Deleted product {product_id}")
    
    def get_stats(
        self,
        db: Session,
        customer_id: Optional[int] = None,
        include_by_customer: bool = False,
        include_by_date: bool = False
    ) -> Dict[str, Any]:
        """
        Get product statistics.
        """
        query = db.query(Product)
        
        if customer_id:
            query = query.filter(Product.customer_id == customer_id)
        
        total = query.count()
        
        # By status
        status_query = db.query(Product.approval_status, func.count(Product.id))
        if customer_id:
            status_query = status_query.filter(Product.customer_id == customer_id)
        status_query = status_query.group_by(Product.approval_status)
        
        by_status = {status.value: 0 for status in ApprovalStatus}
        for status, count in status_query.all():
            by_status[status.value] = count
        
        # By type
        type_query = db.query(Product.product_type, func.count(Product.id))
        if customer_id:
            type_query = type_query.filter(Product.customer_id == customer_id)
        type_query = type_query.group_by(Product.product_type)
        
        by_type = {ptype.value: 0 for ptype in ProductType}
        for ptype, count in type_query.all():
            by_type[ptype.value] = count
        
        result = {
            "total": total,
            "by_status": by_status,
            "by_type": by_type
        }
        
        # By customer (optional)
        if include_by_customer and not customer_id:
            cust_query = db.query(Product.customer_id, func.count(Product.id)).group_by(Product.customer_id)
            result["by_customer"] = {str(cid): cnt for cid, cnt in cust_query.all()}
        
        # By date (optional, last 7 days)
        if include_by_date:
            date_query = db.query(
                cast(Product.created_at, Date),
                func.count(Product.id)
            )
            if customer_id:
                date_query = date_query.filter(Product.customer_id == customer_id)
            date_query = date_query.group_by(cast(Product.created_at, Date)).order_by(cast(Product.created_at, Date).desc()).limit(7)
            result["by_date"] = {str(d): cnt for d, cnt in date_query.all()}
        
        return result


# Service instance
product_service = ProductService(Product)
