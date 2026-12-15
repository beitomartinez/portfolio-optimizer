"""Constrained Markowitz portfolio optimization."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import OptimizeResult, minimize

from portfolio_optimizer.services.analytics import (
    annualized_expected_returns,
    annualized_sample_covariance,
    portfolio_expected_return,
    portfolio_volatility,
)

WEIGHT_TOLERANCE = 1e-8
RISK_TOLERANCE = 1e-8
SLSQP_FTOL = 1e-12
SLSQP_MAX_ITERATIONS = 1000


class InfeasiblePortfolioError(ValueError):
    """Raised when the mathematical portfolio constraints cannot be met."""


class OptimizationSolverError(RuntimeError):
    """Raised when SLSQP fails or returns an invalid optimization result."""


@dataclass(frozen=True)
class PortfolioOptimizationResult:
    """Optimized weights and annualized portfolio statistics."""

    weights: NDArray[np.float64]
    expected_return: float
    volatility: float
    minimum_volatility: float


def optimize_portfolio(
    daily_returns: ArrayLike,
    *,
    risk_level: float,
    max_weight: float,
) -> PortfolioOptimizationResult:
    """Maximize expected return under long-only allocation and risk limits.

    The service uses annualized arithmetic mean returns and sample covariance.
    It first minimizes variance under allocation constraints, then maximizes
    expected return from that feasible starting portfolio subject to the risk
    limit.
    """
    returns = annualized_expected_returns(daily_returns)
    covariance = annualized_sample_covariance(daily_returns)
    risk_limit = _finite_scalar(risk_level, "risk_level")
    weight_limit = _finite_scalar(max_weight, "max_weight")
    asset_count = returns.size

    if risk_limit < 0:
        raise ValueError("risk_level must be non-negative.")
    if not 0 < weight_limit <= 1:
        raise ValueError("max_weight must be greater than 0 and at most 1.")
    if asset_count * weight_limit < 1:
        raise InfeasiblePortfolioError(
            "Allocation constraints are infeasible: asset count multiplied by "
            "max_weight must be at least 1."
        )

    equality_constraint = {
        "type": "eq",
        "fun": lambda weights: float(np.sum(weights) - 1.0),
        "jac": lambda weights: np.ones_like(weights),
    }
    allocation_constraints = [equality_constraint]
    bounds = [(0.0, weight_limit)] * asset_count
    initial_weights = np.full(asset_count, 1.0 / asset_count, dtype=np.float64)

    def variance_objective(weights: NDArray[np.float64]) -> float:
        return float(weights @ covariance @ weights)

    def variance_gradient(weights: NDArray[np.float64]) -> NDArray[np.float64]:
        return 2.0 * covariance @ weights

    minimum_result = _run_slsqp(
        "minimum-variance",
        variance_objective,
        initial_weights,
        bounds,
        allocation_constraints,
        variance_gradient,
    )
    minimum_weights = _validated_allocation(minimum_result.x, weight_limit, asset_count)
    minimum_volatility = portfolio_volatility(minimum_weights, covariance)

    if minimum_volatility > risk_limit + RISK_TOLERANCE:
        raise InfeasiblePortfolioError(
            "Risk constraint is infeasible: the requested risk_level is below "
            "the minimum achievable annualized volatility."
        )

    risk_constraint = {
        "type": "ineq",
        "fun": lambda weights: float(risk_limit**2 - weights @ covariance @ weights),
        "jac": lambda weights: -2.0 * covariance @ weights,
    }

    def return_objective(weights: NDArray[np.float64]) -> float:
        return -portfolio_expected_return(weights, returns)

    def return_gradient(weights: NDArray[np.float64]) -> NDArray[np.float64]:
        return -returns

    final_result = _run_slsqp(
        "maximum-return",
        return_objective,
        minimum_weights,
        bounds,
        [*allocation_constraints, risk_constraint],
        return_gradient,
    )
    final_weights = _validated_allocation(final_result.x, weight_limit, asset_count)
    final_return = portfolio_expected_return(final_weights, returns)
    final_volatility = portfolio_volatility(final_weights, covariance)

    if final_volatility > risk_limit + RISK_TOLERANCE:
        raise OptimizationSolverError(
            "Maximum-return solver returned weights that exceed the risk limit."
        )

    return PortfolioOptimizationResult(
        weights=final_weights.copy(),
        expected_return=final_return,
        volatility=final_volatility,
        minimum_volatility=minimum_volatility,
    )


def _run_slsqp(
    stage: str,
    objective: Callable[[NDArray[np.float64]], float],
    initial_weights: NDArray[np.float64],
    bounds: list[tuple[float, float]],
    constraints: list[dict[str, object]],
    gradient: Callable[[NDArray[np.float64]], NDArray[np.float64]],
) -> OptimizeResult:
    try:
        result = minimize(
            objective,
            initial_weights,
            method="SLSQP",
            jac=gradient,
            bounds=bounds,
            constraints=constraints,
            options={"ftol": SLSQP_FTOL, "maxiter": SLSQP_MAX_ITERATIONS},
        )
    except Exception as error:
        raise OptimizationSolverError(
            f"The {stage} solver raised an error: {error}"
        ) from error

    if not result.success:
        raise OptimizationSolverError(f"The {stage} solver failed: {result.message}")
    if not hasattr(result, "x") or result.x is None:
        raise OptimizationSolverError(
            f"The {stage} solver did not return portfolio weights."
        )
    return result


def _validated_allocation(
    weights: ArrayLike, max_weight: float, asset_count: int
) -> NDArray[np.float64]:
    try:
        values = np.asarray(weights, dtype=np.float64)
    except (TypeError, ValueError) as error:
        raise OptimizationSolverError(
            "The solver returned non-numeric weights."
        ) from error

    if values.shape != (asset_count,) or not np.isfinite(values).all():
        raise OptimizationSolverError("The solver returned invalid portfolio weights.")
    if not np.isclose(np.sum(values), 1.0, rtol=0.0, atol=WEIGHT_TOLERANCE):
        raise OptimizationSolverError(
            "The solver returned weights that do not sum to 1 within tolerance."
        )
    if np.any(values < -WEIGHT_TOLERANCE) or np.any(
        values > max_weight + WEIGHT_TOLERANCE
    ):
        raise OptimizationSolverError(
            "The solver returned weights outside the allocation bounds."
        )
    return values


def _finite_scalar(value: float, name: str) -> float:
    try:
        scalar = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be a finite number.") from error
    if not np.isfinite(scalar):
        raise ValueError(f"{name} must be a finite number.")
    return scalar
