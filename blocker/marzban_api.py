import requests
import time
from typing import Optional
from typing import Dict


class MarzbanAPI:
    def __init__(self, base_url: str, username: str, password: str):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.token = None
        self._authenticate()

    def _authenticate(self):
        auth_data = {
            "username": self.username,
            "password": self.password
        }

        response = requests.post(
            f"{self.base_url}/admin/token",
            data=auth_data
        )
        response.raise_for_status()

        self.token = response.json()['access_token']
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def get_user(self, username: str) -> Optional[Dict]:
        response = requests.get(
            f"{self.base_url}/user/{username}",
            headers=self.headers
        )
        if response.status_code == 200:
            return response.json()

        return None

    def revoke_user_subscription(self, username: str) -> bool:
        user = self.get_user(username)

        if not user:
            return False

        response = requests.post(
            f"{self.base_url}/user/{username}/revoke_sub",
            headers = self.headers
        )
        if response.status_code != 200:
            return False

        return True

    def remove_user(self, username: str) -> bool:
        user = self.get_user(username)

        if not user:
            return False

        response = requests.delete(
            f"{self.base_url}/user/{username}",
            headers=self.headers
        )
        if response.status_code != 200:
            return False

        return True

    def suspend_user(self, username: str, expire: int = 0) -> bool:
        user = self.get_user(username)

        if not user:
            return False

        payload = {
            "expire": int(time.time()) + expire
        }

        response = requests.put(
            f"{self.base_url}/user/{username}",
            headers=self.headers,
            json=payload
        )

        if response.status_code != 200:
            return False

        return True

    def throttle_user(self, username: str, data_limit: int = 0) -> bool:
        user = self.get_user(username)

        if not user:
            return False

        payload = {
            "data_limit": data_limit
        }

        response = requests.put(
            f"{self.base_url}/user/{username}",
            headers=self.headers,
            json=payload
        )

        if response.status_code != 200:
            return False

        return True

    def disable_user(self, username: str) -> bool:
        user = self.get_user(username)

        if not user:
            return False

        payload = {
            "status": "disabled"
        }

        response = requests.put(
            f"{self.base_url}/user/{username}",
            headers=self.headers,
            json=payload
        )

        if response.status_code != 200:
            return False

        return True
