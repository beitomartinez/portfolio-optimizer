"""Deterministic tests for portfolio return and risk calculations."""

import numpy as np
import pytest

from portfolio_optimizer.services.analytics import (
    annualized_expected_returns,
    annualized_sample_covariance,
    portfolio_expected_return,
    portfolio_volatility,
)


def test_annualized_expected_returns_use_daily_arithmetic_means() -> None:
    daily_returns = np.array(
        [[0.01, 0.03], [0.03, 0.05], [0.05, 0.07]], dtype=np.float64
    )

    actual = annualized_expected_returns(daily_returns)

    np.testing.assert_allclose(actual, [7.56, 12.60], rtol=0.0, atol=1e-12)


def test_annualized_covariance_uses_sample_covariance_and_252_days() -> None:
    daily_returns = np.array([[-0.1, -0.2], [0.0, 0.0], [0.1, 0.2]])

    actual = annualized_sample_covariance(daily_returns)

    np.testing.assert_allclose(
        actual, [[2.52, 5.04], [5.04, 10.08]], rtol=0.0, atol=1e-12
    )


def test_portfolio_expected_return_is_weighted_sum() -> None:
    actual = portfolio_expected_return([0.25, 0.75], [0.10, 0.20])

    assert actual == pytest.approx(0.175)


def test_portfolio_volatility_uses_annualized_covariance() -> None:
    covariance = np.array([[0.04, 0.01], [0.01, 0.09]])

    actual = portfolio_volatility([0.5, 0.5], covariance)

    assert actual == pytest.approx(np.sqrt(0.0375))


def test_annualized_covariance_supports_a_single_asset() -> None:
    actual = annualized_sample_covariance([0.01, 0.03, 0.05])

    np.testing.assert_allclose([[actual[0, 0]]], [[0.1008]], rtol=0.0, atol=1e-12)


@pytest.mark.parametrize(
    "daily_returns",
    [np.array([[0.01], [np.nan]]), np.array([[0.01, 0.02]])],
)
def test_return_estimation_rejects_non_finite_or_insufficient_data(
    daily_returns: np.ndarray,
) -> None:
    with pytest.raises(ValueError):
        annualized_expected_returns(daily_returns)
