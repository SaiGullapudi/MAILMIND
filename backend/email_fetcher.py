import base64
from html import unescape
import re
from difflib import SequenceMatcher



def decode_email_body(data):
    """Decode Gmail's Base64 URL-safe email content."""
    try:
        decoded = base64.urlsafe_b64decode(data)
        return decoded.decode("utf-8", errors="replace")
    except Exception:
        return ""

def clean_email_body(body):
    # Decode HTML entities
    body = unescape(body)

    # Remove HTML tags
    body = re.sub(r"<[^>]+>", " ", body)

    # Remove invisible Unicode characters
    body = re.sub(r"[\u200b-\u200f\uFEFF]", "", body)

    # Remove excessive whitespace
    body = re.sub(r"\s+", " ", body)

    return body.strip()


def extract_email_body(payload):
    """Extract plain-text or HTML content from Gmail MIME payload."""

    plain_text = ""
    html_text = ""

    mime_type = payload.get("mimeType", "")

    if mime_type in ["text/plain", "text/html"]:
        data = payload.get("body", {}).get("data", "")
        content = decode_email_body(data)

        if mime_type == "text/plain":
            return content

        return unescape(re.sub(r"<[^>]+>", " ", content))

    for part in payload.get("parts", []):

        content = extract_email_body(part)

        if part.get("mimeType") == "text/plain":
            plain_text += content

        elif part.get("mimeType") == "text/html":
            html_text += content

        elif part.get("parts"):
            plain_text += content

    return plain_text if plain_text.strip() else html_text




def extract_indeed_job_ids(body):

    job_ids = re.findall(
        r"[?&]jk=([a-zA-Z0-9]+)",
        body
    )

    return set(job_ids)


def is_duplicate_email(email, existing_emails):

    sender = email["from"].lower().strip()
    body = email["body"].lower().strip()

    # Check Indeed job IDs only once for the new email
    new_job_ids = extract_indeed_job_ids(body)

    for existing in existing_emails:

        existing_sender = existing["from"].lower().strip()

        if sender != existing_sender:
            continue

        existing_body = existing["body"].lower().strip()

        # Compare Indeed job IDs
        old_job_ids = extract_indeed_job_ids(existing_body)

        if new_job_ids and old_job_ids:
            if new_job_ids.intersection(old_job_ids):
                return True

        # Skip expensive comparison for very different body lengths
        if abs(len(body) - len(existing_body)) > 100:
            continue

        # Compare only the first 3000 characters
        similarity = SequenceMatcher(
            None,
            body[:3000],
            existing_body[:3000],
            autojunk=True
        ).quick_ratio()

        if similarity >= 0.90:
            return True

    return False


def fetch_recent_emails(service, limit=50):

    results = service.users().messages().list(
        userId="me",
        maxResults=limit
    ).execute()

    messages = results.get("messages", [])
    emails = []

    for message in messages:

        try:
            email = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="full"
            ).execute()

            payload = email.get("payload", {})
            headers = payload.get("headers", [])

            details = {
                "id": email["id"],
                "snippet": email.get("snippet", ""),
                "body": clean_email_body(
                    extract_email_body(payload)
                ),
                "from": "",
                "subject": "",
                "date": ""
            }

            for header in headers:
                name = header["name"].lower()

                if name == "from":
                    details["from"] = header["value"]

                elif name == "subject":
                    details["subject"] = header["value"]

                elif name == "date":
                    details["date"] = header["value"]

            if not is_duplicate_email(details, emails):
                emails.append(details)

        except Exception as error:
            print(
                f"Skipping email {message['id']}: {error}"
            )
            continue

    return emails
