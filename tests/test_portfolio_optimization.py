"""Deterministic tests for constrained Markowitz portfolio optimization."""

import numpy as np
import pytest
from scipy.optimize import OptimizeResult

import portfolio_optimizer.services.optimization as optimization
from portfolio_optimizer.services.analytics import portfolio_volatility
from portfolio_optimizer.services.optimization import (
    InfeasiblePortfolioError,
    OptimizationSolverError,
    optimize_portfolio,
)


def test_optimizer_finds_analytical_highest_return_allocation() -> None:
    daily_returns = np.array([[0.00, 0.01], [0.00, 0.03], [0.00, 0.02], [0.00, 0.04]])

    result = optimize_portfolio(daily_returns, risk_level=10.0, max_weight=0.6)

    np.testing.assert_allclose(result.weights, [0.4, 0.6], atol=1e-7, rtol=0.0)
    assert result.expected_return == pytest.approx(0.025 * 252 * 0.6, abs=1e-7)
    assert result.volatility < 10.0


def test_optimizer_diversifies_perfectly_offsetting_assets_to_zero_risk() -> None:
    daily_returns = np.array([[0.00, 0.02], [0.02, 0.00], [0.00, 0.02], [0.02, 0.00]])

    result = optimize_portfolio(daily_returns, risk_level=0.0, max_weight=1.0)

    np.testing.assert_allclose(result.weights, [0.5, 0.5], atol=1e-7, rtol=0.0)
    assert result.minimum_volatility == pytest.approx(0.0, abs=1e-8)
    assert result.volatility == pytest.approx(0.0, abs=1e-8)


def test_optimizer_enforces_binding_risk_limit_analytically() -> None:
    safe_returns = np.array([-0.001, 0.001, -0.001, 0.001])
    daily_returns = np.column_stack((safe_returns, 1.5 * safe_returns + 0.01))
    safe_volatility = float(np.sqrt(np.var(safe_returns, ddof=1) * 252))
    risk_level = 1.25 * safe_volatility

    result = optimize_portfolio(daily_returns, risk_level=risk_level, max_weight=1.0)

    np.testing.assert_allclose(result.weights, [0.5, 0.5], atol=1e-6, rtol=0.0)
    assert result.volatility == pytest.approx(risk_level, abs=1e-7)


def test_optimizer_handles_perfectly_correlated_assets() -> None:
    first_asset = np.array([-0.01, 0.01, -0.01, 0.01])
    daily_returns = np.column_stack((first_asset, first_asset + 0.005))

    result = optimize_portfolio(daily_returns, risk_level=10.0, max_weight=0.6)

    np.testing.assert_allclose(result.weights, [0.4, 0.6], atol=1e-7, rtol=0.0)
    assert result.volatility == pytest.approx(
        portfolio_volatility(
            [1.0, 0.0], optimization.annualized_sample_covariance(daily_returns)
        ),
        abs=1e-8,
    )


def test_optimizer_raises_for_infeasible_allocation_cap() -> None:
    daily_returns = np.array([[0.0, 0.01], [0.01, 0.02]])

    with pytest.raises(InfeasiblePortfolioError, match="asset count"):
        optimize_portfolio(daily_returns, risk_level=1.0, max_weight=0.4)


def test_optimizer_raises_when_risk_is_below_minimum_volatility() -> None:
    common_returns = np.array([[-0.01, -0.01], [0.01, 0.01], [-0.01, -0.01]])

    with pytest.raises(InfeasiblePortfolioError, match="minimum achievable"):
        optimize_portfolio(common_returns, risk_level=0.1, max_weight=1.0)


def test_optimizer_distinguishes_solver_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed_minimize(*args: object, **kwargs: object) -> OptimizeResult:
        return OptimizeResult(
            success=False, message="iteration limit", x=np.array([0.5, 0.5])
        )

    monkeypatch.setattr(optimization, "minimize", failed_minimize)
    daily_returns = np.array([[0.0, 0.01], [0.01, 0.02]])

    with pytest.raises(OptimizationSolverError, match="iteration limit"):
        optimize_portfolio(daily_returns, risk_level=1.0, max_weight=1.0)


def test_optimizer_independently_rejects_invalid_solver_weights(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    results = iter(
        [
            OptimizeResult(success=True, message="ok", x=np.array([0.5, 0.5])),
            OptimizeResult(success=True, message="ok", x=np.array([1.1, -0.1])),
        ]
    )

    def next_result(*args: object, **kwargs: object) -> OptimizeResult:
        return next(results)

    monkeypatch.setattr(optimization, "minimize", next_result)
    daily_returns = np.array([[0.0, 0.01], [0.01, 0.02], [0.0, 0.03]])

    with pytest.raises(OptimizationSolverError, match="allocation bounds"):
        optimize_portfolio(daily_returns, risk_level=10.0, max_weight=1.0)


def test_optimizer_independently_rejects_solver_risk_breach(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    results = iter(
        [
            OptimizeResult(success=True, message="ok", x=np.array([1.0, 0.0])),
            OptimizeResult(success=True, message="ok", x=np.array([0.0, 1.0])),
        ]
    )

    def next_result(*args: object, **kwargs: object) -> OptimizeResult:
        return next(results)

    monkeypatch.setattr(optimization, "minimize", next_result)
    safe_returns = np.array([-0.001, 0.001, -0.001, 0.001])
    daily_returns = np.column_stack((safe_returns, 1.5 * safe_returns + 0.01))

    with pytest.raises(OptimizationSolverError, match="exceed the risk limit"):
        optimize_portfolio(daily_returns, risk_level=0.02, max_weight=1.0)
