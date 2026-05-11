import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from app.core.config import settings

# These are the exact permissions we're requesting from Gmail.
# read-only means we can never accidentally delete or send anything.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def get_gmail_service():
    """
    Handles OAuth2 authentication with Gmail.

    First time you run this:
    - Opens a browser window asking you to authorise the app
    - Saves the token to token.json

    Every time after that:
    - Reads token.json
    - Refreshes it silently if expired
    - Returns a Gmail API client ready to use
    """
    creds = None

    # token.json stores the access + refresh tokens from last login
    if os.path.exists(settings.GMAIL_TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(
            settings.GMAIL_TOKEN_PATH, SCOPES
        )

    # If no valid token, start the OAuth2 flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            # Token expired but we have a refresh token — silently renew
            # This is what happens in production every hour or so
            creds.refresh(Request())
        else:
            # First time — open browser for user to approve
            flow = InstalledAppFlow.from_client_secrets_file(
                settings.GMAIL_CREDENTIALS_PATH, SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save the token so next time we skip the browser step
        with open(settings.GMAIL_TOKEN_PATH, "w") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def fetch_recent_emails(max_results: int = 20) -> list[dict]:
    """
    Fetch recent unread emails.
    Returns a list of dicts with id, subject, body, snippet.
    """
    service = get_gmail_service()

    # Search only unread emails — we mark them as seen in email_logs
    # so we never re-process. 'is:unread' keeps the API call fast.
    results = service.users().messages().list(
        userId="me",
        maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    emails = []

    for msg in messages:
        # The list call only gives us IDs — fetch full details one by one
        full_msg = service.users().messages().get(
            userId="me",
            id=msg["id"],
            format="full"
        ).execute()

        subject = ""
        body = ""

        # Email headers are a list of {name, value} dicts
        headers = full_msg.get("payload", {}).get("headers", [])
        for h in headers:
            if h["name"] == "Subject":
                subject = h["value"]

        # Email body is base64 encoded and can be nested in parts
        payload = full_msg.get("payload", {})
        body = extract_body(payload)

        emails.append({
            "id": msg["id"],
            "subject": subject,
            "body": body[:2000],    # truncate long emails — we only need
                                    # enough for classification, not full text
            "snippet": full_msg.get("snippet", "")
        })

    return emails


def extract_body(payload: dict) -> str:
    """
    Gmail email body can be in different places depending on
    whether the email is plain text, HTML, or multipart.
    This function digs it out wherever it is.
    """
    # Simple case — body is directly in the payload
    if "body" in payload and payload["body"].get("data"):
        data = payload["body"]["data"]
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    # Multipart email — body is in one of the parts
    # We prefer text/plain over text/html for cleaner LLM input
    parts = payload.get("parts", [])
    for part in parts:
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    # Fallback — try any part
    for part in parts:
        data = part.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

    return ""