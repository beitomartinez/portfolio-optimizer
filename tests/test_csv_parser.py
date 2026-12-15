"""Unit tests for CSV parsing without the HTTP layer."""

import numpy as np
import pytest

from portfolio_optimizer.services.csv_parser import (
    CSVValidationError,
    parse_daily_returns_csv,
)


def test_parser_excludes_date_and_drops_one_empty_initial_observation() -> None:
    content = (
        b"Date,AAA,BBB\n2026-01-01,,\n2026-01-02,0.01,0.02\n2026-01-03,0.03,0.04\n"
    )

    result = parse_daily_returns_csv(content, max_assets=2, max_observations=2)

    assert result.tickers == ("AAA", "BBB")
    np.testing.assert_allclose(result.daily_returns, [[0.01, 0.02], [0.03, 0.04]])


def test_parser_accepts_csv_without_date_column() -> None:
    result = parse_daily_returns_csv(
        b"AAA,BBB\n0.01,0.02\n0.03,0.04\n",
        max_assets=2,
        max_observations=2,
    )

    assert result.tickers == ("AAA", "BBB")
    assert result.daily_returns.shape == (2, 2)


def test_parser_accepts_unnamed_first_column_as_date_index() -> None:
    result = parse_daily_returns_csv(
        b",AAA,BBB\n2026-01-01,0.01,0.02\n2026-01-02,0.03,0.04\n",
        max_assets=2,
        max_observations=2,
    )

    assert result.tickers == ("AAA", "BBB")
    np.testing.assert_allclose(result.daily_returns, [[0.01, 0.02], [0.03, 0.04]])


@pytest.mark.parametrize(
    "content",
    [
        b"AAA,aaa\n0.01,0.02\n0.03,0.04\n",
        b"AAA,BBB\n0.01,not-a-number\n0.03,0.04\n",
        b"AAA,BBB\n0.01,inf\n0.03,0.04\n",
        b"AAA,BBB\n0.01,0.02\n,0.04\n",
        b",AAA\nnot-a-date,0.01\n2026-01-02,0.02\n",
        b"AAA,,BBB\n0.01,0.02,0.03\n0.04,0.05,0.06\n",
        b'AAA,BBB\n0.01,"0.02\n',
    ],
)
def test_parser_rejects_duplicate_invalid_or_malformed_data(content: bytes) -> None:
    with pytest.raises(CSVValidationError):
        parse_daily_returns_csv(content, max_assets=2, max_observations=10)


def test_parser_enforces_asset_and_observation_limits() -> None:
    too_many_assets = b"AAA,BBB,CCC\n0.01,0.02,0.03\n0.04,0.05,0.06\n"
    too_many_observations = b"AAA\n0.01\n0.02\n0.03\n"

    with pytest.raises(CSVValidationError, match="assets"):
        parse_daily_returns_csv(too_many_assets, max_assets=2, max_observations=10)
    with pytest.raises(CSVValidationError, match="observation limit"):
        parse_daily_returns_csv(too_many_observations, max_assets=2, max_observations=2)
