
# Project Guidelines

## Project Overview

A REST API for portfolio optimization using historical daily asset returns and Modern Portfolio Theory (Markowitz mean-variance optimization).

The project prioritizes mathematical correctness, simplicity, maintainability, reproducibility, and clear documentation.

## Technology Stack

- Python 3.12
- FastAPI and Uvicorn
- Pandas, NumPy, and SciPy
- Pydantic
- Pytest
- Ruff
- Docker
- GitHub Actions

## Engineering Principles

- Follow Python conventions and PEP 8.
- Use explicit type hints.
- Prefer simple, readable solutions over unnecessary abstractions.
- Maintain clear separation between HTTP handling, data processing, financial calculations, and optimization.
- Keep business logic independent of FastAPI.
- Avoid unnecessary dependencies.
- Do not introduce databases or external services without explicit approval.
- Write code, comments, documentation, and commit messages in English.

## Financial Model

- Use Markowitz mean-variance optimization.
- Maximize expected annualized portfolio return.
- Estimate expected returns using historical arithmetic means.
- Use sample covariance to calculate portfolio volatility.
- Assume 252 trading days per year.
- Interpret risk_level as maximum annualized volatility expressed as a decimal.
- Interpret max_weight as the maximum allocation per asset expressed as a decimal.
- Require a fully invested, long-only portfolio.
- Use SciPy SLSQP for constrained optimization.
- Determine minimum achievable volatility before maximizing returns.
- Independently validate optimization results.
- Distinguish mathematical infeasibility from numerical solver failures.
- Document all financial assumptions and numerical tolerances.

## API Contract

POST /optimize-portfolio

Content-Type: multipart/form-data

Required parameters:
- file: CSV containing daily asset returns.
- risk_level: maximum annualized volatility.
- max_weight: maximum allocation per asset.

Successful responses must follow this structure:

```json
{
  "optimal_portfolio": {
    "TICKER": 0.15
  }
}
```

Include all input asset tickers in the response, including assets with zero allocation.

Do not modify the successful response contract without approval.

## Testing

- Use Pytest for unit and integration tests.
- Test mathematical calculations independently of the API.
- Cover valid inputs, invalid inputs, and edge cases.
- Include deterministic test cases with known mathematical solutions.
- Verify portfolio weights, allocation limits, and risk constraints.
- Use explicit numerical tolerances for floating-point comparisons.
- Mock solver failures when testing error handling.
- Run relevant tests and Ruff checks before completing an issue.

## Security

- Validate all user inputs.
- Enforce configurable upload and computational limits.
- Reject non-finite numerical values.
- Do not permanently store uploaded CSV files.
- Do not log uploaded financial data.
- Never commit credentials or secrets.
- Run Docker containers as a non-root user.
- Do not publish assessment-provided datasets without authorization.

## Development Workflow

- Work on one GitHub issue at a time.
- Review requirements and acceptance criteria before implementation.
- Request clarification when requirements are ambiguous.
- Keep changes focused on the current issue.
- Include relevant automated tests with every implementation.
- Update documentation when behavior changes.
- Report implementation details, test results, assumptions, and known limitations.
- Do not commit, push, or merge changes without explicit approval.

## Definition of Done

- Acceptance criteria are satisfied.
- Relevant automated tests pass.
- Linting and formatting checks pass.
- Documentation is updated.
- No unrelated changes are introduced.
- Mathematical and technical limitations are documented.
- Implementation is ready for human review.
