from re import S
from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_USR_ID = os.getenv("ADMIN_USR_ID")
ADMIN_LOG_CHAT = os.getenv("ADMIN_LOG_CHAT")
PASSWORD = os.getenv("PASSWORD")
LOGIN = os.getenv("LOGIN")
SECRETPATH = os.getenv("SECRETPATH")
print(BOT_TOKEN, ADMIN_USR_ID)
