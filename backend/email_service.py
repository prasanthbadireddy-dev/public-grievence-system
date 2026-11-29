import os
import smtplib
import qrcode
import base64
import logging
from io import BytesIO
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from dotenv import load_dotenv
from jinja2 import Template

# Load environment variables from backend/.env and current working directory
_backend_dir = os.path.dirname(os.path.abspath(__file__))
_dotenv_backend = os.path.join(_backend_dir, ".env")
if os.path.exists(_dotenv_backend):
    load_dotenv(dotenv_path=_dotenv_backend)
load_dotenv()  # also load root .env or cwd .env if present

def get_smtp_config():
    """Retrieve current SMTP configuration, dynamically reading environment."""
    server = os.getenv("SMTP_SERVER", "smtp.gmail.com").strip()
    try:
        port = int(os.getenv("SMTP_PORT", 465))
    except (ValueError, TypeError):
        port = 465
    email = os.getenv("SMTP_EMAIL", "").strip()
    # Gmail App Passwords are 16 chars — strip spaces if copied with spaces
    app_pwd = os.getenv("SMTP_APP_PASSWORD", "").replace(" ", "").strip()
    return server, port, email, app_pwd

SMTP_SERVER, SMTP_PORT, SMTP_EMAIL, SMTP_APP_PASSWORD = get_smtp_config()

logger = logging.getLogger("email_service")
logger.setLevel(logging.INFO)
if not logger.handlers:
    ch = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    ch.setFormatter(formatter)
    logger.addHandler(ch)

# -----------------
# Email Templates
# -----------------

