from gmail_auth import authenticate_gmail

try:
    service = authenticate_gmail()

    profile = service.users().getProfile(
        userId="me"
    ).execute()

    print("\nMAILMIND CONNECTED SUCCESSFULLY!")
    print("Gmail address:", profile["emailAddress"])
    print("Total messages:", profile["messagesTotal"])

except Exception as e:
    print("Gmail connection failed:", e)