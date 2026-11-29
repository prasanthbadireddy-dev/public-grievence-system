import os
import sys
import logging

# Ensure backend directory is in sys.path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import email_service

logging.basicConfig(level=logging.INFO)

dummy_complaint = {
    "complaint_id": "TEST-12345",
    "name": "Test User",
    "email": "prasanthbadireddy2005@gmail.com",
    "description": "This is a test complaint to verify if the automated email system is working properly.",
    "category": "Test Category",
    "priority": "Low",
    "department": "Test Department",
    "status": "Registered",
    "created_at": "2026-07-09T16:35:00Z"
}

try:
    print("Attempting to send test registration email...")
    success = email_service.send_registration_email(dummy_complaint)
    if success:
        print("Test email sent successfully!")
    else:
        print("Failed to send test email (check credentials or connection).")
        sys.exit(1)
except Exception as e:
    print(f"Failed to send email: {e}")
    sys.exit(1)
