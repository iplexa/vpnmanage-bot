import os
import json

from re import S
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_USR_IDS = os.getenv("ADMIN_USR_ID").split(",")
ADMIN_LOG_CHAT = os.getenv("ADMIN_LOG_CHAT")

PASSWORD = os.getenv("PASSWORD")
LOGIN = os.getenv("LOGIN")

# print(BOT_TOKEN, ADMIN_USR_ID, ADMIN_LOG_CHAT, PASSWORD, LOGIN, SECRETPATH, PANEL_SERVER_PORT)
