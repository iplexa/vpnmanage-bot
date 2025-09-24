"""Callback handlers for the Telegram bot."""

from typing import Optional
from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from loguru import logger

from config.settings import settings
from db.models import User, XUIServer
from db.session import async_session
from bot.services import xui_api, XUIApiError
from utils.notifications import MessageFormatter, format_traffic

router = Router()


async def _is_admin(user_id: int) -> bool:
    """Check if user is admin."""
    async with async_session() as session:
        from sqlalchemy import select
        
        user = await session.execute(
            select(User).where(User.telegram_id == user_id)
        )
        user = user.scalar_one_or_none()
        return user and user.is_admin


@router.callback_query(F.data == "traffic_report")
async def callback_traffic_report(callback: CallbackQuery):
    """Handle traffic report callback."""
    await callback.answer()
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        report_text = "📊 <b>Отчет об использовании трафика</b>\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                report_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                if inbounds:
                    for inbound in inbounds:
                        clients = inbound.get("clientStats", [])
                        if clients:
                            # Сортируем клиентов по трафику
                            sorted_clients = sorted(clients, key=lambda x: x.get("up", 0) + x.get("down", 0), reverse=True)
                            
                            for client in sorted_clients:
                                email = client.get("email", "Unknown")
                                up = client.get("up", 0)
                                down = client.get("down", 0)
                                total = up + down
                                
                                # Форматируем трафик
                                up_str = format_traffic(up)
                                down_str = format_traffic(down)
                                total_str = format_traffic(total)
                                
                                report_text += f"  👤 <b>{email}</b>\n"
                                report_text += f"    📤 Загружено: {up_str}\n"
                                report_text += f"    📥 Скачано: {down_str}\n"
                                report_text += f"    📊 Всего: {total_str}\n\n"
                        else:
                            report_text += "  ❌ Нет клиентов\n\n"
                else:
                    report_text += "  ❌ Нет инбаундов\n\n"
                    
            except Exception as e:
                logger.error(f"Error getting traffic report for {server.name}: {e}")
                report_text += f"  ❌ Ошибка: {str(e)}\n\n"
        
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="traffic_report")]
        ])
        
        try:
            await callback.message.edit_text(report_text, parse_mode="HTML", reply_markup=keyboard)
        except Exception as edit_error:
            # Если сообщение не изменилось, просто отвечаем
            if "message is not modified" in str(edit_error):
                await callback.answer("📊 Отчет уже актуален")
            else:
                raise edit_error
        
    except Exception as e:
        logger.error(f"Error in callback_traffic_report: {e}")
        await callback.message.edit_text("❌ Error generating traffic report.")


