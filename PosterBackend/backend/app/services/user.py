"""
User business logic service.
"""
import os
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List, BinaryIO
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.services.base import CRUDBase
from app.models import User, Customer
from app.schemas.user import UserCreate, UserUpdate, UserImportResult
from app.exceptions import NotFoundError, BusinessError, ValidationError
from app.utils.logger import logger


# Upload directory for QR codes
QRCODE_DIR = "../uploads/qrcodes"
os.makedirs(QRCODE_DIR, exist_ok=True)


class UserService(CRUDBase[User, UserCreate, UserUpdate]):
    """
    User service with business logic.
    """
    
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
        Search users with filters.
        """
        query = db.query(User)
        
        if active_only:
            query = query.filter(User.is_active == True)
        
        if customer_id:
            query = query.filter(User.customer_id == customer_id)
        
        if keyword:
            pattern = f"%{keyword}%"
            query = query.filter(
                or_(
                    User.name.ilike(pattern),
                    User.phone.ilike(pattern),
                    User.wechat.ilike(pattern)
                )
            )
        
        # Order by name
        query = query.order_by(User.name)
        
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
    
    def create_user(self, db: Session, *, obj_in: UserCreate) -> User:
        """
        Create a new user.
        """
        # Verify customer exists
        customer = db.query(Customer).filter(Customer.id == obj_in.customer_id).first()
        if not customer:
            raise NotFoundError(message="Customer not found", resource="Customer", resource_id=obj_in.customer_id)
        
        # Check phone uniqueness within customer
        if obj_in.phone:
            existing = db.query(User).filter(
                User.customer_id == obj_in.customer_id,
                User.phone == obj_in.phone
            ).first()
            if existing:
                raise BusinessError(
                    message="Phone number already exists for this customer",
                    code="DUPLICATE_PHONE",
                    details={"phone": obj_in.phone}
                )
        
        user = User(
            customer_id=obj_in.customer_id,
            name=obj_in.name,
            phone=obj_in.phone,
            wechat=obj_in.wechat,
            qrcode_url=obj_in.qrcode_url,
            avatar_url=obj_in.avatar_url,
            extra_info=obj_in.extra_info,
            is_active=obj_in.is_active
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        return user
    
    def upload_qrcode(
        self,
        db: Session,
        *,
        user_id: int,
        file: BinaryIO,
        filename: str
    ) -> Dict[str, str]:
        """
        Upload QR code image for a user.
        """
        user = self.get(db, user_id)
        if not user:
            raise NotFoundError(message="User not found", resource="User", resource_id=user_id)
        
        # Generate unique filename
        ext = os.path.splitext(filename)[1] or ".png"
        new_filename = f"qr_{user_id}_{uuid.uuid4().hex[:8]}{ext}"
        file_path = os.path.join(QRCODE_DIR, new_filename)
        
        # Save file
        with open(file_path, "wb") as f:
            f.write(file.read())
        
        # Update user
        user.qrcode_path = file_path
        user.qrcode_url = f"/uploads/qrcodes/{new_filename}"
        db.commit()
        db.refresh(user)
        
        logger.info(f"Uploaded QR code for user {user_id}: {file_path}")
        
        return {
            "user_id": user_id,
            "qrcode_url": user.qrcode_url,
            "qrcode_path": user.qrcode_path
        }
    
    def import_users(
        self,
        db: Session,
        *,
        customer_id: int,
        rows: List[Dict[str, Any]]
    ) -> UserImportResult:
        """
        Import users from parsed data.
        """
        # Verify customer exists
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise NotFoundError(message="Customer not found", resource="Customer", resource_id=customer_id)
        
        success_count = 0
        failed_count = 0
        errors = []
        
        for i, row in enumerate(rows, start=1):
            try:
                name = row.get("name", "").strip() or row.get("姓名", "").strip()
                if not name:
                    raise ValueError("Name is required")
                
                phone = row.get("phone", "").strip() or row.get("手机号", "").strip() or None
                wechat = row.get("wechat", "").strip() or row.get("微信号", "").strip() or None
                remark = row.get("remark", "").strip() or row.get("备注", "").strip() or None
                
                # Check phone uniqueness
                if phone:
                    existing = db.query(User).filter(
                        User.customer_id == customer_id,
                        User.phone == phone
                    ).first()
                    if existing:
                        raise ValueError(f"Phone {phone} already exists")
                
                # Create user
                user = User(
                    customer_id=customer_id,
                    name=name,
                    phone=phone,
                    wechat=wechat,
                    extra_info={"remark": remark} if remark else None,
                    is_active=True
                )
                db.add(user)
                success_count += 1
                
            except Exception as e:
                failed_count += 1
                errors.append({
                    "row": i,
                    "data": row,
                    "error": str(e)
                })
        
        db.commit()
        
        logger.info(f"Imported users for customer {customer_id}: {success_count} success, {failed_count} failed")
        
        return UserImportResult(
            total_rows=len(rows),
            success_count=success_count,
            failed_count=failed_count,
            errors=errors
        )
    
    def get_by_phone(self, db: Session, customer_id: int, phone: str) -> Optional[User]:
        """
        Get user by phone within a customer.
        """
        return db.query(User).filter(
            User.customer_id == customer_id,
            User.phone == phone
        ).first()
    
    def batch_delete(self, db: Session, *, ids: List[int]) -> Dict[str, int]:
        """
        Batch delete users (soft delete).
        """
        count = 0
        for user_id in ids:
            user = self.get(db, user_id)
            if user:
                user.is_active = False
                count += 1
        db.commit()
        return {"deleted_count": count}


# Service instance
user_service = UserService(User)
