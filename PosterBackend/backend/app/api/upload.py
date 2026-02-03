"""
File upload API routes.
"""
import os
import uuid
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from pydantic import BaseModel

router = APIRouter(prefix="/upload", tags=["Upload"])

# Upload directory
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class UploadResponse(BaseModel):
    """上传响应"""
    filename: str
    original_filename: str
    file_url: str
    size: int
    content_type: Optional[str] = None


class MultiUploadResponse(BaseModel):
    """批量上传响应"""
    files: List[UploadResponse]
    total: int



@router.post("/", response_model=UploadResponse, summary="上传文件")
async def upload_file(
    file: UploadFile = File(..., description="要上传的文件"),
    folder: str = Query("default", description="存储子目录")
):
    """
    上传单个文件。
    支持图片、视频等常见格式。
    """
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    # Generate unique filename
    ext = os.path.splitext(file.filename)[1].lower()
    unique_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    
    # Create folder if needed
    folder_path = os.path.join(UPLOAD_DIR, folder)
    os.makedirs(folder_path, exist_ok=True)
    
    # Save file
    file_path = os.path.join(folder_path, unique_name)
    content = await file.read()
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    # Generate URL (relative path for now)
    file_url = f"/{UPLOAD_DIR}/{folder}/{unique_name}"
    
    return UploadResponse(
        filename=unique_name,
        original_filename=file.filename,
        file_url=file_url,
        size=len(content),
        content_type=file.content_type
    )


@router.post("/batch", response_model=MultiUploadResponse, summary="批量上传文件")
async def upload_files(
    files: List[UploadFile] = File(..., description="要上传的文件列表"),
    folder: str = Query("default", description="存储子目录")
):

    """
    批量上传多个文件。
    最多支持10个文件同时上传。
    """
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files per upload")
    
    results = []
    for file in files:
        if not file.filename:
            continue
            
        ext = os.path.splitext(file.filename)[1].lower()
        unique_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
        
        folder_path = os.path.join(UPLOAD_DIR, folder)
        os.makedirs(folder_path, exist_ok=True)
        
        file_path = os.path.join(folder_path, unique_name)
        content = await file.read()
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        file_url = f"/{UPLOAD_DIR}/{folder}/{unique_name}"
        
        results.append(UploadResponse(
            filename=unique_name,
            original_filename=file.filename,
            file_url=file_url,
            size=len(content),
            content_type=file.content_type
        ))
    
    return MultiUploadResponse(files=results, total=len(results))


@router.delete("/{folder}/{filename}", status_code=204, summary="删除文件")
async def delete_file(folder: str, filename: str):
    """删除已上传的文件"""
    file_path = os.path.join(UPLOAD_DIR, folder, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    os.remove(file_path)
    return None
