
from email_fetcher import fetch_recent_emails
from email_analyzer import analyze_email
from database import get_db_connection, save_email, save_analysis


# Step 1: Create or retrieve demo user
connection = get_db_connection()
cursor = connection.cursor()

cursor.execute("""
    INSERT INTO users (name, email)
    VALUES (%s, %s)
    ON CONFLICT (email)
    DO NOTHING;
""", ("MAILMIND Demo", "demo@mailmind.local"))

cursor.execute(
    "SELECT user_id FROM users WHERE email = %s;",
    ("demo@mailmind.local",)
)

user_id = cursor.fetchone()[0]

connection.commit()
cursor.close()
connection.close()

print("Demo user ID:", user_id)


# Step 2: Fetch emails
emails = fetch_recent_emails(10)

print("\nTotal emails fetched:", len(emails))


# Step 3: Analyze and save emails
for index, email in enumerate(emails, start=1):

    try:
        result = analyze_email(email)

        email_id = save_email(email, user_id)

        save_analysis(email_id, result)

        print(f"Email {index} saved successfully")
        print("Subject:", email["subject"])

    except Exception as error:
        print(f"Email {index} failed:", error)


print("\nMAILMIND DATABASE INTEGRATION COMPLETED!")
