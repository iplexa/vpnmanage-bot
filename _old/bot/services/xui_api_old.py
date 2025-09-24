"""3x-ui API service."""

import json
import base64
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import httpx
from loguru import logger

from config.settings import settings
from db.models import XUIServer, UserTraffic


class XUIApiError(Exception):
    """Custom exception for XUI API errors."""
    pass


class XUIApiService:
    """Service for interacting with 3x-ui panel API."""
    
    def __init__(self):
        self.sessions: Dict[str, str] = {}  # server_ip -> session_token
        self.base_urls: Dict[str, str] = {}  # server_ip -> base_url
        
    async def _get_base_url(self, server: XUIServer) -> str:
        """Get base URL for server."""
        if server.ip not in self.base_urls:
            # Use HTTPS with the secret path from server configuration
            secret_path = getattr(server, 'secret_path', None) or "/a5BRXTri74lOMmw"
            self.base_urls[server.ip] = f"https://{server.ip}:{server.port}{secret_path}"
        return self.base_urls[server.ip]
    
    async def _login(self, server: XUIServer) -> str:
        """Login to 3x-ui panel and get session token."""
        logger.info(f"Attempting login to server: {server.name} ({server.ip}:{server.port})")
        base_url = await self._get_base_url(server)
        
        login_data = {
            "username": server.username,
            "password": server.password
        }
        
        async with httpx.AsyncClient(
            timeout=30.0,
            verify=False,  # Disable SSL verification for self-signed certificates
            follow_redirects=True
        ) as client:
            try:
                response = await client.post(
                    f"{base_url}/login",
                    json=login_data,
                    headers={"Content-Type": "application/json"}
                )
                
                # Check if we got a valid response
                if response.status_code != 200:
                    raise XUIApiError(f"Login failed with status {response.status_code}")
                
                # Check if we got cookies (session token)
                # Extract session token from set-cookie header
                session_token = None
                set_cookie_header = response.headers.get('set-cookie', '')
                
                if "3x-ui=" in set_cookie_header:
                    session_token = set_cookie_header.split("3x-ui=")[1].split(";")[0]
                elif "session=" in set_cookie_header:
                    session_token = set_cookie_header.split("session=")[1].split(";")[0]
                
                if not session_token:
                    # If no session cookie, check if response contains success indicator
                    try:
                        response_data = response.json()
                        if response_data.get("success") or response_data.get("ok"):
                            # Login successful but no session cookie - use a placeholder
                            session_token = "authenticated"
                        else:
                            raise XUIApiError("Login failed - invalid credentials or server error")
                    except:
                        # If response is not JSON, check for empty response
                        if not response.text.strip():
                            raise XUIApiError("Server returned empty response - check server configuration")
                        else:
                            raise XUIApiError("No session token received and response is not valid JSON")
                
                self.sessions[server.ip] = session_token
                logger.info(f"Successfully logged in to server {server.name} ({server.ip})")
                return session_token
                
            except httpx.ConnectError as e:
                logger.error(f"Cannot connect to server {server.name}: {e}")
                raise XUIApiError(f"Cannot connect to server {server.name} - check if server is running")
            except httpx.TimeoutException as e:
                logger.error(f"Connection timeout to server {server.name}: {e}")
                raise XUIApiError(f"Connection timeout to server {server.name}")
            except httpx.HTTPError as e:
                logger.error(f"HTTP error during login to {server.name}: {e}")
                raise XUIApiError(f"Failed to login to server {server.name}")
            except XUIApiError:
                raise  # Re-raise our custom errors
            except Exception as e:
                logger.error(f"Unexpected error during login to {server.name}: {e}")
                raise XUIApiError(f"Failed to login to server {server.name}")
    
    async def _get_session(self, server: XUIServer) -> str:
        """Get valid session token for server."""
        if server.ip not in self.sessions:
            return await self._login(server)
        return self.sessions[server.ip]
    
    async def _make_request(self, server: XUIServer, endpoint: str, method: str = "GET", 
                          data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make authenticated request to 3x-ui API."""
        base_url = await self._get_base_url(server)
        session_token = await self._get_session(server)
        
        headers = {
            "Accept": "application/json",
            "Cookie": f"3x-ui={session_token}"
        }
        
        async with httpx.AsyncClient(
            timeout=30.0,
            verify=False,
            follow_redirects=True
        ) as client:
            try:
                if method.upper() == "GET":
                    response = await client.get(f"{base_url}{endpoint}", headers=headers)
                elif method.upper() == "POST":
                    response = await client.post(
                        f"{base_url}{endpoint}", 
                        json=data, 
                        headers={**headers, "Content-Type": "application/json"}
                    )
                else:
                    raise XUIApiError(f"Unsupported HTTP method: {method}")
                
                # Check if we need to re-authenticate
                if response.status_code == 401 or "text/html" in response.headers.get("content-type", ""):
                    logger.warning(f"Session expired for {server.name}, re-authenticating...")
                    await self._login(server)
                    session_token = self.sessions[server.ip]
                    headers["Cookie"] = f"3x-ui={session_token}"
                    
                    # Retry the request
                    if method.upper() == "GET":
                        response = await client.get(f"{base_url}{endpoint}", headers=headers)
                    else:
                        response = await client.post(
                            f"{base_url}{endpoint}", 
                            json=data, 
                            headers={**headers, "Content-Type": "application/json"}
                        )
                
                response.raise_for_status()
                
                # Handle empty responses
                if not response.text.strip():
                    logger.warning(f"Empty response from {server.name} {endpoint}")
                    return {}
                
                try:
                    return response.json()
                except Exception as e:
                    logger.warning(f"Failed to parse JSON from {server.name} {endpoint}: {e}")
                    return {}
                
            except httpx.HTTPError as e:
                logger.error(f"HTTP error for {server.name} {endpoint}: {e}")
                raise XUIApiError(f"API request failed: {e}")
            except Exception as e:
                logger.error(f"Unexpected error for {server.name} {endpoint}: {e}")
                raise XUIApiError(f"API request failed: {e}")
    
    async def get_client_traffic(self, server: XUIServer, user_email: str) -> Optional[Dict[str, Any]]:
        """Get client traffic information."""
        try:
            response = await self._make_request(
                server, 
                f"/panel/api/inbounds/getClientTraffics/{user_email}",
                method="GET"
            )
            
            if response.get("success") and response.get("obj"):
                return response["obj"]
            return None
            
        except XUIApiError:
            raise
        except Exception as e:
            logger.error(f"Error getting client traffic for {user_email}: {e}")
            raise XUIApiError(f"Failed to get client traffic: {e}")
    
    async def get_all_inbounds(self, server: XUIServer) -> List[Dict[str, Any]]:
        """Get all inbounds from server."""
        try:
            # Use GET method as per 3x-ui API documentation
            response = await self._make_request(server, "/panel/api/inbounds/list", method="GET")
            
            if response and response.get("success") and response.get("obj"):
                return response["obj"]
            elif response and response.get("success"):
                # API вернул success=true, но obj пустой
                logger.info(f"Empty inbounds list from {server.name}")
                return []
            else:
                # API вернул success=false или пустой ответ
                logger.warning(f"No inbounds data from {server.name}")
                return []
            
        except XUIApiError:
            raise
        except Exception as e:
            logger.error(f"Error getting inbounds from {server.name}: {e}")
            raise XUIApiError(f"Failed to get inbounds: {e}")
    
    async def get_server_stats(self, server: XUIServer) -> Dict[str, Any]:
        """Get server statistics."""
        try:
            # Try multiple endpoints to get comprehensive server info
            stats = {}
            
            # Get server status
            try:
                status_response = await self._make_request(server, "/panel/api/server/status", method="GET")
                if status_response.get("success") and status_response.get("obj"):
                    stats["status"] = status_response["obj"]
            except Exception as e:
                logger.warning(f"Failed to get server status: {e}")
            
            # Get system info (fallback)
            try:
                system_response = await self._make_request(server, "/panel/api/system", method="GET")
                if system_response.get("success") and system_response.get("obj"):
                    stats["system"] = system_response["obj"]
            except Exception as e:
                logger.warning(f"Failed to get system info: {e}")
            
            return stats
            
        except XUIApiError:
            raise
        except Exception as e:
            logger.error(f"Error getting server stats from {server.name}: {e}")
            raise XUIApiError(f"Failed to get server stats: {e}")
    
    async def add_user(self, server: XUIServer, inbound_id: int, user_data: Dict[str, Any]) -> bool:
        """Add new user to inbound."""
        try:
            response = await self._make_request(
                server,
                f"/panel/api/inbounds/{inbound_id}/addClient",
                method="POST",
                data=user_data
            )
            
            return response.get("success", False)
            
        except XUIApiError:
            raise
        except Exception as e:
            logger.error(f"Error adding user to {server.name}: {e}")
            raise XUIApiError(f"Failed to add user: {e}")
    
    async def delete_user(self, server: XUIServer, inbound_id: int, client_id: int) -> bool:
        """Delete user from inbound."""
        try:
            response = await self._make_request(
                server,
                f"/panel/api/inbounds/{inbound_id}/delClient/{client_id}",
                method="POST"
            )
            
            return response.get("success", False)
            
        except XUIApiError:
            raise
        except Exception as e:
            logger.error(f"Error deleting user from {server.name}: {e}")
            raise XUIApiError(f"Failed to delete user: {e}")
    
    async def update_user(self, server: XUIServer, inbound_id: int, client_id: int, 
                         user_data: Dict[str, Any]) -> bool:
        """Update user in inbound."""
        try:
            response = await self._make_request(
                server,
                f"/panel/api/inbounds/{inbound_id}/updateClient/{client_id}",
                method="POST",
                data=user_data
            )
            
            return response.get("success", False)
            
        except XUIApiError:
            raise
        except Exception as e:
            logger.error(f"Error updating user in {server.name}: {e}")
            raise XUIApiError(f"Failed to update user: {e}")


class ConfigParser:
    """Parser for VLESS/VMESS configuration URLs."""
    
    @staticmethod
    def parse_vless_url(url: str) -> Tuple[str, str]:
        """Parse VLESS URL and extract user email and server address."""
        try:
            # Remove vless:// prefix
            if not url.startswith("vless://"):
                raise ValueError("Invalid VLESS URL format")
            
            url_part = url[8:]  # Remove "vless://"
            
            # Split by # to get the part after the hash
            if "#" not in url_part:
                raise ValueError("Invalid VLESS URL format - missing #")
            
            parts = url_part.split("#")
            if len(parts) < 2:
                raise ValueError("Invalid VLESS URL format")
            
            # Extract user email from the part after #
            user_info = parts[-1]
            if "-" in user_info:
                user_email = user_info.split("-")[-1]
            else:
                user_email = user_info
            
            # Extract server address (between @ and :)
            if "@" in url_part and ":" in url_part:
                start = url_part.find("@") + 1
                end = url_part.find(":", start)
                if end == -1:
                    end = url_part.find("#", start)
                server_address = url_part[start:end]
            else:
                raise ValueError("Invalid VLESS URL format - missing server info")
            
            return user_email, server_address
            
        except Exception as e:
            logger.error(f"Error parsing VLESS URL: {e}")
            raise ValueError(f"Failed to parse VLESS URL: {e}")
    
    @staticmethod
    def parse_vmess_url(url: str) -> Tuple[str, str]:
        """Parse VMESS URL and extract user email and server address."""
        try:
            # Remove vmess:// prefix
            if not url.startswith("vmess://"):
                raise ValueError("Invalid VMESS URL format")
            
            url_part = url[8:]  # Remove "vmess://"
            
            # Decode base64
            try:
                decoded_bytes = base64.b64decode(url_part)
                decoded_str = decoded_bytes.decode('utf-8')
            except Exception as e:
                raise ValueError(f"Failed to decode base64: {e}")
            
            # Parse JSON
            try:
                vmess_data = json.loads(decoded_str)
            except json.JSONDecodeError as e:
                raise ValueError(f"Failed to parse JSON: {e}")
            
            # Extract user email and server address
            user_info = vmess_data.get("ps", "")
            if "-" in user_info:
                user_email = user_info.split("-")[-1]
            else:
                user_email = user_info
            
            server_address = vmess_data.get("add", "")
            
            if not user_email or not server_address:
                raise ValueError("Invalid VMESS data - missing user info or server address")
            
            return user_email, server_address
            
        except Exception as e:
            logger.error(f"Error parsing VMESS URL: {e}")
            raise ValueError(f"Failed to parse VMESS URL: {e}")
    
    @staticmethod
    def parse_config_url(url: str) -> Tuple[str, str]:
        """Parse configuration URL (VLESS or VMESS) and return user email and server address."""
        if url.startswith("vless://"):
            return ConfigParser.parse_vless_url(url)
        elif url.startswith("vmess://"):
            return ConfigParser.parse_vmess_url(url)
        else:
            raise ValueError("Unsupported protocol. Only VLESS and VMESS are supported.")


# Global XUI API service instance
xui_api = XUIApiService()
