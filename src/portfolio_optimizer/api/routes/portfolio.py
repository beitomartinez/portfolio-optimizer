"""Portfolio optimization HTTP endpoint."""

import math
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from portfolio_optimizer.config import Settings, settings
from portfolio_optimizer.schemas.portfolio import (
    APIErrorResponse,
    PortfolioOptimizationResponse,
)
from portfolio_optimizer.services.csv_parser import (
    CSVValidationError,
    parse_daily_returns_csv,
)
from portfolio_optimizer.services.optimization import (
    InfeasiblePortfolioError,
    OptimizationSolverError,
    optimize_portfolio,
)

router = APIRouter()


@router.post(
    "/optimize-portfolio",
    response_model=PortfolioOptimizationResponse,
    tags=["portfolio"],
    summary="Optimize a portfolio from daily asset returns",
    description=(
        "Upload historical daily asset returns as CSV and maximize annualized "
        "expected portfolio return subject to allocation and volatility limits. "
        "CSV headers must contain unique, non-empty asset tickers and may "
        "include one `date` or `datetime` column, or an unnamed first column "
        "containing ISO dates as the date index."
    ),
    responses={
        413: {
            "model": APIErrorResponse,
            "description": "Uploaded CSV exceeds the configured size limit.",
        },
        422: {
            "model": APIErrorResponse,
            "description": "Invalid CSV, parameters, or infeasible constraints.",
        },
        500: {
            "model": APIErrorResponse,
            "description": "Portfolio optimization solver failed.",
        },
    },
)
async def post_optimize_portfolio(
    file: Annotated[
        UploadFile,
        File(description="CSV of historical daily asset returns."),
    ],
    risk_level: Annotated[
        float,
        Form(
            ge=0.0,
            description="Maximum annualized portfolio volatility as a decimal.",
        ),
    ],
    max_weight: Annotated[
        float,
        Form(
            gt=0.0,
            le=1.0,
            description="Maximum allocation per asset as a decimal.",
        ),
    ],
) -> PortfolioOptimizationResponse:
    """Validate an uploaded CSV, optimize, and return ticker allocations."""
    if not math.isfinite(risk_level) or risk_level < 0:
        raise HTTPException(
            status_code=422,
            detail="risk_level must be finite and non-negative.",
        )
    if not math.isfinite(max_weight) or not 0 < max_weight <= 1:
        raise HTTPException(
            status_code=422,
            detail="max_weight must be finite, greater than 0, and at most 1.",
        )

    request_settings: Settings = settings
    try:
        content = await file.read(request_settings.max_upload_bytes + 1)
    finally:
        await file.close()
    if len(content) > request_settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail="Uploaded CSV exceeds the configured maximum size.",
        )

    try:
        parsed_returns = parse_daily_returns_csv(
            content,
            max_assets=request_settings.max_assets,
            max_observations=request_settings.max_observations,
        )
    except CSVValidationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    try:
        result = optimize_portfolio(
            parsed_returns.daily_returns,
            risk_level=risk_level,
            max_weight=max_weight,
        )
    except InfeasiblePortfolioError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except OptimizationSolverError as error:
        raise HTTPException(
            status_code=500,
            detail="Portfolio optimization failed.",
        ) from error

    allocations = {
        ticker: float(weight)
        for ticker, weight in zip(parsed_returns.tickers, result.weights, strict=True)
    }
    return PortfolioOptimizationResponse(optimal_portfolio=allocations)
