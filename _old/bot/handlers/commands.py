"""Command handlers for the Telegram bot."""

from typing import Optional
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from loguru import logger

from config.settings import settings
from db.models import User, XUIServer
from db.session import async_session
from bot.services import xui_api, ConfigParser, XUIApiError
from utils.notifications import MessageFormatter
from bot.handlers.states import BotStates


router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Handle /start command."""
    user_id = message.from_user.id
    
    # Check if user is authorized
    async with async_session() as session:
        from sqlalchemy import select
        
        user = await session.execute(
            select(User).where(User.telegram_id == user_id)
        )
        user = user.scalar_one_or_none()
        
        if not user:
            await message.answer(
                "❌ <b>Access Denied</b>\n\n"
                "You are not authorized to use this bot. Please contact an administrator.",
                parse_mode="HTML"
            )
            return
        
        # Update user language if changed
        if user.language != message.from_user.language_code:
            user.language = message.from_user.language_code or settings.default_language
            await session.commit()
    
    # Простое приветствие как в оригинальном Go боте
    welcome_text = (
        "👋 <b>Welcome!</b>\n\n"
        "Send me your VLESS or VMESS configuration to check your traffic usage.\n\n"
        "<b>Supported formats:</b>\n"
        "• VLESS URLs (vless://...)\n"
        "• VMESS URLs (vmess://...)\n"
        "• QR codes with configurations\n\n"
        "<b>Commands:</b>\n"
        "/help - Show help\n"
        "/users - List all users (admin only)\n"
        "/stats - Server statistics (admin only)"
    )

    await message.answer(welcome_text, parse_mode="HTML")


@router.message(Command("menu"))
async def cmd_menu(message: Message):
    """Handle /menu command - show admin menu with buttons."""
    user_id = message.from_user.id
    
    # Check if user is authorized
    async with async_session() as session:
        from sqlalchemy import select
        
        user = await session.execute(
            select(User).where(User.telegram_id == user_id)
        )
        user = user.scalar_one_or_none()
        
        if not user:
            await message.answer(
                "❌ <b>Access Denied</b>\n\n"
                "You are not authorized to use this bot. Please contact an administrator.",
                parse_mode="HTML"
            )
            return
    
    # Создаем красивую клавиатуру
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Отсортированный отчет об использовании трафика", callback_data="traffic_report")],
        [
            InlineKeyboardButton(text="💻 Состояние сервера", callback_data="server_status"),
            InlineKeyboardButton(text="🔄 Сбросить весь трафик", callback_data="reset_all_traffic")
        ],
        [
            InlineKeyboardButton(text="📁 Бэкап БД", callback_data="db_backup"),
            InlineKeyboardButton(text="📄 Лог банов", callback_data="ban_log")
        ],
        [
            InlineKeyboardButton(text="🔌 Инбаунды", callback_data="inbounds"),
            InlineKeyboardButton(text="⚠️ Скоро конец", callback_data="expiring_soon")
        ],
        [
            InlineKeyboardButton(text="⚪ Команды", callback_data="commands"),
            InlineKeyboardButton(text="🟢 Онлайн", callback_data="online_clients")
        ],
        [
            InlineKeyboardButton(text="👥 Все клиенты", callback_data="all_clients"),
            InlineKeyboardButton(text="➕ Новый клиент", callback_data="new_client")
        ]
    ])

    welcome_text = (
        f"👋 Привет, {message.from_user.first_name}.\n"
        f"🤖 Добро пожаловать в бота управления!\n"
        f"👇 Пожалуйста, выберите:"
    )

    await message.answer(welcome_text, parse_mode="HTML", reply_markup=keyboard)


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Handle /help command."""
    await message.answer(
        "📖 <b>Help</b>\n\n"
        "<b>How to use:</b>\n"
        "1. Send your VLESS or VMESS configuration URL\n"
        "2. Or send a QR code containing the configuration\n"
        "3. The bot will show your traffic usage and subscription info\n\n"
        "<b>Supported formats:</b>\n"
        "• <code>vless://...</code>\n"
        "• <code>vmess://...</code>\n\n"
        "<b>Commands:</b>\n"
        "• <code>/menu</code> - Show admin menu with buttons\n"
        "• <code>/users</code> - List all users\n"
        "• <code>/adduser</code> - Add new user\n"
        "• <code>/deluser</code> - Delete user\n"
        "• <code>/extend</code> - Extend user subscription\n"
        "• <code>/stats</code> - Server statistics\n"
        "• <code>/addtelegramuser &lt;id&gt;</code> - Add Telegram user\n"
        "• <code>/deltelegramuser &lt;id&gt;</code> - Remove Telegram user",
        parse_mode="HTML"
    )


