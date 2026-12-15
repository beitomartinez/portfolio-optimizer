# Portfolio Optimizer

A REST API that estimates portfolio allocations from historical daily asset returns using Markowitz mean-variance optimization.

## Technology and architecture

- Python 3.12, FastAPI, and Uvicorn provide the HTTP API and interactive OpenAPI documentation.
- Pandas, NumPy, and SciPy implement data handling and portfolio analytics.
- Pydantic and a dedicated CSV service validate request data.
- The `src/portfolio_optimizer` package separates API routes, schemas, services, and application setup. Financial calculations and CSV parsing remain independent of FastAPI.
- Pytest and Ruff provide automated tests, linting, and formatting checks. Docker packages the application; GitHub Actions runs quality checks and validates multi-architecture image builds.

## Mathematical model

Markowitz mean-variance optimization provides a transparent way to balance expected return against portfolio risk using historical returns and explicit allocation constraints. It fits this service's inputs and constraints while keeping the model understandable and independently testable. Its estimates are historical and should not be interpreted as forecasts or investment advice.

For each asset, expected annual return is the arithmetic average daily return multiplied by 252 trading days. Annualized covariance is the sample covariance matrix of daily returns (`ddof=1`) multiplied by 252. For portfolio weights `w`, expected annual return is `w.T @ expected_returns`, and annualized volatility is `sqrt(w.T @ annualized_covariance @ w)`.

The optimizer uses SciPy SLSQP in two stages: it first finds a minimum-volatility allocation under the allocation constraints, then maximizes expected return subject to the requested risk limit. Portfolios must be fully invested, long-only, and each asset's weight must not exceed `max_weight`. The optimizer independently validates its output and distinguishes infeasible constraints from numerical solver failures.

Numerical tolerances are explicit: allocation sum and bounds may differ by at most `1e-8`; annualized volatility may exceed `risk_level` by at most `1e-8`; SLSQP uses `ftol=1e-12` and up to 1,000 iterations. A negative portfolio variance caused by roundoff is treated as zero only when it is no less than `-1e-12` in annualized variance units.

The model assumes historical returns are representative of future returns, uses arithmetic means and sample covariance, and assumes 252 trading days per year. Estimates can be unstable, especially for short histories. It excludes short selling, a risk-free asset, transaction costs, rebalancing, and forward-looking estimates.

## Local setup with Conda

Create and activate a Python 3.12 environment, then install the pinned development dependencies. `requirements-dev.lock` includes the runtime lock as well as test and lint tools.

```bash
conda create --name portfolio-optimizer python=3.12
conda activate portfolio-optimizer
python -m pip install -r requirements-dev.lock
```

Run the API from the repository root:

```bash
python -m uvicorn portfolio_optimizer.main:app --app-dir src --reload
```

The `--app-dir src` option makes the src-based package importable when starting the app from the repository root. The server listens on `127.0.0.1:8000`. Health is available at <http://127.0.0.1:8000/health>, Swagger UI at <http://127.0.0.1:8000/docs>, and the OpenAPI schema at <http://127.0.0.1:8000/openapi.json>.

## API and input validation

`POST /optimize-portfolio` accepts `multipart/form-data` with:

| Parameter | Description |
| --- | --- |
| `file` | CSV of historical daily arithmetic asset returns. Each asset is a column. One optional `date` or `datetime` column is ignored; an unnamed first column is also accepted as a date index when it contains ISO dates. |
| `risk_level` | Maximum annualized portfolio volatility, as a finite non-negative decimal. |
| `max_weight` | Maximum per-asset allocation, greater than zero and no greater than one. |

CSV asset headers must be non-empty and unique. An unnamed column is allowed only in the first position as an ISO date index; unnamed asset columns are rejected. Values must be finite numbers. One leading observation with all asset returns blank is allowed and excluded; all other missing asset values are rejected. The parser enforces asset and observation limits, and the API enforces the upload size limit. Uploaded data is processed in memory for the request, is not logged, and is not permanently stored.

A successful response includes every input ticker, including assets assigned zero weight:

```json
{
  "optimal_portfolio": {
    "AAA": 0.6,
    "BBB": 0.4
  }
}
```

Invalid files or parameters and mathematically infeasible portfolios return HTTP 422. Oversized uploads return HTTP 413. Numerical solver failures return a generic HTTP 500 response without exposing solver details. OpenAPI describes the endpoint and its responses in `/docs`.

Resource limits can be configured before startup using positive integer environment variables:

- `PORTFOLIO_OPTIMIZER_MAX_UPLOAD_BYTES` (default: 10 MiB)
- `PORTFOLIO_OPTIMIZER_MAX_ASSETS` (default: 100)
- `PORTFOLIO_OPTIMIZER_MAX_OBSERVATIONS` (default: 10,000)

The API listener port is configured with `PORT` (default: `8000`).

## Docker

The image uses Python 3.12 slim, installs exact versions from `requirements.lock`, and runs as an unprivileged user. The same Dockerfile supports Linux AMD64 and ARM64.

Build and run it from the repository root:

```bash
docker build -t portfolio-optimizer .
docker run --rm -p 8000:8000 -e PORT=8000 portfolio-optimizer
```

To use a different host and container port, for example 8080:

```bash
docker run --rm -p 8080:8080 -e PORT=8080 portfolio-optimizer
```

The image has a health check that requests `/health` on the configured port. No Conda installation or host Python environment is needed to run the container.

## Synthetic example request

The repository includes [`examples/returns.csv`](examples/returns.csv), a small synthetic dataset intended for local development. With the API running on port 8000, send it with:

```bash
curl --fail-with-body -X POST http://127.0.0.1:8000/optimize-portfolio \
  -F 'file=@examples/returns.csv;type=text/csv' \
  -F 'risk_level=0.1' \
  -F 'max_weight=0.6'
```

## Automated checks

Install the development dependencies as shown above, then run:

```bash
python -m pytest
ruff check .
ruff format --check .
```

GitHub Actions runs these checks and builds the Docker image for both `linux/amd64` and `linux/arm64` on pushes and pull requests targeting `main` or `develop`. The workflow builds without publishing an image.
