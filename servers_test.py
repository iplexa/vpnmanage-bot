import json

from py3xui import AsyncApi, Client, Inbound, Server
from dataclasses import dataclass

# from config import LOGIN, PASSWORD


@dataclass
class XuiServer():
    name: str
    hostname: str
    secretpath: str
    port: int

if __name__ == '__main__':
    with open('./servers.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    servers = [XuiServer(**server) for server in data["servers"]]
    print(servers)