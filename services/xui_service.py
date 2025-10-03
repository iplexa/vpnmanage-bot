import json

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
    def __init__(self, servers: list[XuiServer]) -> None:
        with open('../servers.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        servers = [XuiServer(**server) for server in data["servers"]]
        self.servers = servers

        self.login = LOGIN
        self.password = PASSWORD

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
        
    async def get_inbound(self, server: XuiServer | str, inbound_id: int) -> Inbound | None:
        api: AsyncApi = await self.get_api(server)
        try:
            inbound: Inbound | None = await api.inbound.get_by_id(inbound_id)
            return inbound
        except Exception as e:
            print(f"Failed to get inbound {inbound_id} from {server}: {e}")
            return None

    

    

    
