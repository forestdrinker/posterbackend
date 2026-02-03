"""
Config schemas for API validation and serialization.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class ConfigCreate(BaseModel):
    """Create config request."""
    key: str = Field(..., min_length=1, max_length=100, description="Config key")
    value: Optional[str] = Field(None, description="Config value")
    description: Optional[str] = Field(None, max_length=500, description="Description")
    group: Optional[str] = Field(None, max_length=50, description="Config group")
    is_secret: bool = Field(False, description="Is secret (will be masked on read)")


class ConfigUpdate(BaseModel):
    """Update config request."""
    value: Optional[str] = Field(None, description="Config value (use '$KEEP$' to keep current)")
    description: Optional[str] = Field(None, max_length=500)
    is_secret: Optional[bool] = None
    is_active: Optional[bool] = None


class ConfigResponse(BaseModel):
    """Config response with full value (for admins)."""
    id: int
    key: str
    value: Optional[str] = None
    description: Optional[str] = None
    group: Optional[str] = None
    is_secret: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConfigResponseSafe(BaseModel):
    """Config response with masked secret values."""
    id: int
    key: str
    value: Optional[str] = None  # Will be masked if is_secret
    description: Optional[str] = None
    group: Optional[str] = None
    is_secret: bool
    is_active: bool

    class Config:
        from_attributes = True


class ConfigList(BaseModel):
    """Config list response."""
    items: List[ConfigResponseSafe]
    total: int


class ConfigGroup(BaseModel):
    """Configs grouped by category."""
    system: List[ConfigResponseSafe] = []
    api: List[ConfigResponseSafe] = []
    storage: List[ConfigResponseSafe] = []
    other: List[ConfigResponseSafe] = []


class ConnectionTestResult(BaseModel):
    """Result of API connection test."""
    service: str
    success: bool
    message: str
    latency_ms: Optional[float] = None
