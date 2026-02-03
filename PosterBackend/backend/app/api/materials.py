"""
Material management API routes.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MaterialType, MaterialScope
from app.services.material import material_service
from app.services.file import file_service
from app.schemas.material import (
    MaterialCreate, MaterialUpdate, MaterialResponse, MaterialList,
    MaterialStats, CopywritingCreate, BatchDeleteRequest, 
    BatchUpdateTypeRequest, BatchOperationResponse
)
from app.exceptions import ValidationError

router = APIRouter(prefix="/materials", tags=["Materials"])


@router.get("/", response_model=MaterialList, summary="获取素材列表")
async def list_materials(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    customer_id: Optional[int] = Query(None, description="按客户ID筛选"),
    type: Optional[MaterialType] = Query(None, description="按素材类型筛选"),
    scope: Optional[MaterialScope] = Query(None, description="按作用域筛选"),
    keyword: Optional[str] = Query(None, description="搜索名称或标签"),
    db: Session = Depends(get_db)
):
    """
    获取素材列表，支持多条件筛选。
    
    - **customer_id**: 按客户筛选
    - **type**: 按类型筛选 (logo/case/copywriting/background/qrcode/avatar/other)
    - **scope**: 按作用域筛选 (common/exclusive)
    - **keyword**: 搜索名称或标签
    """
    return material_service.search(
        db,
        customer_id=customer_id,
        material_type=type,
        scope=scope,
        keyword=keyword,
        page=page,
        page_size=page_size
    )


@router.get("/stats/{customer_id}", response_model=MaterialStats, summary="获取素材统计")
async def get_material_stats(customer_id: int, db: Session = Depends(get_db)):
    """
    获取指定客户的素材数量统计（按类型分组）。
    """
    stats = material_service.get_stats_by_customer(db, customer_id)
    return MaterialStats(**stats)


@router.get("/{material_id}", response_model=MaterialResponse, summary="获取素材详情")
async def get_material(material_id: int, db: Session = Depends(get_db)):
    """根据ID获取素材详情"""
    material = material_service.get(db, material_id)
    if not material:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="素材不存在", resource="Material", resource_id=material_id)
    return material


@router.post("/upload", response_model=MaterialResponse, status_code=201, summary="上传素材文件")
async def upload_material(
    file: UploadFile = File(..., description="素材文件"),
    customer_id: int = Form(..., description="客户ID"),
    type: MaterialType = Form(..., description="素材类型"),
    name: Optional[str] = Form(None, description="素材名称（默认使用文件名）"),
    scope: MaterialScope = Form(MaterialScope.COMMON, description="作用域"),
    exclusive_user_id: Optional[int] = Form(None, description="专属用户ID"),
    tags: Optional[str] = Form(None, description="标签，逗号分隔"),
    description: Optional[str] = Form(None, description="描述"),
    db: Session = Depends(get_db)
):
    """
    上传单个素材文件。
    
    文件存储路径: uploads/materials/{customer_code}/{type}/{filename}
    
    支持的文件类型: jpg, jpeg, png, gif, webp, svg, mp4, mov, avi, webm
    """
    # Validate file
    is_valid, error_msg = file_service.validate_file(file)
    if not is_valid:
        raise ValidationError(message=error_msg, field="file")
    
    # Get customer code
    customer_code = material_service.get_customer_code(db, customer_id)
    
    # Save file
    filename, file_url, file_size = await file_service.save_file(
        file, customer_code, type.value
    )
    
    # Use original filename as name if not provided
    material_name = name or file.filename
    
    # Create database record
    material = material_service.create_from_upload(
        db,
        customer_id=customer_id,
        material_type=type,
        name=material_name,
        file_url=file_url,
        scope=scope,
        exclusive_user_id=exclusive_user_id,
        tags=tags,
        description=description
    )
    
    return material


@router.post("/upload/batch", response_model=List[MaterialResponse], status_code=201, summary="批量上传素材")
async def upload_materials_batch(
    files: List[UploadFile] = File(..., description="素材文件列表"),
    customer_id: int = Form(..., description="客户ID"),
    type: MaterialType = Form(..., description="素材类型"),
    scope: MaterialScope = Form(MaterialScope.COMMON, description="作用域"),
    tags: Optional[str] = Form(None, description="标签，逗号分隔"),
    db: Session = Depends(get_db)
):
    """
    批量上传素材文件（最多10个）。
    
    所有文件将使用相同的类型、作用域和标签。
    """
    if len(files) > 10:
        raise ValidationError(message="单次最多上传10个文件", field="files")
    
    # Get customer code
    customer_code = material_service.get_customer_code(db, customer_id)
    
    results = []
    for file in files:
        # Validate file
        is_valid, error_msg = file_service.validate_file(file)
        if not is_valid:
            continue  # Skip invalid files
        
        # Save file
        filename, file_url, file_size = await file_service.save_file(
            file, customer_code, type.value
        )
        
        # Create database record
        material = material_service.create_from_upload(
            db,
            customer_id=customer_id,
            material_type=type,
            name=file.filename,
            file_url=file_url,
            scope=scope,
            tags=tags
        )
        results.append(material)
    
    return results


@router.post("/copywriting", response_model=MaterialResponse, status_code=201, summary="创建文案素材")
async def create_copywriting(data: CopywritingCreate, db: Session = Depends(get_db)):
    """
    创建文案类素材（纯文本，无文件）。
    """
    return material_service.create_copywriting(
        db,
        customer_id=data.customer_id,
        name=data.name,
        content=data.content,
        scope=data.scope,
        exclusive_user_id=data.exclusive_user_id,
        tags=data.tags
    )


@router.put("/{material_id}", response_model=MaterialResponse, summary="更新素材")
async def update_material(
    material_id: int,
    data: MaterialUpdate,
    db: Session = Depends(get_db)
):
    """更新素材信息"""
    return material_service.update_material(db, material_id=material_id, obj_in=data)


@router.delete("/{material_id}", status_code=204, summary="删除素材")
async def delete_material(
    material_id: int,
    delete_file: bool = Query(True, description="是否同时删除文件"),
    db: Session = Depends(get_db)
):
    """
    删除素材。
    
    - 默认同时删除物理文件
    - 设置 delete_file=false 只删除数据库记录
    """
    material_service.delete_material(db, material_id=material_id, delete_file=delete_file)
    return None


@router.post("/batch/delete", response_model=BatchOperationResponse, summary="批量删除素材")
async def batch_delete_materials(
    request: BatchDeleteRequest,
    db: Session = Depends(get_db)
):
    """
    批量删除素材。
    
    - **ids**: 要删除的素材ID列表
    - **delete_files**: 是否同时删除物理文件
    """
    count = material_service.batch_delete(
        db, 
        material_ids=request.ids, 
        delete_files=request.delete_files
    )
    return BatchOperationResponse(
        affected_count=count,
        message=f"成功删除 {count} 个素材"
    )


@router.post("/batch/update-type", response_model=BatchOperationResponse, summary="批量更新素材类型")
async def batch_update_material_type(
    request: BatchUpdateTypeRequest,
    db: Session = Depends(get_db)
):
    """
    批量更新素材类型。
    
    - **ids**: 要更新的素材ID列表
    - **new_type**: 新的素材类型
    
    注意：文件会被移动到新类型对应的目录
    """
    count = material_service.batch_update_type(
        db,
        material_ids=request.ids,
        new_type=request.new_type
    )
    return BatchOperationResponse(
        affected_count=count,
        message=f"成功更新 {count} 个素材的类型"
    )
