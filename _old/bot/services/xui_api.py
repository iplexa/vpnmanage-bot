import aiohttp
import json
import uuid
from datetime import datetime
from config import settings
from typing import Optional, Tuple
import asyncio

class XUIService:
    def __init__(self):
        self.base_url = settings.XUI_PANEL_URL
        self.username = settings.XUI_PANEL_USERNAME
        self.password = settings.XUI_PANEL_PASSWORD
        self.session = None
        self.token = None
        self._cookies = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self.session

    async def _login(self) -> bool:
        try:
            session = await self._get_session()
            async with session.post(
                f"{self.base_url}/login",
                json={"username": self.username, "password": self.password}
            ) as response:
                if response.status == 200:
                    try:
                        data = await response.json()
                        if data and isinstance(data, dict) and data.get("success"):
                            # Сохраняем cookies для последующих запросов
                            self._cookies = response.cookies
                            return True
                    except Exception as e:
                        print(f"Ошибка при парсинге ответа авторизации: {e}")
                        print(f"Ответ сервера: {await response.text()}")
        except Exception as e:
            print(f"Ошибка при авторизации в 3x-ui: {e}")
        return False

    async def _ensure_authenticated(self) -> bool:
        if not self._cookies:
            return await self._login()
        return True

    async def get_connection_settings(self) -> Optional[dict]:
        for _ in range(3):  # 3 попытки
            try:
                if not await self._ensure_authenticated():
                    return None
                    
                session = await self._get_session()
                async with session.get(
                    f"{self.base_url}/panel/api/inbounds/get/1",
                    cookies=self._cookies
                ) as response:
                    if response.status == 200:
                        try:
                            data = await response.json()
                            if data and isinstance(data, dict) and data.get("success"):
                                return data
                        except Exception as e:
                            print(f"Ошибка при парсинге ответа настроек: {e}")
                            print(f"Ответ сервера: {await response.text()}")
            except Exception as e:
                print(f"Ошибка при получении настроек подключения: {e}")
                await asyncio.sleep(1)  # Пауза перед повторной попыткой
        return None

    async def _get_cookies(self):
        if not self._cookies:
            async with aiohttp.ClientSession() as session:
                auth_data = {
                    "username": self.username,
                    "password": self.password
                }
                async with session.post(f"{self.base_url}/login", json=auth_data) as response:
                    if response.status != 200:
                        text = await response.text()
                        raise Exception(f"Ошибка авторизации в 3x-ui: {response.status}, текст: {text}")
                    self._cookies = response.cookies
        return self._cookies

    async def add_client(self, user_id: int, username: str, key_expires_at: datetime) -> Tuple[str, str]:
        for _ in range(3):  # 3 попытки
            try:
                if not await self._ensure_authenticated():
                    raise Exception("Не удалось авторизоваться в 3x-ui")
                    
                # Получаем текущие настройки
                settings_data = await self.get_connection_settings()
                if not settings_data or "obj" not in settings_data:
                    raise Exception("Не удалось получить настройки подключения")
                    
                # Получаем текущих клиентов
                current_settings = json.loads(settings_data["obj"]["settings"])
                clients = current_settings.get("clients", [])
                
                # Ищем существующего клиента по tgId
                client_found = False
                for client in clients:
                    if str(client.get("tgId")) == str(user_id):
                        # Обновляем существующего клиента
                        client["expiryTime"] = int(key_expires_at.timestamp() * 1000)
                        client["email"] = username
                        client["flow"] = "xtls-rprx-vision"
                        client_found = True
                        client_id = client["id"]
                        break
                
                if not client_found:
                    # Создаем нового клиента только если не нашли существующего
                    client_id = str(uuid.uuid4())
                    client_data = {
                        "id": client_id,
                        "email": username,
                        "enable": True,
                        "expiryTime": int(key_expires_at.timestamp() * 1000),
                        "flow": "xtls-rprx-vision",
                        "limitIp": 0,
                        "reset": 0,
                        "subId": str(uuid.uuid4()),
                        "tgId": str(user_id),
                        "totalGB": 0
                    }
                    clients.append(client_data)
                
                # Обновляем настройки
                update_data = {
                    "id": 1,
                    "up": settings_data["obj"]["up"],
                    "down": settings_data["obj"]["down"],
                    "total": settings_data["obj"]["total"],
                    "remark": settings_data["obj"]["remark"],
                    "enable": True,
                    "expiryTime": settings_data["obj"]["expiryTime"],
                    "listen": settings_data["obj"]["listen"],
                    "port": settings_data["obj"]["port"],
                    "protocol": settings_data["obj"]["protocol"],
                    "settings": json.dumps({
                        "clients": clients,
                        "decryption": "none",
                        "fallbacks": []
                    }),
                    "streamSettings": settings_data["obj"]["streamSettings"],
                    "tag": settings_data["obj"]["tag"],
                    "sniffing": settings_data["obj"]["sniffing"],
                    "allocate": settings_data["obj"]["allocate"]
                }
                
                # Отправляем обновление
                session = await self._get_session()
                async with session.post(
                    f"{self.base_url}/panel/api/inbounds/update/1",
                    cookies=self._cookies,
                    json=update_data
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("success"):
                            # Генерируем vless ссылку
                            vless_link = self._generate_vless_link(client_id)
                            return client_id, vless_link
            except Exception as e:
                print(f"Ошибка при добавлении клиента: {e}")
                await asyncio.sleep(1)  # Пауза перед повторной попыткой
                
        raise Exception("Не удалось добавить клиента после нескольких попыток")

    def _generate_vless_link(self, client_id: str) -> str:
        # Генерируем vless ссылку на основе настроек
        server = settings.XUI_PANEL_URL.split("://")[1].split(":")[0]
        port = 443
        return f"vless://{client_id}@{server}:{port}?encryption=none&security=reality&sni=google.com&fp=chrome&pbk=2uZBSKsbxA2-YIjBZLbGcQjnDndtZZFSb2dKNamrECs&sid=5d50ba57cc&spx=%2F&type=tcp&headerType=none#MSKVPN"

    async def create_inbound(self, remark: str, port: int, protocol: str = "vless"):
        async with aiohttp.ClientSession(auth=self.auth) as session:
            url = f"{self.base_url}/xui/inbound/add"
            data = {
                "up": 0,
                "down": 0,
                "total": 0,
                "remark": remark,
                "enable": True,
                "expiryTime": 0,
                "listen": "",
                "port": port,
                "protocol": protocol,
                "settings": {
                    "clients": [
                        {
                            "id": "auto",
                            "alterId": 0
                        }
                    ],
                    "decryption": "none",
                    "fallbacks": []
                },
                "streamSettings": {
                    "network": "tcp",
                    "security": "none",
                    "tcpSettings": {
                        "header": {
                            "type": "none"
                        }
                    }
                },
                "sniffing": {
                    "enabled": True,
                    "destOverride": ["http", "tls"]
                }
            }
            
            async with session.post(url, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result.get("obj", {}).get("id")
                return None
                
    async def get_inbound(self, inbound_id: int):
        async with aiohttp.ClientSession(auth=self.auth) as session:
            url = f"{self.base_url}/xui/inbound/get/{inbound_id}"
            async with session.get(url) as response:
                if response.status == 200:
                    return await response.json()
                return None
                
    async def update_inbound(self, inbound_id: int, data: dict):
        async with aiohttp.ClientSession(auth=self.auth) as session:
            url = f"{self.base_url}/xui/inbound/update/{inbound_id}"
            async with session.post(url, json=data) as response:
                return response.status == 200
                
    async def delete_inbound(self, inbound_id: int):
        async with aiohttp.ClientSession(auth=self.auth) as session:
            url = f"{self.base_url}/xui/inbound/del/{inbound_id}"
            async with session.post(url) as response:
                return response.status == 200
                
    async def get_client_config(self, inbound_id: int, client_id: str):
        inbound = await self.get_inbound(inbound_id)
        if not inbound:
            return None
            
        config = {
            "protocol": inbound["protocol"],
            "address": settings.XUI_PANEL_URL.split("://")[1].split(":")[0],
            "port": inbound["port"],
            "id": client_id,
            "security": "none",
            "type": "tcp"
        }
        
        return config

    async def get_client_info(self, user_id: int) -> tuple[Optional[str], Optional[str], Optional[datetime]]:
        """Получает информацию о клиенте из x-ui"""
        cookies = await self._get_cookies()
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.base_url}/panel/api/inbounds/get/1",
                cookies=cookies
            ) as response:
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"Ошибка получения подключения: {response.status}, текст: {text}")
                
                try:
                    result = await response.json()
                    print(f"Получены настройки подключения: {json.dumps(result, indent=2)}")
                except Exception as e:
                    text = await response.text()
                    print(f"Полный ответ сервера: {text}")
                    raise Exception(f"Ошибка парсинга ответа: {e}, текст ответа: {text}")
                
                if not result.get("success"):
                    raise Exception(f"Ошибка получения подключения: {result.get('msg')}")
                
                # Получаем текущие настройки
                current_settings = json.loads(result["obj"]["settings"])
                
                # Ищем клиента по tgId, учитывая оба формата (число и строка)
                user_id_str = str(user_id)
                for client in current_settings["clients"]:
                    print(f"Проверяем клиента: {json.dumps(client, indent=2)}")
                    client_tg_id = str(client.get("tgId", ""))
                    if client_tg_id == user_id_str:
                        print(f"Найден клиент для user_id {user_id}: {json.dumps(client, indent=2)}")
                        # Формируем vless ссылку
                        vless_link = (
                            f"vless://{client['id']}@fl.mskvpn.ru:443"
                            f"?type=tcp"
                            f"&security=reality"
                            f"&pbk=2uZBSKsbxA2-YIjBZLbGcQjnDndtZZFSb2dKNamrECs"
                            f"&fp=chrome"
                            f"&sni=google.com"
                            f"&sid=5d50ba57cc"
                            f"&spx=%2F"
                            f"#fl-{client['email']}"
                        )
                        
                        # Преобразуем expiryTime из миллисекунд в datetime
                        expiry_time = None
                        if client.get("expiryTime") and client["expiryTime"] > 0:
                            expiry_time = datetime.fromtimestamp(client["expiryTime"] / 1000)
                        
                        return client["id"], vless_link, expiry_time
                
                print(f"Клиент с user_id {user_id} не найден")
                return None, None, None 