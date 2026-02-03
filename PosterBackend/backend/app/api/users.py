"""
User management API routes.
"""
import io
import csv
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.user import user_service
from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse, UserList,
    UserImportResult, QRCodeUploadResponse
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=UserList, summary="Get user list")
async def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    customer_id: Optional[int] = Query(None, description="Filter by customer ID"),
    keyword: Optional[str] = Query(None, description="Search in name/phone/wechat"),
    active_only: bool = Query(True, description="Only return active users"),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of users.
    
    - **customer_id**: Filter by customer
    - **keyword**: Search in name, phone, or wechat
    - **active_only**: Only return active users (default: True)
    """
    return user_service.search(
        db,
        customer_id=customer_id,
        keyword=keyword,
        active_only=active_only,
        page=page,
        page_size=page_size
    )


@router.get("/{user_id}", response_model=UserResponse, summary="Get user detail")
async def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get user by ID."""
    user = user_service.get(db, user_id)
    if not user:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="User not found", resource="User", resource_id=user_id)
    return user


@router.post("/", response_model=UserResponse, status_code=201, summary="Create user")
async def create_user(data: UserCreate, db: Session = Depends(get_db)):
    """
    Create a new user.
    
    Phone must be unique within the same customer.
    """
    return user_service.create_user(db, obj_in=data)


@router.put("/{user_id}", response_model=UserResponse, summary="Update user")
async def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db)
):
    """Update user information."""
    user = user_service.get(db, user_id)
    if not user:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="User not found", resource="User", resource_id=user_id)
    return user_service.update(db, db_obj=user, obj_in=data)


@router.delete("/{user_id}", status_code=204, summary="Delete user")
async def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Delete (deactivate) a user."""
    user = user_service.get(db, user_id)
    if not user:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="User not found", resource="User", resource_id=user_id)
    user.is_active = False
    db.commit()
    return None


@router.post("/{user_id}/qrcode", response_model=QRCodeUploadResponse, summary="Upload QR code")
async def upload_qrcode(
    user_id: int,
    file: UploadFile = File(..., description="QR code image file"),
    db: Session = Depends(get_db)
):
    """
    Upload a QR code image for a user.
    
    Supported formats: PNG, JPG, JPEG
    """
    # Validate file type
    allowed_types = ["image/png", "image/jpeg", "image/jpg"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Allowed: PNG, JPG")
    
    return user_service.upload_qrcode(
        db,
        user_id=user_id,
        file=file.file,
        filename=file.filename
    )


@router.post("/import", response_model=UserImportResult, summary="Import users from file")
async def import_users(
    customer_id: int = Query(..., description="Customer ID to import users into"),
    file: UploadFile = File(..., description="CSV or Excel file"),
    db: Session = Depends(get_db)
):
    """
    Import users from CSV or Excel file.
    
    **CSV Format:**
    ```
    姓名,手机号,微信号,备注
    张三,138xxx,zhangsan,备注
    ```
    
    **Column Mapping:**
    - 姓名/name: User name (required)
    - 手机号/phone: Phone number
    - 微信号/wechat: WeChat ID
    - 备注/remark: Remark
    
    Returns detailed import result with success/failure counts and error details.
    """
    # Read file content
    content = await file.read()
    
    # Parse based on file type
    rows = []
    filename = file.filename.lower()
    
    if filename.endswith(".csv"):
        # Parse CSV
        try:
            # Try UTF-8 first, then GBK
            try:
                text = content.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = content.decode("gbk")
            
            reader = csv.DictReader(io.StringIO(text))
            rows = list(reader)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"CSV parsing error: {str(e)}")
    
    elif filename.endswith(".xlsx") or filename.endswith(".xls"):
        # Parse Excel
        try:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content))
            ws = wb.active
            
            # Get headers from first row
            headers = [cell.value for cell in ws[1]]
            
            # Parse data rows
            for row in ws.iter_rows(min_row=2, values_only=True):
                if any(row):  # Skip empty rows
                    row_dict = {headers[i]: (row[i] or "") for i in range(len(headers)) if i < len(row)}
                    rows.append(row_dict)
        except ImportError:
            raise HTTPException(status_code=400, detail="Excel support requires openpyxl. Please install it or use CSV format.")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Excel parsing error: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format. Use CSV or Excel.")
    
    if not rows:
        raise HTTPException(status_code=400, detail="No data rows found in file")
    
    return user_service.import_users(db, customer_id=customer_id, rows=rows)


@router.post("/batch-delete", summary="Batch delete users")
async def batch_delete_users(
    ids: List[int] = Query(..., description="User IDs to delete"),
    db: Session = Depends(get_db)
):
    """
    Batch delete (deactivate) multiple users.
    """
    result = user_service.batch_delete(db, ids=ids)
    return {"success": True, "data": result}
