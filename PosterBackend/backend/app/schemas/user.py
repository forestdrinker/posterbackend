"""
User schemas for API validation and serialization.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    """Create user request."""
    customer_id: int = Field(..., description="Customer ID")
    name: str = Field(..., min_length=1, max_length=50, description="User name")
    phone: Optional[str] = Field(None, max_length=20, description="Phone number")
    wechat: Optional[str] = Field(None, max_length=50, description="WeChat ID")
    qrcode_url: Optional[str] = Field(None, max_length=500, description="QR code image URL")
    avatar_url: Optional[str] = Field(None, max_length=500, description="Avatar URL")
    extra_info: Optional[Dict[str, Any]] = Field(None, description="Additional custom fields")
    is_active: bool = Field(True, description="Is active")


class UserUpdate(BaseModel):
    """Update user request."""
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    wechat: Optional[str] = Field(None, max_length=50)
    qrcode_url: Optional[str] = Field(None, max_length=500)
    avatar_url: Optional[str] = Field(None, max_length=500)
    extra_info: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    """User response."""
    id: int
    customer_id: int
    name: str
    phone: Optional[str] = None
    wechat: Optional[str] = None
    qrcode_url: Optional[str] = None
    qrcode_path: Optional[str] = None
    avatar_url: Optional[str] = None
    extra_info: Optional[Dict[str, Any]] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserBrief(BaseModel):
    """Brief user info for lists."""
    id: int
    name: str
    phone: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class UserList(BaseModel):
    """Paginated user list."""
    items: List[UserResponse]
    total: int
    page: int
    page_size: int
    pages: int


class UserImportRow(BaseModel):
    """Single row for user import."""
    name: str = Field(..., min_length=1, description="User name (required)")
    phone: Optional[str] = Field(None, description="Phone number")
    wechat: Optional[str] = Field(None, description="WeChat ID")
    remark: Optional[str] = Field(None, description="Remark")


class UserImportResult(BaseModel):
    """Result of user import operation."""
    total_rows: int
    success_count: int
    failed_count: int
    errors: List[Dict[str, Any]] = []


class QRCodeUploadResponse(BaseModel):
    """Response for QR code upload."""
    user_id: int
    qrcode_url: str
    qrcode_path: str
