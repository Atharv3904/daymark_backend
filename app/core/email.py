import html
import logging
from typing import Protocol
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx

from app.core.config import settings
from app.core.exceptions import EmailDeliveryError

logger = logging.getLogger(__name__)

_RESEND_EMAILS_URL = "https://api.resend.com/emails"


class EmailService(Protocol):
    """Abstract email delivery contract for authentication notifications."""

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None: ...


def build_password_reset_url(base_url: str, raw_token: str) -> str:
    """Append the reset token query parameter safely to the configured base URL."""
    parsed = urlparse(base_url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query["token"] = raw_token
    return urlunparse(parsed._replace(query=urlencode(query)))


def render_password_reset_email(
    *,
    reset_url: str,
    expires_in_minutes: int,
) -> tuple[str, str, str]:
    """Return (subject, html_body, text_body) for the password reset email."""
    safe_url = html.escape(reset_url, quote=True)
    subject = "Reset your DayMark password"

    text_body = (
        "Reset your DayMark password\n\n"
        "We received a request to reset the password for your DayMark account.\n"
        f"Open this link to choose a new password (expires in {expires_in_minutes} minutes):\n\n"
        f"{reset_url}\n\n"
        "If you did not request a password reset, you can safely ignore this email.\n"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{subject}</title>
</head>
<body style="margin:0;padding:0;background-color:#0b1120;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#e2e8f0;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#0b1120;padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:520px;background-color:#111a2e;border:1px solid #24324d;border-radius:16px;padding:32px;">
          <tr>
            <td>
              <div style="font-size:22px;font-weight:700;letter-spacing:0.3px;color:#93c5fd;margin-bottom:16px;">
                DayMark
              </div>
              <h1 style="margin:0 0 12px 0;font-size:20px;font-weight:700;color:#f8fafc;">
                Reset your password
              </h1>
              <p style="margin:0 0 20px 0;font-size:15px;line-height:1.6;color:#cbd5e1;">
                We received a request to reset your DayMark account password. Tap the button below to set a new password.
              </p>
              <table role="presentation" cellspacing="0" cellpadding="0" style="margin:24px 0;">
                <tr>
                  <td align="center" style="border-radius:10px;background:linear-gradient(135deg,#3b82f6,#6366f1);">
                    <a href="{safe_url}" style="display:inline-block;padding:13px 24px;font-size:15px;font-weight:600;color:#ffffff;text-decoration:none;border-radius:10px;">
                      Reset Password
                    </a>
                  </td>
                </tr>
              </table>
              <p style="margin:0 0 12px 0;font-size:13px;line-height:1.5;color:#94a3b8;">
                This link expires in {expires_in_minutes} minutes and can only be used once.
              </p>
              <p style="margin:0 0 16px 0;font-size:12px;line-height:1.5;color:#94a3b8;word-break:break-all;">
                If the button does not work, copy and paste this link into your device:<br />
                <a href="{safe_url}" style="color:#93c5fd;text-decoration:underline;">{safe_url}</a>
              </p>
              <hr style="border:none;border-top:1px solid #24324d;margin:20px 0;" />
              <p style="margin:0;font-size:12px;line-height:1.5;color:#64748b;">
                If you did not request a password reset, you can safely ignore this email.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    return subject, html_body, text_body


class ResendEmailService:
    """Resend REST API implementation of [EmailService]."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        from_email: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = settings.resend_api_key if api_key is None else api_key
        self._from_email = settings.email_from if from_email is None else from_email
        self._client = client

    def send_password_reset_email(
        self,
        *,
        to_email: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None:
        if not self._api_key:
            logger.error("Resend email delivery failed: RESEND_API_KEY is not configured.")
            raise EmailDeliveryError()

        subject, html_body, text_body = render_password_reset_email(
            reset_url=reset_url,
            expires_in_minutes=expires_in_minutes,
        )
        payload = {
            "from": self._from_email,
            "to": [to_email],
            "subject": subject,
            "html": html_body,
            "text": text_body,
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            if self._client is not None:
                response = self._client.post(
                    _RESEND_EMAILS_URL,
                    json=payload,
                    headers=headers,
                    timeout=10.0,
                )
            else:
                with httpx.Client(timeout=10.0) as client:
                    response = client.post(
                        _RESEND_EMAILS_URL,
                        json=payload,
                        headers=headers,
                    )
        except httpx.HTTPError as exc:
            logger.error("Resend request failed due to transport error: %s", type(exc).__name__)
            raise EmailDeliveryError() from exc

        if response.status_code >= 400:
            logger.error("Resend API rejected email with status=%s", response.status_code)
            raise EmailDeliveryError()
