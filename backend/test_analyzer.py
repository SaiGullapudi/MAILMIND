
from email_fetcher import fetch_recent_emails
from email_analyzer import analyze_email

emails = fetch_recent_emails(10)

print("\n===== MAILMIND AI ANALYSIS =====\n")

for index, email in enumerate(emails, start=1):

    try:
        result = analyze_email(email)

        print(f"\nEmail {index}")
        print("Subject:", email["subject"])
        print("Category:", result["category"])
        print("Priority:", result["priority"])
        print("Summary:", result["summary"])
        print("Action required:", result["action_required"])
        print("Important Reason:", result["important_reason"])
        print("Action:", result["action"])
        print("Deadline:", result["deadline"])
        print("Sentiment:", result["sentiment"])
        print("Relevance Score:", result["relevance_score"])
        print("Relevance Level:", result["relevance_level"])
        print("Matched Interests:", result["matched_interests"])
        print("Opportunity Type:", result["opportunity_type"])

        print("-" * 50)

    except Exception as error:
        print(f"Email {index} analysis failed:", error)
