"""CSV parsing and validation independent of the HTTP layer."""

import csv
import io
import math
from dataclasses import dataclass
from datetime import date

import numpy as np
from numpy.typing import NDArray


class CSVValidationError(ValueError):
    """Raised when an uploaded returns CSV is malformed or invalid."""


@dataclass(frozen=True)
class ParsedAssetReturns:
    """Asset tickers and daily returns in matching column order."""

    tickers: tuple[str, ...]
    daily_returns: NDArray[np.float64]


def parse_daily_returns_csv(
    content: bytes,
    *,
    max_assets: int,
    max_observations: int,
) -> ParsedAssetReturns:
    """Parse a CSV of daily asset returns and validate its content.

    A single optional ``date`` or ``datetime`` column is ignored. An unnamed
    first column is accepted as a date index only when all its values are ISO
    dates. One leading observation with all asset values empty is discarded;
    all other missing, non-numeric, or non-finite asset values are rejected.
    """
    if max_assets < 1 or max_observations < 2:
        raise ValueError(
            "CSV limits must allow at least one asset and two observations."
        )

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CSVValidationError("CSV must be valid UTF-8 text.") from error

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        raw_headers = next(reader)
    except StopIteration as error:
        raise CSVValidationError(
            "CSV must include a header row and observations."
        ) from error
    except csv.Error as error:
        raise CSVValidationError("CSV header is malformed.") from error

    headers = tuple(header.strip() for header in raw_headers)
    if not headers:
        raise CSVValidationError("CSV headers must be non-empty.")

    unnamed_indices = [index for index, header in enumerate(headers) if not header]
    if unnamed_indices and unnamed_indices != [0]:
        raise CSVValidationError("CSV headers must be non-empty.")

    unnamed_date_index = unnamed_indices[0] if unnamed_indices else None
    normalized_headers = [header.casefold() for header in headers if header]
    if len(set(normalized_headers)) != len(normalized_headers):
        raise CSVValidationError("CSV headers and asset tickers must be unique.")

    named_date_indices = [
        index
        for index, header in enumerate(normalized_headers)
        if header in {"date", "datetime"}
    ]
    if len(named_date_indices) + int(unnamed_date_index is not None) > 1:
        raise CSVValidationError("CSV may contain at most one date column.")

    date_index = (
        unnamed_date_index
        if unnamed_date_index is not None
        else (named_date_indices[0] if named_date_indices else None)
    )
    asset_indices = tuple(index for index in range(len(headers)) if index != date_index)
    tickers = tuple(headers[index] for index in asset_indices)
    if not tickers:
        raise CSVValidationError("CSV must contain at least one asset ticker column.")
    if len(tickers) > max_assets:
        raise CSVValidationError(
            f"CSV exceeds the configured limit of {max_assets} assets."
        )

    observations: list[list[float]] = []
    try:
        for row_number, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(headers):
                raise CSVValidationError(
                    f"CSV row {row_number} has an unexpected number of columns."
                )
            if unnamed_date_index is not None:
                try:
                    date.fromisoformat(row[unnamed_date_index].strip())
                except ValueError as error:
                    raise CSVValidationError(
                        "Unnamed first column must contain valid ISO dates."
                    ) from error

            observation: list[float] = []
            for ticker, column_index in zip(tickers, asset_indices, strict=True):
                raw_value = row[column_index].strip()
                if not raw_value:
                    observation.append(float("nan"))
                    continue
                try:
                    value = float(raw_value)
                except ValueError as error:
                    raise CSVValidationError(
                        f"Asset column '{ticker}' contains a non-numeric value."
                    ) from error
                if not math.isfinite(value):
                    raise CSVValidationError(
                        f"Asset column '{ticker}' contains a non-finite value."
                    )
                observation.append(value)

            observations.append(observation)
            if len(observations) > max_observations + 1:
                raise CSVValidationError(
                    "CSV exceeds the configured observation limit."
                )
    except csv.Error as error:
        raise CSVValidationError("CSV data is malformed.") from error

    if not observations:
        raise CSVValidationError("CSV must contain at least two observations.")

    values = np.asarray(observations, dtype=np.float64)
    if np.isnan(values[0]).all():
        values = values[1:]
    if np.isnan(values).any():
        raise CSVValidationError(
            "Missing asset returns are allowed only when all asset values are "
            "empty in the first observation."
        )
    if values.shape[0] < 2:
        raise CSVValidationError("At least two asset observations are required.")
    if values.shape[0] > max_observations:
        raise CSVValidationError("CSV exceeds the configured observation limit.")

    return ParsedAssetReturns(tickers=tickers, daily_returns=values)
