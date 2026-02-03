"""
Schemas package - exports all schemas for easy import.
"""
from app.schemas.common import PaginatedResponse, MessageResponse

from app.schemas.customer import (
    CustomerBase, CustomerCreate, CustomerUpdate, CustomerResponse, CustomerWithStats, CustomerList
)

from app.schemas.user import (
    UserCreate, UserUpdate, UserResponse, UserBrief, UserList,
    UserImportResult, QRCodeUploadResponse
)
from app.schemas.material import (
    MaterialBase, MaterialCreate, MaterialUpdate, MaterialResponse, MaterialBrief, MaterialList,
    MaterialStats, CopywritingCreate, BatchDeleteRequest, BatchUpdateTypeRequest, BatchOperationResponse
)
from app.schemas.template import (
    TemplateBase, TemplateCreate, TemplateUpdate, TemplateResponse, TemplateBrief, TemplateList
)
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse, TaskBrief, TaskList, TaskProgress
)
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductBrief, ProductList,
    ProductStats, ReviewRequest, BatchReviewRequest, BatchReviewResponse
)
from app.schemas.config import (
    ConfigCreate, ConfigUpdate, ConfigResponse, ConfigResponseSafe, ConfigList,
    ConfigGroup, ConnectionTestResult
)

__all__ = [
    # Common
    "PaginatedResponse",
    "MessageResponse",
    # Customer
    "CustomerBase", "CustomerCreate", "CustomerUpdate", "CustomerResponse", "CustomerWithStats", "CustomerList",

    # User
    "UserCreate", "UserUpdate", "UserResponse", "UserBrief", "UserList",
    "UserImportResult", "QRCodeUploadResponse",
    # Material
    "MaterialBase", "MaterialCreate", "MaterialUpdate", "MaterialResponse", "MaterialBrief", "MaterialList",
    "MaterialStats", "CopywritingCreate", "BatchDeleteRequest", "BatchUpdateTypeRequest", "BatchOperationResponse",
    # Template
    "TemplateBase", "TemplateCreate", "TemplateUpdate", "TemplateResponse", "TemplateBrief", "TemplateList",
    # Task
    "TaskCreate", "TaskUpdate", "TaskResponse", "TaskBrief", "TaskList", "TaskProgress",
    # Product
    "ProductCreate", "ProductUpdate", "ProductResponse", "ProductBrief", "ProductList",
    "ProductStats", "ReviewRequest", "BatchReviewRequest", "BatchReviewResponse",
    # Config
    "ConfigCreate", "ConfigUpdate", "ConfigResponse", "ConfigResponseSafe", "ConfigList",
    "ConfigGroup", "ConnectionTestResult",
]
