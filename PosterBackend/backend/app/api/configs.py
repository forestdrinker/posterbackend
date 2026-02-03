"""
Config management API routes.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.config import config_service, KEEP_TOKEN
from app.schemas.config import (
    ConfigCreate, ConfigUpdate, ConfigResponseSafe, ConfigList,
    ConfigGroup, ConnectionTestResult
)

router = APIRouter(prefix="/configs", tags=["Configs"])


@router.get("/", response_model=ConfigList, summary="Get all configs")
async def list_configs(
    active_only: bool = Query(True, description="Only return active configs"),
    db: Session = Depends(get_db)
):
    """
    Get all configs with masked secret values.
    
    Secret values are shown as: `xxxx****xxxx`
    """
    configs = config_service.get_all(db, active_only=active_only)
    return {"items": configs, "total": len(configs)}


@router.get("/grouped", response_model=ConfigGroup, summary="Get configs by group")
async def get_configs_grouped(db: Session = Depends(get_db)):
    """
    Get all configs grouped by category.
    
    Groups: system, api, storage, other
    """
    configs = config_service.get_all(db)
    
    grouped = {"system": [], "api": [], "storage": [], "other": []}
    for config in configs:
        group = config.group or "other"
        if group in grouped:
            grouped[group].append(config)
        else:
            grouped["other"].append(config)
    
    return grouped


@router.get("/group/{group}", response_model=List[ConfigResponseSafe], summary="Get configs by group")
async def get_configs_by_group(
    group: str,
    db: Session = Depends(get_db)
):
    """
    Get configs for a specific group.
    """
    return config_service.get_by_group(db, group)


@router.get("/{key}", response_model=ConfigResponseSafe, summary="Get config by key")
async def get_config(key: str, db: Session = Depends(get_db)):
    """
    Get a single config by key.
    
    Secret values are masked.
    """
    return config_service.get_safe_config(db, key)


@router.post("/", response_model=ConfigResponseSafe, status_code=201, summary="Create config")
async def create_config(data: ConfigCreate, db: Session = Depends(get_db)):
    """
    Create a new config.
    """
    config = config_service.set_value(
        db,
        key=data.key,
        value=data.value,
        description=data.description,
        group=data.group,
        is_secret=data.is_secret
    )
    
    return config_service.get_safe_config(db, config.key)


@router.put("/{key}", response_model=ConfigResponseSafe, summary="Update config")
async def update_config(
    key: str,
    data: ConfigUpdate,
    db: Session = Depends(get_db)
):
    """
    Update a config value.
    
    **Special values:**
    - Use `$KEEP$` as value to keep current secret value unchanged
    """
    # Check if config exists
    existing = config_service.get_by_key(db, key)
    if not existing:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Config not found", resource="Config", resource_id=key)
    
    # Update fields
    if data.value is not None:
        if data.value == KEEP_TOKEN:
            pass  # Keep current value
        else:
            existing.value = data.value
    
    if data.description is not None:
        existing.description = data.description
    
    if data.is_secret is not None:
        existing.is_secret = data.is_secret
    
    if data.is_active is not None:
        existing.is_active = data.is_active
    
    db.commit()
    db.refresh(existing)
    
    return config_service.get_safe_config(db, key)


@router.delete("/{key}", status_code=204, summary="Delete config")
async def delete_config(key: str, db: Session = Depends(get_db)):
    """Delete a config (deactivate)."""
    config = config_service.get_by_key(db, key)
    if not config:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Config not found", resource="Config", resource_id=key)
    
    config.is_active = False
    db.commit()
    return None


@router.post("/test-connection/{service}", response_model=ConnectionTestResult, summary="Test API connection")
async def test_connection(
    service: str,
    db: Session = Depends(get_db)
):
    """
    Test API connection for a service.
    
    Supported services:
    - `banana`: Test Banana API connection
    - `coze`: Test Coze API connection
    """
    return config_service.test_connection(db, service)


@router.post("/init-defaults", summary="Initialize default configs")
async def init_defaults(db: Session = Depends(get_db)):
    """
    Initialize default config entries if they don't exist.
    
    Creates entries for:
    - API keys and hosts
    - System parameters
    - Storage paths
    """
    config_service.init_default_configs(db)
    return {"success": True, "message": "Default configs initialized"}
