"""Notification utilities."""

from typing import List, Optional
from datetime import datetime, timedelta
from loguru import logger

from config.settings import settings
from db.models import User, UserTraffic, NotificationLog
from db.session import async_session


class NotificationService:
    """Service for sending notifications to users."""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def send_notification(self, telegram_id: int, message: str, 
                              notification_type: str = "info") -> bool:
        """Send notification to user."""
        try:
            await self.bot.send_message(
                chat_id=telegram_id,
                text=message,
                parse_mode="HTML"
            )
            
            # Log notification
            await self._log_notification(telegram_id, notification_type, message, True)
            return True
            
        except Exception as e:
            logger.error(f"Failed to send notification to {telegram_id}: {e}")
            # Log failed notification
            await self._log_notification(telegram_id, notification_type, message, False)
            return False
    
    async def send_admin_notification(self, message: str, notification_type: str = "admin") -> int:
        """Send notification to all admins."""
        sent_count = 0
        
        for admin_id in settings.admin_telegram_ids:
            if await self.send_notification(admin_id, message, notification_type):
                sent_count += 1
        
        return sent_count
    
    async def check_traffic_warnings(self) -> int:
        """Check for users approaching traffic limits and send warnings."""
        warnings_sent = 0
        
        async with async_session() as session:
            # Get all active users with traffic data
            from sqlalchemy import select, and_
            
            # This is a simplified query - in real implementation you'd join with UserTraffic
            users = await session.execute(
                select(User).where(User.is_admin == False)
            )
            users = users.scalars().all()
            
            for user in users:
                # Check if user is approaching traffic limit
                # This would need to be implemented based on your traffic tracking logic
                if await self._should_send_traffic_warning(user.telegram_id):
                    message = self._format_traffic_warning_message(user.telegram_id)
                    if await self.send_notification(user.telegram_id, message, "traffic_warning"):
                        warnings_sent += 1
        
        return warnings_sent
    
    async def check_expiry_warnings(self) -> int:
        """Check for users with expiring subscriptions and send warnings."""
        warnings_sent = 0
        
        async with async_session() as session:
            from sqlalchemy import select, and_
            from datetime import datetime, timedelta
            
            # Get users with subscriptions expiring in the next 3 days
            expiry_threshold = datetime.utcnow() + timedelta(days=3)
            
            # This is a simplified query - in real implementation you'd join with UserTraffic
            users = await session.execute(
                select(User).where(User.is_admin == False)
            )
            users = users.scalars().all()
            
            for user in users:
                # Check if user's subscription is expiring soon
                if await self._should_send_expiry_warning(user.telegram_id, expiry_threshold):
                    message = self._format_expiry_warning_message(user.telegram_id)
                    if await self.send_notification(user.telegram_id, message, "expiry_warning"):
                        warnings_sent += 1
        
        return warnings_sent
    
    async def send_server_down_notification(self, server_name: str) -> int:
        """Send notification about server being down."""
        message = f"🚨 <b>Server Alert</b>\n\nServer <code>{server_name}</code> is currently down or unreachable."
        return await self.send_admin_notification(message, "server_down")
    
    async def send_server_recovered_notification(self, server_name: str) -> int:
        """Send notification about server recovery."""
        message = f"✅ <b>Server Recovered</b>\n\nServer <code>{server_name}</code> is back online."
        return await self.send_admin_notification(message, "server_recovered")
    
    async def _log_notification(self, telegram_id: int, notification_type: str, 
                               message: str, is_sent: bool) -> None:
        """Log notification to database."""
        try:
            async with async_session() as session:
                notification = NotificationLog(
                    telegram_id=telegram_id,
                    notification_type=notification_type,
                    message=message,
                    is_sent=is_sent
                )
                session.add(notification)
                await session.commit()
        except Exception as e:
            logger.error(f"Failed to log notification: {e}")
    
    async def _should_send_traffic_warning(self, telegram_id: int) -> bool:
        """Check if user should receive traffic warning."""
        # Implement your traffic warning logic here
        # For example, check if user has used more than 80% of their limit
        return False  # Placeholder
    
    async def _should_send_expiry_warning(self, telegram_id: int, threshold: datetime) -> bool:
        """Check if user should receive expiry warning."""
        # Implement your expiry warning logic here
        # For example, check if user's subscription expires within threshold
        return False  # Placeholder
    
    def _format_traffic_warning_message(self, telegram_id: int) -> str:
        """Format traffic warning message."""
        return f"⚠️ <b>Traffic Warning</b>\n\nYou are approaching your traffic limit. Please check your usage."
    
    def _format_expiry_warning_message(self, telegram_id: int) -> str:
        """Format expiry warning message."""
        return f"⏰ <b>Subscription Expiry</b>\n\nYour subscription will expire soon. Please renew to continue using the service."


