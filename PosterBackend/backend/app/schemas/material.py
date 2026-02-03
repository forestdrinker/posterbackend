"""
Material schemas for API validation and serialization.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from app.models.material import MaterialType, MaterialScope


class MaterialBase(BaseModel):
    """素材基础字段"""
    name: str = Field(..., min_length=1, max_length=200, description="素材名称")
    type: MaterialType = Field(..., description="素材类型")
    scope: MaterialScope = Field(MaterialScope.COMMON, description="作用域: common/exclusive")
    tags: Optional[str] = Field(None, max_length=500, description="标签，逗号分隔")
    description: Optional[str] = Field(None, description="描述")


class MaterialCreate(MaterialBase):
    """创建素材（通过API直接创建，非上传）"""
    customer_id: int = Field(..., description="所属客户ID")
    exclusive_user_id: Optional[int] = Field(None, description="专属用户ID（scope=exclusive时）")
    file_url: Optional[str] = Field(None, max_length=500, description="文件URL")
    content: Optional[str] = Field(None, description="文本内容（文案类）")
    thumbnail_url: Optional[str] = Field(None, max_length=500, description="缩略图URL")


class MaterialUpload(BaseModel):
    """上传素材时的元数据"""
    customer_id: int = Field(..., description="所属客户ID")
    type: MaterialType = Field(..., description="素材类型")
    name: Optional[str] = Field(None, max_length=200, description="素材名称（默认使用文件名）")
    scope: MaterialScope = Field(MaterialScope.COMMON, description="作用域")
    exclusive_user_id: Optional[int] = Field(None, description="专属用户ID")
    tags: Optional[str] = Field(None, max_length=500, description="标签")
    description: Optional[str] = Field(None, description="描述")


class MaterialUpdate(BaseModel):
    """更新素材（所有字段可选）"""
    name: Optional[str] = Field(None, max_length=200)
    type: Optional[MaterialType] = None
    scope: Optional[MaterialScope] = None
    exclusive_user_id: Optional[int] = None
    tags: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CopywritingCreate(BaseModel):
    """创建文案素材"""
    customer_id: int = Field(..., description="所属客户ID")
    name: str = Field(..., min_length=1, max_length=200, description="素材名称")
    content: str = Field(..., min_length=1, description="文案内容")
    scope: MaterialScope = Field(MaterialScope.COMMON, description="作用域")
    exclusive_user_id: Optional[int] = Field(None, description="专属用户ID")
    tags: Optional[str] = Field(None, max_length=500, description="标签")


class MaterialResponse(BaseModel):
    """素材响应"""
    id: int
    customer_id: int
    name: str
    type: MaterialType
    scope: MaterialScope
    exclusive_user_id: Optional[int] = None
    file_url: Optional[str] = None
    content: Optional[str] = None
    thumbnail_url: Optional[str] = None
    tags: Optional[str] = None
    description: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MaterialBrief(BaseModel):
    """素材简要信息"""
    id: int
    name: str
    type: MaterialType
    file_url: Optional[str] = None
    thumbnail_url: Optional[str] = None

    class Config:
        from_attributes = True


class MaterialList(BaseModel):
    """素材列表响应"""
    items: List[MaterialResponse]
    total: int
    page: int
    page_size: int
    pages: int


class MaterialStats(BaseModel):
    """素材统计"""
    logo: int = 0
    case: int = 0
    copywriting: int = 0
    background: int = 0
    qrcode: int = 0
    avatar: int = 0
    other: int = 0


class BatchDeleteRequest(BaseModel):
    """批量删除请求"""
    ids: List[int] = Field(..., min_length=1, description="素材ID列表")
    delete_files: bool = Field(True, description="是否同时删除文件")


class BatchUpdateTypeRequest(BaseModel):
    """批量更新类型请求"""
    ids: List[int] = Field(..., min_length=1, description="素材ID列表")
    new_type: MaterialType = Field(..., description="新素材类型")


class BatchOperationResponse(BaseModel):
    """批量操作响应"""
    success: bool = True
    affected_count: int = Field(..., description="影响的记录数")
    message: str = Field("操作成功", description="操作结果消息")
