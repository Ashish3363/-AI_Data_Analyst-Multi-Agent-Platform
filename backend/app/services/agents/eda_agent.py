"""
EDA Agent - Performs Exploratory Data Analysis on a cleaned DataFrame
"""
import pandas as pd
import numpy as np
from typing import Dict, Any


def _safe(val):
    """Convert a single value to a JSON-safe Python type."""
    if val is None:
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return None if (np.isnan(val) or np.isinf(val)) else float(val)
    if isinstance(val, np.ndarray):
        return [_safe(v) for v in val.tolist()]
    if isinstance(val, pd.Timestamp):
        return val.isoformat()
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    return val


def make_serializable(obj):
    """Recursively convert pandas/numpy types to JSON-safe Python types."""
    if isinstance(obj, dict):
        return {str(k): make_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [make_serializable(i) for i in obj]
    return _safe(obj)


class EDAAgent:
    name = "EDA"

    def run(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Perform comprehensive EDA on the cleaned DataFrame.
        Works well on numeric, categorical, and mixed datasets.
        """
        results: Dict[str, Any] = {}

        # ── Shape & columns ───────────────────────────────────────
        results["shape"] = {"rows": int(df.shape[0]), "cols": int(df.shape[1])}
        results["columns"] = list(df.columns)

        # ── Data types ────────────────────────────────────────────
        results["data_types"] = {col: str(dtype) for col, dtype in df.dtypes.items()}

        # ── Null counts ───────────────────────────────────────────
        results["null_counts"] = make_serializable(
            {col: int(df[col].isnull().sum()) for col in df.columns}
        )

        # ── Numeric column analysis ────────────────────────────────
        numeric_df = df.select_dtypes(include=[np.number])
        if not numeric_df.empty:
            results["summary_stats"] = make_serializable(numeric_df.describe().to_dict())
            results["skewness"] = make_serializable(numeric_df.skew().to_dict())
            results["kurtosis"] = make_serializable(numeric_df.kurtosis().to_dict())

            # Correlation (only when there are at least 2 numeric cols)
            if len(numeric_df.columns) >= 2:
                corr = numeric_df.corr()
                results["correlations"] = make_serializable(corr.to_dict())
            else:
                results["correlations"] = {}
        else:
            results["summary_stats"] = {}
            results["skewness"] = {}
            results["kurtosis"] = {}
            results["correlations"] = {}

        # ── Categorical / object column analysis ──────────────────
        cat_df = df.select_dtypes(include=["object", "category"])
        value_counts: Dict[str, Any] = {}
        unique_counts: Dict[str, int] = {}
        for col in cat_df.columns:
            vc = df[col].value_counts(dropna=True).head(10)
            value_counts[col] = make_serializable(vc.to_dict())
            unique_counts[col] = int(df[col].nunique())

        results["value_counts"] = value_counts
        results["unique_counts"] = unique_counts

        # ── General dataset overview (all columns) ─────────────────
        # Missing % per column
        results["missing_pct"] = make_serializable(
            {col: round(df[col].isnull().mean() * 100, 2) for col in df.columns}
        )

        # Quick column profile
        profile: Dict[str, Any] = {}
        for col in df.columns:
            col_type = str(df[col].dtype)
            entry: Dict[str, Any] = {
                "dtype": col_type,
                "null_count": int(df[col].isnull().sum()),
                "null_pct": round(df[col].isnull().mean() * 100, 1),
                "unique": int(df[col].nunique()),
            }
            if pd.api.types.is_numeric_dtype(df[col]):
                entry["mean"] = _safe(df[col].mean())
                entry["std"] = _safe(df[col].std())
                entry["min"] = _safe(df[col].min())
                entry["max"] = _safe(df[col].max())
            else:
                mode_val = df[col].mode()
                entry["most_common"] = str(mode_val.iloc[0]) if not mode_val.empty else None
            profile[col] = entry

        results["column_profile"] = profile

        return results
