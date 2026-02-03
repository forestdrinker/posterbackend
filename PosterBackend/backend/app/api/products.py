"""
Product management API routes.
"""
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ApprovalStatus, ProductType
from app.services.product import product_service
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductList,
    ProductStats, ReviewRequest, BatchReviewRequest, BatchReviewResponse
)

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=ProductList, summary="Get product list")
async def list_products(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    customer_id: Optional[int] = Query(None, description="Filter by customer ID"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    task_id: Optional[int] = Query(None, description="Filter by task ID"),
    status: Optional[ApprovalStatus] = Query(None, description="Filter by approval status"),
    product_type: Optional[ProductType] = Query(None, description="Filter by product type"),
    date_from: Optional[date] = Query(None, description="Filter from date"),
    date_to: Optional[date] = Query(None, description="Filter to date"),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of products.
    
    - **customer_id**: Filter by customer
    - **status**: Filter by approval status (pending/approved/rejected)
    - **product_type**: Filter by type (universal/personalized)
    - **date_from/date_to**: Filter by date range
    """
    return product_service.search(
        db,
        customer_id=customer_id,
        user_id=user_id,
        task_id=task_id,
        status=status,
        product_type=product_type,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size
    )


@router.get("/stats", response_model=ProductStats, summary="Get product statistics")
async def get_product_stats(
    customer_id: Optional[int] = Query(None, description="Filter by customer ID"),
    include_by_customer: bool = Query(False, description="Include stats by customer"),
    include_by_date: bool = Query(False, description="Include stats by date (last 7 days)"),
    db: Session = Depends(get_db)
):
    """
    Get product statistics.
    
    Returns counts by status, type, and optionally by customer and date.
    """
    return product_service.get_stats(
        db,
        customer_id=customer_id,
        include_by_customer=include_by_customer,
        include_by_date=include_by_date
    )


@router.get("/{product_id}", response_model=ProductResponse, summary="Get product detail")
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get product by ID."""
    product = product_service.get(db, product_id)
    if not product:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Product not found", resource="Product", resource_id=product_id)
    return product


@router.post("/", response_model=ProductResponse, status_code=201, summary="Create product")
async def create_product(data: ProductCreate, db: Session = Depends(get_db)):
    """
    Create a new product.
    
    Usually called by task executor, not directly by users.
    """
    return product_service.create_product(db, obj_in=data)


@router.put("/{product_id}", response_model=ProductResponse, summary="Update product")
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db)
):
    """Update product information (title, thumbnail, metadata)."""
    product = product_service.get(db, product_id)
    if not product:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Product not found", resource="Product", resource_id=product_id)
    return product_service.update(db, db_obj=product, obj_in=data)


@router.post("/{product_id}/review", response_model=ProductResponse, summary="Review product")
async def review_product(
    product_id: int,
    data: ReviewRequest,
    db: Session = Depends(get_db)
):
    """
    Review a product (approve or reject).
    
    - **action**: `approve` or `reject`
    - **comment**: Optional review comment
    - **reviewer**: Optional reviewer name
    """
    return product_service.review_product(
        db,
        product_id=product_id,
        action=data.action,
        comment=data.comment,
        reviewer=data.reviewer
    )


@router.post("/batch-review", response_model=BatchReviewResponse, summary="Batch review products")
async def batch_review_products(
    data: BatchReviewRequest,
    db: Session = Depends(get_db)
):
    """
    Batch review multiple products.
    
    - **ids**: List of product IDs to review
    - **action**: `approve` or `reject`
    - **comment**: Optional review comment
    """
    return product_service.batch_review(
        db,
        ids=data.ids,
        action=data.action,
        comment=data.comment,
        reviewer=data.reviewer
    )


@router.delete("/{product_id}", status_code=204, summary="Delete product")
async def delete_product(
    product_id: int,
    delete_file: bool = Query(True, description="Also delete the file"),
    db: Session = Depends(get_db)
):
    """
    Delete a product.
    
    - **delete_file**: If True, also delete the associated file (default: True)
    """
    product_service.delete_product(db, product_id=product_id, delete_file=delete_file)
    return None
