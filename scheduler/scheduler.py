"""Scheduler configuration and management."""

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from config.settings import settings
from scheduler.tasks import SchedulerTasks


class BotScheduler:
    """Bot scheduler for periodic tasks."""
    
    def __init__(self, bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()
        self.tasks = SchedulerTasks(bot)
    
    def start(self):
        """Start the scheduler."""
        try:
            # Daily health check at 9:00 AM
            self.scheduler.add_job(
                self.tasks.daily_health_check,
                CronTrigger(hour=9, minute=0),
                id="daily_health_check",
                name="Daily Health Check",
                replace_existing=True
            )
            
            # Check traffic warnings every 6 hours
            self.scheduler.add_job(
                self.tasks.check_traffic_warnings,
                IntervalTrigger(hours=6),
                id="traffic_warnings",
                name="Traffic Warnings Check",
                replace_existing=True
            )
            
            # Check expiry warnings every 12 hours
            self.scheduler.add_job(
                self.tasks.check_expiry_warnings,
                IntervalTrigger(hours=12),
                id="expiry_warnings",
                name="Expiry Warnings Check",
                replace_existing=True
            )
            
            # Update traffic data every hour
            self.scheduler.add_job(
                self.tasks.update_user_traffic_data,
                IntervalTrigger(hours=1),
                id="update_traffic_data",
                name="Update Traffic Data",
                replace_existing=True
            )
            
            # Cleanup old logs daily at 2:00 AM
            self.scheduler.add_job(
                self.tasks.cleanup_old_logs,
                CronTrigger(hour=2, minute=0),
                id="cleanup_logs",
                name="Cleanup Old Logs",
                replace_existing=True
            )
            
            # Send daily report at 8:00 AM
            self.scheduler.add_job(
                self.tasks.send_daily_report,
                CronTrigger(hour=8, minute=0),
                id="daily_report",
                name="Daily Report",
                replace_existing=True
            )
            
            # Server health check every 5 minutes
            self.scheduler.add_job(
                self.tasks.daily_health_check,
                IntervalTrigger(minutes=5),
                id="server_health_check",
                name="Server Health Check",
                replace_existing=True
            )
            
            self.scheduler.start()
            logger.info("Scheduler started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start scheduler: {e}")
            raise
    
    def stop(self):
        """Stop the scheduler."""
        try:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
    
    def get_jobs(self):
        """Get list of scheduled jobs."""
        return self.scheduler.get_jobs()
    
    def add_job(self, func, trigger, **kwargs):
        """Add a new job to the scheduler."""
        return self.scheduler.add_job(func, trigger, **kwargs)
    
    def remove_job(self, job_id):
        """Remove a job from the scheduler."""
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"Removed job: {job_id}")
        except Exception as e:
            logger.error(f"Error removing job {job_id}: {e}")
    
    async def run_initial_tasks(self):
        """Run initial tasks on startup."""
        logger.info("Running initial tasks...")
        
        try:
            # Update traffic data
            await self.tasks.update_user_traffic_data()
            
            # Check server health
            await self.tasks.daily_health_check()
            
            logger.info("Initial tasks completed")
            
        except Exception as e:
            logger.error(f"Error running initial tasks: {e}")
