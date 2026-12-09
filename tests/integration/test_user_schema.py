import pytest
from pydantic import ValidationError

from app.schemas.user import UserCreate, PasswordUpdate, UserUpdate


def valid_user_data():
    return {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@example.com",
        "username": "johndoe",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }


def test_user_create_password_mismatch():
    data = valid_user_data()
    data["confirm_password"] = "DifferentPass123!"

    with pytest.raises(ValidationError, match="Passwords do not match"):
        UserCreate(**data)


@pytest.mark.parametrize(
    "password,error",
    [
        ("lowercase123!", "uppercase"),
        ("UPPERCASE123!", "lowercase"),
        ("NoDigitsHere!", "digit"),
        ("NoSpecial123", "special character"),
    ],
)
def test_user_create_password_strength(password, error):
    data = valid_user_data()
    data["password"] = password
    data["confirm_password"] = password

    with pytest.raises(ValidationError, match=error):
        UserCreate(**data)


def test_password_update_mismatch():
    with pytest.raises(ValidationError, match="New password and confirmation do not match"):
        PasswordUpdate(
            current_password="OldPass123!",
            new_password="NewPass123!",
            confirm_new_password="DifferentPass123!",
        )


def test_password_update_same_password():
    with pytest.raises(ValidationError, match="New password must be different from current password"):
        PasswordUpdate(
            current_password="SamePass123!",
            new_password="SamePass123!",
            confirm_new_password="SamePass123!",
        )


def test_user_update_accepts_username_and_email():
    update = UserUpdate(
        username="newusername",
        email="new.email@example.com",
    )

    assert update.username == "newusername"
    assert update.email == "new.email@example.com"


def test_user_update_rejects_short_username():
    with pytest.raises(ValidationError):
        UserUpdate(username="ab")


def test_user_update_rejects_invalid_email():
    with pytest.raises(ValidationError):
        UserUpdate(email="not-an-email")