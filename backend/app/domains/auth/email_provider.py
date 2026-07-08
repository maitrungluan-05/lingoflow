"""Email provider boundary for authentication workflows."""

import structlog

log = structlog.get_logger(__name__)


class EmailProvider:
    """Interface for auth email delivery providers."""

    async def send_verification_email(self, email: str, display_name: str, token: str) -> None:
        raise NotImplementedError

    async def send_password_reset_email(self, email: str, display_name: str, token: str) -> None:
        raise NotImplementedError


class NoopEmailProvider(EmailProvider):
    """Development/test email provider that logs metadata without secrets."""

    async def send_verification_email(self, email: str, display_name: str, token: str) -> None:
        log.info(
            "email.verification.noop",
            email=email,
            display_name=display_name,
            token_length=len(token),
        )

    async def send_password_reset_email(self, email: str, display_name: str, token: str) -> None:
        log.info(
            "email.password_reset.noop",
            email=email,
            display_name=display_name,
            token_length=len(token),
        )
