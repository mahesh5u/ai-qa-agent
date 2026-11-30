import pytest
from playwright.sync_api import Playwright, sync_playwright, expect

# Base URL for the application
BASE_URL = "http://localhost:3000" # Replace with your actual application URL
LOGIN_PATH = "/login"
DASHBOARD_PATH = "/dashboard"

# --- Selectors (replace with actual selectors for your application) ---
USERNAME_FIELD = 'input[name="username"], input[id="username"], #username'
PASSWORD_FIELD = 'input[name="password"], input[id="password"], #password'
LOGIN_BUTTON = 'button[type="submit"], button:has-text("Login")'
ERROR_MESSAGE_COMMON = '.error-message, [role="alert"]' # Common error message container
USERNAME_ERROR_MESSAGE = '.username-error, #username-error' # Specific error for username field
PASSWORD_ERROR_MESSAGE = '.password-error, #password-error' # Specific error for password field
DASHBOARD_HEADING = 'h1:has-text("Welcome to your Dashboard"), h2:has-text("Dashboard")'
SUCCESS_MESSAGE = '.success-message, [role="status"]' # Optional success message
PASSWORD_TOGGLE_BUTTON = 'button[aria-label="Toggle password visibility"], .password-toggle-icon'

# --- Test Fixture ---
@pytest.fixture(scope="function")
def page(playwright: Playwright):
    """Provides a Playwright page instance for each test."""
    browser = playwright.chromium.launch(headless=True) # Set to False for visible browser
    context = browser.new_context()
    page = context.new_page()
    yield page
    context.close()
    browser.close()

# --- Helper Function for Login ---
def navigate_and_login(page, username, password):
    """Navigates to login and attempts to log in."""
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    page.locator(USERNAME_FIELD).fill(username)
    page.locator(PASSWORD_FIELD).fill(password)
    page.locator(LOGIN_BUTTON).click()

# --- Test Scenarios ---

@pytest.mark.login
def test_successful_login_with_valid_credentials(page):
    """
    Scenario: Successful Login with Valid Credentials
    Verifies that a user can successfully log in using correct credentials
    and is redirected to their dashboard.
    """
    # Preconditions: A valid user account exists with known username and password.
    valid_username = "testuser@example.com"
    valid_password = "demo-valid-password"

    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user enters a valid username "testuser@example.com" in the username field
    page.locator(USERNAME_FIELD).fill(valid_username)
    # And the user enters a valid password "demo-valid-password" in the password field
    page.locator(PASSWORD_FIELD).fill(valid_password)
    # And the user clicks the "Login" button
    page.locator(LOGIN_BUTTON).click()

    # Then the user should be redirected to the dashboard page
    expect(page).to_have_url(f"{BASE_URL}{DASHBOARD_PATH}")
    # And the dashboard should display personalized content for "testuser@example.com"
    expect(page.locator(DASHBOARD_HEADING)).to_be_visible()
    expect(page.locator(f'text="{valid_username}"')).to_be_visible() # Assuming username is displayed

    # And a success message "You have been successfully logged in." should be displayed (optional)
    # This assertion is conditional. If your app displays such a message, uncomment.
    # expect(page.locator(SUCCESS_MESSAGE)).to_be_visible()
    # expect(page.locator(SUCCESS_MESSAGE)).to_contain_text("You have been successfully logged in.")

    # And the URL should be "/dashboard" or similar
    expect(page).to_have_url(f"{BASE_URL}{DASHBOARD_PATH}")

@pytest.mark.login
@pytest.mark.parametrize("username, password, error_message", [
    ("invalid@example.com", "demo-valid-password", "Invalid username or password."),
    ("testuser@example.com", "demo-invalid-password", "Invalid username or password."),
    ("invalid@example.com", "demo-invalid-password", "Invalid username or password."),
])
def test_unsuccessful_login_with_invalid_credentials(page, username, password, error_message):
    """
    Scenario Outline: Unsuccessful Login with Invalid Credentials
    Verifies that users cannot log in with incorrect usernames or passwords
    and remain on the login page with an appropriate error message.
    """
    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user enters "<username>" in the username field
    page.locator(USERNAME_FIELD).fill(username)
    # And the user enters "<password>" in the password field
    page.locator(PASSWORD_FIELD).fill(password)
    # And the user clicks the "Login" button
    page.locator(LOGIN_BUTTON).click()

    # Then the user should remain on the login page
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")
    # And an error message "<error_message>" should be displayed
    expect(page.locator(ERROR_MESSAGE_COMMON)).to_be_visible()
    expect(page.locator(ERROR_MESSAGE_COMMON)).to_have_text(error_message)
    # And the URL should remain "/login" or similar
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")


