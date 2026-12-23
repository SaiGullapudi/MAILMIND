import os
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

from flask import Flask, request, jsonify, session, redirect
from gmail_auth import create_oauth_flow, save_user_credentials
from user_auth import register_user, login_user
from dotenv import load_dotenv
import os
from database import get_db_connection, save_email
from flask import send_from_directory
from email_analyzer import analyze_email
import base64
from email.message import EmailMessage
from database import save_email, save_analysis
from entity_extractor import extract_email_entities
from gmail_auth import get_user_gmail_service
from email_fetcher import fetch_recent_emails
from voice_processor import process_voice_command

load_dotenv()

app = Flask(
    __name__,
    static_folder="../frontend",
    static_url_path=""
)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from .env")





@app.route("/register", methods=["POST"])
def register():

    data = request.get_json()

    if not data:
        return jsonify({"message": "Invalid request"}), 400

    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({
            "message": "All fields are required"
        }), 400

    if len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters"
        }), 400

    result = register_user(name, email, password)

    status_code = 201 if result["success"] else 409

    return jsonify(result), status_code


@app.route("/login", methods=["POST"])
def login():

    data = request.get_json()

    if not data:
        return jsonify({"message": "Invalid request"}), 400

    email = data.get("email", "").strip()
    password = data.get("password", "")

    result = login_user(email, password)

    if result["success"]:
        session.clear()
        session["user_id"] = result["user_id"]

    status_code = 200 if result["success"] else 401

    return jsonify(result), status_code


@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "message": "Logged out successfully"
    })


@app.route("/profile")
def profile():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "message": "Please login first"
        }), 401

    return jsonify({
        "message": "User authenticated",
        "user_id": user_id
    })


@app.route("/")
def home():
    return send_from_directory("../frontend", "index.html")

@app.route("/emails", methods=["GET"])
def get_emails():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "message": "Please login first"
        }), 401

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                e.email_id,
                e.sender,
                e.subject,
                e.received_at,
                a.category,
                a.priority,
                a.summary,
                a.action_required,
                a.relevance_score
            FROM emails e
            LEFT JOIN email_analysis a
                ON e.email_id = a.email_id
            WHERE e.user_id = %s
            ORDER BY e.email_id DESC;
        """, (user_id,))

        rows = cursor.fetchall()

        emails = []

        for row in rows:
            emails.append({
                "email_id": row[0],
                "sender": row[1],
                "subject": row[2],
                "received_at": row[3].isoformat() if row[3] else None,
                "category": row[4],
                "priority": row[5],
                "summary": row[6],
                "action_required": row[7],
                "relevance_score": row[8]
            })

        return jsonify({
            "user_id": user_id,
            "total_emails": len(emails),
            "emails": emails
        })

    finally:
        cursor.close()
        connection.close()


@app.route("/sent-emails", methods=["GET"])
def get_sent_emails():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    try:
        service = get_user_gmail_service(user_id)

        if not service:
            return jsonify({
                "success": False,
                "message": "Please connect Gmail again."
            }), 400

        results = service.users().messages().list(
            userId="me",
            labelIds=["SENT"],
            maxResults=20
        ).execute()

        messages = results.get("messages", [])
        sent_emails = []

        for message in messages:

            email = service.users().messages().get(
                userId="me",
                id=message["id"],
                format="metadata",
                metadataHeaders=["To", "Subject", "Date"]
            ).execute()

            headers = email.get("payload", {}).get("headers", [])

            details = {
                "id": email["id"],
                "to": "",
                "subject": "(No Subject)",
                "date": None,
                "snippet": email.get("snippet", "")
            }

            for header in headers:
                name = header["name"].lower()

                if name == "to":
                    details["to"] = header["value"]

                elif name == "subject":
                    details["subject"] = header["value"]

                elif name == "date":
                    details["date"] = header["value"]

            sent_emails.append(details)

        return jsonify({
            "success": True,
            "total_sent": len(sent_emails),
            "sent_emails": sent_emails
        })

    except Exception as error:
        print("SENT EMAIL ERROR:", repr(error))

        return jsonify({
            "success": False,
            "message": "Unable to fetch sent emails."
        }), 500


# GET: Display all saved drafts
@app.route("/drafts", methods=["GET"])
def get_drafts():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first."}), 401

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT draft_id, recipient, subject, body,
                   created_at, updated_at
            FROM drafts
            WHERE user_id = %s
            ORDER BY updated_at DESC;
        """, (user_id,))

        rows = cursor.fetchall()

        drafts = []

        for row in rows:
            drafts.append({
                "draft_id": row[0],
                "recipient": row[1],
                "subject": row[2],
                "body": row[3],
                "created_at": row[4].isoformat() if row[4] else None,
                "updated_at": row[5].isoformat() if row[5] else None
            })

        return jsonify({
            "success": True,
            "drafts": drafts,
            "total_drafts": len(drafts)
        })

    finally:
        cursor.close()
        connection.close()


