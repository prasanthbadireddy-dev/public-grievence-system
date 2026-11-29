import os
import sys
import requests
import json
from dotenv import load_dotenv

backend_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(backend_dir, ".env"))
load_dotenv()

api_key = os.getenv("BREVO_API_KEY", "").strip()
sender_email = os.getenv("SMTP_EMAIL", "").strip() or "prasanthbadireddy2005@gmail.com"

if not api_key and len(sys.argv) > 1:
    api_key = sys.argv[1].strip()

if not api_key:
    print("[ERROR] BREVO_API_KEY not configured.")
    sys.exit(1)

print(f"[INFO] Testing Brevo Transactional Email API with key: {api_key[:10]}...{api_key[-5:]}")
url = "https://api.brevo.com/v3/smtp/email"
headers = {
    "api-key": api_key,
    "Content-Type": "application/json",
    "accept": "application/json"
}

payload = {
    "sender": {"name": "Public Grievance Portal", "email": sender_email},
    "to": [{"email": sender_email}],
    "subject": "Brevo Integration Verified - Public Grievance Portal",
    "htmlContent": "<h3>Brevo Integration Successful!</h3><p>Your Public Grievance Portal is now configured to send emails via Brevo HTTPS API over Port 443.</p>"
}

try:
    resp = requests.post(url, headers=headers, json=payload, timeout=15)
    print(f"[STATUS] POST /v3/smtp/email: {resp.status_code}")
    if resp.status_code in (200, 201, 202):
        print(f"[SUCCESS] Email sent successfully to {sender_email}! Response: {resp.text}")
    else:
        print(f"[ERROR] Brevo API rejected request: {resp.status_code} - {resp.text}")
        sys.exit(1)
except Exception as e:
    print(f"[EXCEPTION] Request failed: {e}")
    sys.exit(1)
