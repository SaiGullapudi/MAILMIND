from email_fetcher import fetch_recent_emails

emails = fetch_recent_emails(10)

print("\n===== MAILMIND INBOX =====\n")

for index, email in enumerate(emails, start=1):
    print(f"\nEmail {index}")
    print("From:", email["from"])
    print("Subject:", email["subject"])
    print("Date:", email["date"])
    print("Snippet:", email["snippet"])
    print("Full body length:", len(email.get("body", "")))
    print("Full body:", email.get("body", "")[:1500])
    print("-" * 50)

print("\nTotal emails fetched:", len(emails))
