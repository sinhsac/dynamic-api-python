from __future__ import annotations

from typing import Any, Dict, Optional


class DynamicApiError(Exception):
    """Typed exception raised by DynamicApiClient on HTTP or transport failures."""

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        details: Optional[Dict[str, Any]] = None,
        retry_after: Optional[int] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details: Dict[str, Any] = details or {}
        self.retry_after = retry_after

    @property
    def is_unauthorized(self) -> bool:
        return self.status_code == 401

    @property
    def is_forbidden(self) -> bool:
        return self.status_code == 403

    @property
    def is_not_found(self) -> bool:
        return self.status_code == 404

    @property
    def is_validation_error(self) -> bool:
        return self.status_code in (400, 422)

    @property
    def is_rate_limited(self) -> bool:
        return self.status_code == 429
