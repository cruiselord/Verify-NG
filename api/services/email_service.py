import logging
import smtplib
from email.mime.text import MIMEText
from typing import Optional

from api.config import settings
from api.models.database import get_supabase

logger = logging.getLogger(__name__)


def send_email(
    to_email: str,
    subject: str,
    body: str,
    customer_id: Optional[str] = None,
    notification_type: str = "general",
) -> bool:
    try:
        msg = MIMEText(body, "plain")
        msg["Subject"] = subject
        msg["To"] = to_email

        if settings.smtp_from_email:
            msg["From"] = settings.smtp_from_email

            with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
                if settings.smtp_tls:
                    server.starttls()
                if settings.smtp_username:
                    server.login(settings.smtp_username, settings.smtp_password)
                server.send_message(msg)

            if customer_id:
                try:
                    supabase = get_supabase()
                    supabase.table("email_notifications").insert({
                        "customer_id": customer_id,
                        "notification_type": notification_type,
                        "recipient_email": to_email,
                        "subject": subject,
                        "body": body,
                        "status": "sent",
                        "sent_at": "now()",
                    }).execute()
                except Exception as e:
                    logger.error(f"Failed to log email notification: {e}")

            return True
        else:
            logger.info(f"Email not configured. Would send to {to_email}: {subject}")
            return False

    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        if customer_id:
            try:
                supabase = get_supabase()
                supabase.table("email_notifications").insert({
                    "customer_id": customer_id,
                    "notification_type": notification_type,
                    "recipient_email": to_email,
                    "subject": subject,
                    "body": body,
                    "status": "failed",
                    "error_message": str(e),
                }).execute()
            except Exception:
                pass
        return False


def send_usage_alert(customer: dict) -> bool:
    used = customer.get("current_month_usage", 0)
    quota = customer.get("monthly_quota", 0)
    if quota == 0:
        return False
    pct = (used / quota) * 100
    email = customer.get("email", "")
    name = customer.get("company_name", "Customer")

    if pct >= 80 and pct < 100:
        subject = f"VerifyNG: You've used {pct:.0f}% of your monthly quota"
        body = (
            f"Hi {name},\n\n"
            f"Your VerifyNG account has used {pct:.0f}% of your monthly quota "
            f"({used}/{quota} verifications).\n\n"
            f"Upgrade your plan at any time to avoid service interruption.\n\n"
            f"Best,\nVerifyNG Team"
        )
        return send_email(email, subject, body, customer.get("id"), "usage_80pct")
    elif pct >= 100:
        subject = "VerifyNG: Monthly quota reached"
        body = (
            f"Hi {name},\n\n"
            f"Your VerifyNG account has reached its monthly quota of {quota} verifications. "
            f"Further verifications will be blocked until your quota resets.\n\n"
            f"Upgrade your plan to increase your quota.\n\n"
            f"Best,\nVerifyNG Team"
        )
        return send_email(email, subject, body, customer.get("id"), "usage_100pct")

    return False