REGISTRATION_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #333; line-height: 1.6; }
        .container { max-width: 600px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; overflow: hidden; }
        .header { background-color: #002046; color: #fff; padding: 20px; text-align: center; }
        .header h2 { margin: 0; font-size: 24px; }
        .content { padding: 30px; background-color: #f9fbfd; }
        .details-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        .details-table th, .details-table td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        .details-table th { width: 40%; color: #002046; }
        .btn { display: inline-block; padding: 12px 24px; background-color: #155fa8; color: #fff; text-decoration: none; border-radius: 6px; font-weight: bold; margin-top: 20px; text-align: center;}
        .footer { background-color: #f1f1f1; color: #666; font-size: 12px; text-align: center; padding: 15px; }
        .qr-container { text-align: center; margin-top: 20px; }
        .qr-container p { font-size: 12px; color: #777; margin-top: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>Grievance Registered Successfully</h2>
        </div>
        <div class="content">
            <p>Dear <strong>{{ name }}</strong>,</p>
            <p>Your grievance has been successfully submitted and logged into our system. Please find the details below:</p>
            
            <table class="details-table">
                <tr><th>Complaint ID</th><td><strong>{{ complaint_id }}</strong></td></tr>
                <tr><th>Category</th><td>{{ category }}</td></tr>
                <tr><th>Priority</th><td>{{ priority }}</td></tr>
                <tr><th>Assigned Department</th><td>{{ department }}</td></tr>
                <tr><th>Date & Time</th><td>{{ created_at }}</td></tr>
                <tr><th>Status</th><td><span style="color: #2196f3; font-weight: bold;">{{ status }}</span></td></tr>
                <tr><th>Summary</th><td>{{ summary }}...</td></tr>
            </table>

            <div style="text-align: center;">
                <a href="{{ track_url }}" class="btn">Track Complaint</a>
            </div>

            <div class="qr-container">
                <p>Scan to track status on mobile:</p>
                <img src="cid:qrcode_img" alt="Track QR Code" width="150" height="150">
            </div>
        </div>
        <div class="footer">
            <p>Public Grievance Portal - Government of Information Technology</p>
            <p>If you have any questions, please contact our support team.</p>
            <p>This is an automated message. Please do not reply.</p>
        </div>
    </div>
</body>
</html>
"""

STATUS_UPDATE_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #333; line-height: 1.6; }
        .container { max-width: 600px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; overflow: hidden; }
        .header { background-color: #155fa8; color: #fff; padding: 20px; text-align: center; }
        .header h2 { margin: 0; font-size: 24px; }
        .content { padding: 30px; background-color: #f9fbfd; }
        .details-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        .details-table th, .details-table td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        .details-table th { width: 35%; color: #002046; }
        .note-box { background-color: #fff3cd; color: #856404; padding: 15px; border-left: 4px solid #ffeeba; margin-top: 20px; }
        .btn { display: inline-block; padding: 12px 24px; background-color: #155fa8; color: #fff; text-decoration: none; border-radius: 6px; font-weight: bold; margin-top: 20px; text-align: center;}
        .footer { background-color: #f1f1f1; color: #666; font-size: 12px; text-align: center; padding: 15px; }
        .qr-container { text-align: center; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>Complaint Status Updated</h2>
        </div>
        <div class="content">
            <p>Dear Citizen,</p>
            <p>There is an update regarding your complaint <strong>{{ complaint_id }}</strong>.</p>
            
            <table class="details-table">
                <tr><th>New Status</th><td><strong style="color: #e65100;">{{ status }}</strong></td></tr>
                <tr><th>Updated On</th><td>{{ updated_at }}</td></tr>
            </table>

            {% if note %}
            <div class="note-box">
                <strong>Officer Remarks:</strong><br>
                {{ note }}
            </div>
            {% endif %}

            <div style="text-align: center;">
                <a href="{{ track_url }}" class="btn">Track Complaint</a>
            </div>

            <div class="qr-container">
                <img src="cid:qrcode_img" alt="Track QR Code" width="120" height="120">
            </div>
        </div>
        <div class="footer">
            <p>Public Grievance Portal</p>
        </div>
    </div>
</body>
</html>
"""

def generate_qr_code(url: str) -> bytes:
    """Generate a QR code for the given URL and return it as PNG bytes."""
    qr = qrcode.QRCode(version=1, box_size=5, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    img_io = BytesIO()
    img.save(img_io, 'PNG')
    return img_io.getvalue()

def render_email_template(template_str: str, **kwargs) -> str:
    """Render a Jinja2 template with provided arguments."""
    template = Template(template_str)
    return template.render(**kwargs)

_cached_brevo_sender = None

def get_brevo_verified_sender(api_key: str, fallback_email: str) -> str:
    """Query Brevo API to dynamically get the first active verified sender."""
    global _cached_brevo_sender
    if _cached_brevo_sender:
        return _cached_brevo_sender
    try:
        import requests
        resp = requests.get(
            "https://api.brevo.com/v3/senders",
            headers={"api-key": api_key, "accept": "application/json"},
            timeout=8
        )
        if resp.status_code == 200:
            senders = resp.json().get("senders", [])
            for s in senders:
                if s.get("active") and s.get("email"):
                    _cached_brevo_sender = s["email"]
                    logger.info(f"Auto-detected verified Brevo sender: {_cached_brevo_sender}")
                    return _cached_brevo_sender
    except Exception as e:
        logger.warning(f"Could not auto-detect Brevo sender: {e}")
    return fallback_email

def send_email_via_brevo(api_key: str, sender_email: str, to_email: str, subject: str, html_content: str, qr_code_bytes: bytes) -> bool:
    """Send email over HTTPS (Port 443) via Brevo API - works on Render Free Tier."""
    try:
        import requests
        verified_sender = get_brevo_verified_sender(api_key, sender_email)
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {
            "api-key": api_key,
            "Content-Type": "application/json",
            "accept": "application/json"
        }
        payload = {
            "sender": {"name": "Public Grievance Portal", "email": verified_sender},
            "to": [{"email": to_email}],
            "subject": subject,
            "htmlContent": html_content
        }
        if qr_code_bytes:
            b64_qr = base64.b64encode(qr_code_bytes).decode('utf-8')
            payload["attachment"] = [
                {"name": "qrcode.png", "content": b64_qr}
            ]
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        if resp.status_code in (200, 201, 202):
            logger.info(f"Email sent successfully to {to_email} via Brevo API (sender: {verified_sender})")
            return True
        else:
            logger.error(f"Brevo API error: {resp.status_code} - {resp.text}")
            return False
    except Exception as e:
        logger.error(f"Failed to send email via Brevo API: {e}")
        return False

def send_email_via_resend(api_key: str, sender_email: str, to_email: str, subject: str, html_content: str, qr_code_bytes: bytes) -> bool:
    """Send email over HTTPS (Port 443) via Resend API - works on Render Free Tier."""
    try:
        import requests
        url = "https://api.resend.com/emails"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        from_email = sender_email if ("@" in sender_email and not sender_email.endswith("@gmail.com")) else "onboarding@resend.dev"
        payload = {
            "from": f"Public Grievance Portal <{from_email}>",
            "to": [to_email],
            "subject": subject,
            "html": html_content
        }
        if qr_code_bytes:
            payload["attachments"] = [{
                "filename": "qrcode.png",
                "content": base64.b64encode(qr_code_bytes).decode('utf-8')
            }]
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        if resp.status_code in (200, 201, 202):
            logger.info(f"Email sent successfully to {to_email} via Resend API")
            return True
        else:
            logger.error(f"Resend API error: {resp.status_code} - {resp.text}")
            return False
    except Exception as e:
        logger.error(f"Failed to send email via Resend API: {e}")
        return False

def send_email_with_qr(to_email: str, subject: str, html_content: str, qr_code_bytes: bytes) -> bool:
    """Core function to send HTML email with embedded QR code. Supports Brevo/Resend HTTPS APIs (Port 443) and SMTP."""
    brevo_api_key = os.getenv("BREVO_API_KEY", "").strip()
    resend_api_key = os.getenv("RESEND_API_KEY", "").strip()

    if brevo_api_key:
        sender = os.getenv("SMTP_EMAIL", "").strip() or "notifications@grievance-portal.org"
        return send_email_via_brevo(brevo_api_key, sender, to_email, subject, html_content, qr_code_bytes)

    if resend_api_key:
        sender = os.getenv("SMTP_EMAIL", "").strip()
        return send_email_via_resend(resend_api_key, sender, to_email, subject, html_content, qr_code_bytes)

    server_host, port, sender_email, app_pwd = get_smtp_config()
    if not sender_email or not app_pwd:
        logger.error("SMTP credentials not configured. Skipping email.")
        return False
        
    try:
        msg = MIMEMultipart('related')
        msg['Subject'] = subject
        msg['From'] = f"Grievance Portal <{sender_email}>"
        msg['To'] = to_email

        # Attach HTML content
        msg_alternative = MIMEMultipart('alternative')
        msg.attach(msg_alternative)
        msg_text = MIMEText("Please view this email in an HTML-compatible client.", 'plain')
        msg_html = MIMEText(html_content, 'html')
        msg_alternative.attach(msg_text)
        msg_alternative.attach(msg_html)

        # Attach QR Code Image
        if qr_code_bytes:
            img = MIMEImage(qr_code_bytes, 'png')
            img.add_header('Content-ID', '<qrcode_img>')
            img.add_header('Content-Disposition', 'inline', filename='qrcode.png')
            msg.attach(img)

        # Use direct SSL for port 465, or STARTTLS for port 587 / others
        if port == 465:
            with smtplib.SMTP_SSL(server_host, port, timeout=15) as server:
                server.login(sender_email, app_pwd)
                server.send_message(msg)
        else:
            with smtplib.SMTP(server_host, port, timeout=15) as server:
                server.starttls()
                server.login(sender_email, app_pwd)
                server.send_message(msg)
            
        logger.info(f"Email sent successfully to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False

def send_registration_email(complaint: dict, base_domain: str = "http://127.0.0.1:5000") -> bool:
    """Format and send the registration email."""
    if not complaint.get('email'):
        logger.warning(f"No email provided for complaint {complaint.get('complaint_id')}. Skipping email.")
        return False

    track_url = f"{base_domain}/track?id={complaint['complaint_id']}"
    qr_bytes = generate_qr_code(track_url)
    
    # Format a short summary
    desc = complaint.get('description', '')
    summary = desc[:100] if len(desc) > 100 else desc
    
    html = render_email_template(
        REGISTRATION_TEMPLATE,
        name=complaint.get('name', 'Citizen'),
        complaint_id=complaint['complaint_id'],
        category=complaint.get('category', 'N/A'),
        priority=complaint.get('priority', 'Medium'),
        department=complaint.get('department', 'Pending'),
        created_at=complaint.get('created_at', 'Now'),
        status=complaint.get('status', 'Registered'),
        summary=summary,
        track_url=track_url
    )
    
    subject = f"Grievance Registered - ID: {complaint['complaint_id']}"
    return send_email_with_qr(complaint['email'], subject, html, qr_bytes)

def send_status_email(complaint: dict, new_status: str, note: str, base_domain: str = "http://127.0.0.1:5000") -> bool:
    """Format and send the status update email."""
    if not complaint.get('email'):
        return False

    track_url = f"{base_domain}/track?id={complaint['complaint_id']}"
    qr_bytes = generate_qr_code(track_url)
    
    from datetime import datetime
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    
    html = render_email_template(
        STATUS_UPDATE_TEMPLATE,
        complaint_id=complaint['complaint_id'],
        status=new_status,
        updated_at=now_str,
        note=note,
        track_url=track_url
    )
    
    subject = f"Grievance Status Update - {new_status} (ID: {complaint['complaint_id']})"
    return send_email_with_qr(complaint['email'], subject, html, qr_bytes)
