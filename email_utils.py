import os
import smtplib
from email.message import EmailMessage

def send_email(to_address, subject, body):
    smtp_host = os.environ.get('SMTP_HOST')
    smtp_port = int(os.environ.get('SMTP_PORT', '0') or 0)
    smtp_user = os.environ.get('SMTP_USER')
    smtp_pass = os.environ.get('SMTP_PASS')

    if smtp_host and smtp_port and smtp_user and smtp_pass:
        try:
            msg = EmailMessage()
            msg['Subject'] = subject
            msg['From'] = smtp_user
            msg['To'] = to_address
            msg.set_content(body)
            # connect and send
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=10)
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
            server.quit()
            print(f"[send_email] Sent real email to {to_address} via {smtp_host}:{smtp_port}")
            return True
        except Exception as e:
            print('[send_email] SMTP failed:', e)
            # fallback to placeholder print
    # placeholder fallback
    print(f"[send_email placeholder] To: {to_address} Subject: {subject}\n{body}\n(smtp_host={smtp_host}, smtp_user={smtp_user})")
    return False
