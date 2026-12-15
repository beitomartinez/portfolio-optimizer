"""Environment-configurable API resource limits."""

import os
from dataclasses import dataclass

DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
DEFAULT_MAX_ASSETS = 100
DEFAULT_MAX_OBSERVATIONS = 10_000


@dataclass(frozen=True)
class Settings:
    """Resource limits for uploaded portfolio data."""

    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES
    max_assets: int = DEFAULT_MAX_ASSETS
    max_observations: int = DEFAULT_MAX_OBSERVATIONS

    def __post_init__(self) -> None:
        if self.max_upload_bytes < 1:
            raise ValueError("max_upload_bytes must be positive.")
        if self.max_assets < 1:
            raise ValueError("max_assets must be positive.")
        if self.max_observations < 2:
            raise ValueError("max_observations must be at least 2.")

    @classmethod
    def from_environment(cls) -> "Settings":
        """Create settings from documented environment variables."""
        return cls(
            max_upload_bytes=_positive_int_from_environment(
                "PORTFOLIO_OPTIMIZER_MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD_BYTES
            ),
            max_assets=_positive_int_from_environment(
                "PORTFOLIO_OPTIMIZER_MAX_ASSETS", DEFAULT_MAX_ASSETS
            ),
            max_observations=_positive_int_from_environment(
                "PORTFOLIO_OPTIMIZER_MAX_OBSERVATIONS", DEFAULT_MAX_OBSERVATIONS
            ),
        )


def _positive_int_from_environment(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        value = int(raw_value)
    except ValueError as error:
        raise ValueError(f"{name} must be a positive integer.") from error
    if value < 1:
        raise ValueError(f"{name} must be a positive integer.")
    return value


settings = Settings.from_environment()
