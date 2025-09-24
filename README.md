# 3x-ui Telegram Bot

Python Telegram bot for managing 3x-ui panel accounts with beautiful interface and comprehensive functionality.

## Features

- 🤖 **Beautiful Interface** - Modern keyboard with all essential functions
- 📊 **Traffic Reports** - Sorted traffic usage reports for all clients
- 🖥 **Server Status** - Real-time server monitoring and statistics
- 👥 **User Management** - Complete client and user management
- 🔌 **Inbound Management** - View and manage all inbounds
- ⚠️ **Notifications** - Traffic warnings and expiry notifications
- 🌐 **Multi-language** - Russian and English support
- 🔐 **Admin Controls** - Full administrative access control

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd pjbottg
   ```

2. **Install dependencies**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure the bot**
   ```bash
   cp config.env.example config.env
   # Edit config.env with your settings
   ```

4. **Run the bot**
   ```bash
   python main.py
   ```

## Configuration

Edit `config.env` with your settings:

```env
# Telegram Bot Configuration
BOT_TOKEN="your_bot_token_here"

# Database Configuration
DATABASE_URL=sqlite+aiosqlite:///./telegram_bot.db

# 3x-ui Panel Configuration
XUI_PANELS=[{"name": "Server 1", "ip": "your.server.ip", "port": "2053", "username": "admin", "password": "password", "secret_path": "/your_secret_path"}]

# Admin Configuration
ADMIN_TELEGRAM_IDS=[123456789]

# Language Configuration
DEFAULT_LANGUAGE=ru

# Notification Configuration
ENABLE_NOTIFICATIONS=true
TRAFFIC_WARNING_THRESHOLD=0.8
DAILY_CHECK_TIME=09:00

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=logs/bot.log
```

## Bot Commands

### User Commands
- `/start` - Main menu with beautiful keyboard
- `/help` - Show help information

### Admin Commands
- `/stats` - Server statistics
- `/users` - List all panel users
- `/adduser` - Add new user to panel
- `/deluser` - Delete user from panel
- `/extend` - Extend user subscription
- `/addtelegramuser <id>` - Add Telegram user to bot
- `/deltelegramuser <id>` - Remove Telegram user from bot

## Keyboard Functions

- 📊 **Traffic Report** - Sorted traffic usage by all clients
- 💻 **Server Status** - Real-time server monitoring
- 🔄 **Reset Traffic** - Reset all traffic (admin only)
- 📁 **Database Backup** - Create database backup (admin only)
- 📄 **Ban Log** - View ban logs (admin only)
- 🔌 **Inbounds** - View all inbounds and their settings
- ⚠️ **Expiring Soon** - Show users with expiring subscriptions
- ⚪ **Commands** - Show all available commands
- 🟢 **Online** - Show online clients
- 👥 **All Clients** - List all clients with details
- ➕ **New Client** - Add new client (admin only)

## Project Structure

```
pjbottg/
├── bot/
│   ├── handlers/
│   │   ├── commands.py      # Command handlers
│   │   ├── callbacks.py     # Callback handlers
│   │   └── states.py        # FSM states
│   └── services/
│       └── xui_api.py       # 3x-ui API client
├── config/
│   └── settings.py          # Configuration management
├── db/
│   ├── models.py            # Database models
│   └── session.py           # Database session
├── scheduler/
│   ├── scheduler.py         # Task scheduler
│   └── tasks.py             # Scheduled tasks
├── utils/
│   └── notifications.py     # Notification utilities
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── config.env.example       # Configuration template
├── docker-compose.yml       # Docker configuration
└── Dockerfile              # Docker image
```

## Docker Deployment

1. **Using Docker Compose**
   ```bash
   docker-compose up -d
   ```

2. **Manual Docker build**
   ```bash
   docker build -t 3x-ui-bot .
   docker run -d --name 3x-ui-bot --env-file config.env 3x-ui-bot
   ```

## Database

The bot uses SQLite by default for easy setup. For production, consider using PostgreSQL:

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/telegram_bot_db
```

## API Integration

The bot integrates with 3x-ui panel API:
- Authentication with session cookies
- Traffic monitoring and reporting
- User and inbound management
- Real-time server statistics

## Requirements

- Python 3.10+
- 3x-ui panel with API access
- Telegram Bot Token

## License

This project is licensed under the MIT License.

## Support

For support and questions, please open an issue in the repository.