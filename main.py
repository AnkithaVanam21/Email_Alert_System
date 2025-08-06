# main.py

from core.gmail_client import fetch_unread_emails
from core.llm_classifier import classify_email_with_llm
from core.redactor import redact_email_text
from core.alert_manager import check_unread_duration
from core.storage import store_email_metadata, load_existing_ids_with_status

def run_assistant():
    existing_status = load_existing_ids_with_status()  # ✅ ID → unread mapping
    emails = fetch_unread_emails()

    for email in emails:
        email_id = email["id"]
        current_unread = email["unread"]

        # ✅ Skip only if status hasn't changed
        if email_id in existing_status and existing_status[email_id] == current_unread:
            print(f"🔁 Skipping already processed email: {email['subject']}")
            continue

        print(f"📥 Fetching email with ID: {email_id}")
        print(f"📌 Subject: {email['subject']}")

        subject = redact_email_text(email["subject"])
        body = redact_email_text(email["body"])

        # ✅ New RAG-based classification
        label = classify_email_with_llm(subject, body)
        # ✅ Overrule RAG with a keyword blacklist
        # ✅ Only blacklist if no trusted keywords are present
        blacklist_keywords = ["discount", "sale", "mega", "limited time", "deal", "promotion", "free", "buy", "subscribe"]
        trusted_keywords = ["job", "internship", "interview", "assignment", "meeting", "joining", "project", "role"]

        if (
            label == "important"
            and any(word in subject.lower() for word in blacklist_keywords)
            and not any(word in subject.lower() for word in trusted_keywords)
        ):
            print("❌ Overruled by blacklist — likely spam or ad.")
            continue


        print(f"🤖 RAG classified as: '{label}'")

        if label == "important":
            print(f"📌 Storing important email: {subject}")
            store_email_metadata(
                email_id=email_id,
                subject=subject,
                timestamp=email["timestamp"],
                unread=current_unread,
                alert_sent=False,
                label=label
            )
        else:
            print("ℹ️ Skipping email — not marked important.")

    # Check for alerts
    alerts = check_unread_duration(threshold_minutes=5)
    for alert in alerts:
        print(f"⚠️ ALERT: You have not seen '{alert['subject']}' in 5+ minutes!")

if __name__ == "__main__":
    run_assistant()
