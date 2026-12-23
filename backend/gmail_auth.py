
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build


BASE_DIR = Path(__file__).resolve().parent.parent

CREDENTIALS_FILE = BASE_DIR / "credentials" / "web_credentials.json"

TOKEN_DIR = BASE_DIR / "credentials" / "user_tokens"
TOKEN_DIR.mkdir(parents=True, exist_ok=True)

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send"
]

REDIRECT_URI = "http://127.0.0.1:5000/oauth2callback"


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

    token_file = get_user_token_file(user_id)

    token_file.write_text(credentials.to_json())


def get_user_credentials(user_id):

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
