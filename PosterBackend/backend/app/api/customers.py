"""
Customer management API routes.
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.customer import customer_service
from app.schemas.customer import (
    CustomerCreate, CustomerUpdate, CustomerResponse, 
    CustomerWithStats, CustomerList
)

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("/", response_model=CustomerList, summary="获取客户列表")
async def list_customers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query(None, description="搜索关键词（名称或编码）"),
    db: Session = Depends(get_db)
):
    """
    获取客户列表，支持分页和关键词搜索。
    
    - **keyword**: 可以搜索客户名称或编码
    - **page**: 页码，从1开始
    - **page_size**: 每页数量，最大100
    """
    result = customer_service.search(
        db,
        keyword=keyword,
        page=page,
        page_size=page_size
    )
    return result


@router.get("/{customer_id}", response_model=CustomerWithStats, summary="获取客户详情")
async def get_customer(customer_id: int, db: Session = Depends(get_db)):
    """
    根据ID获取客户详情，包含关联数据统计。
    
    返回值包含：
    - **user_count**: 该客户下的用户数量
    - **material_count**: 该客户下的素材数量
    - **template_count**: 该客户下的模板数量
    """
    return customer_service.get_with_stats(db, customer_id)


@router.post("/", response_model=CustomerResponse, status_code=201, summary="创建客户")
async def create_customer(data: CustomerCreate, db: Session = Depends(get_db)):
    """
    创建新客户。
    
    - **name**: 客户名称（必填）
    - **code**: 客户编码（必填，唯一，只能包含字母、数字和下划线）
    - **logo_url**: 客户Logo URL（可选）
    - **description**: 客户描述（可选）
    
    客户编码会自动转换为小写。
    """
    return customer_service.create_customer(db, obj_in=data)


@router.put("/{customer_id}", response_model=CustomerResponse, summary="更新客户")
async def update_customer(
    customer_id: int, 
    data: CustomerUpdate, 
    db: Session = Depends(get_db)
):
    """
    更新客户信息。
    
    只需要传递需要更新的字段。
    注意：客户编码（code）创建后不可修改。
    """
    return customer_service.update_customer(db, customer_id=customer_id, obj_in=data)


@router.delete("/{customer_id}", status_code=204, summary="删除客户")
async def delete_customer(
    customer_id: int,
    force: bool = Query(False, description="强制删除（忽略关联数据检查）"),
    db: Session = Depends(get_db)
):
    """
    删除客户（软删除）。
    
    - 默认情况下，如果客户下有用户、素材或模板，将拒绝删除
    - 设置 **force=true** 可以强制删除（关联数据不会被删除）
    """
    customer_service.delete_customer(db, customer_id=customer_id, force=force)
    return None
