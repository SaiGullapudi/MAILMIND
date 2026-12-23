
from user_auth import register_user, login_user

# Test registration
result = register_user(
    "Test User",
    "testuser@mailmind.com",
    "TestPassword123!"
)

print("Registration:", result)

# Test login
result = login_user(
    "testuser@mailmind.com",
    "TestPassword123!"
)

print("Login:", result)
