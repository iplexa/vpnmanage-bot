"""Scheduled tasks for the bot."""

import asyncio
from datetime import datetime, timedelta
from typing import List
from loguru import logger

from config.settings import settings
from db.models import XUIServer, User
from db.session import async_session
from bot.services import xui_api, XUIApiError
from utils.notifications import NotificationService


class SchedulerTasks:
    """Scheduled tasks for monitoring and notifications."""
    
    def __init__(self, bot):
        self.bot = bot
        self.notification_service = NotificationService(bot)
        self.server_status = {}  # Track server status for recovery notifications
    
    async def daily_health_check(self):
        """Daily health check for all servers."""
        logger.info("Starting daily health check...")
        
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(
                select(XUIServer).where(XUIServer.is_active == True)
            )
            servers = servers.scalars().all()
        
        for server in servers:
            try:
                # Test server connectivity
                await xui_api.get_server_stats(server)
                
                # Check if server was previously down
                if server.ip in self.server_status and not self.server_status[server.ip]:
                    await self.notification_service.send_server_recovered_notification(server.name)
                
                self.server_status[server.ip] = True
                logger.info(f"Server {server.name} is healthy")
                
            except XUIApiError as e:
                logger.warning(f"Server {server.name} is down: {e}")
                
                # Check if server was previously up
                if server.ip not in self.server_status or self.server_status[server.ip]:
                    await self.notification_service.send_server_down_notification(server.name)
                
                self.server_status[server.ip] = False
    
    async def check_traffic_warnings(self):
        """Check for users approaching traffic limits."""
        if not settings.enable_notifications:
            return
        
        logger.info("Checking traffic warnings...")
        
        try:
            warnings_sent = await self.notification_service.check_traffic_warnings()
            logger.info(f"Sent {warnings_sent} traffic warnings")
        except Exception as e:
            logger.error(f"Error checking traffic warnings: {e}")
    
    async def check_expiry_warnings(self):
        """Check for users with expiring subscriptions."""
        if not settings.enable_notifications:
            return
        
        logger.info("Checking expiry warnings...")
        
        try:
            warnings_sent = await self.notification_service.check_expiry_warnings()
            logger.info(f"Sent {warnings_sent} expiry warnings")
        except Exception as e:
            logger.error(f"Error checking expiry warnings: {e}")
    
    async def update_user_traffic_data(self):
        """Update user traffic data from all servers."""
        logger.info("Updating user traffic data...")
        
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(
                select(XUIServer).where(XUIServer.is_active == True)
            )
            servers = servers.scalars().all()
        
        for server in servers:
            try:
                # Get all inbounds from server
                inbounds = await xui_api.get_all_inbounds(server)
                
                for inbound in inbounds:
                    clients = inbound.get("clients", [])
                    for client in clients:
                        email = client.get("email")
                        if not email:
                            continue
                        
                        # Get detailed traffic info
                        try:
                            traffic_data = await xui_api.get_client_traffic(server, email)
                            if traffic_data:
                                await self._update_traffic_record(
                                    server.id, email, traffic_data
                                )
                        except XUIApiError as e:
                            logger.warning(f"Failed to get traffic for {email} on {server.name}: {e}")
                
                logger.info(f"Updated traffic data for server {server.name}")
                
            except XUIApiError as e:
                logger.error(f"Failed to update traffic data for server {server.name}: {e}")
    
    async def _update_traffic_record(self, server_id: int, user_email: str, traffic_data: dict):
        """Update traffic record in database."""
        try:
            from db.models import UserTraffic
            from sqlalchemy import select, update
            
            async with async_session() as session:
                # Check if record exists
                existing = await session.execute(
                    select(UserTraffic).where(
                        UserTraffic.server_id == server_id,
                        UserTraffic.user_email == user_email
                    )
                )
                existing = existing.scalar_one_or_none()
                
                # Prepare data
                upload_bytes = traffic_data.get("up", 0)
                download_bytes = traffic_data.get("down", 0)
                total_bytes = upload_bytes + download_bytes
                expiry_time = traffic_data.get("expiryTime", 0)
                
                expiry_datetime = None
                if expiry_time > 0:
                    expiry_datetime = datetime.fromtimestamp(expiry_time / 1000)
                
                if existing:
                    # Update existing record
                    await session.execute(
                        update(UserTraffic)
                        .where(UserTraffic.id == existing.id)
                        .values(
                            upload_bytes=upload_bytes,
                            download_bytes=download_bytes,
                            total_bytes=total_bytes,
                            expiry_time=expiry_datetime,
                            last_updated=datetime.utcnow()
                        )
                    )
                else:
                    # Create new record
                    new_record = UserTraffic(
                        telegram_id=0,  # Will be updated when user checks their traffic
                        server_id=server_id,
                        user_email=user_email,
                        upload_bytes=upload_bytes,
                        download_bytes=download_bytes,
                        total_bytes=total_bytes,
                        expiry_time=expiry_datetime
                    )
                    session.add(new_record)
                
                await session.commit()
                
        except Exception as e:
            logger.error(f"Error updating traffic record for {user_email}: {e}")
    
    async def cleanup_old_logs(self):
        """Clean up old notification logs."""
        logger.info("Cleaning up old notification logs...")
        
        try:
            from db.models import NotificationLog
            from sqlalchemy import delete
            
            # Delete logs older than 30 days
            cutoff_date = datetime.utcnow() - timedelta(days=30)
            
            async with async_session() as session:
                result = await session.execute(
                    delete(NotificationLog).where(
                        NotificationLog.sent_at < cutoff_date
                    )
                )
                await session.commit()
                
                logger.info(f"Cleaned up {result.rowcount} old notification logs")
                
        except Exception as e:
            logger.error(f"Error cleaning up old logs: {e}")
    
    async def send_daily_report(self):
        """Send daily report to admins."""
        if not settings.enable_notifications:
            return
        
        logger.info("Sending daily report...")
        
        try:
            # Get server statistics
            async with async_session() as session:
                from sqlalchemy import select, func
                
                servers = await session.execute(
                    select(XUIServer).where(XUIServer.is_active == True)
                )
                servers = servers.scalars().all()
                
                # Count total users
                total_users = await session.execute(
                    select(func.count(User.id)).where(User.is_admin == False)
                )
                total_users = total_users.scalar()
            
            report_text = f"📊 <b>Daily Report</b>\n\n"
            report_text += f"👥 Total Users: {total_users}\n"
            report_text += f"🖥 Active Servers: {len(servers)}\n\n"
            
            for server in servers:
                try:
                    stats = await xui_api.get_server_stats(server)
                    report_text += f"🖥 <b>{server.name}</b>\n"
                    report_text += f"  Status: ✅ Online\n"
                    report_text += f"  Uptime: {stats.get('uptime', 'Unknown')}\n\n"
                except XUIApiError:
                    report_text += f"🖥 <b>{server.name}</b>\n"
                    report_text += f"  Status: ❌ Offline\n\n"
            
            await self.notification_service.send_admin_notification(report_text, "daily_report")
            
        except Exception as e:
            logger.error(f"Error sending daily report: {e}")
