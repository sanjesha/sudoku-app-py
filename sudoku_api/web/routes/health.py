"""Public health checks (no token needed)."""

from datetime import UTC, datetime

from fastapi import APIRouter

from sudoku_api.web.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", timestamp=datetime.now(UTC))


@router.get("/actuator/health")
def actuator_health() -> dict[str, str]:
    """Kept so anything that probed the Spring Boot actuator still works."""
    return {"status": "UP"}