@router.callback_query(F.data == "server_status")
async def callback_server_status(callback: CallbackQuery):
    """Handle server status callback."""
    await callback.answer()
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        stats_text = "📊 <b>Server Statistics</b>\n\n"
        
        for server in servers:
            try:
                stats = await xui_api.get_server_stats(server)
                stats_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                stats_text += f"  Status: ✅ Online\n"
                stats_text += f"  Uptime: Unknown\n"
                stats_text += f"  Memory: Unknown\n"
                stats_text += f"  CPU: Unknown\n\n"
                    
            except XUIApiError as e:
                stats_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                stats_text += f"  Status: ❌ Offline\n"
                stats_text += f"  Error: {str(e)}\n\n"
        
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="server_status")]
        ])
        
        await callback.message.edit_text(stats_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_server_status: {e}")
        await callback.message.edit_text("❌ Error getting server status.")


@router.callback_query(F.data == "reset_all_traffic")
async def callback_reset_all_traffic(callback: CallbackQuery):
    """Handle reset all traffic callback."""
    await callback.answer()
    
    if not await _is_admin(callback.from_user.id):
        await callback.message.edit_text("❌ Access denied. Admin privileges required.")
        return
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        reset_text = "🔄 <b>Сбросить весь трафик</b>\n\n"
        reset_text += "⚠️ <b>ВНИМАНИЕ!</b> Эта операция сбросит статистику трафика для всех клиентов.\n\n"
        reset_text += "Для сброса трафика используйте команду:\n"
        reset_text += "<code>/resetalltraffic</code>\n\n"
        reset_text += "📋 <b>Что произойдет:</b>\n"
        reset_text += "• Статистика загруженного трафика будет сброшена\n"
        reset_text += "• Статистика скачанного трафика будет сброшена\n"
        reset_text += "• Общая статистика будет сброшена\n"
        reset_text += "• Лимиты трафика останутся без изменений\n\n"
        reset_text += "💡 <b>Совет:</b> Используйте команду в чате для подтверждения операции."
        
        # Добавляем кнопку "Назад"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Меню", callback_data="show_menu")]
        ])
        
        await callback.message.edit_text(reset_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_reset_all_traffic: {e}")
        await callback.message.edit_text("❌ Error getting reset traffic info.")


@router.callback_query(F.data == "db_backup")
async def callback_db_backup(callback: CallbackQuery):
    """Handle database backup callback."""
    await callback.answer()
    
    if not await _is_admin(callback.from_user.id):
        await callback.message.edit_text("❌ Access denied. Admin privileges required.")
        return
    
    try:
        import os
        import shutil
        from datetime import datetime
        
        # Создаем папку для бэкапов если её нет
        backup_dir = "backups"
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        
        # Имя файла бэкапа с датой и временем
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"telegram_bot_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        # Копируем базу данных
        source_db = "telegram_bot.db"
        if os.path.exists(source_db):
            shutil.copy2(source_db, backup_path)
            
            # Получаем размер файла
            file_size = os.path.getsize(backup_path)
            size_mb = file_size / (1024 * 1024)
            
            backup_text = "📁 <b>Бэкап БД</b>\n\n"
            backup_text += "✅ <b>Бэкап успешно создан!</b>\n\n"
            backup_text += f"📄 <b>Файл:</b> {backup_filename}\n"
            backup_text += f"📊 <b>Размер:</b> {size_mb:.2f} MB\n"
            backup_text += f"📅 <b>Дата:</b> {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
            backup_text += f"📁 <b>Путь:</b> {backup_path}\n\n"
            backup_text += "💡 <b>Совет:</b> Регулярно создавайте бэкапы для безопасности данных."
            
            # Добавляем кнопку "Назад"
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📋 Меню", callback_data="show_menu")]
            ])
            
            await callback.message.edit_text(backup_text, parse_mode="HTML", reply_markup=keyboard)
        else:
            await callback.message.edit_text("❌ База данных не найдена.")
        
    except Exception as e:
        logger.error(f"Error in callback_db_backup: {e}")
        await callback.message.edit_text("❌ Error creating database backup.")


