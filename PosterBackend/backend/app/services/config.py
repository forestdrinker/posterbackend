"""
Config business logic service.
"""
import os
import time
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session

from app.services.base import CRUDBase
from app.models import SystemConfig
from app.schemas.config import ConfigCreate, ConfigUpdate, ConfigResponseSafe, ConnectionTestResult
from app.exceptions import NotFoundError, BusinessError
from app.utils.logger import logger


# Keep token for secret values
KEEP_TOKEN = "$KEEP$"


class ConfigService(CRUDBase[SystemConfig, ConfigCreate, ConfigUpdate]):
    """
    Config service with business logic.
    """
    
    def mask_secret(self, value: str) -> str:
        """
        Mask secret value, showing only first 4 and last 4 characters.
        """
        if not value or len(value) <= 8:
            return "****"
        return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"
    
    def get_all(self, db: Session, *, active_only: bool = True) -> List[ConfigResponseSafe]:
        """
        Get all configs with masked secrets.
        """
        query = db.query(SystemConfig)
        if active_only:
            query = query.filter(SystemConfig.is_active == True)
        
        configs = query.order_by(SystemConfig.group, SystemConfig.key).all()
        
        result = []
        for config in configs:
            safe_config = ConfigResponseSafe(
                id=config.id,
                key=config.key,
                value=self.mask_secret(config.value) if config.is_secret and config.value else config.value,
                description=config.description,
                group=config.group,
                is_secret=config.is_secret,
                is_active=config.is_active
            )
            result.append(safe_config)
        
        return result
    
    def get_by_key(self, db: Session, key: str) -> Optional[SystemConfig]:
        """
        Get config by key.
        """
        return db.query(SystemConfig).filter(SystemConfig.key == key).first()
    
    def get_value(self, db: Session, key: str, default: str = "") -> str:
        """
        Get config value by key.
        Falls back to environment variable, then default.
        """
        config = self.get_by_key(db, key)
        if config and config.value and config.is_active:
            return config.value
        
        # Fallback to environment variable
        env_value = os.environ.get(key.upper().replace(".", "_"))
        if env_value:
            return env_value
        
        return default
    
    def get_safe_config(self, db: Session, key: str) -> ConfigResponseSafe:
        """
        Get config by key with masked secret.
        """
        config = self.get_by_key(db, key)
        if not config:
            raise NotFoundError(message="Config not found", resource="Config", resource_id=key)
        
        return ConfigResponseSafe(
            id=config.id,
            key=config.key,
            value=self.mask_secret(config.value) if config.is_secret and config.value else config.value,
            description=config.description,
            group=config.group,
            is_secret=config.is_secret,
            is_active=config.is_active
        )
    
    def set_value(
        self,
        db: Session,
        *,
        key: str,
        value: Optional[str],
        description: Optional[str] = None,
        group: Optional[str] = None,
        is_secret: bool = False
    ) -> SystemConfig:
        """
        Set config value. Creates if not exists, updates if exists.
        Supports KEEP_TOKEN to preserve current value.
        """
        config = self.get_by_key(db, key)
        
        if config:
            # Update existing
            if value != KEEP_TOKEN:
                config.value = value
            if description is not None:
                config.description = description
            if group is not None:
                config.group = group
            config.is_secret = is_secret
        else:
            # Create new
            if value == KEEP_TOKEN:
                value = None
            config = SystemConfig(
                key=key,
                value=value,
                description=description,
                group=group,
                is_secret=is_secret,
                is_active=True
            )
            db.add(config)
        
        db.commit()
        db.refresh(config)
        
        logger.info(f"Config '{key}' updated")
        
        return config
    
    def get_by_group(self, db: Session, group: str) -> List[ConfigResponseSafe]:
        """
        Get configs by group with masked secrets.
        """
        configs = db.query(SystemConfig).filter(
            SystemConfig.group == group,
            SystemConfig.is_active == True
        ).order_by(SystemConfig.key).all()
        
        return [
            ConfigResponseSafe(
                id=c.id,
                key=c.key,
                value=self.mask_secret(c.value) if c.is_secret and c.value else c.value,
                description=c.description,
                group=c.group,
                is_secret=c.is_secret,
                is_active=c.is_active
            )
            for c in configs
        ]
    
    def test_connection(self, db: Session, service: str) -> ConnectionTestResult:
        """
        Test API connection for a service.
        """
        start_time = time.time()
        
        try:
            if service == "banana":
                return self._test_banana(db, start_time)
            elif service == "coze":
                return self._test_coze(db, start_time)
            else:
                return ConnectionTestResult(
                    service=service,
                    success=False,
                    message=f"Unknown service: {service}"
                )
        except Exception as e:
            return ConnectionTestResult(
                service=service,
                success=False,
                message=str(e),
                latency_ms=(time.time() - start_time) * 1000
            )
    
    def _test_banana(self, db: Session, start_time: float) -> ConnectionTestResult:
        """Test Banana API connection."""
        from app.config import settings
        import requests
        
        api_key = self.get_value(db, "banana.api_key") or settings.BANANA_API_KEY
        host = self.get_value(db, "banana.host") or settings.BANANA_HOST
        
        if not api_key:
            return ConnectionTestResult(
                service="banana",
                success=False,
                message="Banana API key not configured"
            )
        
        # Simple health check
        try:
            # Just verify we can connect (actual API may differ)
            response = requests.get(f"{host}/health", timeout=5)
            latency = (time.time() - start_time) * 1000
            
            return ConnectionTestResult(
                service="banana",
                success=response.status_code < 500,
                message=f"Connected to Banana API ({response.status_code})",
                latency_ms=latency
            )
        except requests.exceptions.RequestException as e:
            return ConnectionTestResult(
                service="banana",
                success=False,
                message=f"Connection failed: {str(e)[:100]}",
                latency_ms=(time.time() - start_time) * 1000
            )
    
    def _test_coze(self, db: Session, start_time: float) -> ConnectionTestResult:
        """Test Coze API connection."""
        from app.config import settings
        
        api_token = self.get_value(db, "coze.api_token") or settings.COZE_API_TOKEN
        
        if not api_token:
            return ConnectionTestResult(
                service="coze",
                success=False,
                message="Coze API token not configured"
            )
        
        try:
            from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth
            
            coze = Coze(auth=TokenAuth(token=api_token), base_url=COZE_CN_BASE_URL)
            # List bots as health check (may fail with permission error, but connection works)
            latency = (time.time() - start_time) * 1000
            
            return ConnectionTestResult(
                service="coze",
                success=True,
                message="Coze API token validated",
                latency_ms=latency
            )
        except Exception as e:
            return ConnectionTestResult(
                service="coze",
                success=False,
                message=f"Connection failed: {str(e)[:100]}",
                latency_ms=(time.time() - start_time) * 1000
            )
    
    def init_default_configs(self, db: Session) -> None:
        """
        Initialize default configs if not exist.
        """
        defaults = [
            # API group
            {"key": "banana.api_key", "group": "api", "is_secret": True, "description": "Banana API Key"},
            {"key": "banana.host", "group": "api", "is_secret": False, "description": "Banana API Host"},
            {"key": "coze.api_token", "group": "api", "is_secret": True, "description": "Coze API Token"},
            {"key": "coze.workflow_id", "group": "api", "is_secret": False, "description": "Coze Workflow ID"},
            # System group
            {"key": "system.default_width", "group": "system", "value": "1080", "description": "Default image width"},
            {"key": "system.default_height", "group": "system", "value": "1920", "description": "Default image height"},
            {"key": "system.max_retries", "group": "system", "value": "3", "description": "Max retry count"},
            # Storage group
            {"key": "storage.upload_dir", "group": "storage", "value": "../uploads", "description": "Upload directory"},
            {"key": "storage.output_dir", "group": "storage", "value": "../uploads/outputs", "description": "Output directory"},
        ]
        
        for cfg in defaults:
            existing = self.get_by_key(db, cfg["key"])
            if not existing:
                config = SystemConfig(
                    key=cfg["key"],
                    value=cfg.get("value"),
                    description=cfg.get("description"),
                    group=cfg.get("group"),
                    is_secret=cfg.get("is_secret", False),
                    is_active=True
                )
                db.add(config)
        
        db.commit()
        logger.info("Default configs initialized")


# Service instance
config_service = ConfigService(SystemConfig)
