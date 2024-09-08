import secrets
from datetime import datetime, timedelta

from manedge_auth.models import User, UserConfirmationCode
from manedge_auth.utils.emails_manager import send_mail


def generate_otp_code() -> str:
    return f"{secrets.randbelow(10000):04}"  # 4-digit zero-padded code

async def assign_confirmation_code(user: User) -> UserConfirmationCode:
    code = generate_otp_code()
    expires_at = datetime.utcnow() + timedelta(minutes=10)
    user_confirmation_code = UserConfirmationCode(
        email=user.email,
        confirmation_code=code,
        confirmation_code_expires_at=expires_at,
    )
    await user_confirmation_code.save()
    return user_confirmation_code

async def send_confirmation_code_email(user: User, code: UserConfirmationCode):
    subject = "Your Confirmation Code"
    body = f"""
    Hello {user.name or user.email},

    Your confirmation code is: {code.confirmation_code}
    It will expire in 10 minutes.

    If you didn't request this, please ignore this message.

    Regards,
    Your Team
    """
    await send_mail(to=user.email, subject=subject, body=body)