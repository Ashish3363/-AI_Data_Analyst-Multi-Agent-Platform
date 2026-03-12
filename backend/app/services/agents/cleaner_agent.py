"""
Data Cleaner Agent - Cleans raw pandas DataFrame
"""
import warnings
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple


class CleanerAgent:
    name = "Cleaner"

    def run(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Clean the dataset:
        1. Drop duplicate rows
        2. Fill missing numeric values with column mean
        3. Fill missing categorical values with mode
        4. Attempt to parse date columns (suppressing noisy warnings)
        5. Handle outliers using IQR clipping on numeric columns

        Returns (cleaned_df, summary_dict)
        """
        original_rows = len(df)
        summary: Dict[str, Any] = {
            "original_rows": original_rows,
            "duplicates_removed": 0,
            "missing_values_filled": {},
            "columns_fixed": [],
            "outliers_handled": 0,
            "cleaned_rows": 0,
        }

        # ── 1. Drop duplicates ──────────────────────────────
        df_clean = df.drop_duplicates()
        summary["duplicates_removed"] = original_rows - len(df_clean)

        # ── 2. Fill missing values ──────────────────────────
        for col in df_clean.columns:
            null_count = int(df_clean[col].isnull().sum())
            if null_count == 0:
                continue
            if pd.api.types.is_numeric_dtype(df_clean[col]):
                mean_val = df_clean[col].mean()
                df_clean[col] = df_clean[col].fillna(mean_val)
            else:
                mode_vals = df_clean[col].mode()
                if not mode_vals.empty:
                    df_clean[col] = df_clean[col].fillna(mode_vals[0])
            summary["missing_values_filled"][col] = null_count

        # ── 3. Try to parse date-like columns ──────────────
        # Only attempt columns that look like they could contain dates
        # (has strings with "-", "/", or looks like ISO format)
        date_hints = {"-", "/", "T", ":"}
        for col in df_clean.select_dtypes(include=["object"]).columns:
            sample = df_clean[col].dropna().head(20).astype(str)
            # Quick heuristic: skip if most values don't contain date separators
            if not any(any(ch in v for ch in date_hints) for v in sample):
                continue
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    parsed = pd.to_datetime(df_clean[col], errors="coerce")
                if parsed.notnull().mean() > 0.7:
                    df_clean[col] = parsed
                    summary["columns_fixed"].append(col)
            except Exception:
                pass

        # ── 4. Clip outliers using IQR ──────────────────────
        outlier_count = 0
        for col in df_clean.select_dtypes(include=[np.number]).columns:
            Q1 = df_clean[col].quantile(0.25)
            Q3 = df_clean[col].quantile(0.75)
            IQR = Q3 - Q1
            if IQR == 0:
                continue
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            before = df_clean[col].copy()
            df_clean[col] = df_clean[col].clip(lower=lower, upper=upper)
            outlier_count += int((before != df_clean[col]).sum())

        summary["outliers_handled"] = outlier_count
        summary["cleaned_rows"] = len(df_clean)

        return df_clean, summary