@router.callback_query(F.data == "ban_log")
async def callback_ban_log(callback: CallbackQuery):
    """Handle ban log callback."""
    await callback.answer()
    
    if not await _is_admin(callback.from_user.id):
        await callback.message.edit_text("❌ Access denied. Admin privileges required.")
        return
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            from db.models import NotificationLog
            
            # Получаем последние 10 записей из лога уведомлений
            logs = await session.execute(
                select(NotificationLog)
                .order_by(NotificationLog.created_at.desc())
                .limit(10)
            )
            logs = logs.scalars().all()
        
        ban_text = "📄 <b>Лог банов</b>\n\n"
        
        if logs:
            ban_text += "📋 <b>Последние события:</b>\n\n"
            
            for log in logs:
                timestamp = log.created_at.strftime("%d.%m.%Y %H:%M")
                ban_text += f"🕐 <b>{timestamp}</b>\n"
                ban_text += f"📧 <b>Email:</b> {log.user_email}\n"
                ban_text += f"📝 <b>Тип:</b> {log.notification_type}\n"
                ban_text += f"💬 <b>Сообщение:</b> {log.message}\n"
                ban_text += f"✅ <b>Отправлено:</b> {'Да' if log.sent else 'Нет'}\n\n"
        else:
            ban_text += "📭 <b>Лог пуст</b>\n\n"
            ban_text += "Здесь будут отображаться события:\n"
            ban_text += "• Превышение лимитов трафика\n"
            ban_text += "• Истечение подписок\n"
            ban_text += "• Ошибки сервера\n"
            ban_text += "• Другие уведомления\n\n"
            ban_text += "💡 <b>Совет:</b> Лог автоматически заполняется при работе бота."
        
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="ban_log")]
        ])
        
        await callback.message.edit_text(ban_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_ban_log: {e}")
        await callback.message.edit_text("❌ Error getting ban log.")


@router.callback_query(F.data == "inbounds")
async def callback_inbounds(callback: CallbackQuery):
    """Handle inbounds callback."""
    await callback.answer()
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        inbounds_text = "🔌 <b>Инбаунды</b>\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                inbounds_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                if inbounds:
                    for inbound in inbounds:
                        remark = inbound.get("remark", "No name")
                        port = inbound.get("port", "Unknown")
                        protocol = inbound.get("protocol", "Unknown")
                        enable = inbound.get("enable", False)
                        status = "✅ Включен" if enable else "❌ Отключен"
                        
                        inbounds_text += f"  📡 {remark}\n"
                        inbounds_text += f"    Порт: {port}\n"
                        inbounds_text += f"    Протокол: {protocol}\n"
                        inbounds_text += f"    Статус: {status}\n\n"
                else:
                    inbounds_text += "  ❌ Нет инбаундов\n\n"
                    
            except Exception as e:
                logger.error(f"Error getting inbounds for {server.name}: {e}")
                inbounds_text += f"  ❌ Ошибка: {str(e)}\n\n"
        
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="inbounds")]
        ])
        
        await callback.message.edit_text(inbounds_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_inbounds: {e}")
        await callback.message.edit_text("❌ Error getting inbounds.")


@router.callback_query(F.data == "expiring_soon")
async def callback_expiring_soon(callback: CallbackQuery):
    """Handle expiring soon callback."""
    await callback.answer()
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        expiring_text = "⚠️ <b>Скоро конец</b>\n\n"
        expiring_text += "Клиенты с истекающими подписками:\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                expiring_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                if inbounds:
                    expiring_found = False
                    for inbound in inbounds:
                        clients = inbound.get("clientStats", [])
                        if clients:
                            for client in clients:
                                email = client.get("email", "Unknown")
                                enable = client.get("enable", False)
                                expire = client.get("expire", 0)
                                
                                if enable and expire > 0:
                                    # Проверяем, истекает ли подписка в ближайшие 7 дней
                                    import time
                                    current_time = int(time.time())
                                    days_left = (expire - current_time) // 86400  # 86400 секунд в дне
                                    
                                    if days_left <= 7 and days_left > 0:
                                        expiring_found = True
                                        if days_left == 1:
                                            expiring_text += f"  🔴 {email} - истекает завтра!\n"
                                        elif days_left <= 3:
                                            expiring_text += f"  🟠 {email} - истекает через {days_left} дня\n"
                                        else:
                                            expiring_text += f"  🟡 {email} - истекает через {days_left} дней\n"
                                    elif days_left <= 0:
                                        expiring_found = True
                                        expiring_text += f"  ❌ {email} - подписка истекла\n"
                    
                    if not expiring_found:
                        expiring_text += "  ✅ Нет истекающих подписок\n"
                else:
                    expiring_text += "  ❌ Нет инбаундов\n"
                
                expiring_text += "\n"
                    
            except Exception as e:
                logger.error(f"Error getting expiring clients for {server.name}: {e}")
                expiring_text += f"  ❌ Ошибка: {str(e)}\n\n"
        
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="expiring_soon")]
        ])
        
        await callback.message.edit_text(expiring_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_expiring_soon: {e}")
        await callback.message.edit_text("❌ Error getting expiring clients.")


@router.callback_query(F.data == "commands")
async def callback_commands(callback: CallbackQuery):
    """Handle commands callback."""
    await callback.answer()
    
    commands_text = (
        "⚪ <b>Команды</b>\n\n"
        "<b>Основные команды:</b>\n"
        "/start - Главное меню\n"
        "/help - Справка\n\n"
        "<b>Команды администратора:</b>\n"
        "/stats - Статистика сервера\n"
        "/users - Список пользователей\n"
        "/adduser - Добавить пользователя\n"
        "/deluser - Удалить пользователя\n"
        "/extend - Продлить пользователя\n"
        "/addtelegramuser - Добавить пользователя Telegram\n"
        "/deltelegramuser - Удалить пользователя Telegram\n\n"
        "<b>Использование:</b>\n"
        "Отправьте конфигурацию VLESS/VMESS или QR-код для проверки трафика."
    )
    
    await callback.message.edit_text(commands_text, parse_mode="HTML")


@router.callback_query(F.data == "online_clients")
async def callback_online_clients(callback: CallbackQuery):
    """Handle online clients callback."""
    await callback.answer()
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        online_text = "🟢 <b>Онлайн клиенты</b>\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                online_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                if inbounds:
                    online_clients = []
                    for inbound in inbounds:
                        clients = inbound.get("clientStats", [])
                        if clients:
                            for client in clients:
                                email = client.get("email", "Unknown")
                                enable = client.get("enable", False)
                                last_online = client.get("lastOnline", 0)
                                
                                # Проверка онлайн статуса
                                import time
                                current_time = int(time.time())
                                
                                # Если lastOnline доступен, используем его
                                if last_online > 0:
                                    is_online = (current_time - last_online) < 300  # 5 минут
                                else:
                                    # Если lastOnline недоступен, проверяем активность по трафику
                                    # Считаем клиента онлайн, если он активен и имеет трафик
                                    total_traffic = client.get("up", 0) + client.get("down", 0)
                                    is_online = total_traffic > 0  # Есть трафик = активен
                                
                                if enable and is_online:
                                    online_clients.append(email)
                    
                    if online_clients:
                        online_text += f"  📊 Клиентов онлайн: {len(online_clients)}\n\n"
                        # Создаем кнопки для каждого онлайн клиента
                        keyboard_buttons = []
                        for i in range(0, len(online_clients), 2):
                            row = []
                            for j in range(2):
                                if i + j < len(online_clients):
                                    row.append(InlineKeyboardButton(
                                        text=online_clients[i + j], 
                                        callback_data=f"client_{online_clients[i + j]}"
                                    ))
                            keyboard_buttons.append(row)
                        
                        # Добавляем кнопку "Обновить"
                        keyboard_buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="online_clients")])
                        
                        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
                        try:
                            await callback.message.edit_text(online_text, parse_mode="HTML", reply_markup=keyboard)
                        except Exception as edit_error:
                            # Если сообщение не изменилось, просто отвечаем
                            if "message is not modified" in str(edit_error):
                                await callback.answer("🟢 Список онлайн клиентов уже актуален")
                            else:
                                raise edit_error
                        return
                    else:
                        online_text += "  ❌ Нет онлайн клиентов\n"
                else:
                    online_text += "  ❌ Нет инбаундов\n"
                
                online_text += "\n"
                    
            except Exception as e:
                logger.error(f"Error getting online clients for {server.name}: {e}")
                online_text += f"  ❌ Ошибка: {str(e)}\n\n"
        
        # Если дошли сюда, значит нет онлайн клиентов
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="online_clients")]
        ])
        
        try:
            await callback.message.edit_text(online_text, parse_mode="HTML", reply_markup=keyboard)
        except Exception as edit_error:
            # Если сообщение не изменилось, просто отвечаем
            if "message is not modified" in str(edit_error):
                await callback.answer("🟢 Список онлайн клиентов уже актуален")
            else:
                raise edit_error
        
    except Exception as e:
        logger.error(f"Error in callback_online_clients: {e}")
        await callback.message.edit_text("❌ Error getting online clients.")


