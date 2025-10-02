from py3xui import Client, AsyncApi, Inbound

from aiogram import Router, types, Bot
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.exceptions import TelegramBadRequest
from aiogram.enums.chat_member_status import ChatMemberStatus


from config import LOGIN, PASSWORD, SECRETPATH,PANEL_SERVER_PORT


router = Router()

INBOUND_ID = 1
XUI_EXTERNAL_IP = "nl2.mskvpn.ru"  # ⬅️ Your external IP here or domain name.
MAIN_REMARK = "nl2"  # ⬅️ It can be any string.
SERVER_PORT = 10991  # ⬅️ Your server port here.

api = AsyncApi(
    f"https://{XUI_EXTERNAL_IP}:{PANEL_SERVER_PORT}/{SECRETPATH}/", f"{LOGIN}", f"{PASSWORD}"
)


def get_connection_string(inbound: Inbound, user_uuid: str, user_email: int) -> str:
    """Prepare a connection string for the given inbound, user UUID and telegram ID.

    Arguments:
        inbound (Inbound): The inbound object.
        user_uuid (str): The UUID of the user.
        user_email (int): The email of the user.

    Returns:
        str: The connection string.
    """
    public_key = inbound.stream_settings.reality_settings.get("settings").get(
        "publicKey"
    )
    website_name = inbound.stream_settings.reality_settings.get("serverNames")[0]
    short_id = inbound.stream_settings.reality_settings.get("shortIds")[0]

    connection_string = (
        f"vless://{user_uuid}@{XUI_EXTERNAL_IP}:{SERVER_PORT}"
        f"?type=tcp&security=reality&pbk={public_key}&fp=chrome&sni={website_name}"
        f"&sid={short_id}&spx=%2F#{MAIN_REMARK}-{user_email}"
    )

    return connection_string


@router.message(Command("client"))
async def get_client(message: types.Message):
    data = message.text.split(" ")[1:]
    if len(data) != 1:
        await message.answer("Usage: /client <user_email>")
        return

    user_email = data[-1]
    await api.login()

    inbound = await api.inbound.get_by_id(INBOUND_ID)
    # print(f"Inbound has {len(inbound.settings.clients)} clients")
    for c in inbound.settings.clients:
        if c.email == user_email:
            inb_client = c
            break
    if inb_client:
        print(f"Found client with ID: {inb_client.id}")
    else:
        await message.answer(f"Client with email {user_email} not found")

    client_uuid = inb_client.id
    connection_string = get_connection_string(inbound, client_uuid, user_email)

    try:
        client = await api.client.get_by_email(user_email)
        client_json = client.model_dump()
        # print(client)
    except Exception as e:
        print(f"Error: {e}")
        await message.answer(f"Error: {e}")
        return

    await message.answer(
        f"client_json: {client_json}\n\n"
        f"Your connection string is: {connection_string}\n\n"
        f"client_enable: {client.enable}"
    )
