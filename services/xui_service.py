import os
import json
from pathlib import Path

from py3xui import AsyncApi, Client, Inbound, Server
from dataclasses import dataclass

from config import LOGIN, PASSWORD


@dataclass
class XuiServer():
    name: str
    hostname: str
    secretpath: str
    port: int


class XuiService:
    def _get_connection_string(
            inbound: Inbound, 
            user_uuid: str, 
            user_email: int, 
            hostname: str, 
            port: int, 
            main_remark: str
        ) -> str:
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
            f"vless://{user_uuid}@{hostname}:{port}"
            f"?type=tcp&security=reality&pbk={public_key}&fp=chrome&sni={website_name}"
            f"&sid={short_id}&spx=%2F#{main_remark}-{user_email}"
        )

        return connection_string
    
    def __init__(self) -> None:
        project_root = Path(__file__).parent.parent
        servers_file = project_root / 'servers.json'

        with open(servers_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        servers = [XuiServer(**server) for server in data["servers"]]
        self.servers = servers

        self.login = LOGIN
        self.password = PASSWORD

    def get_server_list(self) -> list[XuiServer]:
        return self.servers

    async def get_server_by_name(self, name: str) -> XuiServer | None:
        for server in self.servers:
            if server.name == name:
                return server
        return None

    async def get_api(self, server: XuiServer | str) -> AsyncApi:
        match server:
            case str():
                server = await self.get_server_by_name(server)
                if not server:
                    raise ValueError(f"Server {server} not found")
            case XuiServer():
                pass
            case _:
                raise TypeError(
                    f"server must be of type str or XuiServer, not {type(server)}"
                )
        
        api = AsyncApi(
            f"https://{server.hostname}:{server.port}/{server.secretpath}/", 
            self.login,
            self.password
        )

        try:
            await api.login()
        except Exception as e:
            raise ConnectionError(f"Failed to login to {server.hostname}: {e}")

        return api
    
    async def get_client(self, server: XuiServer | str, email: str) -> Client | None:
        api: AsyncApi = await self.get_api(server)
        try:
            client: Client | None = await api.client.get_by_email(email)
            return client
        except Exception as e:
            print(f"Failed to get client {email} from {server}: {e}")
            return None
        
    async def get_inbound(self, server: XuiServer | str, inbound_id: int = 1) -> Inbound | None:
        api: AsyncApi = await self.get_api(server)
        try:
            inbound: Inbound | None = await api.inbound.get_by_id(inbound_id)
            return inbound
        except Exception as e:
            print(f"Failed to get inbound {inbound_id} from {server}: {e}")
            return None
        
    async def get_client_connection_string(self, server: XuiServer | str, client: str | Client, inbound_id: int = 1) -> str | None:
        if isinstance(client, Client):
            client = client.email
        
        inbound: Inbound = await self.get_inbound(
            server=server, inbound_id=inbound_id
        )

        if inbound is None:
            raise ValueError(f"Inbound {inbound_id} not found on server {server}")

        for c in inbound.settings.clients:
            if c.email == client:
                inb_client = c
                break
        if not inb_client:
            raise ValueError(f"Client with email {client} not found in inbound {inbound_id}")

        client_uuid = inb_client.id
        
        connection_string = self._get_connection_string(
            inbound, client_uuid, client, server.hostname, server.port, inbound.remark
        )

        if not connection_string:
            raise ValueError(f"Failed to generate connection string for client {client}")
        
        return connection_string
        


        

        


    

    
