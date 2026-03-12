"""
Insight Generator Agent - Converts EDA results into human-readable insights.
Uses OpenAI if API key is set; falls back to rich rule-based generation.
"""
import os
import json
from typing import Dict, Any, List

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")


def _rule_based_insights(eda: Dict[str, Any]) -> List[str]:
    """Generate rich insights from EDA results without needing an LLM."""
    insights: List[str] = []

    shape = eda.get("shape", {})
    cols: List[str] = eda.get("columns", [])

    # ── Dataset basics ────────────────────────────────────────
    if shape:
        insights.append(
            f"The dataset contains {shape.get('rows', 0):,} rows and "
            f"{shape.get('cols', 0)} columns: {', '.join(cols[:6])}"
            + (f", and {len(cols) - 6} more." if len(cols) > 6 else ".")
        )

    # ── Missing values ────────────────────────────────────────
    null_counts: Dict[str, int] = eda.get("null_counts", {})
    missing = {c: n for c, n in null_counts.items() if n > 0}
    if missing:
        total_missing = sum(missing.values())
        insights.append(
            f"{total_missing:,} missing value(s) detected across "
            f"{len(missing)} column(s): {', '.join(missing.keys())}. "
            "These were filled using column mean (numeric) or mode (categorical)."
        )
    else:
        insights.append("No missing values detected — the dataset is complete.")

    # ── Correlations ──────────────────────────────────────────
    corr: Dict[str, Dict[str, float]] = eda.get("correlations", {})
    strong_pairs: List[tuple] = []
    seen = set()
    for c1, row in corr.items():
        for c2, v in row.items():
            if c1 != c2 and v is not None:
                key = tuple(sorted([c1, c2]))
                if key not in seen and abs(v) > 0.6:
                    strong_pairs.append((c1, c2, v))
                    seen.add(key)
    if strong_pairs:
        for c1, c2, v in sorted(strong_pairs, key=lambda x: -abs(x[2]))[:3]:
            dir_word = "positively" if v > 0 else "negatively"
            insights.append(
                f"'{c1}' and '{c2}' are strongly {dir_word} correlated "
                f"(r = {v:.2f}). This may indicate a meaningful relationship."
            )
    else:
        numeric_cols = [c for c, t in eda.get("data_types", {}).items() if "float" in t or "int" in t]
        if len(numeric_cols) < 2:
            insights.append(
                "Only one numeric column found — correlation analysis was skipped. "
                "Consider converting categorical columns to numeric for deeper analysis."
            )
        else:
            insights.append("No strong correlations (r > 0.6) detected between numeric columns.")

    # ── Categorical value distribution ────────────────────────
    value_counts: Dict[str, Dict[str, int]] = eda.get("value_counts", {})
    for col, vc in list(value_counts.items())[:2]:
        if not vc:
            continue
        top_val = list(vc.keys())[0]
        top_n = list(vc.values())[0]
        total = shape.get("rows", 1) or 1
        pct = top_n / total * 100
        insights.append(
            f"In '{col}', the most frequent value is '{top_val}' "
            f"({top_n:,} occurrences, {pct:.1f}% of rows)."
        )

    # ── Unique counts ─────────────────────────────────────────
    unique_counts: Dict[str, int] = eda.get("unique_counts", {})
    high_cardinality = [c for c, u in unique_counts.items() if u > 50]
    if high_cardinality:
        insights.append(
            f"High-cardinality columns detected: {', '.join(high_cardinality[:3])}. "
            "These may be identifiers or free-text fields; consider encoding or excluding them from ML models."
        )

    # ── Skewness ──────────────────────────────────────────────
    skewness: Dict[str, float] = eda.get("skewness", {})
    skewed = {k: v for k, v in skewness.items() if v is not None and abs(v) > 1.5}
    for col, sk in list(skewed.items())[:2]:
        direction = "right (positively)" if sk > 0 else "left (negatively)"
        insights.append(
            f"'{col}' is highly {direction} skewed (skewness = {sk:.2f}). "
            "Log transformation may improve model performance."
        )

    # ── Outliers (from cleaning summary placeholder) ──────────
    col_profile: Dict[str, Any] = eda.get("column_profile", {})
    outlier_hints = []
    for col, info in col_profile.items():
        if "std" in info and "mean" in info and info["std"] and info["mean"]:
            cv = abs(info["std"] / info["mean"]) if info["mean"] != 0 else 0
            if cv > 2:
                outlier_hints.append(col)
    if outlier_hints:
        insights.append(
            f"High coefficient of variation detected in: {', '.join(outlier_hints[:3])}. "
            "These columns may contain outliers that could affect analysis."
        )

    return insights


class InsightAgent:
    name = "Insight"

    def run(self, eda_results: Dict[str, Any]) -> List[str]:
        if OPENAI_API_KEY:
            result = self._llm_insights(eda_results)
            if result:
                return result
        return _rule_based_insights(eda_results)

    def _llm_insights(self, eda_results: Dict[str, Any]) -> List[str]:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=OPENAI_API_KEY)
            simplified = {
                "shape": eda_results.get("shape"),
                "columns": eda_results.get("columns"),
                "summary_stats": eda_results.get("summary_stats"),
                "null_counts": eda_results.get("null_counts"),
                "correlations": eda_results.get("correlations"),
                "skewness": eda_results.get("skewness"),
                "value_counts": eda_results.get("value_counts"),
            }
            prompt = (
                "You are a senior data analyst. Based on the dataset statistics below, "
                "generate 7-8 specific, actionable insights about patterns, correlations, "
                "anomalies, and recommendations. Be precise with numbers.\n"
                'Return ONLY a JSON array of strings, e.g. ["Insight 1", "Insight 2"]\n\n'
                f"Statistics:\n{json.dumps(simplified, indent=2)[:4000]}"
            )
            resp = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=900,
            )
            text = resp.choices[0].message.content.strip()
            start, end = text.find("["), text.rfind("]") + 1
            if start != -1 and end > 0:
                return json.loads(text[start:end])
        except Exception as e:
            print(f"[InsightAgent] LLM error: {e}")
        return []
