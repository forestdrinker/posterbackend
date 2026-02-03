"""
SystemConfig model for storing API keys and sensitive configurations.
"""
from typing import Optional
from sqlalchemy import String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class SystemConfig(Base, TimestampMixin):
    """
    系统配置表 - 存储API密钥等敏感信息
    采用 key-value 形式存储
    """
    __tablename__ = "system_configs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # 配置键值
    key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True, comment="配置键名")
    value: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="配置值")
    
    # 元信息
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="配置描述")
    is_secret: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, comment="是否敏感信息")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, comment="是否启用")
    
    # 分组（可选）
    group: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True, comment="配置分组")

    def __repr__(self) -> str:
        return f"<SystemConfig(key='{self.key}', group='{self.group}')>"
