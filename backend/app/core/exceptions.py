"""
LingoFlow — Exception Hierarchy

All application exceptions inherit from LingoFlowException.
Each exception maps to an HTTP status code and carries a machine-readable
error code for frontend handling.

Design principle: raise domain exceptions in services/use-cases;
the global exception handler in exception_handlers.py converts them to HTTP.
"""


class LingoFlowError(Exception):
    """Base exception for all LingoFlow domain errors."""

    http_status: int = 500
    error_code: str = "internal_error"
    message: str = "An unexpected error occurred."

    def __init__(
        self,
        message: str | None = None,
        error_code: str | None = None,
        detail: object = None,
    ) -> None:
        self.message = message or self.__class__.message
        self.error_code = error_code or self.__class__.error_code
        self.detail = detail
        super().__init__(self.message)


LingoFlowException = LingoFlowError


# ── 400 Bad Request ──────────────────────────────────────────────────────────


class BadRequestError(LingoFlowError):
    http_status = 400
    error_code = "bad_request"
    message = "The request is malformed."


class InvalidTokenError(BadRequestError):
    error_code = "invalid_token"
    message = "The provided token is invalid."


# ── 401 Unauthorized ─────────────────────────────────────────────────────────


class AuthenticationError(LingoFlowException):
    http_status = 401
    error_code = "authentication_failed"
    message = "Authentication is required."


class InvalidCredentialsError(AuthenticationError):
    error_code = "invalid_credentials"
    message = "Email or password is incorrect."


class TokenExpiredError(AuthenticationError):
    error_code = "token_expired"
    message = "The authentication token has expired."


class RefreshTokenExpiredError(AuthenticationError):
    error_code = "refresh_token_expired"
    message = "Session has expired. Please log in again."


# ── 402 Payment Required ─────────────────────────────────────────────────────


class SubscriptionLimitError(LingoFlowError):
    http_status = 402
    error_code = "subscription_limit_reached"
    message = "You have reached the limit for your subscription tier."


class TokenBudgetExceededError(SubscriptionLimitError):
    error_code = "token_budget_exceeded"
    message = "Daily AI usage limit reached. Upgrade to Pro for unlimited access."


# ── 403 Forbidden ────────────────────────────────────────────────────────────


class AuthorizationError(LingoFlowError):
    http_status = 403
    error_code = "forbidden"
    message = "You do not have permission to perform this action."


class AccountLockedError(AuthorizationError):
    error_code = "account_locked"
    message = "Account is temporarily locked due to too many failed login attempts."


class EmailNotVerifiedError(AuthorizationError):
    error_code = "email_not_verified"
    message = "Please verify your email address before continuing."


class AccountInactiveError(AuthorizationError):
    error_code = "account_inactive"
    message = "This account has been deactivated."


# ── 404 Not Found ────────────────────────────────────────────────────────────


class NotFoundError(LingoFlowError):
    http_status = 404
    error_code = "not_found"
    message = "The requested resource was not found."


class UserNotFoundError(NotFoundError):
    error_code = "user_not_found"
    message = "User not found."


class SessionNotFoundError(NotFoundError):
    error_code = "session_not_found"
    message = "Conversation session not found."


class ScenarioNotFoundError(NotFoundError):
    error_code = "scenario_not_found"
    message = "Conversation scenario not found."


# ── 409 Conflict ─────────────────────────────────────────────────────────────


class ConflictError(LingoFlowError):
    http_status = 409
    error_code = "conflict"
    message = "A conflict occurred with an existing resource."


class EmailAlreadyExistsError(ConflictError):
    error_code = "email_already_exists"
    message = "An account with this email address already exists."


# ── 410 Gone ─────────────────────────────────────────────────────────────────


class ResourceExpiredError(LingoFlowError):
    http_status = 410
    error_code = "resource_expired"
    message = "This resource has expired."


class VerificationTokenExpiredError(ResourceExpiredError):
    error_code = "verification_token_expired"
    message = "The email verification link has expired. Please request a new one."


class ResetTokenExpiredError(ResourceExpiredError):
    error_code = "reset_token_expired"
    message = "The password reset link has expired. Please request a new one."


class RefreshTokenReuseDetectedError(AuthenticationError):
    error_code = "refresh_token_reuse_detected"
    message = "Session security issue detected. Please log in again."


class SessionRevokedError(AuthenticationError):
    error_code = "session_revoked"
    message = "This session has been revoked. Please log in again."


class EmailAlreadyVerifiedError(ConflictError):
    error_code = "email_already_verified"
    message = "This email address is already verified."


class PasswordResetInvalidError(BadRequestError):
    error_code = "password_reset_invalid"
    message = "The password reset token is invalid."


class VerificationTokenInvalidError(BadRequestError):
    error_code = "verification_token_invalid"
    message = "The email verification token is invalid."


class RoleRequiredError(AuthorizationError):
    error_code = "role_required"
    message = "A required role is missing for this action."


# ── 422 Unprocessable ────────────────────────────────────────────────────────


class ValidationError(LingoFlowError):
    http_status = 422
    error_code = "validation_error"
    message = "The request data is invalid."


# ── 429 Too Many Requests ────────────────────────────────────────────────────


class RateLimitError(LingoFlowError):
    http_status = 429
    error_code = "rate_limit_exceeded"
    message = "Too many requests. Please slow down."


# ── 500 Internal Server Error ────────────────────────────────────────────────


class InternalError(LingoFlowError):
    http_status = 500
    error_code = "internal_error"
    message = "An internal error occurred."


# ── 502 Bad Gateway (AI / External Services) ─────────────────────────────────


class AIProviderError(LingoFlowError):
    http_status = 502
    error_code = "ai_provider_error"
    message = "The AI service is temporarily unavailable."


class AIProviderAllFailedError(AIProviderError):
    error_code = "ai_all_providers_failed"
    message = "All AI providers failed. Please try again later."


class STTProviderError(LingoFlowException):
    http_status = 502
    error_code = "stt_provider_error"
    message = "Speech recognition service is temporarily unavailable."


class TTSProviderError(LingoFlowException):
    http_status = 502
    error_code = "tts_provider_error"
    message = "Text-to-speech service is temporarily unavailable."


# ── 503 Service Unavailable ──────────────────────────────────────────────────


class ServiceUnavailableError(LingoFlowException):
    http_status = 503
    error_code = "service_unavailable"
    message = "Service is temporarily unavailable."


class ActiveSessionExistsError(ConflictError):
    error_code = "active_session_exists"
    message = "You already have an active conversation session."
