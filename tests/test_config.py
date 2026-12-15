"""Tests for environment-configurable API resource limits."""

import pytest

from portfolio_optimizer.config import Settings


def test_settings_read_resource_limits_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PORTFOLIO_OPTIMIZER_MAX_UPLOAD_BYTES", "2048")
    monkeypatch.setenv("PORTFOLIO_OPTIMIZER_MAX_ASSETS", "12")
    monkeypatch.setenv("PORTFOLIO_OPTIMIZER_MAX_OBSERVATIONS", "1500")

    settings = Settings.from_environment()

    assert settings == Settings(
        max_upload_bytes=2048,
        max_assets=12,
        max_observations=1500,
    )


def test_settings_reject_non_positive_resource_limits() -> None:
    with pytest.raises(ValueError, match="max_assets"):
        Settings(max_assets=0)
