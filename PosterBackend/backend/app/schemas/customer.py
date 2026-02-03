"""
Customer schemas for API validation and serialization.
"""
import re
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class CustomerBase(BaseModel):
    """客户基础字段"""
    name: str = Field(..., min_length=1, max_length=100, description="客户名称")
    code: str = Field(..., min_length=1, max_length=50, description="客户编码，如 'dfh' 代表东方红")
    logo_url: Optional[str] = Field(None, max_length=500, description="客户Logo URL")
    description: Optional[str] = Field(None, description="客户描述")
    
    @field_validator('code')
    @classmethod
    def validate_code(cls, v: str) -> str:
        """验证 code 只包含字母、数字和下划线"""
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('客户编码只能包含字母、数字和下划线')
        return v.lower()  # 转换为小写


class CustomerCreate(CustomerBase):
    """创建客户"""
    pass


class CustomerUpdate(BaseModel):
    """更新客户（所有字段可选）"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    logo_url: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CustomerResponse(CustomerBase):
    """客户响应"""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CustomerWithStats(CustomerResponse):
    """客户响应（含统计信息）"""
    user_count: int = Field(0, description="用户数量")
    material_count: int = Field(0, description="素材数量")
    template_count: int = Field(0, description="模板数量")


class CustomerList(BaseModel):
    """客户列表响应"""
    items: List[CustomerResponse]
    total: int
    page: int
    page_size: int
    pages: int
