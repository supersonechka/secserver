"""
Отправка писем с кодом подтверждения через SMTP.

Аналог nodemailer.createTransport() в Node.js — здесь smtplib.SMTP:
один служебный Gmail-ящик из .env отправляет письма на любой email,
который пользователь указал при регистрации.
"""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

from app.config import settings

logger = logging.getLogger(__name__)


def _create_smtp_transporter() -> smtplib.SMTP:
    """SMTP-transporter: подключение к серверу (Gmail/Yandex) и авторизация."""
    if not settings.smtp_host:
        raise RuntimeError("SMTP_HOST не задан в backend/.env")

    if not settings.smtp_user or not settings.smtp_password:
        raise RuntimeError(
            "Задайте SMTP_USER и SMTP_PASSWORD в backend/.env "
            "(пароль приложения, не обычный пароль от входа)"
        )

    use_ssl = settings.smtp_use_ssl or settings.smtp_port == 465
    if use_ssl:
        server = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=30
        )
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30)
        if settings.smtp_use_tls:
            server.starttls()
    server.login(settings.smtp_user, settings.smtp_password)
    return server


def send_registration_verification_email(*, to_email: str, code: str) -> None:
    """
    Отправляет 6-значный код на email регистрирующегося пользователя.
    to_email — любая почта из формы (/register), не из .env.
    """
    subject = "Код подтверждения регистрации — ФизБезопасность"
    body = (
        "Здравствуйте!\n\n"
        f"Ваш код подтверждения регистрации: {code}\n\n"
        f"Код действителен {settings.email_verification_expire_minutes} мин.\n"
        "Если вы не регистрировались в системе, проигнорируйте это письмо.\n"
    )

    if not settings.smtp_host:
        logger.warning(
            "SMTP не настроен. Код подтверждения для %s: %s",
            to_email,
            code,
        )
        return

    msg = MIMEMultipart()
    from_addr = settings.smtp_from or settings.smtp_user
    from_name = (settings.smtp_from_name or "").strip()
    msg["From"] = formataddr((from_name, from_addr)) if from_name else from_addr
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    server: smtplib.SMTP | None = None
    try:
        server = _create_smtp_transporter()
        server.send_message(msg)
        logger.info("Verification email sent to %s via %s", to_email, settings.smtp_host)
    except smtplib.SMTPException as exc:
        logger.exception("Failed to send verification email to %s", to_email)
        raise RuntimeError(f"SMTP: {exc}") from exc
    except OSError as exc:
        logger.exception(
            "Failed to connect to SMTP %s:%s", settings.smtp_host, settings.smtp_port
        )
        raise RuntimeError(f"Не удалось подключиться к SMTP-серверу: {exc}") from exc
    finally:
        if server is not None:
            try:
                server.quit()
            except smtplib.SMTPException:
                pass