class MessageFormatter:
    """Utility class for formatting messages."""
    
    @staticmethod
    def format_traffic_info(traffic_data: dict, language: str = "ru") -> str:
        """Format traffic information for display."""
        if language == "ru":
            return MessageFormatter._format_traffic_ru(traffic_data)
        else:
            return MessageFormatter._format_traffic_en(traffic_data)
    
    @staticmethod
    def _format_traffic_ru(traffic_data: dict) -> str:
        """Format traffic info in Russian."""
        email = traffic_data.get("email", "Unknown")
        upload = traffic_data.get("up", 0)
        download = traffic_data.get("down", 0)
        total_usage = upload + download
        allowed = traffic_data.get("total", 0)
        expiry = traffic_data.get("expiryTime", 0)
        
        # Format bytes to human readable
        upload_str = MessageFormatter._format_bytes(upload)
        download_str = MessageFormatter._format_bytes(download)
        total_str = MessageFormatter._format_bytes(total_usage)
        allowed_str = MessageFormatter._format_bytes(allowed) if allowed > 0 else "♾ Безлимит"
        
        # Format expiry date
        if expiry > 0:
            expiry_date = datetime.fromtimestamp(expiry / 1000).strftime("%d.%m.%Y")
            expiry_str = f"<code>{expiry_date}</code>"
        else:
            expiry_str = "♾ Безлимит"
        
        return f"""👤 <b>Пользователь:</b> <code>{email}</code>
⬆️ <b>Загружено:</b> {upload_str}
⬇️ <b>Скачано:</b> {download_str}
⚠️ <b>Общий трафик:</b> {total_str}
✅ <b>Лимит:</b> {allowed_str}
⏳ <b>Истекает:</b> {expiry_str}"""
    
    @staticmethod
    def _format_traffic_en(traffic_data: dict) -> str:
        """Format traffic info in English."""
        email = traffic_data.get("email", "Unknown")
        upload = traffic_data.get("up", 0)
        download = traffic_data.get("down", 0)
        total_usage = upload + download
        allowed = traffic_data.get("total", 0)
        expiry = traffic_data.get("expiryTime", 0)
        
        # Format bytes to human readable
        upload_str = MessageFormatter._format_bytes(upload)
        download_str = MessageFormatter._format_bytes(download)
        total_str = MessageFormatter._format_bytes(total_usage)
        allowed_str = MessageFormatter._format_bytes(allowed) if allowed > 0 else "♾ Unlimited"
        
        # Format expiry date
        if expiry > 0:
            expiry_date = datetime.fromtimestamp(expiry / 1000).strftime("%Y-%m-%d")
            expiry_str = f"<code>{expiry_date}</code>"
        else:
            expiry_str = "♾ Unlimited"
        
        return f"""👤 <b>User:</b> <code>{email}</code>
⬆️ <b>Uploaded:</b> {upload_str}
⬇️ <b>Downloaded:</b> {download_str}
⚠️ <b>Total Usage:</b> {total_str}
✅ <b>Limit:</b> {allowed_str}
⏳ <b>Expires:</b> {expiry_str}"""
    
    @staticmethod
    def _format_bytes(bytes_count: int) -> str:
        """Convert bytes to human readable format."""
        if bytes_count == 0:
            return "0 B"
        
        units = ["B", "KB", "MB", "GB", "TB", "PB"]
        unit_index = 0
        size = float(bytes_count)
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1
        
        return f"{size:.2f} {units[unit_index]}"


def format_traffic(bytes_count: int) -> str:
    """Convert bytes to human readable format (alias for MessageFormatter._format_bytes)."""
    return MessageFormatter._format_bytes(bytes_count)
