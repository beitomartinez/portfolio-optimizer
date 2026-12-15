"""Integration tests for the portfolio optimization API."""

import pytest
from fastapi.testclient import TestClient
from httpx import Response

import portfolio_optimizer.api.routes.portfolio as portfolio_route
from portfolio_optimizer.config import Settings
from portfolio_optimizer.main import app
from portfolio_optimizer.services.optimization import OptimizationSolverError

client = TestClient(app)

VALID_CSV = (
    b"Date,AAA,BBB,CCC\n"
    b"2026-01-01,, ,\n"
    b"2026-01-02,0,0.03,0.01\n"
    b"2026-01-03,0,0.02,0.01\n"
    b"2026-01-04,0,0.04,0.01\n"
    b"2026-01-05,0,0.03,0.01\n"
)


def post_csv(
    content: bytes = VALID_CSV,
    *,
    risk_level: str = "10",
    max_weight: str = "0.6",
) -> Response:
    return client.post(
        "/optimize-portfolio",
        data={"risk_level": risk_level, "max_weight": max_weight},
        files={"file": ("returns.csv", content, "text/csv")},
    )


def test_endpoint_returns_all_tickers_and_valid_allocations() -> None:
    response = post_csv()

    assert response.status_code == 200
    allocations = response.json()["optimal_portfolio"]
    assert set(allocations) == {"AAA", "BBB", "CCC"}
    assert allocations["AAA"] == pytest.approx(0.0, abs=1e-8)
    assert sum(allocations.values()) == pytest.approx(1.0, abs=1e-8)
    assert all(0 <= weight <= 0.6 + 1e-8 for weight in allocations.values())


@pytest.mark.parametrize(
    "content",
    [
        b"AAA,BBB\n0.01,0.02\n0.03\n",
        b"AAA,aaa\n0.01,0.02\n0.03,0.04\n",
        b"AAA,BBB\n0.01,unknown\n0.03,0.04\n",
        b"AAA,BBB\n0.01,inf\n0.03,0.04\n",
        b"AAA,BBB\n0.01,0.02\n,0.04\n",
        b"AAA,BBB\n0.01,0.02\n",
    ],
)
def test_endpoint_returns_422_for_invalid_csv(content: bytes) -> None:
    response = post_csv(content)

    assert response.status_code == 422
    assert response.json()["detail"]


@pytest.mark.parametrize(
    ("risk_level", "max_weight"),
    [
        ("-0.1", "0.6"),
        ("nan", "0.6"),
        ("inf", "0.6"),
        ("0.1", "0"),
        ("0.1", "1.1"),
        ("0.1", "nan"),
        ("0.1", "inf"),
    ],
)
def test_endpoint_returns_422_for_invalid_parameters(
    risk_level: str, max_weight: str
) -> None:
    response = post_csv(risk_level=risk_level, max_weight=max_weight)

    assert response.status_code == 422


def test_endpoint_returns_422_for_infeasible_allocation() -> None:
    response = post_csv(max_weight="0.3")

    assert response.status_code == 422
    assert "infeasible" in response.json()["detail"].lower()


def test_endpoint_returns_413_for_oversized_upload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        portfolio_route,
        "settings",
        Settings(max_upload_bytes=8, max_assets=10, max_observations=100),
    )

    response = post_csv()

    assert response.status_code == 413
    assert "size" in response.json()["detail"].lower()


def test_solver_failure_returns_generic_500_without_internal_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_solver(*args: object, **kwargs: object) -> None:
        raise OptimizationSolverError("private solver internals")

    monkeypatch.setattr(portfolio_route, "optimize_portfolio", fail_solver)

    response = post_csv()

    assert response.status_code == 500
    assert response.json()["detail"] == "Portfolio optimization failed."
    assert "private solver internals" not in response.text


def test_openapi_documents_multipart_endpoint_and_error_codes() -> None:
    docs_response = client.get("/docs")
    schema_response = client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert schema_response.status_code == 200
    operation = schema_response.json()["paths"]["/optimize-portfolio"]["post"]
    assert "multipart/form-data" in operation["requestBody"]["content"]
    assert {"200", "413", "422", "500"}.issubset(operation["responses"])
    assert "application/json" in operation["responses"]["413"]["content"]
    assert "application/json" in operation["responses"]["422"]["content"]
    assert "application/json" in operation["responses"]["500"]["content"]


def test_uploaded_financial_values_are_not_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    sensitive_value = b"0.987654321"
    content = b"AAA,BBB\n" + sensitive_value + b",0.01\n0.02,0.03\n"

    post_csv(content)

    assert sensitive_value.decode() not in caplog.text
