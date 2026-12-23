import psycopg2
import os
from dotenv import load_dotenv
import json
from email.utils import parsedate_to_datetime

load_dotenv()

def get_db_connection():
    database_url = os.getenv("DATABASE_URL")

    if database_url:
        connection = psycopg2.connect(database_url)
    else:
        connection = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            database=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT")
        )

    return connection


def save_email(email, user_id):
    connection = get_db_connection()
    cursor = connection.cursor()
    received_at = email.get("date")

    if received_at:
        try:
            received_at = parsedate_to_datetime(received_at)
        except (TypeError, ValueError):
            received_at = None
    

    query = """
        INSERT INTO emails (
            user_id,
            gmail_message_id,
            sender,
            subject,
            email_body,
            received_at
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (user_id, gmail_message_id)
        DO NOTHING
        RETURNING email_id;
    """

    cursor.execute(query, (
        user_id,
        email["id"],
        email["from"],
        email["subject"],
        email["body"],
        email["date"]
    ))

    result = cursor.fetchone()

    if result:
        email_id = result[0]
    else:
        cursor.execute(
            """
            SELECT email_id FROM emails
            WHERE user_id = %s AND gmail_message_id = %s;
            """,
            (user_id, email["id"])
        )
        email_id = cursor.fetchone()[0]

    connection.commit()
    cursor.close()
    connection.close()

    return email_id


def save_analysis(email_id, result):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
        INSERT INTO email_analysis (
            email_id,
            category,
            priority,
            summary,
            action_required,
            important_reason,
            action_text,
            deadline,
            sentiment,
            relevance_score,
            relevance_level,
            matched_interests,
            opportunity_type
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        )
        ON CONFLICT (email_id)
        DO UPDATE SET
            category = EXCLUDED.category,
            priority = EXCLUDED.priority,
            summary = EXCLUDED.summary,
            action_required = EXCLUDED.action_required,
            important_reason = EXCLUDED.important_reason,
            action_text = EXCLUDED.action_text,
            deadline = EXCLUDED.deadline,
            sentiment = EXCLUDED.sentiment,
            relevance_score = EXCLUDED.relevance_score,
            relevance_level = EXCLUDED.relevance_level,
            matched_interests = EXCLUDED.matched_interests,
            opportunity_type = EXCLUDED.opportunity_type,
            analyzed_at = CURRENT_TIMESTAMP;
    """

    cursor.execute(query, (
        email_id,
        result["category"],
        result["priority"],
        result["summary"],
        result["action_required"],
        result["important_reason"],
        result["action"],
        result["deadline"],
        result["sentiment"],
        result["relevance_score"],
        result["relevance_level"],
        json.dumps(result["matched_interests"]),
        result["opportunity_type"]
    ))

    connection.commit()
    cursor.close()
    connection.close()
