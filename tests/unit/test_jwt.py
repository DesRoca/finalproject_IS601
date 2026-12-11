import pytest
import asyncio
from datetime import timedelta
from uuid import uuid4
from jose import jwt
from unittest.mock import patch, MagicMock, AsyncMock
from app.auth.jwt import (
    create_token,
    settings,
    get_password_hash,
    verify_password,
    decode_token,
    get_current_user,
    JWTError,
)
from app.models.user import User
from app.schemas.token import TokenType
from fastapi import HTTPException
from concurrent.futures import ThreadPoolExecutor


def run_async(coroutine):
    with ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, coroutine).result()


def test_create_token_with_uuid_and_custom_expiration():
    user_id = uuid4()

    token = create_token(
        user_id=user_id,
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(minutes=5),
    )

    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.ALGORITHM],
    )

    assert payload["sub"] == str(user_id)
    assert payload["type"] == "access"
    assert payload["exp"] > payload["iat"]


def test_get_password_hash():
    password = "SecurePassword123!"

    hashed_password = get_password_hash(password)

    assert hashed_password != password
    assert verify_password(password, hashed_password)


def test_verify_password_rejects_incorrect_password():
    hashed_password = get_password_hash("SecurePassword123!")

    assert not verify_password("WrongPassword123!", hashed_password)


def test_create_token_uses_default_expiration():
    access_token = create_token(
        user_id="user-123",
        token_type=TokenType.ACCESS,
    )

    refresh_token = create_token(
        user_id="user-123",
        token_type=TokenType.REFRESH,
    )

    access_payload = jwt.decode(
        access_token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.ALGORITHM],
    )

    refresh_payload = jwt.decode(
        refresh_token,
        settings.JWT_REFRESH_SECRET_KEY,
        algorithms=[settings.ALGORITHM],
    )

    assert access_payload["type"] == "access"
    assert refresh_payload["type"] == "refresh"
    assert access_payload["exp"] > access_payload["iat"]
    assert refresh_payload["exp"] > refresh_payload["iat"]


def test_create_token_handles_encoding_error():
    with patch("app.auth.jwt.jwt.encode", side_effect=Exception("Encoding failed")):
        with pytest.raises(HTTPException) as exc_info:
            create_token(
                user_id="user-123",
                token_type=TokenType.ACCESS,
            )

    assert exc_info.value.status_code == 500
    assert "Could not create token: Encoding failed" in exc_info.value.detail


def test_decode_valid_access_token():
    token = create_token(
        user_id="user-123",
        token_type=TokenType.ACCESS,
    )

    async def run_test():
        with patch("app.auth.jwt.is_blacklisted", return_value=False):
            return await decode_token(token, TokenType.ACCESS)

    payload = run_async(run_test())

    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_decode_token_rejects_wrong_token_type():
    token = "mock-token"

    async def run_test():
        with patch(
            "app.auth.jwt.jwt.decode",
            return_value={"type": "refresh", "jti": "test-jti"},
        ):
            return await decode_token(token, TokenType.ACCESS)

    with pytest.raises(HTTPException) as exc_info:
        run_async(run_test())

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Invalid token type"


def test_decode_token_rejects_blacklisted_token():
    token = "mock-token"

    async def run_test():
        with patch(
            "app.auth.jwt.jwt.decode",
            return_value={"type": "access", "jti": "revoked-token"},
        ), patch(
            "app.auth.jwt.is_blacklisted",
            return_value=True,
        ):
            return await decode_token(token, TokenType.ACCESS)

    with pytest.raises(HTTPException) as exc_info:
        run_async(run_test())

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token has been revoked"


def test_decode_token_rejects_expired_token():
    token = "expired-token"

    async def run_test():
        with patch(
            "app.auth.jwt.jwt.decode",
            side_effect=jwt.ExpiredSignatureError,
        ):
            return await decode_token(token, TokenType.ACCESS)

    with pytest.raises(HTTPException) as exc_info:
        run_async(run_test())

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token has expired"


def test_decode_token_rejects_invalid_token():
    token = "invalid-token"

    async def run_test():
        with patch(
            "app.auth.jwt.jwt.decode",
            side_effect=JWTError("Invalid token"),
        ):
            return await decode_token(token, TokenType.ACCESS)

    with pytest.raises(HTTPException) as exc_info:
        run_async(run_test())

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Could not validate credentials"


def test_get_current_user_returns_active_user():
    user = MagicMock()
    user.is_active = True

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = user

    async def run_test():
        with patch(
            "app.auth.jwt.decode_token",
            new_callable=AsyncMock,
            return_value={"sub": "user-123"},
        ):
            return await get_current_user(token="mock-token", db=db)

    result = run_async(run_test())

    assert result == user
    db.query.assert_called_once_with(User)


def test_get_current_user_rejects_missing_user():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    async def run_test():
        with patch(
            "app.auth.jwt.decode_token",
            new_callable=AsyncMock,
            return_value={"sub": "missing-user"},
        ):
            return await get_current_user(token="mock-token", db=db)

    with pytest.raises(HTTPException) as exc_info:
        run_async(run_test())

    assert exc_info.value.status_code == 401
    assert "User not found" in exc_info.value.detail


def test_get_current_user_rejects_inactive_user():
    user = MagicMock()
    user.is_active = False

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = user

    async def run_test():
        with patch(
            "app.auth.jwt.decode_token",
            new_callable=AsyncMock,
            return_value={"sub": "inactive-user"},
        ):
            return await get_current_user(token="mock-token", db=db)

    with pytest.raises(HTTPException) as exc_info:
        run_async(run_test())

    assert exc_info.value.status_code == 401
    assert "Inactive user" in exc_info.value.detail