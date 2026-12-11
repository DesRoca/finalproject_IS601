
import requests
from uuid import uuid4

import pytest
from playwright.sync_api import expect


def create_test_user(base_url):
    """Register a unique user for browser testing."""
    suffix = uuid4().hex[:10]

    user_data = {
        "first_name": "Playwright",
        "last_name": "Tester",
        "email": f"playwright_{suffix}@example.com",
        "username": f"pw_{suffix}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    response = requests.post(
        f"{base_url}/auth/register",
        json=user_data
    )

    assert response.status_code == 201, response.text

    return user_data


def login_with_browser(page, base_url, user_data):
    """Log in through the actual browser interface."""
    page.goto(f"{base_url}/login")

    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill(user_data["password"])

    page.locator("#loginForm button[type='submit']").click()

    page.wait_for_url("**/dashboard", timeout=10000)


def test_playwright_bread_workflow(page, fastapi_server):
    """Test creating, browsing, reading, editing, and deleting a calculation."""
    base_url = fastapi_server.rstrip("/")

    user_data = create_test_user(base_url)
    login_with_browser(page, base_url, user_data)

    # ADD: Create a multiplication calculation.
    page.locator("#calcType").select_option("multiplication")
    page.locator("#calcInputs").fill("3, 4")
    page.locator("#calculationForm button[type='submit']").click()

    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="multiplication"
    ).filter(has_text="3, 4")

    expect(calculation_row).to_contain_text("12")

    # READ: Open the calculation details.
    calculation_row.get_by_role("link", name="View").click()

    expect(page.locator("#calcDetails")).to_contain_text("12")
    expect(page.locator("#calcDetails")).to_contain_text("multiplication")

    # EDIT: Change the inputs and verify the updated result.
    page.locator("#editLink").click()

    page.locator("#calcInputs").fill("5, 6")
    page.get_by_role("button", name="Save Changes").click()

    page.wait_for_url("**/dashboard/view/*", timeout=10000)

    expect(page.locator("#calcDetails")).to_contain_text("30")
    expect(page.locator("#calcDetails")).to_contain_text("5, 6")

    # DELETE: Confirm deletion and verify the calculation disappears.
    page.once("dialog", lambda dialog: dialog.accept())

    page.locator("#deleteBtn").click()

    page.wait_for_url("**/dashboard", timeout=10000)

    expect(page.locator("#calculationsTable")).not_to_contain_text(
        "5, 6",
        timeout=10000
    )


def test_playwright_invalid_calculation_input(page, fastapi_server):
    """Verify the frontend rejects calculations with fewer than two numbers."""
    base_url = fastapi_server.rstrip("/")

    user_data = create_test_user(base_url)
    login_with_browser(page, base_url, user_data)

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("5")
    page.locator("#calculationForm button[type='submit']").click()

    expect(page.locator("#errorAlert")).to_be_visible()

    expect(page.locator("#errorMessage")).to_contain_text(
        "at least two valid numbers"
    )

    expect(page.locator("#calculationsTable")).to_contain_text(
        "No calculations found"
    )


def test_playwright_division_by_zero_error(page, fastapi_server):
    """Verify the frontend handles a backend validation error."""
    base_url = fastapi_server.rstrip("/")

    user_data = create_test_user(base_url)
    login_with_browser(page, base_url, user_data)

    page.locator("#calcType").select_option("division")
    page.locator("#calcInputs").fill("10, 0")
    page.locator("#calculationForm button[type='submit']").click()

    # The API rejects division by zero with a validation error.
    expect(page.locator("#errorAlert")).to_be_visible()

    expect(page.locator("#calculationsTable")).to_contain_text(
        "No calculations found"
    )


def test_playwright_unauthorized_access(page, fastapi_server):
    """Verify unauthenticated users cannot access protected functionality."""
    base_url = fastapi_server.rstrip("/")

    # Attempt to access the dashboard without logging in.
    page.goto(f"{base_url}/dashboard")

    # The frontend should redirect the user to login.
    page.wait_for_url("**/login", timeout=10000)

    # Verify that the protected API also rejects unauthenticated requests.
    response = page.request.get(f"{base_url}/calculations")

    assert response.status == 401


def test_playwright_edit_profile(page, fastapi_server):
    """Verify a user can edit their username and email from the profile page."""
    base_url = fastapi_server.rstrip("/")

    user_data = create_test_user(base_url)
    login_with_browser(page, base_url, user_data)

    page.goto(f"{base_url}/profile")

    # Wait for the profile form to load with the user's current information.
    expect(page.locator("#editUsername")).to_have_value(user_data["username"])
    expect(page.locator("#editEmail")).to_have_value(user_data["email"])

    updated_username = f"{user_data['username']}_updated"
    updated_email = f"updated_{user_data['email']}"

    page.locator("#editUsername").fill(updated_username)
    page.locator("#editEmail").fill(updated_email)
    page.locator("#editProfileBtn").click()

    # Verify the displayed profile information updates.
    expect(page.locator("#profileUsername")).to_have_text(updated_username)
    expect(page.locator("#profileEmail")).to_have_text(updated_email)

    # Verify the changes persist after refreshing the page.
    page.reload()

    expect(page.locator("#editUsername")).to_have_value(updated_username)
    expect(page.locator("#editEmail")).to_have_value(updated_email)
    expect(page.locator("#profileUsername")).to_have_text(updated_username)
    expect(page.locator("#profileEmail")).to_have_text(updated_email)


def test_playwright_change_password(page, fastapi_server):
    """Verify a user can change their password and log in with the new password."""
    base_url = fastapi_server.rstrip("/")

    # Register a new test user.
    user_data = create_test_user(base_url)
    original_password = user_data["password"]
    new_password = "NewSecurePass456!"

    # Log in using the original password.
    login_with_browser(page, base_url, user_data)

    # Navigate to the profile page.
    page.goto(f"{base_url}/profile")

    # Fill out the password change form.
    page.locator("#currentPassword").fill(original_password)
    page.locator("#newPassword").fill(new_password)
    page.locator("#confirmNewPassword").fill(new_password)

    page.locator("#changePasswordBtn").click()

    # Verify the password change succeeds.
    expect(page.get_by_text(
        "Password changed successfully!",
        exact=True
    )).to_be_visible()

    # Log out.
    page.evaluate("localStorage.clear()")
    page.goto(f"{base_url}/login")

    # Verify the old password no longer works.
    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill(original_password)
    page.locator("#loginForm button[type='submit']").click()

    expect(page).to_have_url(f"{base_url}/login")

    # Verify the new password works.
    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill(new_password)
    page.locator("#loginForm button[type='submit']").click()

    page.wait_for_url("**/dashboard", timeout=10000)