@router.callback_query(F.data == "all_clients")
async def callback_all_clients(callback: CallbackQuery):
    """Handle all clients callback."""
    await callback.answer()
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        clients_text = "👥 <b>Все клиенты</b>\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                clients_text += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                if inbounds:
                    for inbound in inbounds:
                        clients = inbound.get("clientStats", [])
                        if clients:
                            for client in clients:
                                email = client.get("email", "Unknown")
                                enable = client.get("enable", False)
                                status = "✅ Активен" if enable else "❌ Неактивен"
                                
                                clients_text += f"  👤 {email} - {status}\n"
                        else:
                            clients_text += "  ❌ Нет клиентов\n"
                else:
                    clients_text += "  ❌ Нет инбаундов\n"
                
                clients_text += "\n"
                    
            except Exception as e:
                logger.error(f"Error getting clients for {server.name}: {e}")
                clients_text += f"  ❌ Ошибка: {str(e)}\n\n"
        
        # Добавляем кнопку "Обновить"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="all_clients")]
        ])
        
        await callback.message.edit_text(clients_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_all_clients: {e}")
        await callback.message.edit_text("❌ Error getting clients.")


@router.callback_query(F.data == "new_client")
async def callback_new_client(callback: CallbackQuery):
    """Handle new client callback."""
    await callback.answer()
    
    if not await _is_admin(callback.from_user.id):
        await callback.message.edit_text("❌ Access denied. Admin privileges required.")
        return
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        new_client_text = "➕ <b>Новый клиент</b>\n\n"
        new_client_text += "Для создания нового клиента используйте команды:\n\n"
        new_client_text += "📝 <b>Доступные команды:</b>\n"
        new_client_text += "• /adduser <email> <password> - добавить пользователя\n"
        new_client_text += "• /deluser <email> - удалить пользователя\n"
        new_client_text += "• /extend <email> <days> - продлить подписку\n\n"
        new_client_text += "📋 <b>Примеры:</b>\n"
        new_client_text += "• <code>/adduser user@example.com password123</code>\n"
        new_client_text += "• <code>/deluser user@example.com</code>\n"
        new_client_text += "• <code>/extend user@example.com 30</code>\n\n"
        new_client_text += "💡 <b>Совет:</b> Используйте команды в чате для управления клиентами."
        
        # Добавляем кнопку "Назад"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📋 Меню", callback_data="show_menu")]
        ])
        
        await callback.message.edit_text(new_client_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logger.error(f"Error in callback_new_client: {e}")
        await callback.message.edit_text("❌ Error getting new client info.")


@router.callback_query(F.data == "show_menu")
async def callback_show_menu(callback: CallbackQuery):
    """Handle show menu callback."""
    await callback.answer()
    
    # Создаем главное меню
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
        f"👋 Привет, {callback.from_user.first_name}.\n"
        f"🤖 Добро пожаловать в бота управления!\n"
        f"👇 Пожалуйста, выберите:"
    )

    await callback.message.edit_text(welcome_text, parse_mode="HTML", reply_markup=keyboard)


