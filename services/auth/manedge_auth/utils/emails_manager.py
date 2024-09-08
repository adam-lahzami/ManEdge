import base64

import aiosmtplib
from email.message import EmailMessage
from oauthlib.oauth2 import BackendApplicationClient
from requests_oauthlib import OAuth2Session

from manedge_auth.config import settings


async def send_mail(to: str, subject: str, body: str):
    message = EmailMessage()
    message["From"] = settings.gmail_sender_email
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    # Generate access token using refresh token
    token_url = "https://oauth2.googleapis.com/token"
    payload = {
        "client_id": settings.gmail_client_id,
        "client_secret": settings.gmail_client_secret,
        "refresh_token": settings.gmail_refresh_token,
        "grant_type": "refresh_token",
    }

    import httpx
    async with httpx.AsyncClient() as client:
        response = await client.post(token_url, data=payload)
        response.raise_for_status()
        access_token = response.json()["access_token"]

    auth_string = f"user={settings.gmail_sender_email}\x01auth=Bearer {access_token}\x01\x01"
    encoded_auth_string = base64.b64encode(auth_string.encode()).decode()

    smtp = aiosmtplib.SMTP(hostname="smtp.gmail.com", port=587, start_tls=True)
    await smtp.connect()
    await smtp.starttls()
    await smtp.execute_command(("AUTH XOAUTH2 " + encoded_auth_string).encode())
    await smtp.send_message(message)
    await smtp.quit()
