"""
Template schemas for API validation and serialization.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, field_validator
import re


class ElementPosition(BaseModel):
    """Single element position configuration."""
    x: int = Field(..., ge=0, description="X position")
    y: int = Field(..., ge=0, description="Y position")
    width: Optional[int] = Field(None, ge=0, description="Element width")
    height: Optional[int] = Field(None, ge=0, description="Element height")
    visible: bool = Field(True, description="Is element visible")


class TextElementConfig(ElementPosition):
    """Text element configuration."""
    font_size: int = Field(24, ge=8, le=200, description="Font size in pixels")
    color: str = Field("#333333", description="Text color (hex)")
    font_family: Optional[str] = Field(None, description="Font family name")
    align: str = Field("left", description="Text alignment: left/center/right")


class ElementsConfig(BaseModel):
    """Complete elements configuration."""
    logo: Optional[ElementPosition] = None
    main_image: Optional[ElementPosition] = None
    title: Optional[TextElementConfig] = None
    subtitle: Optional[TextElementConfig] = None
    content: Optional[TextElementConfig] = None
    qrcode: Optional[ElementPosition] = None
    phone: Optional[TextElementConfig] = None
    avatar: Optional[ElementPosition] = None
    
    class Config:
        extra = "allow"  # Allow additional custom elements


class TemplateBase(BaseModel):
    """Base template fields."""
    name: str = Field(..., min_length=1, max_length=200, description="Template name")
    code: str = Field(..., min_length=1, max_length=100, description="Template code")
    description: Optional[str] = Field(None, description="Template description")
    
    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_]+$", v):
            raise ValueError("Code must contain only alphanumeric characters and underscores")
        return v.lower()


class TemplateCreate(TemplateBase):
    """Create template request."""
    customer_id: int = Field(..., description="Customer ID")
    width: int = Field(1080, ge=100, le=4096, description="Canvas width")
    height: int = Field(1920, ge=100, le=4096, description="Canvas height")
    background_type: str = Field("color", description="Background type: image/color/ai_generate")
    background_value: Optional[str] = Field("#FFFFFF", max_length=500, description="Background value")
    elements_config: Optional[Dict[str, Any]] = Field(None, description="Element layout configuration")
    prompt_template: Optional[str] = Field(None, description="AI prompt template")
    workflow_id: Optional[str] = Field(None, max_length=100, description="Coze workflow ID")
    is_default: bool = Field(False, description="Set as default template")
    
    @field_validator("background_type")
    @classmethod
    def validate_background_type(cls, v: str) -> str:
        allowed = ["image", "color", "ai_generate"]
        if v not in allowed:
            raise ValueError(f"background_type must be one of: {allowed}")
        return v


class TemplateUpdate(BaseModel):
    """Update template request (all fields optional)."""
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    width: Optional[int] = Field(None, ge=100, le=4096)
    height: Optional[int] = Field(None, ge=100, le=4096)
    background_type: Optional[str] = None
    background_value: Optional[str] = Field(None, max_length=500)
    elements_config: Optional[Dict[str, Any]] = None
    prompt_template: Optional[str] = None
    workflow_id: Optional[str] = Field(None, max_length=100)
    preview_url: Optional[str] = Field(None, max_length=500)
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None


class TemplateCopy(BaseModel):
    """Copy template request."""
    new_name: str = Field(..., min_length=1, max_length=200, description="New template name")
    new_code: str = Field(..., min_length=1, max_length=100, description="New template code")
    target_customer_id: Optional[int] = Field(None, description="Target customer (optional, defaults to same customer)")
    
    @field_validator("new_code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_]+$", v):
            raise ValueError("Code must contain only alphanumeric characters and underscores")
        return v.lower()


class TemplateResponse(BaseModel):
    """Template response."""
    id: int
    customer_id: int
    name: str
    code: str
    description: Optional[str] = None
    width: int
    height: int
    background_type: str
    background_value: Optional[str] = None
    elements_config: Optional[Dict[str, Any]] = None
    prompt_template: Optional[str] = None
    workflow_id: Optional[str] = None
    preview_url: Optional[str] = None
    is_default: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TemplateBrief(BaseModel):
    """Brief template info for lists."""
    id: int
    name: str
    code: str
    width: int
    height: int
    preview_url: Optional[str] = None
    is_default: bool
    is_active: bool

    class Config:
        from_attributes = True


class TemplateList(BaseModel):
    """Paginated template list."""
    items: List[TemplateResponse]
    total: int
    page: int
    page_size: int
    pages: int


class TemplatePreview(BaseModel):
    """Template preview with full configuration."""
    id: int
    name: str
    code: str
    customer_id: int
    dimensions: Dict[str, int]
    background: Dict[str, Any]
    elements: Optional[Dict[str, Any]] = None
    ai_config: Optional[Dict[str, Any]] = None
