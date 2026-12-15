"""FastAPI application entry point."""

from fastapi import FastAPI

from portfolio_optimizer.api.routes.health import router as health_router
from portfolio_optimizer.api.routes.portfolio import router as portfolio_router

app = FastAPI(
    title="Portfolio Optimizer API",
    description="REST API for portfolio optimization.",
    version="0.1.0",
)
app.include_router(health_router)
app.include_router(portfolio_router)
