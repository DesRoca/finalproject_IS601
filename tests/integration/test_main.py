import pytest
import uuid

from datetime import datetime
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.database import get_db
from app.main import app, lifespan


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def authenticated_client(client, db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    yield client

    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/login",
        "/register",
        "/dashboard",
        "/dashboard/view/test-id",
        "/dashboard/edit/test-id",
    ],
)
def test_web_pages(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_lifespan():
    with patch("app.main.Base.metadata.create_all") as mock_create:
        with TestClient(app):
            mock_create.assert_called_once()


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_register_user(authenticated_client):
    response = authenticated_client.post(
        "/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": "api.test@example.com",
            "username": "apitestuser",
            "password": "SecurePass123!",
            "confirm_password": "SecurePass123!"
        }
    )

    assert response.status_code == 201
    data = response.json()

    assert data["email"] == "api.test@example.com"
    assert data["username"] == "apitestuser"
    assert data["is_active"] is True


def test_register_user_password_mismatch(authenticated_client):
    response = authenticated_client.post(
        "/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": "mismatch@example.com",
            "username": "mismatchuser",
            "password": "SecurePass123!",
            "confirm_password": "DifferentPass123!"
        }
    )

    assert response.status_code == 422

def test_register_duplicate_email(authenticated_client):
    user_data = {
        "first_name": "Test",
        "last_name": "User",
        "email": "duplicate@example.com",
        "username": "duplicateuser",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    first_response = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201

    duplicate_data = user_data.copy()
    duplicate_data["username"] = "anotheruser"

    response = authenticated_client.post(
        "/auth/register",
        json=duplicate_data
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Username or email already exists"

def test_login_user(authenticated_client):
    user_data = {
        "first_name": "Login",
        "last_name": "Test",
        "email": "login.test@example.com",
        "username": "logintest",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    response = authenticated_client.post(
        "/auth/login",
        json={
            "username": "logintest",
            "password": "SecurePass123!"
        }
    )

    assert response.status_code == 200

    data = response.json()
    
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["username"] == "logintest"
    assert data["email"] == "login.test@example.com"
    assert data["is_active"] is True

def test_login_invalid_password(authenticated_client):
    user_data = {
        "first_name": "Login",
        "last_name": "Test",
        "email": "invalid.login@example.com",
        "username": "invalidlogin",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    response = authenticated_client.post(
        "/auth/login",
        json={
            "username": "invalidlogin",
            "password": "WrongPass123!"
        }
    )

    assert response.status_code == 401

def test_create_token(authenticated_client):
    user_data = {
        "first_name": "Token",
        "last_name": "Test",
        "email": "token.test@example.com",
        "username": "tokentest",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    response = authenticated_client.post(
        "/auth/token",
        data={
            "username": "tokentest",
            "password": "SecurePass123!"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"

def test_create_token_invalid_credentials(authenticated_client):
    response = authenticated_client.post(
        "/auth/token",
        data={
            "username": "nonexistent",
            "password": "WrongPass123!"
        }
    )

    assert response.status_code == 401

def test_create_calculation(authenticated_client):
    user_data = {
        "first_name": "Calculation",
        "last_name": "Test",
        "email": "calculation.test@example.com",
        "username": "calculationtest",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "calculationtest",
            "password": "SecurePass123!"
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    response = authenticated_client.post(
        "/calculations",
        json={
            "type": "addition",
            "inputs": [10, 5, 3]
        },
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["type"] == "addition"
    assert data["inputs"] == [10, 5, 3]
    assert data["result"] == 18
    assert "id" in data
    assert "user_id" in data
    assert "created_at" in data
    assert "updated_at" in data

def test_list_calculations(authenticated_client):
    user_data = {
        "first_name": "Calculation",
        "last_name": "Test",
        "email": "list.calculations@example.com",
        "username": "listcalculations",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "listcalculations",
            "password": "SecurePass123!"
        }
    )

    assert login.status_code == 200
    token = login.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    authenticated_client.post(
        "/calculations",
        json={"type": "addition", "inputs": [10, 5]},
        headers=headers
    )

    response = authenticated_client.get(
        "/calculations",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["type"] == "addition"
    assert data[0]["inputs"] == [10, 5]
    assert data[0]["result"] == 15

def test_get_calculation(authenticated_client):
    user_data = {
        "first_name": "Calculation",
        "last_name": "Test",
        "email": "get.calculation@example.com",
        "username": "getcalculation",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "getcalculation",
            "password": "SecurePass123!"
        }
    )

    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    creation = authenticated_client.post(
        "/calculations",
        json={"type": "multiplication", "inputs": [4, 5]},
        headers=headers
    )

    assert creation.status_code == 201
    calculation_id = creation.json()["id"]

    response = authenticated_client.get(
        f"/calculations/{calculation_id}",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == calculation_id
    assert data["type"] == "multiplication"
    assert data["inputs"] == [4, 5]
    assert data["result"] == 20

def test_get_calculation_invalid_id(authenticated_client):
    user_data = {
        "first_name": "Calculation",
        "last_name": "Test",
        "email": "invalid.id@example.com",
        "username": "invalididtest",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "invalididtest",
            "password": "SecurePass123!"
        }
    )

    assert login.status_code == 200
    token = login.json()["access_token"]

    response = authenticated_client.get(
        "/calculations/not-a-valid-uuid",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid calculation id format."

def test_get_calculation_not_found(authenticated_client):
    user_data = {
        "first_name": "Calculation",
        "last_name": "Test",
        "email": "notfound@example.com",
        "username": "notfoundtest",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data
    )

    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "notfoundtest",
            "password": "SecurePass123!"
        }
    )

    assert login.status_code == 200
    token = login.json()["access_token"]

    response = authenticated_client.get(
        f"/calculations/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Calculation not found."

def test_update_calculation(authenticated_client):
    user_data = {
        "first_name": "Update",
        "last_name": "Test",
        "email": "update@example.com",
        "username": "updateuser",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "updateuser",
            "password": "SecurePass123!"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    calculation = authenticated_client.post(
        "/calculations",
        json={"type": "addition", "inputs": [10, 5]},
        headers=headers
    )

    calc_id = calculation.json()["id"]

    response = authenticated_client.put(
        f"/calculations/{calc_id}",
        json={"inputs": [20, 5]},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["id"] == calc_id
    assert response.json()["inputs"] == [20, 5]
    assert response.json()["result"] == 25

def test_delete_calculation(authenticated_client):
    user_data = {
        "first_name": "Delete",
        "last_name": "Test",
        "email": "delete@example.com",
        "username": "deleteuser",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "deleteuser",
            "password": "SecurePass123!"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    calculation = authenticated_client.post(
        "/calculations",
        json={"type": "addition", "inputs": [10, 5]},
        headers=headers
    )

    calc_id = calculation.json()["id"]

    response = authenticated_client.delete(
        f"/calculations/{calc_id}",
        headers=headers
    )

    assert response.status_code == 204

    get_response = authenticated_client.get(
        f"/calculations/{calc_id}",
        headers=headers
    )

    assert get_response.status_code == 404

def test_delete_calculation_invalid_id(authenticated_client):
    user_data = {
        "first_name": "Delete",
        "last_name": "Invalid",
        "email": "deleteinvalid@example.com",
        "username": "deleteinvalid",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={"username": "deleteinvalid", "password": "SecurePass123!"}
    )

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = authenticated_client.delete(
        "/calculations/not-a-uuid",
        headers=headers
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid calculation id format."


def test_delete_calculation_not_found(authenticated_client):
    user_data = {
        "first_name": "Delete",
        "last_name": "Missing",
        "email": "deletemissing@example.com",
        "username": "deletemissing",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={"username": "deletemissing", "password": "SecurePass123!"}
    )

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = authenticated_client.delete(
        f"/calculations/{uuid.uuid4()}",
        headers=headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Calculation not found."

def test_create_calculation_value_error(authenticated_client):
    user_data = {
        "first_name": "Error",
        "last_name": "Test",
        "email": "calcerror@example.com",
        "username": "calcerror",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={"username": "calcerror", "password": "SecurePass123!"}
    )

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    with patch(
        "app.main.Calculation.create",
        side_effect=ValueError("Invalid calculation")
    ):
        response = authenticated_client.post(
            "/calculations",
            json={"type": "addition", "inputs": [10, 5]},
            headers=headers
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid calculation"

def test_update_calculation_invalid_id(authenticated_client):
    user_data = {
        "first_name": "Update",
        "last_name": "Invalid",
        "email": "updateinvalid@example.com",
        "username": "updateinvalid",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={"username": "updateinvalid", "password": "SecurePass123!"}
    )

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = authenticated_client.put(
        "/calculations/not-a-uuid",
        json={"inputs": [20, 5]},
        headers=headers
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid calculation id format."

def test_update_calculation_not_found(authenticated_client):
    user_data = {
        "first_name": "Update",
        "last_name": "Missing",
        "email": "updatemissing@example.com",
        "username": "updatemissing",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={"username": "updatemissing", "password": "SecurePass123!"}
    )

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = authenticated_client.put(
        f"/calculations/{uuid.uuid4()}",
        json={"inputs": [20, 5]},
        headers=headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Calculation not found."


def test_profile_page(client):
    response = client.get("/profile")

    assert response.status_code == 200
    assert "profile" in response.text.lower()

def test_update_my_profile(authenticated_client):
    user_data = {
        "first_name": "Profile",
        "last_name": "Test",
        "email": "profile.update@example.com",
        "username": "profileupdate",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data,
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = authenticated_client.patch(
        "/auth/profile",
        json={
            "username": "profileupdated",
            "email": "profile.updated@example.com",
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["username"] == "profileupdated"
    assert response.json()["email"] == "profile.updated@example.com"

    profile_response = authenticated_client.get(
        "/auth/me",
        headers=headers,
    )

    assert profile_response.status_code == 200
    assert profile_response.json()["username"] == "profileupdated"
    assert profile_response.json()["email"] == "profile.updated@example.com"

def test_update_my_profile_rejects_duplicate_username(authenticated_client):
    first_user = {
        "first_name": "First",
        "last_name": "User",
        "email": "first.profile@example.com",
        "username": "firstprofile",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    second_user = {
        "first_name": "Second",
        "last_name": "User",
        "email": "second.profile@example.com",
        "username": "secondprofile",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    assert authenticated_client.post(
        "/auth/register", json=first_user
    ).status_code == 201

    assert authenticated_client.post(
        "/auth/register", json=second_user
    ).status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": first_user["username"],
            "password": first_user["password"],
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = authenticated_client.patch(
        "/auth/profile",
        json={"username": second_user["username"]},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Username is already taken"

def test_update_my_profile_rejects_duplicate_email(authenticated_client):
    first_user = {
        "first_name": "First",
        "last_name": "User",
        "email": "first.email@example.com",
        "username": "firstemailuser",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    second_user = {
        "first_name": "Second",
        "last_name": "User",
        "email": "second.email@example.com",
        "username": "secondemailuser",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    assert authenticated_client.post(
        "/auth/register", json=first_user
    ).status_code == 201

    assert authenticated_client.post(
        "/auth/register", json=second_user
    ).status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": first_user["username"],
            "password": first_user["password"],
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = authenticated_client.patch(
        "/auth/profile",
        json={"email": second_user["email"]},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email is already registered"

def test_update_my_profile_requires_authentication(client):
    response = client.patch(
        "/auth/profile",
        json={"username": "unauthorizeduser"},
    )

    assert response.status_code == 401

def test_update_my_profile_rejects_empty_update(authenticated_client):
    user_data = {
        "first_name": "Empty",
        "last_name": "Update",
        "email": "empty.update@example.com",
        "username": "emptyupdate",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data,
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = authenticated_client.patch(
        "/auth/profile",
        json={},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "No profile information provided"

def test_update_my_profile_user_not_found(authenticated_client, db_session):
    user_data = {
        "first_name": "Missing",
        "last_name": "User",
        "email": "missing.update@example.com",
        "username": "missingupdate",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "missingupdate",
            "password": "SecurePass123!"
        }
    )

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    from app.models.user import User

    user = db_session.query(User).filter(
        User.username == "missingupdate"
    ).first()

    db_session.delete(user)
    db_session.commit()

    response = authenticated_client.patch(
        "/auth/profile",
        json={"first_name": "Updated"},
        headers=headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"

def test_get_my_profile_user_not_found(authenticated_client, db_session):
    user_data = {
        "first_name": "Missing",
        "last_name": "User",
        "email": "missing.profile@example.com",
        "username": "missingprofile",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "missingprofile",
            "password": "SecurePass123!"
        }
    )

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    from app.models.user import User

    user = db_session.query(User).filter(
        User.username == "missingprofile"
    ).first()

    db_session.delete(user)
    db_session.commit()

    response = authenticated_client.get("/auth/me", headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"

def test_change_password_success(authenticated_client):
    user_data = {
        "first_name": "Password",
        "last_name": "User",
        "email": "password.change@example.com",
        "username": "passwordchange",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data,
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    new_password = "NewSecurePass456!"

    response = authenticated_client.patch(
        "/auth/password",
        json={
            "current_password": user_data["password"],
            "new_password": new_password,
            "confirm_new_password": new_password,
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Password changed successfully"

    old_password_login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert old_password_login.status_code == 401

    new_password_login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": new_password,
        },
    )
    assert new_password_login.status_code == 200


def test_change_password_rejects_incorrect_current_password(
    authenticated_client,
):
    user_data = {
        "first_name": "Incorrect",
        "last_name": "Password",
        "email": "incorrect.password@example.com",
        "username": "incorrectpassword",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    registration = authenticated_client.post(
        "/auth/register",
        json=user_data,
    )
    assert registration.status_code == 201

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = authenticated_client.patch(
        "/auth/password",
        json={
            "current_password": "WrongPassword123!",
            "new_password": "NewSecurePass456!",
            "confirm_new_password": "NewSecurePass456!",
        },
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Current password is incorrect"

    original_password_login = authenticated_client.post(
        "/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert original_password_login.status_code == 200


def test_change_password_requires_authentication(client):
    response = client.patch(
        "/auth/password",
        json={
            "current_password": "SecurePass123!",
            "new_password": "NewSecurePass456!",
            "confirm_new_password": "NewSecurePass456!",
        },
    )

    assert response.status_code == 401

def test_change_password_user_not_found(authenticated_client, db_session):
    user_data = {
        "first_name": "Missing",
        "last_name": "User",
        "email": "missing.password@example.com",
        "username": "missingpassword",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    authenticated_client.post("/auth/register", json=user_data)

    login = authenticated_client.post(
        "/auth/login",
        json={
            "username": "missingpassword",
            "password": "SecurePass123!"
        }
    )

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    from app.models.user import User

    user = db_session.query(User).filter(
        User.username == "missingpassword"
    ).first()

    db_session.delete(user)
    db_session.commit()

    response = authenticated_client.patch(
        "/auth/password",
        json={
            "current_password": "SecurePass123!",
            "new_password": "NewSecurePass456!",
            "confirm_new_password": "NewSecurePass456!"
        },
        headers=headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"
