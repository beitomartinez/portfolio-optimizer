"""Pure portfolio return and risk calculations."""

import numpy as np
from numpy.typing import ArrayLike, NDArray

TRADING_DAYS_PER_YEAR = 252
VARIANCE_ROUNDOFF_TOLERANCE = 1e-12


def _as_daily_return_matrix(daily_returns: ArrayLike) -> NDArray[np.float64]:
    """Return validated observations-by-assets daily returns."""
    try:
        values = np.asarray(daily_returns, dtype=np.float64)
    except (TypeError, ValueError) as error:
        raise ValueError("Daily returns must be numeric.") from error

    if values.ndim == 1:
        values = values.reshape(-1, 1)
    if values.ndim != 2 or values.shape[1] == 0:
        raise ValueError("Daily returns must contain at least one asset column.")
    if values.shape[0] < 2:
        raise ValueError("At least two daily observations are required.")
    if not np.isfinite(values).all():
        raise ValueError("Daily returns must contain only finite values.")

    return values


def annualized_expected_returns(daily_returns: ArrayLike) -> NDArray[np.float64]:
    """Estimate annualized expected asset returns from daily arithmetic means."""
    values = _as_daily_return_matrix(daily_returns)
    with np.errstate(over="ignore", invalid="ignore"):
        estimates = np.asarray(
            values.mean(axis=0) * TRADING_DAYS_PER_YEAR, dtype=np.float64
        )
    if not np.isfinite(estimates).all():
        raise ValueError("Annualized expected returns must be finite.")
    return estimates


def annualized_sample_covariance(daily_returns: ArrayLike) -> NDArray[np.float64]:
    """Estimate annualized sample covariance from daily asset returns."""
    values = _as_daily_return_matrix(daily_returns)
    covariance = np.cov(values, rowvar=False, ddof=1)
    covariance_matrix = np.asarray(covariance, dtype=np.float64).reshape(
        values.shape[1], values.shape[1]
    )
    with np.errstate(over="ignore", invalid="ignore"):
        estimates = covariance_matrix * TRADING_DAYS_PER_YEAR
    if not np.isfinite(estimates).all():
        raise ValueError("Annualized covariance must be finite.")
    return estimates


def portfolio_expected_return(weights: ArrayLike, expected_returns: ArrayLike) -> float:
    """Calculate portfolio expected return from annualized asset returns."""
    weight_values = _as_vector(weights, "weights")
    return_values = _as_vector(expected_returns, "expected returns")
    if weight_values.shape != return_values.shape:
        raise ValueError("Weights and expected returns must have the same length.")

    result = float(weight_values @ return_values)
    if not np.isfinite(result):
        raise ValueError("Portfolio expected return must be finite.")
    return result


def portfolio_volatility(weights: ArrayLike, covariance: ArrayLike) -> float:
    """Calculate annualized portfolio volatility from an annualized covariance."""
    weight_values = _as_vector(weights, "weights")
    covariance_matrix = np.asarray(covariance, dtype=np.float64)
    if covariance_matrix.shape != (weight_values.size, weight_values.size):
        raise ValueError("Covariance dimensions must match the number of weights.")
    if not np.isfinite(covariance_matrix).all():
        raise ValueError("Covariance must contain only finite values.")

    with np.errstate(over="ignore", invalid="ignore"):
        variance = float(weight_values @ covariance_matrix @ weight_values)
    if not np.isfinite(variance):
        raise ValueError("Portfolio variance must be finite.")
    if variance < -VARIANCE_ROUNDOFF_TOLERANCE:
        raise ValueError("Covariance produces a negative portfolio variance.")
    return float(np.sqrt(max(variance, 0.0)))


def _as_vector(values: ArrayLike, name: str) -> NDArray[np.float64]:
    try:
        vector = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name.capitalize()} must be numeric.") from error
    if vector.ndim != 1 or vector.size == 0:
        raise ValueError(f"{name.capitalize()} must be a non-empty vector.")
    if not np.isfinite(vector).all():
        raise ValueError(f"{name.capitalize()} must contain only finite values.")
    return vector
