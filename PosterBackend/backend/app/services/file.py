"""
File operations service.
Handles file uploads, storage, and deletion.
"""
import os
import uuid
import shutil
from datetime import datetime
from typing import Optional, List, Tuple
from pathlib import Path
from fastapi import UploadFile

from app.utils.logger import logger

# Base upload directory (relative to project root, not backend/)
# When running from backend/, this points to ../uploads
UPLOAD_BASE_DIR = "../uploads"
MATERIALS_DIR = f"{UPLOAD_BASE_DIR}/materials"

# Allowed image extensions
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm"}
ALLOWED_EXTENSIONS = ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS

# Max file size (10MB)
MAX_FILE_SIZE = 10 * 1024 * 1024


class FileService:
    """
    File operations service for handling uploads and file management.
    """
    
    def __init__(self, base_dir: str = MATERIALS_DIR):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
    
    def get_customer_dir(self, customer_code: str, material_type: str) -> str:
        """
        Get the directory path for a customer and material type.
        Creates the directory if it doesn't exist.
        
        Args:
            customer_code: Customer code (e.g., 'dfh')
            material_type: Material type (e.g., 'logo', 'case')
            
        Returns:
            Full directory path
        """
        dir_path = os.path.join(self.base_dir, customer_code, material_type)
        os.makedirs(dir_path, exist_ok=True)
        return dir_path
    
    def generate_filename(self, original_filename: str) -> str:
        """
        Generate a unique filename to avoid conflicts.
        Format: {timestamp}_{uuid8}.{ext}
        
        Args:
            original_filename: Original filename from upload
            
        Returns:
            Unique filename
        """
        ext = Path(original_filename).suffix.lower()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        return f"{timestamp}_{unique_id}{ext}"
    
    def validate_file(self, file: UploadFile) -> Tuple[bool, str]:
        """
        Validate uploaded file.
        
        Args:
            file: UploadFile object
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not file.filename:
            return False, "文件名不能为空"
        
        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return False, f"不支持的文件类型: {ext}"
        
        return True, ""
    
    def is_image(self, filename: str) -> bool:
        """Check if file is an image."""
        ext = Path(filename).suffix.lower()
        return ext in ALLOWED_IMAGE_EXTENSIONS
    
    def is_video(self, filename: str) -> bool:
        """Check if file is a video."""
        ext = Path(filename).suffix.lower()
        return ext in ALLOWED_VIDEO_EXTENSIONS
    
    async def save_file(
        self,
        file: UploadFile,
        customer_code: str,
        material_type: str
    ) -> Tuple[str, str, int]:
        """
        Save uploaded file to disk.
        
        Args:
            file: UploadFile object
            customer_code: Customer code
            material_type: Material type
            
        Returns:
            Tuple of (saved_filename, file_url, file_size)
        """
        # Generate unique filename
        filename = self.generate_filename(file.filename)
        
        # Get directory path
        dir_path = self.get_customer_dir(customer_code, material_type)
        file_path = os.path.join(dir_path, filename)
        
        # Read and save file
        content = await file.read()
        file_size = len(content)
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Generate URL
        file_url = f"/{self.base_dir}/{customer_code}/{material_type}/{filename}"
        
        logger.info(f"Saved file: {file_path} ({file_size} bytes)")
        
        return filename, file_url, file_size
    
    async def save_multiple_files(
        self,
        files: List[UploadFile],
        customer_code: str,
        material_type: str
    ) -> List[Tuple[str, str, str, int]]:
        """
        Save multiple files.
        
        Args:
            files: List of UploadFile objects
            customer_code: Customer code
            material_type: Material type
            
        Returns:
            List of (original_name, saved_filename, file_url, file_size) tuples
        """
        results = []
        for file in files:
            original_name = file.filename
            filename, file_url, file_size = await self.save_file(
                file, customer_code, material_type
            )
            results.append((original_name, filename, file_url, file_size))
        return results
    
    def delete_file(self, file_url: str) -> bool:
        """
        Delete file from disk.
        
        Args:
            file_url: File URL (relative path starting with /)
            
        Returns:
            True if deleted, False if not found
        """
        # Convert URL to file path
        if file_url.startswith("/"):
            file_path = file_url[1:]  # Remove leading /
        else:
            file_path = file_url
        
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted file: {file_path}")
            return True
        
        logger.warning(f"File not found for deletion: {file_path}")
        return False
    
    def move_file(
        self,
        file_url: str,
        new_customer_code: str,
        new_material_type: str
    ) -> Optional[str]:
        """
        Move file to a new location.
        
        Args:
            file_url: Current file URL
            new_customer_code: New customer code
            new_material_type: New material type
            
        Returns:
            New file URL or None if failed
        """
        # Get current file path
        if file_url.startswith("/"):
            old_path = file_url[1:]
        else:
            old_path = file_url
        
        if not os.path.exists(old_path):
            return None
        
        # Get filename
        filename = os.path.basename(old_path)
        
        # Get new directory
        new_dir = self.get_customer_dir(new_customer_code, new_material_type)
        new_path = os.path.join(new_dir, filename)
        
        # Move file
        shutil.move(old_path, new_path)
        
        # Generate new URL
        new_url = f"/{self.base_dir}/{new_customer_code}/{new_material_type}/{filename}"
        
        logger.info(f"Moved file: {old_path} -> {new_path}")
        
        return new_url
    
    def get_file_info(self, file_url: str) -> Optional[dict]:
        """
        Get file information.
        
        Args:
            file_url: File URL
            
        Returns:
            Dict with file info or None if not found
        """
        if file_url.startswith("/"):
            file_path = file_url[1:]
        else:
            file_path = file_url
        
        if not os.path.exists(file_path):
            return None
        
        stat = os.stat(file_path)
        return {
            "path": file_path,
            "size": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "is_image": self.is_image(file_path),
            "is_video": self.is_video(file_path)
        }


# Service instance
file_service = FileService()