# POST: Save a new draft
@app.route("/drafts", methods=["POST"])
def save_draft():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first."}), 401

    data = request.get_json(silent=True) or {}

    recipient = data.get("recipient", "").strip()
    subject = data.get("subject", "").strip()
    body = data.get("body", "").strip()

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO drafts (user_id, recipient, subject, body)
            VALUES (%s, %s, %s, %s)
            RETURNING draft_id;
        """, (user_id, recipient, subject, body))

        draft_id = cursor.fetchone()[0]
        connection.commit()

        return jsonify({
            "success": True,
            "message": "Draft saved successfully!",
            "draft_id": draft_id
        }), 201

    finally:
        cursor.close()
        connection.close()


# PUT: Update an existing draft
@app.route("/drafts/<int:draft_id>", methods=["PUT"])
def update_draft(draft_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first."}), 401

    data = request.get_json(silent=True) or {}

    recipient = data.get("recipient", "").strip()
    subject = data.get("subject", "").strip()
    body = data.get("body", "").strip()

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE drafts
            SET recipient = %s,
                subject = %s,
                body = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE draft_id = %s AND user_id = %s;
        """, (recipient, subject, body, draft_id, user_id))

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Draft not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Draft updated successfully!"
        })

    finally:
        cursor.close()
        connection.close()


