import os
import sys
import requests
import json
from dotenv import load_dotenv

# Load environment
backend_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(backend_dir, ".env"))
load_dotenv()

api_key = os.getenv("BREVO_API_KEY", "").strip()
sender_email = os.getenv("SMTP_EMAIL", "").strip() or "prasanthbadireddy2005@gmail.com"

if not api_key:
    if len(sys.argv) > 1:
        api_key = sys.argv[1].strip()
    else:
        print("[ERROR] BREVO_API_KEY not found in environment or arguments.")
        print("Usage: python backend/test_brevo.py <xkeysib-your-key-here>")
        sys.exit(1)

print(f"[INFO] Testing Brevo API Key: {api_key[:10]}...{api_key[-5:] if len(api_key) > 15 else ''}")

# Step 1: Check account and verified senders
print("[INFO] Fetching verified senders from Brevo...")
headers = {
    "api-key": api_key,
    "accept": "application/json",
    "content-type": "application/json"
}

try:
    resp = requests.get("https://api.brevo.com/v3/senders", headers=headers, timeout=10)
    print(f"[STATUS] GET /v3/senders: {resp.status_code}")
    if resp.status_code != 200:
        print(f"[ERROR] Failed to fetch senders: {resp.text}")
        sys.exit(1)
    
    data = resp.json()
    senders = data.get("senders", [])
    print(f"[INFO] Found {len(senders)} sender(s) in Brevo:")
    verified_sender = None
    for s in senders:
        print(f"  - Email: {s.get('email')} | Name: {s.get('name')} | Active: {s.get('active')}")
        if s.get("active") and not verified_sender:
            verified_sender = s.get("email")

    if not verified_sender:
        print("[WARNING] No active/verified sender found in Brevo! You must verify your email in Brevo dashboard.")
    else:
        print(f"[INFO] Will use verified sender: {verified_sender}")
        sender_email = verified_sender

    # Step 2: Send test email
    to_email = sender_email
    print(f"[INFO] Sending test email from '{sender_email}' to '{to_email}'...")
    send_url = "https://api.brevo.com/v3/smtp/email"
    payload = {
        "sender": {"name": "Public Grievance Portal Test", "email": sender_email},
        "to": [{"email": to_email}],
        "subject": "Brevo Test Email - Public Grievance Portal",
        "htmlContent": "<h3>Brevo Integration Successful!</h3><p>Your Public Grievance Portal is now configured to send emails via Brevo HTTPS API.</p>"
    }
    
    send_resp = requests.post(send_url, headers=headers, json=payload, timeout=15)
    print(f"[STATUS] POST /v3/smtp/email: {send_resp.status_code}")
    if send_resp.status_code in (200, 201, 202):
        print(f"[SUCCESS] Email sent successfully! MessageId: {send_resp.text}")
    else:
        print(f"[ERROR] Failed to send email via Brevo: {send_resp.text}")
        sys.exit(1)

except Exception as e:
    print(f"[EXCEPTION] Connection error: {e}")
    sys.exit(1)
