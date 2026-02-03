"""
Template management API routes.
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.template import template_service
from app.schemas.template import (
    TemplateCreate, TemplateUpdate, TemplateResponse, TemplateList,
    TemplateBrief, TemplatePreview, TemplateCopy
)

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("/", response_model=TemplateList, summary="Get template list")
async def list_templates(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    customer_id: Optional[int] = Query(None, description="Filter by customer ID"),
    keyword: Optional[str] = Query(None, description="Search in name/code/description"),
    active_only: bool = Query(True, description="Only return active templates"),
    db: Session = Depends(get_db)
):
    """
    Get paginated list of templates.
    
    - **customer_id**: Filter by customer
    - **keyword**: Search in name, code, or description
    - **active_only**: Only return active templates (default: True)
    """
    return template_service.search(
        db,
        customer_id=customer_id,
        keyword=keyword,
        active_only=active_only,
        page=page,
        page_size=page_size
    )


@router.get("/default/{customer_id}", response_model=TemplateResponse, summary="Get default template")
async def get_default_template(customer_id: int, db: Session = Depends(get_db)):
    """
    Get the default template for a customer.
    """
    template = template_service.get_default(db, customer_id)
    if not template:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="No default template found", resource="Template", resource_id=customer_id)
    return template


@router.get("/{template_id}", response_model=TemplateResponse, summary="Get template detail")
async def get_template(template_id: int, db: Session = Depends(get_db)):
    """Get template by ID."""
    template = template_service.get(db, template_id)
    if not template:
        from app.exceptions import NotFoundError
        raise NotFoundError(message="Template not found", resource="Template", resource_id=template_id)
    return template


@router.get("/{template_id}/preview", response_model=TemplatePreview, summary="Get template preview")
async def get_template_preview(template_id: int, db: Session = Depends(get_db)):
    """
    Get template preview configuration.
    
    Returns structured configuration data for rendering preview.
    """
    return template_service.get_preview(db, template_id)


@router.post("/", response_model=TemplateResponse, status_code=201, summary="Create template")
async def create_template(data: TemplateCreate, db: Session = Depends(get_db)):
    """
    Create a new template.
    
    **elements_config** example:
    ```json
    {
      "logo": {"x": 50, "y": 50, "width": 200, "height": 80, "visible": true},
      "main_image": {"x": 0, "y": 200, "width": 1080, "height": 800, "visible": true},
      "title": {"x": 50, "y": 1050, "font_size": 48, "color": "#333333", "visible": true},
      "qrcode": {"x": 850, "y": 1700, "width": 150, "height": 150, "visible": false}
    }
    ```
    
    **background_type** options:
    - `image`: Use an image URL as background
    - `color`: Use a solid color (hex value)
    - `ai_generate`: Use AI to generate background from prompt
    """
    return template_service.create_template(db, obj_in=data)


@router.put("/{template_id}", response_model=TemplateResponse, summary="Update template")
async def update_template(
    template_id: int,
    data: TemplateUpdate,
    db: Session = Depends(get_db)
):
    """Update template information."""
    return template_service.update_template(db, template_id=template_id, obj_in=data)


@router.post("/{template_id}/copy", response_model=TemplateResponse, status_code=201, summary="Copy template")
async def copy_template(
    template_id: int,
    data: TemplateCopy,
    db: Session = Depends(get_db)
):
    """
    Create a copy of an existing template.
    
    - **new_name**: Name for the copied template
    - **new_code**: Code for the copied template (must be unique within customer)
    - **target_customer_id**: Optional, copy to a different customer
    """
    return template_service.copy_template(
        db,
        template_id=template_id,
        new_name=data.new_name,
        new_code=data.new_code,
        target_customer_id=data.target_customer_id
    )


@router.post("/{template_id}/set-default", response_model=TemplateResponse, summary="Set default template")
async def set_default_template(template_id: int, db: Session = Depends(get_db)):
    """
    Set a template as the default for its customer.
    
    Only one template per customer can be the default.
    """
    return template_service.set_default(db, template_id=template_id)


@router.delete("/{template_id}", status_code=204, summary="Delete template")
async def delete_template(template_id: int, db: Session = Depends(get_db)):
    """
    Delete a template (soft delete).
    
    The template will be marked as inactive but not removed from the database.
    """
    template_service.delete_template(db, template_id=template_id)
    return None
