"""
Template model for poster/content templates.
"""
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Boolean, ForeignKey, Text, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.customer import Customer


class Template(Base, TimestampMixin):
    """
    Template model for poster generation.
    
    Contains layout configuration, background settings, and element positions.
    """
    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Basic Info
    name: Mapped[str] = mapped_column(String(200), nullable=False, comment="Template name")
    code: Mapped[str] = mapped_column(String(100), nullable=False, index=True, comment="Template code")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Template description")
    
    # Dimensions
    width: Mapped[int] = mapped_column(Integer, default=1080, nullable=False, comment="Canvas width in pixels")
    height: Mapped[int] = mapped_column(Integer, default=1920, nullable=False, comment="Canvas height in pixels")
    
    # Background Configuration
    # background_type: image / color / ai_generate
    background_type: Mapped[str] = mapped_column(String(20), default="color", nullable=False, comment="Background type")
    background_value: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Background value (url/color/prompt)")
    
    # Element Configuration (JSON)
    # Example: {"logo": {"x": 50, "y": 50, "width": 200}, "title": {"x": 50, "y": 1050, "font_size": 48}}
    elements_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, comment="Element layout configuration")
    
    # Coze/AI Configuration
    prompt_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Prompt template for AI generation")
    workflow_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, comment="Coze Workflow ID")
    
    # Preview
    preview_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="Template preview image URL")
    
    # Flags
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="Is default template for customer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="Is template active")
    
    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="templates")

    def __repr__(self) -> str:
        return f"<Template(id={self.id}, name='{self.name}', code='{self.code}')>"
