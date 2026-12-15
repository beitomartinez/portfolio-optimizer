"""Health check route."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["health"])
def get_health() -> dict[str, str]:
    """Return the service health status."""
    return {"status": "ok"}
