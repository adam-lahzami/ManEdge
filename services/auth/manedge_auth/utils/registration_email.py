import secrets
from datetime import datetime, timedelta

from manedge_auth.models import User, UserConfirmationCode
from manedge_auth.utils.emails_manager import send_mail


async def send_registration_email(user: User, password: str):
    subject = "Welcome to Our Platform"
    body = f"""
    Hello {user.name or "ManEdge user"},

    Your account has been successfully created.
    Here is your temporary password: {password}

    Please log in and change it as soon as possible.

    Regards,
    ManEdge team
    """
    await send_mail(to=user.email, subject=subject, body=body)


async def send_password_reset_email(user: User, new_password: str):
    subject = "Your Password Has Been Reset"
    body = f"""
    Hello {user.name or "ManEdge user"},

    Your password has been successfully reset.
    Here is your new temporary password: {new_password}

    For security reasons, please log in and change it immediately.

    If you did not request this change, please contact support.

    Regards,
    ManEdge team
    """
    await send_mail(to=user.email, subject=subject, body=body)
