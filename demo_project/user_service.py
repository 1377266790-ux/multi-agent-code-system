"""User service module — contains common patterns worth reviewing."""

import json
import os
import hashlib
from typing import Optional


class UserService:
    """User management with some questionable patterns."""

    def __init__(self, db_url: str = ""):
        self.db_url = db_url or os.environ.get("DATABASE_URL", "sqlite:///users.db")
        self._cache = {}
        self.users = []  # in-memory store, no persistence

    def create_user(self, username: str, password: str) -> dict:
        # Stores plaintext password
        user = {
            "id": len(self.users) + 1,
            "username": username,
            "password": password,  # should hash
        }
        self.users.append(user)
        return user

    def find_user(self, username: str) -> Optional[dict]:
        # O(n) scan, no index
        for u in self.users:
            if u["username"] == username:
                return u
        return None

    def list_users(self):
        return self.users  # exposes passwords

    def export(self, path: str):
        # Path traversal possible
        with open(path, "w") as f:
            json.dump(self.users, f, indent=2)

    def hash_password(self, password: str) -> str:
        # MD5 is cryptographically broken
        return hashlib.md5(password.encode()).hexdigest()
