
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from cryptography.fernet import Fernet

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

from database import get_db_connection

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# OAuth credentials: Render Secret File or local JSON file
CREDENTIALS_FILE = Path(
    os.getenv(
        "GOOGLE_OAUTH_CLIENT_SECRET_FILE",
        str(BASE_DIR / "credentials" / "web_credentials.json")
    )
)

# Local token storage (used during local development)
TOKEN_DIR = BASE_DIR / "credentials" / "user_tokens"
TOKEN_DIR.mkdir(parents=True, exist_ok=True)

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send"
]

REDIRECT_URI = os.getenv(
    "GOOGLE_REDIRECT_URI",
    "http://127.0.0.1:5000/oauth2callback"
)

# Supabase token storage is enabled when DATABASE_URL is configured.
USE_DATABASE_TOKENS = bool(os.getenv("DATABASE_URL"))


def encrypt_token(token_json):
    key = os.getenv("TOKEN_ENCRYPTION_KEY")

    if not key:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is missing")

    return Fernet(key.encode()).encrypt(token_json.encode())


def decrypt_token(encrypted_token):
    key = os.getenv("TOKEN_ENCRYPTION_KEY")

    if not key:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY is missing")

    return Fernet(key.encode()).decrypt(
        bytes(encrypted_token)
    ).decode()


def create_oauth_flow(state=None, code_verifier=None):

    flow = Flow.from_client_secrets_file(
        str(CREDENTIALS_FILE),
        scopes=SCOPES,
        state=state,
        code_verifier=code_verifier
    )

    flow.redirect_uri = REDIRECT_URI

    return flow


def get_user_token_file(user_id):
    return TOKEN_DIR / f"user_{user_id}.json"


def save_user_credentials(user_id, credentials):

    token_json = credentials.to_json()

    if USE_DATABASE_TOKENS:

        encrypted_token = encrypt_token(token_json)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO gmail_tokens (user_id, token_data)
                VALUES (%s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET
                    token_data = EXCLUDED.token_data,
                    updated_at = CURRENT_TIMESTAMP;
            """, (user_id, encrypted_token))

            connection.commit()

        finally:
            cursor.close()
            connection.close()

    else:
        token_file = get_user_token_file(user_id)
        token_file.write_text(token_json)


def get_user_credentials(user_id):

    if USE_DATABASE_TOKENS:

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                SELECT token_data
                FROM gmail_tokens
                WHERE user_id = %s;
            """, (user_id,))

            result = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if not result:
            return None

        token_json = decrypt_token(result[0])

        credentials = Credentials.from_authorized_user_info(
            json.loads(token_json),
            SCOPES
        )

    else:

        token_file = get_user_token_file(user_id)

        if not token_file.exists():
            return None

        credentials = Credentials.from_authorized_user_file(
            str(token_file),
            SCOPES
        )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        save_user_credentials(user_id, credentials)

    if not credentials.valid:
        return None

    return credentials


def get_user_gmail_service(user_id):

    credentials = get_user_credentials(user_id)

    if not credentials:
        return None

    return build(
        "gmail",
        "v1",
        credentials=credentials
    )