# DELETE: Delete a draft
@app.route("/drafts/<int:draft_id>", methods=["DELETE"])
def delete_draft(draft_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first."}), 401

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM drafts
            WHERE draft_id = %s AND user_id = %s;
        """, (draft_id, user_id))

        if cursor.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "Draft not found."
            }), 404

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Draft deleted successfully!"
        })

    finally:
        cursor.close()
        connection.close()


@app.route("/connect-gmail")
def connect_gmail():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    flow = create_oauth_flow()

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )

    session["oauth_state"] = state
    session["oauth_code_verifier"] = flow.code_verifier

    return redirect(authorization_url)



@app.route("/oauth2callback")
def oauth2callback():
    user_id = session.get("user_id")

    if not user_id:
        return redirect("/")

    state = session.pop("oauth_state", None)
    code_verifier = session.pop("oauth_code_verifier", None)

    if not state or request.args.get("state") != state:
        return redirect("/dashboard.html?gmail=error")

    if request.args.get("error"):
        return redirect("/dashboard.html?gmail=cancelled")

    try:
        flow = create_oauth_flow(
            state=state,
            code_verifier=code_verifier
        )

        flow.fetch_token(
            authorization_response=request.url
        )

        save_user_credentials(user_id, flow.credentials)

        return redirect("/dashboard.html?gmail=success")

    except Exception as error:
        print("GMAIL OAUTH ERROR:", repr(error))

        return redirect("/dashboard.html?gmail=error")



@app.route("/sync-emails", methods=["POST"])
def sync_emails():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first"
        }), 401

    service = get_user_gmail_service(user_id)

    if not service:
        return jsonify({
            "success": False,
            "message": "Please connect your Gmail account first"
        }), 400

    try:
        emails = fetch_recent_emails(service, limit=50)

        saved_count = 0
        analyzed_count = 0

        for email in emails:

            # Save email in PostgreSQL
            email_id = save_email(email, user_id)
            saved_count += 1

            # Analyze email using Gemini
            result = analyze_email(email)

            # Save AI classification
            save_analysis(email_id, result)
            analyzed_count += 1

        return jsonify({
            "success": True,
            "message": "Emails synchronized and analyzed successfully",
            "user_id": user_id,
            "emails_fetched": len(emails),
            "emails_saved": saved_count,
            "emails_analyzed": analyzed_count
        })

    except Exception as error:
        print("EMAIL SYNC ERROR:", repr(error))

        return jsonify({
            "success": False,
            "message": "Email synchronization or analysis failed"
        }), 500




@app.route("/send-email", methods=["POST"])
def send_email():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}

    recipient = data.get("to", "").strip()
    subject = data.get("subject", "").strip()
    body = data.get("body", "").strip()

    if not recipient or not body:
        return jsonify({
            "success": False,
            "message": "Recipient and message are required."
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    outbox_id = None

    try:
        # Step 1: Save email in Outbox as pending

        cursor.execute("""
            INSERT INTO outbox
                (user_id, recipient, subject, body, status)
            VALUES (%s, %s, %s, %s, 'pending')
            RETURNING outbox_id;
        """, (user_id, recipient, subject, body))

        outbox_id = cursor.fetchone()[0]
        connection.commit()

        # Step 2: Connect to Gmail

        service = get_user_gmail_service(user_id)

        if not service:
            raise Exception("Gmail is not connected.")

        # Step 3: Prepare email

        message = EmailMessage()
        message["To"] = recipient
        message["Subject"] = subject or "(No Subject)"
        message.set_content(body)

        encoded_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode()

        # Step 4: Send email

        result = service.users().messages().send(
            userId="me",
            body={"raw": encoded_message}
        ).execute()

        # Step 5: Update Outbox status to sent

        cursor.execute("""
            UPDATE outbox
            SET status = 'sent',
                sent_at = CURRENT_TIMESTAMP,
                error_message = NULL
            WHERE outbox_id = %s AND user_id = %s;
        """, (outbox_id, user_id))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Email sent successfully!",
            "message_id": result.get("id"),
            "outbox_id": outbox_id,
            "status": "sent"
        })

    except Exception as error:

        print("EMAIL SENDING ERROR:", repr(error))

        if outbox_id is not None:
            try:
                cursor.execute("""
                    UPDATE outbox
                    SET status = 'failed',
                        error_message = %s
                    WHERE outbox_id = %s AND user_id = %s;
                """, (str(error)[:1000], outbox_id, user_id))

                connection.commit()

            except Exception as db_error:
                connection.rollback()
                print("OUTBOX UPDATE ERROR:", repr(db_error))

        return jsonify({
            "success": False,
            "message": "Unable to send email. Please try again.",
            "outbox_id": outbox_id,
            "status": "failed"
        }), 500

    finally:
        cursor.close()
        connection.close()

# ========================================
# VOICE COMMAND PROCESSING
# ========================================

@app.route("/process-voice", methods=["POST"])
def process_voice():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}

    command = data.get("command", "").strip()

    if not command:
        return jsonify({
            "success": False,
            "message": "Voice command is empty."
        }), 400

    if len(command) > 2000:
        return jsonify({
            "success": False,
            "message": "Voice command is too long."
        }), 400

    try:

        result = process_voice_command(command)

        return jsonify({
            "success": True,
            "message": "Voice command processed successfully.",
            "command": result
        })

    except Exception as error:

        print("VOICE PROCESSING ERROR:", repr(error))

        return jsonify({
            "success": False,
            "message": "Unable to process voice command."
        }), 500


@app.route("/important-messages", methods=["GET"])
def get_important_messages():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                e.email_id,
                e.sender,
                e.subject,
                e.received_at,
                a.priority,
                a.action_required,
                a.deadline,
                a.important_reason,
                a.summary
            FROM emails e
            JOIN email_analysis a
                ON e.email_id = a.email_id
            WHERE e.user_id = %s
              AND (
                    a.priority IN ('High', 'Critical')
                    OR a.action_required = TRUE
                    OR (
                        a.deadline IS NOT NULL
                        AND TRIM(a.deadline) <> ''
                    )
                  )
            ORDER BY
                CASE
                    WHEN a.deadline IS NOT NULL
                         AND TRIM(a.deadline) <> ''
                    THEN 1
                    WHEN a.priority = 'Critical' THEN 1
                    WHEN a.priority = 'High' THEN 2
                    WHEN a.priority = 'Medium' THEN 3
                    ELSE 4
                END,
                e.received_at DESC NULLS LAST;
        """, (user_id,))

        rows = cursor.fetchall()

        messages = []

        for row in rows:

            deadline = row[6]

            messages.append({
                "email_id": row[0],
                "sender": row[1],
                "subject": row[2],
                "received_at": row[3].isoformat() if row[3] else None,
                "priority": (
                    "Critical"
                    if deadline and str(deadline).strip()
                    else row[4]
                ),
                "action_required": row[5],
                "deadline": deadline,
                "important_reason": row[7],
                "summary": row[8]
            })

        return jsonify({
            "success": True,
            "total_messages": len(messages),
            "important_messages": messages
        })

    except Exception as error:

        print("IMPORTANT MESSAGES ERROR:", repr(error))

        return jsonify({
            "success": False,
            "message": "Unable to fetch important messages."
        }), 500

    finally:
        cursor.close()
        connection.close()



