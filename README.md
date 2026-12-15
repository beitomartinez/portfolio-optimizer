# Portfolio Optimizer

A REST API for portfolio optimization using historical daily asset returns and
Modern Portfolio Theory.

## Requirements

- Conda
- Python 3.12

## Local development

Create and activate a Conda environment, then install the project and its
development tools in editable mode:

```bash
conda create --name portfolio-optimizer python=3.12
conda activate portfolio-optimizer
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Start the development server from the repository root:

```bash
python -m uvicorn portfolio_optimizer.main:app --reload
```

The health endpoint is available at <http://127.0.0.1:8000/health>. Interactive
Swagger documentation is at <http://127.0.0.1:8000/docs>, and the OpenAPI schema
is at <http://127.0.0.1:8000/openapi.json>.

## Financial model

The portfolio service accepts already parsed daily asset returns with rows as
observations and columns as assets (a one-dimensional series represents one
asset). It estimates annualized expected returns as the arithmetic mean daily
return multiplied by 252, and annualized covariance as the sample covariance of
daily returns (`ddof=1`) multiplied by 252. For weights `w`, expected portfolio
return is `w.T @ expected_returns`, and annualized volatility is
`sqrt(w.T @ annualized_covariance @ w)`.

The optimizer requires weights to sum to 1, be long-only, and not exceed
`max_weight`, which is a decimal allocation fraction. `risk_level` is a maximum
annualized volatility in decimal units. The optimizer first finds the
minimum-volatility portfolio under the allocation constraints, then maximizes
expected annualized return subject to `risk_level`. Both stages use SciPy
SLSQP. Mathematical infeasibility is reported separately from solver failures,
and returned weights and risk are checked independently of the solver's
success flag. Returned weights follow the input asset column order.

Numerical tolerances are explicit: weights may differ from their sum and
allocation bounds by at most `1e-8`; annualized volatility may exceed the risk
limit by at most `1e-8`; SLSQP uses `ftol=1e-12` and a 1,000-iteration limit.
The risk tolerance is in annualized decimal-volatility units. Portfolio
variance values below zero only by floating-point roundoff (at most `1e-12` in
annualized variance units) are treated as zero.

This historical mean-variance model assumes the observed return distribution
is representative of future returns. Arithmetic mean and sample covariance
estimates can be unstable, especially with short histories. The model does not
include a risk-free asset, short selling, transaction costs, rebalancing, or
forward-looking estimates.

## Checks

Run the automated tests and Ruff checks with:

```bash
pytest
ruff check .
ruff format --check .
```
