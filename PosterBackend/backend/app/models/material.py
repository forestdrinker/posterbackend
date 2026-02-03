"""
Material model for various asset types.
"""
import enum
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Boolean, ForeignKey, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.user import User


class MaterialType(str, enum.Enum):
    """素材类型"""
    LOGO = "logo"           # Logo图片
    CASE = "case"           # 案例图片
    BACKGROUND = "background"  # 背景图
    COPYWRITING = "copywriting"  # 文案
    QRCODE = "qrcode"       # 二维码
    AVATAR = "avatar"       # 头像
    OTHER = "other"         # 其他


class MaterialScope(str, enum.Enum):
    """素材作用域"""
    COMMON = "common"       # 通用型 - 所有用户可用
    EXCLUSIVE = "exclusive"  # 专用型 - 绑定特定用户


class Material(Base, TimestampMixin):
    """
    素材表 - 管理各类素材资源
    支持通用型和专用型（绑定特定用户）
    """
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # 素材基础信息
    name: Mapped[str] = mapped_column(String(200), nullable=False, comment="素材名称")
    type: Mapped[MaterialType] = mapped_column(Enum(MaterialType), nullable=False, index=True, comment="素材类型")
    scope: Mapped[MaterialScope] = mapped_column(
        Enum(MaterialScope), default=MaterialScope.COMMON, nullable=False, index=True, comment="作用域"
    )
    
    # 专用型素材绑定的用户（scope=EXCLUSIVE时使用）
    exclusive_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True, comment="专属用户ID"
    )
    
    # 素材内容
    file_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="文件URL（图片/视频等）")
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="文本内容（文案类素材）")
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="缩略图URL")
    
    # 元数据
    tags: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="标签，逗号分隔")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="描述")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="是否启用")
    
    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="materials")
    exclusive_user: Mapped[Optional["User"]] = relationship(
        "User", back_populates="exclusive_materials", 
        foreign_keys=[exclusive_user_id]
    )

    def __repr__(self) -> str:
        return f"<Material(id={self.id}, name='{self.name}', type={self.type.value})>"