@app.route("/outbox", methods=["GET"])
def get_outbox():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                outbox_id,
                recipient,
                subject,
                body,
                status,
                error_message,
                created_at,
                sent_at
            FROM outbox
            WHERE user_id = %s
            ORDER BY created_at DESC;
        """, (user_id,))

        rows = cursor.fetchall()

        emails = []

        for row in rows:
            emails.append({
                "outbox_id": row[0],
                "recipient": row[1],
                "subject": row[2],
                "body": row[3],
                "status": row[4],
                "error_message": row[5],
                "created_at": row[6].isoformat() if row[6] else None,
                "sent_at": row[7].isoformat() if row[7] else None
            })

        return jsonify({
            "success": True,
            "total_emails": len(emails),
            "outbox": emails
        })

    finally:
        cursor.close()
        connection.close()


# ========================================
# EMAIL ENTITY EXTRACTION
# ========================================

@app.route("/extract-entities", methods=["POST"])
def extract_entities():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    data = request.get_json(silent=True) or {}

    email_content = data.get("email", "").strip()

    if not email_content:
        return jsonify({
            "success": False,
            "message": "Email content is required."
        }), 400

    try:
        result = extract_email_entities(email_content)

        return jsonify({
            "success": True,
            "entities": result
        })

    except Exception as error:
        print("ENTITY EXTRACTION ERROR:", repr(error))

        return jsonify({
            "success": False,
            "message": "Unable to extract email information."
        }), 500

@app.route("/outbox/<int:outbox_id>/retry", methods=["POST"])
def retry_outbox_email():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    outbox_id = request.view_args["outbox_id"]

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # Get the failed email
        cursor.execute("""
            SELECT recipient, subject, body, status
            FROM outbox
            WHERE outbox_id = %s AND user_id = %s;
        """, (outbox_id, user_id))

        email = cursor.fetchone()

        if not email:
            return jsonify({
                "success": False,
                "message": "Email not found."
            }), 404

        recipient, subject, body, status = email

        if status != "failed":
            return jsonify({
                "success": False,
                "message": "Only failed emails can be retried."
            }), 400

        # Mark as pending before retrying
        cursor.execute("""
            UPDATE outbox
            SET status = 'pending',
                error_message = NULL
            WHERE outbox_id = %s AND user_id = %s;
        """, (outbox_id, user_id))

        connection.commit()

        # Connect to Gmail
        service = get_user_gmail_service(user_id)

        if not service:
            raise Exception("Gmail is not connected.")

        # Create email
        message = EmailMessage()
        message["To"] = recipient
        message["Subject"] = subject or "(No Subject)"
        message.set_content(body)

        encoded_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode()

        # Send email
        service.users().messages().send(
            userId="me",
            body={"raw": encoded_message}
        ).execute()

        # Update status
        cursor.execute("""
            UPDATE outbox
            SET status = 'sent',
                sent_at = CURRENT_TIMESTAMP,
                error_message = NULL
            WHERE outbox_id = %s AND user_id = %s;
        """, (outbox_id, user_id))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Email retried and sent successfully!"
        })

    except Exception as error:

        print("EMAIL RETRY ERROR:", repr(error))

        connection.rollback()

        cursor.execute("""
            UPDATE outbox
            SET status = 'failed',
                error_message = %s
            WHERE outbox_id = %s AND user_id = %s;
        """, (str(error)[:1000], outbox_id, user_id))

        connection.commit()

        return jsonify({
            "success": False,
            "message": "Retry failed. Please try again."
        }), 500

    finally:
        cursor.close()
        connection.close()



     
if __name__ == "__main__":
    app.run(debug=True)