@pytest.mark.login
def test_unsuccessful_login_with_empty_username_field(page):
    """
    Scenario: Unsuccessful Login with Empty Username Field
    Verifies that the system handles attempts to log in with an empty username field.
    """
    valid_password = "demo-valid-password"

    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user leaves the username field empty
    page.locator(USERNAME_FIELD).fill("") # Explicitly empty
    # And the user enters a valid password "demo-valid-password" in the password field
    page.locator(PASSWORD_FIELD).fill(valid_password)
    # And the user clicks the "Login" button
    page.locator(LOGIN_BUTTON).click()

    # Then the user should remain on the login page
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")
    # And an error message "Please enter your username." should be displayed for the username field
    expect(page.locator(USERNAME_ERROR_MESSAGE)).to_be_visible()
    expect(page.locator(USERNAME_ERROR_MESSAGE)).to_have_text("Please enter your username.")
    # And the "Login" button should remain enabled (or disabled, depending on design)
    expect(page.locator(LOGIN_BUTTON)).to_be_enabled() # Adjust to .to_be_disabled() if spec requires

@pytest.mark.login
def test_unsuccessful_login_with_empty_password_field(page):
    """
    Scenario: Unsuccessful Login with Empty Password Field
    Verifies that the system handles attempts to log in with an empty password field.
    """
    valid_username = "testuser@example.com"

    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user enters a valid username "testuser@example.com" in the username field
    page.locator(USERNAME_FIELD).fill(valid_username)
    # And the user leaves the password field empty
    page.locator(PASSWORD_FIELD).fill("") # Explicitly empty
    # And the user clicks the "Login" button
    page.locator(LOGIN_BUTTON).click()

    # Then the user should remain on the login page
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")
    # And an error message "Please enter your password." should be displayed for the password field
    expect(page.locator(PASSWORD_ERROR_MESSAGE)).to_be_visible()
    expect(page.locator(PASSWORD_ERROR_MESSAGE)).to_have_text("Please enter your password.")
    # And the "Login" button should remain enabled (or disabled, depending on design)
    expect(page.locator(LOGIN_BUTTON)).to_be_enabled() # Adjust to .to_be_disabled() if spec requires

@pytest.mark.login
def test_unsuccessful_login_with_both_fields_empty(page):
    """
    Scenario: Unsuccessful Login with Both Fields Empty
    Verifies that the system handles attempts to log in with both username
    and password fields empty.
    """
    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user leaves the username field empty
    page.locator(USERNAME_FIELD).fill("")
    # And the user leaves the password field empty
    page.locator(PASSWORD_FIELD).fill("")
    # And the user clicks the "Login" button
    page.locator(LOGIN_BUTTON).click()

    # Then the user should remain on the login page
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")
    # And an error message "Please enter your username." should be displayed for the username field
    expect(page.locator(USERNAME_ERROR_MESSAGE)).to_be_visible()
    expect(page.locator(USERNAME_ERROR_MESSAGE)).to_have_text("Please enter your username.")
    # And an error message "Please enter your password." should be displayed for the password field
    expect(page.locator(PASSWORD_ERROR_MESSAGE)).to_be_visible()
    expect(page.locator(PASSWORD_ERROR_MESSAGE)).to_have_text("Please enter your password.")

@pytest.mark.login
def test_account_locked_disabled_login_attempt(page):
    """
    Scenario: Account Locked/Disabled Login Attempt
    Verifies that a user whose account is locked or disabled cannot log in.
    """
    # Preconditions: A user account "lockeduser@example.com" is set to a locked or disabled state.
    locked_username = "lockeduser@example.com"
    valid_password = "demo-valid-password" # Assuming the password itself is correct

    # Given a user account "lockeduser@example.com" is locked or disabled
    # (This state must be managed by the test environment or pre-configured in the app)
    # And the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user enters "lockeduser@example.com" in the username field
    page.locator(USERNAME_FIELD).fill(locked_username)
    # And the user enters a valid password "demo-valid-password" in the password field
    page.locator(PASSWORD_FIELD).fill(valid_password)
    # And the user clicks the "Login" button
    page.locator(LOGIN_BUTTON).click()

    # Then the user should remain on the login page
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")
    # And an error message "Your account is locked. Please contact support." should be displayed
    expect(page.locator(ERROR_MESSAGE_COMMON)).to_be_visible()
    expect(page.locator(ERROR_MESSAGE_COMMON)).to_have_text("Your account is locked. Please contact support.")

