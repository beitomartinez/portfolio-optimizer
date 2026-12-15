"""API response schemas for portfolio optimization."""

from pydantic import BaseModel, Field


class PortfolioOptimizationResponse(BaseModel):
    """Successful portfolio optimization response."""

    optimal_portfolio: dict[str, float] = Field(
        description="Allocation weight for each input asset ticker."
    )


class APIErrorResponse(BaseModel):
    """Error response with either a concise message or validation details."""

    detail: str | list[dict[str, object]]
