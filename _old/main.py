"""Main application entry point."""

import asyncio
import os
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from loguru import logger

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import settings
from db.session import engine, Base
from db.models import User, XUIServer, UserTraffic, NotificationLog
from bot.handlers import commands_router
from bot.handlers.callbacks import router as callbacks_router
from scheduler.scheduler import BotScheduler


async def create_tables():
    """Create database tables."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise


async def init_admin_users():
    """Initialize admin users from settings."""
    try:
        from db.session import async_session
        from sqlalchemy import select
        
        async with async_session() as session:
            for admin_id in settings.admin_telegram_ids:
                # Check if admin user exists
                existing_user = await session.execute(
                    select(User).where(User.telegram_id == admin_id)
                )
                existing_user = existing_user.scalar_one_or_none()
                
                if not existing_user:
                    # Create admin user
                    admin_user = User(
                        telegram_id=admin_id,
                        is_admin=True,
                        language=settings.default_language
                    )
                    session.add(admin_user)
                    logger.info(f"Created admin user: {admin_id}")
                else:
                    # Ensure user is admin
                    if not existing_user.is_admin:
                        existing_user.is_admin = True
                        logger.info(f"Updated user {admin_id} to admin")
            
            await session.commit()
            logger.info("Admin users initialized")
            
    except Exception as e:
        logger.error(f"Error initializing admin users: {e}")
        raise


async def init_xui_servers():
    """Initialize XUI servers from settings."""
    try:
        from db.session import async_session
        from sqlalchemy import select
        
        async with async_session() as session:
            for panel_config in settings.xui_panels:
                # Check if server exists
                existing_server = await session.execute(
                    select(XUIServer).where(XUIServer.ip == panel_config.ip)
                )
                existing_server = existing_server.scalar_one_or_none()
                
                if not existing_server:
                    # Create server
                    server = XUIServer(
                        name=panel_config.name,
                        ip=panel_config.ip,
                        port=panel_config.port,
                        username=panel_config.username,
                        password=panel_config.password,
                        secret_path=getattr(panel_config, 'secret_path', ''),
                        is_active=True
                    )
                    session.add(server)
                    logger.info(f"Created XUI server: {panel_config.name} ({panel_config.ip})")
                else:
                    # Update server info
                    existing_server.name = panel_config.name
                    existing_server.port = panel_config.port
                    existing_server.username = panel_config.username
                    existing_server.password = panel_config.password
                    existing_server.secret_path = getattr(panel_config, 'secret_path', '')
                    existing_server.is_active = True
                    logger.info(f"Updated XUI server: {panel_config.name} ({panel_config.ip})")
            
            await session.commit()
            logger.info("XUI servers initialized")
            
    except Exception as e:
        logger.error(f"Error initializing XUI servers: {e}")
        raise


def setup_logging():
    """Setup logging configuration."""
    # Remove default logger
    logger.remove()
    
    # Add console logger
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True
    )
    
    # Add file logger
    log_file = Path(settings.log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logger.add(
        log_file,
        level=settings.log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="1 day",
        retention="30 days",
        compression="zip"
    )


async def main():
    """Main application function."""
    # Setup logging
    setup_logging()
    
    logger.info("Starting Telegram Bot...")
    
    # Create bot and dispatcher
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    
    # Include routers
    dp.include_router(commands_router)
    dp.include_router(callbacks_router)
    
    try:
        # Create database tables
        await create_tables()
        
        # Initialize admin users
        await init_admin_users()
        
        # Initialize XUI servers
        await init_xui_servers()
        
        # Start scheduler
        scheduler = BotScheduler(bot)
        scheduler.start()
        
        # Run initial tasks
        await scheduler.run_initial_tasks()
        
        # Start polling
        logger.info("Bot started successfully")
        await dp.start_polling(bot)
        
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        raise
    finally:
        # Stop scheduler
        scheduler.stop()
        
        # Close bot
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
