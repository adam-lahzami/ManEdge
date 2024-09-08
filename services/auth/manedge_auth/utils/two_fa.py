from datetime import datetime, timedelta
from manedge_auth.utils.emails_manager import send_mail
from manedge_auth.utils.sms_manager import send_sms

from manedge_auth.models import User, TwoFaMethod

import secrets


def generate_2fa_code() -> str:
    return f"{secrets.randbelow(1000000):06}"  # 6-digit code


async def initiate_2fa(user: User):
    code = generate_2fa_code()
    user.two_fa_code = code
    user.two_fa_expires_at = datetime.utcnow() + timedelta(minutes=5)
    await user.save()

    if user.two_fa_method == TwoFaMethod.sms and user.phone_number:
        await send_2fa_sms(user, code)
    else:
        await send_2fa_email(user, code)


async def send_2fa_email(user: User, code: str):
    subject = "Your 2FA Code"
    body = f"Hello {user.name or user.email},\n\nYour 2FA code is: {code}\nIt expires in 5 minutes."
    await send_mail(to=user.email, subject=subject, body=body)


async def send_2fa_sms(user: User, code: str):
    message = f"Your 2FA code is: {code}. It expires in 5 minutes."
    await send_sms(to=user.phone_number, message=message)  # Replace with your SMS provider
