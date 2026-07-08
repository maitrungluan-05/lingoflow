"""Password policy enforcement for Sprint 2.1 authentication security."""

from dataclasses import dataclass

from app.core.config import Settings
from app.core.exceptions import ValidationError
from app.core.security import verify_password


@dataclass(frozen=True, slots=True)
class PasswordPolicy:
    """Configurable password policy with deterministic validation errors."""

    min_length: int

    @classmethod
    def from_settings(cls, settings: Settings) -> "PasswordPolicy":
        return cls(min_length=settings.password_min_length)

    def validate(self, password: str) -> None:
        """Validate password complexity requirements."""
        errors: list[str] = []
        if len(password) < self.min_length:
            errors.append(f"Password must be at least {self.min_length} characters long.")
        if not any(char.islower() for char in password):
            errors.append("Password must contain at least one lowercase letter.")
        if not any(char.isupper() for char in password):
            errors.append("Password must contain at least one uppercase letter.")
        if not any(char.isdigit() for char in password):
            errors.append("Password must contain at least one number.")
        if not any(not char.isalnum() for char in password):
            errors.append("Password must contain at least one symbol.")
        if password.strip() != password:
            errors.append("Password must not start or end with whitespace.")
        if errors:
            raise ValidationError(message=" ".join(errors))

    def ensure_not_reused(self, password: str, previous_hashes: list[str]) -> None:
        """Reject passwords that match any historical password hash."""
        for previous_hash in previous_hashes:
            if verify_password(password, previous_hash):
                raise ValidationError(message="Password was used recently. Choose a new password.")