@pytest.mark.security
def test_accessing_dashboard_directly_without_login(page):
    """
    Scenario: Accessing Dashboard Directly Without Login
    Verifies that an unauthenticated user cannot directly access the dashboard
    by navigating to its URL.
    """
    # Given the user is not logged in (ensured by new browser context per test)
    # When the user attempts to navigate directly to the dashboard URL "/dashboard"
    page.goto(f"{BASE_URL}{DASHBOARD_PATH}")

    # Then the user should be redirected to the login page
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")
    # And an information message "Please log in to access this page." should be displayed (optional)
    # This assertion is conditional. If your app displays such a message, uncomment.
    # expect(page.locator(SUCCESS_MESSAGE)).to_be_visible() # Using SUCCESS_MESSAGE as a generic info bar
    # expect(page.locator(SUCCESS_MESSAGE)).to_contain_text("Please log in to access this page.")
    # And the URL should be "/login" or similar
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

@pytest.mark.usability
def test_login_button_state_when_fields_are_empty(page):
    """
    Scenario: "Login" button state when fields are empty
    Verifies the interactive state of the login button (enabled/disabled)
    when no credentials have been entered.
    """
    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user has not entered any credentials in the username or password fields
    # (By default, the fields are empty after page load)

    # Then the "Login" button should be enabled (or disabled, based on design spec)
    # Most common UX pattern is to enable the button to show field errors on click
    expect(page.locator(LOGIN_BUTTON)).to_be_enabled()
    # If your design requires it to be disabled until both fields are non-empty, use:
    # expect(page.locator(LOGIN_BUTTON)).to_be_disabled()

@pytest.mark.usability
def test_password_visibility_toggle(page):
    """
    Scenario: Password Visibility Toggle
    Verifies that a password visibility toggle (eye icon) functions correctly,
    allowing users to see/hide their entered password.
    """
    password_text = "demo-toggle-password"

    # Given the user is on the login page
    page.goto(f"{BASE_URL}{LOGIN_PATH}")
    expect(page).to_have_url(f"{BASE_URL}{LOGIN_PATH}")

    # When the user enters a password "demo-toggle-password" in the password field
    page.locator(PASSWORD_FIELD).fill(password_text)
    expect(page.locator(PASSWORD_FIELD)).to_have_attribute("type", "password")

    # And the user clicks the "Show Password" toggle icon
    # This selector assumes there's an accessible element for the toggle.
    expect(page.locator(PASSWORD_TOGGLE_BUTTON)).to_be_visible()
    page.locator(PASSWORD_TOGGLE_BUTTON).click()

    # Then the password field should display the text "demo-toggle-password"
    expect(page.locator(PASSWORD_FIELD)).to_have_attribute("type", "text")
    expect(page.locator(PASSWORD_FIELD)).to_have_value(password_text)

    # When the user clicks the "Hide Password" toggle icon again
    page.locator(PASSWORD_TOGGLE_BUTTON).click()

    # Then the password field should mask the text with asterisks or dots
    expect(page.locator(PASSWORD_FIELD)).to_have_attribute("type", "password")
    expect(page.locator(PASSWORD_FIELD)).to_have_value(password_text) # Value remains, but masked
    # Note: Playwright doesn't directly assert "masked" appearance, but rather the input type.
    # Visual verification might be needed for the actual characters (e.g., dots/asterisks).
    # You could add a screenshot here if visual confirmation is critical:
    # page.screenshot(path="password_masked.png")


# To run these tests:
# 1. Make sure you have pytest and playwright installed:
#    pip install pytest playwright
# 2. Install Playwright browsers:
#    playwright install
# 3. Replace BASE_URL and selectors with actual values for your application.
# 4. Save this code as a Python file (e.g., `test_login.py`).
# 5. Run from your terminal: `pytest test_login.py`
#    For a visible browser, change `headless=True` to `headless=False` in the fixture.
#    To run specific tests, use `pytest test_login.py -k "successful"` or `pytest test_login.py -m login`