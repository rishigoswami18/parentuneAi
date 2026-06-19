from __future__ import annotations

from parenting_ai.auth.passwords import hash_password, verify_password
from parenting_ai.auth.tokens import encode_token
from parenting_ai.config import AppConfig
from parenting_ai.repositories.sqlite import SqliteRepository


class AuthService:
    def __init__(self, config: AppConfig, repository: SqliteRepository) -> None:
        self.config = config
        self.repository = repository

    def signup(self, email: str, password: str, name: str) -> dict:
        existing = self.repository.get_user_by_email(email)
        if existing:
            return {
                "id": existing["id"],
                "email": existing["email"],
                "name": existing["name"],
                "role": existing["role"],
                "status": "existing",
            }

        role = "admin" if self.repository.count_rows("users") == 0 else "user"
        user_id = self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role=role,
        )
        return {
            "id": user_id,
            "email": email,
            "name": name,
            "role": role,
            "status": "created",
        }

    def login(self, email: str, password: str) -> dict | None:
        user = self.repository.get_user_by_email(email)
        if not user or not verify_password(password, user["password_hash"]):
            return None

        claims = {
            "sub": user["id"],
            "email": user["email"],
            "role": user["role"],
            "name": user["name"],
        }
        return {
            "access_token": encode_token(
                claims,
                self.config.secret_key,
                self.config.jwt_expiry_minutes,
            ),
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "name": user["name"],
                "role": user["role"],
            },
        }