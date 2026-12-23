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

    for existing in existing_emails:

        same_sender = (
            email["from"].lower().strip()
            == existing["from"].lower().strip()
        )

        if not same_sender:
            continue

        # Compare Indeed job IDs
        new_job_ids = extract_indeed_job_ids(email["body"])
        old_job_ids = extract_indeed_job_ids(existing["body"])

        if new_job_ids and old_job_ids:

            common_ids = new_job_ids.intersection(old_job_ids)

            if common_ids:
                return True

        # Fallback: compare body similarity
        body1 = email["body"].lower().strip()
        body2 = existing["body"].lower().strip()

        similarity = SequenceMatcher(
            None,
            body1,
            body2
        ).ratio()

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
