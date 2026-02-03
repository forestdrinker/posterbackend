"""
Custom exceptions for the application.
"""
from typing import Optional, Any, Dict


class AppException(Exception):
    """Base exception for all application errors."""
    
    def __init__(
        self,
        code: str = "INTERNAL_ERROR",
        message: str = "内部错误",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundError(AppException):
    """Resource not found error."""
    
    def __init__(
        self,
        message: str = "资源不存在",
        resource: Optional[str] = None,
        resource_id: Optional[Any] = None
    ):
        details = {}
        if resource:
            details["resource"] = resource
        if resource_id:
            details["resource_id"] = resource_id
            
        super().__init__(
            code="NOT_FOUND",
            message=message,
            status_code=404,
            details=details
        )


class ValidationError(AppException):
    """Data validation error."""
    
    def __init__(
        self,
        message: str = "数据验证失败",
        field: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if field:
            error_details["field"] = field
            
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
            details=error_details
        )


class AuthenticationError(AppException):
    """Authentication failed error."""
    
    def __init__(
        self,
        message: str = "认证失败",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code="AUTHENTICATION_ERROR",
            message=message,
            status_code=401,
            details=details or {}
        )


class PermissionError(AppException):
    """Permission denied error."""
    
    def __init__(
        self,
        message: str = "权限不足",
        required_permission: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if required_permission:
            error_details["required_permission"] = required_permission
            
        super().__init__(
            code="PERMISSION_DENIED",
            message=message,
            status_code=403,
            details=error_details
        )


class DuplicateError(AppException):
    """Duplicate resource error."""
    
    def __init__(
        self,
        message: str = "资源已存在",
        field: Optional[str] = None,
        value: Optional[Any] = None
    ):
        details = {}
        if field:
            details["field"] = field
        if value:
            details["value"] = value
            
        super().__init__(
            code="DUPLICATE_ERROR",
            message=message,
            status_code=409,
            details=details
        )


class BusinessError(AppException):
    """Business logic error."""
    
    def __init__(
        self,
        message: str = "业务逻辑错误",
        code: str = "BUSINESS_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=code,
            message=message,
            status_code=400,
            details=details or {}
        )