@router.message(Command("users"))
async def cmd_users(message: Message):
    """Handle /users command (admin only)."""
    if not await _is_admin(message.from_user.id):
        await message.answer("❌ Access denied. Admin privileges required.")
        return
    
    try:
        # Get all servers and their users
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await message.answer("❌ No active servers configured.")
            return
        
        users_text = "👥 <b>All Users</b>\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                users_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                for inbound in inbounds:
                    clients = inbound.get("clients", [])
                    for client in clients:
                        email = client.get("email", "Unknown")
                        users_text += f"  • <code>{email}</code>\n"
                
                users_text += "\n"
                
            except XUIApiError as e:
                users_text += f"  ❌ Error: {str(e)}\n\n"
        
        await message.answer(users_text, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error in cmd_users: {e}")
        await message.answer("❌ Error retrieving users list.")


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Handle /stats command (admin only)."""
    if not await _is_admin(message.from_user.id):
        await message.answer("❌ Access denied. Admin privileges required.")
        return
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await message.answer("❌ No active servers configured.")
            return
        
        stats_text = "📊 <b>Server Statistics</b>\n\n"
        
        for server in servers:
            try:
                stats = await xui_api.get_server_stats(server)
                stats_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                # Check if we have detailed stats
                if stats.get('status') or stats.get('system'):
                    # Try to extract detailed information
                    status_data = stats.get('status', {})
                    system_data = stats.get('system', {})
                    
                    # Server status
                    if status_data:
                        stats_text += f"  Status: ✅ Online\n"
                        
                        # Try to get hostname
                        hostname = status_data.get('hostname', server.ip)
                        stats_text += f"  💻 Имя хоста: {hostname}\n"
                        
                        # Try to get versions
                        xui_version = status_data.get('xui_version', 'Unknown')
                        xray_version = status_data.get('xray_version', 'Unknown')
                        stats_text += f"  📡 Версия X-UI: {xui_version}\n"
                        stats_text += f"  🚀 Версия Xray: {xray_version}\n"
                        
                        # Network info
                        ipv4 = status_data.get('ipv4', 'Unknown')
                        ipv6 = status_data.get('ipv6', 'Unknown')
                        stats_text += f"  🌐 IPv4: {ipv4}\n"
                        stats_text += f"  🌐 IPv6: {ipv6}\n"
                        
                        # Uptime
                        uptime = status_data.get('uptime', 'Unknown')
                        stats_text += f"  ⏱ Время работы сервера: {uptime}\n"
                        
                        # Load
                        load = status_data.get('load', 'Unknown')
                        stats_text += f"  📈 Нагрузка сервера: {load}\n"
                        
                        # Disk
                        disk = status_data.get('disk', 'Unknown')
                        stats_text += f"  💾 Диск сервера: {disk}\n"
                        
                        # Online clients
                        online_clients = status_data.get('online_clients', 'Unknown')
                        stats_text += f"  🌐 Клиентов онлайн: {online_clients}\n"
                        
                        # Connections
                        tcp_connections = status_data.get('tcp_connections', 'Unknown')
                        udp_connections = status_data.get('udp_connections', 'Unknown')
                        stats_text += f"  💎 Количество TCP-соединений: {tcp_connections}\n"
                        stats_text += f"  💎 Количество UDP-соединений: {udp_connections}\n"
                        
                        # Traffic
                        traffic = status_data.get('traffic', 'Unknown')
                        stats_text += f"  🚦 Трафик: {traffic}\n"
                        
                        # Xray status
                        xray_status = status_data.get('xray_status', 'Unknown')
                        stats_text += f"  ℹ Состояние Xray: {xray_status}\n"
                    else:
                        stats_text += f"  Status: ✅ Online\n"
                        stats_text += f"  Uptime: Unknown\n"
                        stats_text += f"  Memory: Unknown\n"
                        stats_text += f"  CPU: Unknown\n"
                else:
                    stats_text += f"  Status: ✅ Online\n"
                    stats_text += f"  Uptime: Unknown\n"
                    stats_text += f"  Memory: Unknown\n"
                    stats_text += f"  CPU: Unknown\n"
                
                stats_text += "\n"
                
            except XUIApiError as e:
                stats_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                stats_text += f"  Status: ❌ Offline\n"
                stats_text += f"  Error: {str(e)}\n\n"
        
        await message.answer(stats_text, parse_mode="HTML")
        
    except Exception as e:
        logger.error(f"Error in cmd_stats: {e}")
        await message.answer("❌ Error retrieving server statistics.")


@router.message(Command("addtelegramuser"))
async def cmd_add_telegram_user(message: Message):
    """Handle /addtelegramuser command (admin only)."""
    if not await _is_admin(message.from_user.id):
        await message.answer("❌ Access denied. Admin privileges required.")
        return
    
    try:
        # Extract user ID from command
        command_parts = message.text.split()
        if len(command_parts) < 2:
            await message.answer("❌ Usage: /addtelegramuser &lt;telegram_id&gt;")
            return
        
        telegram_id = int(command_parts[1])
        
        async with async_session() as session:
            # Check if user already exists
            from sqlalchemy import select
            
            existing_user = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            existing_user = existing_user.scalar_one_or_none()
            
            if existing_user:
                await message.answer(f"❌ User with ID {telegram_id} already exists.")
                return
            
            # Add new user
            new_user = User(
                telegram_id=telegram_id,
                is_admin=False
            )
            session.add(new_user)
            await session.commit()
            
            await message.answer(f"✅ User {telegram_id} added successfully.")
            
    except ValueError:
        await message.answer("❌ Invalid Telegram ID. Please provide a valid number.")
    except Exception as e:
        logger.error(f"Error in cmd_add_telegram_user: {e}")
        await message.answer("❌ Error adding user.")


@router.message(Command("deltelegramuser"))
async def cmd_del_telegram_user(message: Message):
    """Handle /deltelegramuser command (admin only)."""
    if not await _is_admin(message.from_user.id):
        await message.answer("❌ Access denied. Admin privileges required.")
        return
    
    try:
        # Extract user ID from command
        command_parts = message.text.split()
        if len(command_parts) < 2:
            await message.answer("❌ Usage: /deltelegramuser &lt;telegram_id&gt;")
            return
        
        telegram_id = int(command_parts[1])
        
        async with async_session() as session:
            from sqlalchemy import select, delete
            
            # Check if user exists
            user = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            user = user.scalar_one_or_none()
            
            if not user:
                await message.answer(f"❌ User with ID {telegram_id} not found.")
                return
            
            if user.is_admin:
                await message.answer("❌ Cannot delete admin user.")
                return
            
            # Delete user
            await session.execute(
                delete(User).where(User.telegram_id == telegram_id)
            )
            await session.commit()
            
            await message.answer(f"✅ User {telegram_id} deleted successfully.")
            
    except ValueError:
        await message.answer("❌ Invalid Telegram ID. Please provide a valid number.")
    except Exception as e:
        logger.error(f"Error in cmd_del_telegram_user: {e}")
        await message.answer("❌ Error deleting user.")


@router.message(F.photo)
async def handle_photo(message: Message):
    """Handle photo messages (QR codes)."""
    user_id = message.from_user.id
    
    # Check if user is authorized
    if not await _is_user_authorized(user_id):
        await message.answer("❌ Access denied. You are not authorized to use this bot.")
        return
    
    try:
        # Download and process QR code
        file = await message.bot.get_file(message.photo[-1].file_id)
        file_path = file.file_path
        
        # Download file content
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.get(f"https://api.telegram.org/file/bot{settings.bot_token}/{file_path}")
            qr_image_data = response.content
        
        # Decode QR code
        from pyzbar import pyzbar
        from PIL import Image
        import io
        
        image = Image.open(io.BytesIO(qr_image_data))
        qr_codes = pyzbar.decode(image)
        
        if not qr_codes:
            await message.answer("❌ No QR code found in the image.")
            return
        
        config_url = qr_codes[0].data.decode('utf-8')
        await _process_config_url(message, config_url)
        
    except Exception as e:
        logger.error(f"Error processing QR code: {e}")
        await message.answer("❌ Error processing QR code. Please try again.")


@router.message(F.text)
async def handle_text(message: Message):
    """Handle text messages (configuration URLs)."""
    user_id = message.from_user.id
    
    # Check if user is authorized
    if not await _is_user_authorized(user_id):
        await message.answer("❌ Access denied. You are not authorized to use this bot.")
        return
    
    config_url = message.text.strip()
    await _process_config_url(message, config_url)


async def _process_config_url(message: Message, config_url: str):
    """Process configuration URL and show traffic info."""
    try:
        # Parse configuration URL
        user_email, server_address = ConfigParser.parse_config_url(config_url)
        
        # Find server by IP
        async with async_session() as session:
            from sqlalchemy import select
            
            server = await session.execute(
                select(XUIServer).where(
                    XUIServer.ip == server_address,
                    XUIServer.is_active == True
                )
            )
            server = server.scalar_one_or_none()
            
            if not server:
                await message.answer(f"❌ Server {server_address} not found or inactive.")
                return
        
        # Get user's language
        user_language = await _get_user_language(message.from_user.id)
        
        # Get traffic information
        traffic_data = await xui_api.get_client_traffic(server, user_email)
        
        if not traffic_data:
            await message.answer("❌ User not found on this server.")
            return
        
        # Format and send traffic information
        traffic_text = MessageFormatter.format_traffic_info(traffic_data, user_language)
        
        # Create retry button
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="🔄 Refresh",
                callback_data=f"retry_{server.ip}_{user_email}"
            )]
        ])
        
        await message.answer(traffic_text, parse_mode="HTML", reply_markup=keyboard)
        
    except ValueError as e:
        await message.answer(f"❌ Invalid configuration format: {str(e)}")
    except XUIApiError as e:
        await message.answer(f"❌ Server error: {str(e)}")
    except Exception as e:
        logger.error(f"Error processing config URL: {e}")
        await message.answer("❌ Error processing configuration. Please try again.")


@router.callback_query(F.data.startswith("retry_"))
async def handle_retry_callback(callback: CallbackQuery):
    """Handle retry callback for traffic refresh."""
    try:
        # Extract server IP and user email from callback data
        data_parts = callback.data.split("_", 2)
        if len(data_parts) < 3:
            await callback.answer("❌ Invalid callback data")
            return
        
        server_ip = data_parts[1]
        user_email = data_parts[2]
        
        # Find server
        async with async_session() as session:
            from sqlalchemy import select
            
            server = await session.execute(
                select(XUIServer).where(
                    XUIServer.ip == server_ip,
                    XUIServer.is_active == True
                )
            )
            server = server.scalar_one_or_none()
            
            if not server:
                await callback.answer("❌ Server not found")
                return
        
        # Get user's language
        user_language = await _get_user_language(callback.from_user.id)
        
        # Get traffic information
        traffic_data = await xui_api.get_client_traffic(server, user_email)
        
        if not traffic_data:
            await callback.answer("❌ User not found")
            return
        
        # Format traffic information
        traffic_text = MessageFormatter.format_traffic_info(traffic_data, user_language)
        
        # Update message
        await callback.message.edit_text(
            traffic_text,
            parse_mode="HTML",
            reply_markup=callback.message.reply_markup
        )
        
        await callback.answer("✅ Refreshed")
        
    except Exception as e:
        logger.error(f"Error in retry callback: {e}")
        await callback.answer("❌ Error refreshing data")


async def _is_admin(telegram_id: int) -> bool:
    """Check if user is admin."""
    async with async_session() as session:
        from sqlalchemy import select
        
        user = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = user.scalar_one_or_none()
        
        return user and user.is_admin


async def _is_user_authorized(telegram_id: int) -> bool:
    """Check if user is authorized to use the bot."""
    async with async_session() as session:
        from sqlalchemy import select
        
        user = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = user.scalar_one_or_none()
        
        return user is not None


async def _get_user_language(telegram_id: int) -> str:
    """Get user's preferred language."""
    async with async_session() as session:
        from sqlalchemy import select
        
        user = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = user.scalar_one_or_none()
        
        return user.language if user else settings.default_language
