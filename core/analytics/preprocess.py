"""
preprocess.py - DATA PROCESSING module.

Steps applied to every uploaded dataset:
  1. read CSV or Excel
  2. map column names to our standard names (aliases)       -> column mapping
  3. check required columns exist                            -> validation
  4. remove duplicate records
  5. convert dates and numbers; drop rows that cannot be fixed (invalid values)
  6. fill remaining blanks: median for numbers, most common value for text
A report of everything done is returned and shown on the Dataset page.
"""

import re

import pandas as pd

from .schemas import SCHEMAS


class DataValidationError(Exception):
    """Raised when a file cannot be analysed (shown to the user as a friendly message)."""


def _key(name) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def read_file(path: str) -> pd.DataFrame:
    try:
        if str(path).lower().endswith((".xlsx", ".xls")):
            return pd.read_excel(path)
        return pd.read_csv(path)
    except Exception as exc:  # unreadable / corrupted file
        raise DataValidationError(f"Could not read the file: {exc}") from exc


def map_columns(df: pd.DataFrame, dept: str):
    schema = SCHEMAS[dept]
    all_cols = {**schema["required"], **schema["optional"]}
    lookup = {}
    for std, (_, aliases) in all_cols.items():
        for k in [_key(std), *aliases]:
            lookup.setdefault(k, std)
    rename, mapped = {}, []
    for col in df.columns:
        std = lookup.get(_key(col))
        if std and std not in rename.values():
            rename[col] = std
            if col != std:
                mapped.append(f"{col} → {std}")
    df = df.rename(columns=rename)
    missing = [c for c in schema["required"] if c not in df.columns]
    if missing:
        raise DataValidationError(
            "This file is missing required column(s): " + ", ".join(missing)
            + ". Download the sample template on the Datasets page to see the expected format.")
    keep = [c for c in all_cols if c in df.columns]
    return df[keep].copy(), mapped


def quality_score(report, schema, cells_total, cells_missing, rows_after_dedup, columns) -> dict:
    """
    DATA QUALITY SCORE (0-100) for an uploaded file, from four checks:
      completeness  - share of cells that were filled in             (weight 35%)
      validity      - share of rows with usable dates / values / IDs  (weight 25%)
      uniqueness    - share of rows that were not duplicates          (weight 20%)
      coverage      - share of optional columns provided              (weight 20%)
    """
    completeness = 1 - cells_missing / cells_total
    validity = 1 - report.get("invalid_removed", 0) / max(rows_after_dedup, 1)
    uniqueness = 1 - report.get("duplicates_removed", 0) / max(report.get("rows_in", 1), 1)
    optional = list(schema["optional"])
    coverage = (sum(1 for c in optional if c in columns) / len(optional)) if optional else 1.0
    parts = {"completeness": completeness, "validity": validity, "uniqueness": uniqueness, "coverage": coverage}
    weights = {"completeness": 0.35, "validity": 0.25, "uniqueness": 0.20, "coverage": 0.20}
    score = round(100 * sum(max(0.0, parts[k]) * w for k, w in weights.items()), 1)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D"
    issues = []
    if completeness < 0.99:
        issues.append(f"{cells_missing} blank or unreadable cells ({(1 - completeness) * 100:.1f}% of all cells)")
    if report.get("duplicates_removed"):
        issues.append(f"{report['duplicates_removed']} duplicate records")
    if report.get("invalid_removed"):
        issues.append(f"{report['invalid_removed']} rows with invalid dates, negative values or missing IDs")
    missing_opt = [c for c in optional if c not in columns]
    if missing_opt:
        issues.append("Optional columns not provided: " + ", ".join(missing_opt))
    return {"score": score, "grade": grade, "issues": issues,
            "parts": {k: round(v * 100, 1) for k, v in parts.items()}}


def clean(df: pd.DataFrame, dept: str):
    schema = SCHEMAS[dept]
    types = {c: t for c, (t, _) in {**schema["required"], **schema["optional"]}.items()}
    report = {"rows_in": int(len(df))}

    df, report["columns_mapped"] = map_columns(df, dept)

    id_col = next((c for c in df.columns if types[c] == "id"), None)
    before = len(df)
    df = df.drop_duplicates(subset=[id_col] if id_col else None)
    report["duplicates_removed"] = before - len(df)
    rows_after_dedup = len(df)

    invalid = 0
    for col in df.columns:
        t = types[col]
        if t == "date":
            df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=False)
            bad = df[col].isna()
            invalid += int(bad.sum())
            df = df[~bad]
        elif t == "num":
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(r"[,₹$\s]", "", regex=True), errors="coerce")

    cells_total = int(df.shape[0] * df.shape[1]) or 1
    cells_missing = int(df.isna().sum().sum())          # blanks + values that could not be converted

    missing_filled = 0
    for col in df.columns:
        n_missing = int(df[col].isna().sum())
        if not n_missing:
            continue
        if col in schema["required"] and types[col] in ("cat", "id"):
            df = df[df[col].notna()]              # cannot guess a missing ID / key category -> drop
            invalid += n_missing
        elif types[col] == "num":
            df[col] = df[col].fillna(df[col].median())
            missing_filled += n_missing
        else:
            mode = df[col].mode()
            df[col] = df[col].fillna(mode.iloc[0] if len(mode) else "Unknown")
            missing_filled += n_missing

    # business rule: money and quantities cannot be negative
    for col in ("Amount", "Sales", "UnitsSold", "StockOnHand", "MonthlyIncome"):
        if col in df.columns:
            bad = df[col] < 0
            invalid += int(bad.sum())
            df = df[~bad]

    report.update(missing_filled=missing_filled, invalid_removed=invalid, rows_out=int(len(df)),
                  columns=list(df.columns))
    report["quality"] = quality_score(report, schema, cells_total, cells_missing, rows_after_dedup, df.columns)
    if len(df) < 30:
        raise DataValidationError(f"Only {len(df)} usable rows after cleaning - at least 30 are needed for analysis.")
    return df.reset_index(drop=True), report