@router.callback_query(F.data.startswith("client_"))
async def callback_client_info(callback: CallbackQuery):
    """Handle client info callback."""
    await callback.answer()
    
    # Извлекаем email клиента из callback_data
    client_email = callback.data.replace("client_", "")
    
    try:
        async with async_session() as session:
            from sqlalchemy import select
            
            servers = await session.execute(select(XUIServer).where(XUIServer.is_active == True))
            servers = servers.scalars().all()
        
        if not servers:
            await callback.message.edit_text("❌ No active servers configured.")
            return
        
        client_info = f"👤 <b>Информация о клиенте</b>\n\n"
        client_info += f"📧 <b>Email:</b> {client_email}\n\n"
        
        for server in servers:
            try:
                inbounds = await xui_api.get_all_inbounds(server)
                client_info += f"🖥 <b>{server.name}</b> ({server.ip})\n"
                
                if inbounds:
                    found = False
                    for inbound in inbounds:
                        clients = inbound.get("clientStats", [])
                        if clients:
                            for client in clients:
                                if client.get("email") == client_email:
                                    found = True
                                    up = client.get("up", 0)
                                    down = client.get("down", 0)
                                    total = up + down
                                    enable = client.get("enable", False)
                                    last_online = client.get("lastOnline", 0)
                                    
                                    # Форматируем трафик
                                    up_str = format_traffic(up)
                                    down_str = format_traffic(down)
                                    total_str = format_traffic(total)
                                    
                                    # Статус
                                    status = "✅ Активен" if enable else "❌ Неактивен"
                                    
                                    # Время последней активности
                                    if last_online > 0:
                                        import time
                                        current_time = int(time.time())
                                        time_diff = current_time - last_online
                                        if time_diff < 60:
                                            last_seen = "только что"
                                        elif time_diff < 3600:
                                            last_seen = f"{time_diff // 60} мин назад"
                                        else:
                                            last_seen = f"{time_diff // 3600} ч назад"
                                    else:
                                        # Если lastOnline недоступен, показываем статус по трафику
                                        if total > 0:
                                            last_seen = "активен (есть трафик)"
                                        else:
                                            last_seen = "никогда не был активен"
                                    
                                    client_info += f"  📊 <b>Статус:</b> {status}\n"
                                    client_info += f"  📤 <b>Загружено:</b> {up_str}\n"
                                    client_info += f"  📥 <b>Скачано:</b> {down_str}\n"
                                    client_info += f"  📊 <b>Всего:</b> {total_str}\n"
                                    client_info += f"  🕐 <b>Последняя активность:</b> {last_seen}\n"
                                    break
                    
                    if not found:
                        client_info += "  ❌ Клиент не найден\n"
                else:
                    client_info += "  ❌ Нет инбаундов\n"
                
                client_info += "\n"
                    
            except Exception as e:
                logger.error(f"Error getting client info for {server.name}: {e}")
                client_info += f"  ❌ Ошибка: {str(e)}\n\n"
        
        # Добавляем кнопку "Назад"
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад к онлайн", callback_data="online_clients")]
        ])
        
        try:
            await callback.message.edit_text(client_info, parse_mode="HTML", reply_markup=keyboard)
        except Exception as edit_error:
            # Если сообщение не изменилось, просто отвечаем
            if "message is not modified" in str(edit_error):
                await callback.answer("👤 Информация о клиенте уже актуальна")
            else:
                raise edit_error
        
    except Exception as e:
        logger.error(f"Error in callback_client_info: {e}")
        await callback.message.edit_text("❌ Error getting client info.")
