"""
Product schemas for API validation and serialization.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

from app.models.product import ApprovalStatus, ProductType


class ProductCreate(BaseModel):
    """Create product request (usually created by task executor)."""
    customer_id: int = Field(..., description="Customer ID")
    task_id: Optional[int] = Field(None, description="Source task ID")
    user_id: Optional[int] = Field(None, description="Target user ID (for personalized)")
    title: Optional[str] = Field(None, max_length=200, description="Product title")
    product_type: ProductType = Field(ProductType.UNIVERSAL, description="Product type")
    file_url: str = Field(..., max_length=500, description="Product file URL")
    file_path: Optional[str] = Field(None, max_length=500, description="Local file path")
    thumbnail_url: Optional[str] = Field(None, max_length=500, description="Thumbnail URL")
    source_url: Optional[str] = Field(None, max_length=500, description="Original source URL")
    extra_data: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class ProductUpdate(BaseModel):
    """Update product request."""
    title: Optional[str] = Field(None, max_length=200)
    thumbnail_url: Optional[str] = Field(None, max_length=500)
    extra_data: Optional[Dict[str, Any]] = None


class ReviewRequest(BaseModel):
    """Single product review request."""
    action: str = Field(..., description="Review action: approve or reject")
    comment: Optional[str] = Field(None, max_length=500, description="Review comment")
    reviewer: Optional[str] = Field(None, max_length=100, description="Reviewer name")


class BatchReviewRequest(BaseModel):
    """Batch review request."""
    ids: List[int] = Field(..., min_length=1, description="Product IDs to review")
    action: str = Field(..., description="Review action: approve or reject")
    comment: Optional[str] = Field(None, max_length=500, description="Review comment")
    reviewer: Optional[str] = Field(None, max_length=100, description="Reviewer name")


class ProductResponse(BaseModel):
    """Product response."""
    id: int
    customer_id: int
    task_id: Optional[int] = None
    user_id: Optional[int] = None
    title: Optional[str] = None
    product_type: ProductType
    file_url: str
    file_path: Optional[str] = None
    thumbnail_url: Optional[str] = None
    source_url: Optional[str] = None
    approval_status: ApprovalStatus
    review_comment: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    extra_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductBrief(BaseModel):
    """Brief product info for lists."""
    id: int
    title: Optional[str] = None
    product_type: ProductType
    file_url: str
    thumbnail_url: Optional[str] = None
    approval_status: ApprovalStatus
    created_at: datetime

    class Config:
        from_attributes = True


class ProductList(BaseModel):
    """Paginated product list."""
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int
    pages: int


class ProductStats(BaseModel):
    """Product statistics."""
    total: int
    by_status: Dict[str, int]
    by_type: Dict[str, int]
    by_customer: Optional[Dict[str, int]] = None
    by_date: Optional[Dict[str, int]] = None


class BatchReviewResponse(BaseModel):
    """Batch review response."""
    success_count: int
    failed_count: int
    failed_ids: List[int] = []
