"""Configuration settings for the Telegram bot."""

import json
from typing import List, Dict, Any
from pydantic import Field
from pydantic_settings import BaseSettings


class XUIPanelConfig(BaseSettings):
    """Configuration for 3x-ui panel."""
    name: str
    ip: str
    port: str
    username: str
    password: str
    secret_path: str = ""  # Secret path for the panel (e.g., /a5BRXTri74lOMmw)


class Settings(BaseSettings):
    """Main application settings."""
    
    # Telegram Bot Configuration
    bot_token: str = Field(..., env="BOT_TOKEN")
    
    # Database Configuration
    database_url: str = Field(..., env="DATABASE_URL")
    
    # 3x-ui Panel Configuration
    xui_panels: List[XUIPanelConfig] = Field(default_factory=list)
    
    # Admin Configuration
    admin_telegram_ids: List[int] = Field(default_factory=list)
    
    # Language Configuration
    default_language: str = Field(default="ru", env="DEFAULT_LANGUAGE")
    
    # Notification Configuration
    enable_notifications: bool = Field(default=True, env="ENABLE_NOTIFICATIONS")
    traffic_warning_threshold: float = Field(default=0.8, env="TRAFFIC_WARNING_THRESHOLD")
    daily_check_time: str = Field(default="09:00", env="DAILY_CHECK_TIME")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="logs/bot.log", env="LOG_FILE")
    
    class Config:
        env_file = "config.env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Parse XUI panels from JSON string if provided
        if isinstance(self.xui_panels, str):
            try:
                panels_data = json.loads(self.xui_panels)
                self.xui_panels = [XUIPanelConfig(**panel) for panel in panels_data]
            except (json.JSONDecodeError, TypeError):
                self.xui_panels = []
        
        # Parse admin IDs from JSON string if provided
        if isinstance(self.admin_telegram_ids, str):
            try:
                self.admin_telegram_ids = json.loads(self.admin_telegram_ids)
            except (json.JSONDecodeError, TypeError):
                self.admin_telegram_ids = []


# Global settings instance
settings = Settings()
