"""FSM states for the bot."""

from aiogram.fsm.state import State, StatesGroup


class BotStates(StatesGroup):
    """Bot states for FSM."""
    
    # User management states
    waiting_for_user_email = State()
    waiting_for_user_limit = State()
    waiting_for_user_expiry = State()
    
    # Server management states
    waiting_for_server_name = State()
    waiting_for_server_ip = State()
    waiting_for_server_port = State()
    waiting_for_server_username = State()
    waiting_for_server_password = State()
    
    # Telegram user management states
    waiting_for_telegram_id = State()
