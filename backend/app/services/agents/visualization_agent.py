"""
Visualization Agent - Generates Plotly chart configurations from cleaned DataFrame.
Handles numeric-heavy, categorical-heavy, and mixed datasets.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any


def _safe_val(val):
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return None if (np.isnan(val) or np.isinf(val)) else float(val)
    if isinstance(val, np.ndarray):
        return [_safe_val(v) for v in val.tolist()]
    if isinstance(val, pd.Timestamp):
        return val.isoformat()
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    return val


def safe(obj):
    if isinstance(obj, dict):
        return {str(k): safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [safe(i) for i in obj]
    return _safe_val(obj)


DARK_LAYOUT = {
    "plot_bgcolor":  "rgba(0,0,0,0)",
    "paper_bgcolor": "rgba(0,0,0,0)",
    "font": {"color": "#94a3b8", "size": 11, "family": "Inter, sans-serif"},
    "xaxis": {
        "gridcolor": "rgba(255,255,255,0.05)",
        "zerolinecolor": "rgba(255,255,255,0.05)",
        "linecolor": "rgba(255,255,255,0.08)",
        "tickfont": {"color": "#64748b"},
    },
    "yaxis": {
        "gridcolor": "rgba(255,255,255,0.05)",
        "zerolinecolor": "rgba(255,255,255,0.05)",
        "linecolor": "rgba(255,255,255,0.08)",
        "tickfont": {"color": "#64748b"},
    },
    "legend": {"bgcolor": "rgba(0,0,0,0)", "font": {"color": "#94a3b8"}},
    "margin": {"t": 50, "b": 50, "l": 55, "r": 20},
}

PALETTE = ["#6366f1", "#8b5cf6", "#22d3ee", "#10b981", "#f59e0b", "#f43f5e", "#a78bfa"]


class VisualizationAgent:
    name = "Visualization"

    def run(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        charts: List[Dict[str, Any]] = []
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        date_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()

        # ── 1. Bar charts for categorical columns (up to 3) ──────────
        for col in cat_cols[:3]:
            vc = df[col].value_counts(dropna=True).head(12)
            if vc.empty:
                continue
            charts.append({
                "title": f"Distribution of '{col}'",
                "type": "bar",
                "data": [{
                    "type": "bar",
                    "x": safe(vc.index.tolist()),
                    "y": safe(vc.values.tolist()),
                    "marker": {
                        "color": PALETTE[:len(vc)],
                        "line": {"color": "rgba(255,255,255,0.05)", "width": 1},
                    },
                    "name": col,
                }],
                "layout": {
                    **DARK_LAYOUT,
                    "title": {"text": f"'{col}' — top values", "font": {"color": "#cbd5e1", "size": 13}},
                    "xaxis": {**DARK_LAYOUT["xaxis"], "title": col},
                    "yaxis": {**DARK_LAYOUT["yaxis"], "title": "Count"},
                    "bargap": 0.3,
                },
            })

        # ── 2. Histograms for numeric columns (up to 3) ──────────────
        for col in numeric_cols[:3]:
            vals = safe(df[col].dropna().tolist())
            color = PALETTE[numeric_cols.index(col) % len(PALETTE)]
            charts.append({
                "title": f"Distribution of '{col}'",
                "type": "histogram",
                "data": [{
                    "type": "histogram",
                    "x": vals,
                    "nbinsx": 25,
                    "marker": {
                        "color": color,
                        "opacity": 0.85,
                        "line": {"color": "rgba(255,255,255,0.05)", "width": 1},
                    },
                    "name": col,
                }],
                "layout": {
                    **DARK_LAYOUT,
                    "title": {"text": f"'{col}' histogram", "font": {"color": "#cbd5e1", "size": 13}},
                    "xaxis": {**DARK_LAYOUT["xaxis"], "title": col},
                    "yaxis": {**DARK_LAYOUT["yaxis"], "title": "Frequency"},
                    "bargap": 0.05,
                },
            })

        # ── 3. Scatter plot (first two numeric columns) ───────────────
        if len(numeric_cols) >= 2:
            cx, cy = numeric_cols[0], numeric_cols[1]
            color_col = cat_cols[0] if cat_cols else None
            if color_col:
                groups = df[color_col].fillna("N/A").unique()
                traces = []
                for i, grp in enumerate(groups[:8]):
                    mask = df[color_col].fillna("N/A") == grp
                    traces.append({
                        "type": "scatter", "mode": "markers",
                        "x": safe(df.loc[mask, cx].tolist()),
                        "y": safe(df.loc[mask, cy].tolist()),
                        "name": str(grp),
                        "marker": {"color": PALETTE[i % len(PALETTE)], "size": 7, "opacity": 0.75},
                    })
            else:
                traces = [{
                    "type": "scatter", "mode": "markers",
                    "x": safe(df[cx].tolist()), "y": safe(df[cy].tolist()),
                    "marker": {"color": "#6366f1", "size": 7, "opacity": 0.65},
                    "name": f"{cx} vs {cy}",
                }]
            charts.append({
                "title": f"'{cx}' vs '{cy}'",
                "type": "scatter",
                "data": traces,
                "layout": {
                    **DARK_LAYOUT,
                    "title": {"text": f"'{cx}' vs '{cy}'", "font": {"color": "#cbd5e1", "size": 13}},
                    "xaxis": {**DARK_LAYOUT["xaxis"], "title": cx},
                    "yaxis": {**DARK_LAYOUT["yaxis"], "title": cy},
                },
            })

        # ── 4. Correlation heatmap ────────────────────────────────────
        if len(numeric_cols) >= 2:
            corr = df[numeric_cols].corr()
            charts.append({
                "title": "Correlation Matrix",
                "type": "heatmap",
                "data": [{
                    "type": "heatmap",
                    "z": safe(corr.values.tolist()),
                    "x": numeric_cols,
                    "y": numeric_cols,
                    "colorscale": "RdBu",
                    "reversescale": True,
                    "zmin": -1, "zmax": 1,
                    "showscale": True,
                    "colorbar": {"tickfont": {"color": "#94a3b8"}, "bgcolor": "rgba(0,0,0,0)"},
                }],
                "layout": {
                    **DARK_LAYOUT,
                    "title": {"text": "Correlation Matrix", "font": {"color": "#cbd5e1", "size": 13}},
                    "xaxis": {**DARK_LAYOUT["xaxis"], "tickangle": -35},
                    "yaxis": {**DARK_LAYOUT["yaxis"]},
                },
            })

        # ── 5. Line chart (date × numeric) ────────────────────────────
        if date_cols and numeric_cols:
            dc, vc_col = date_cols[0], numeric_cols[0]
            sub = df[[dc, vc_col]].dropna().sort_values(dc)
            charts.append({
                "title": f"'{vc_col}' over time",
                "type": "line",
                "data": [{
                    "type": "scatter", "mode": "lines",
                    "x": [str(d) for d in safe(sub[dc].tolist())],
                    "y": safe(sub[vc_col].tolist()),
                    "line": {"color": "#10b981", "width": 2},
                    "fill": "tozeroy",
                    "fillcolor": "rgba(16,185,129,0.08)",
                    "name": vc_col,
                }],
                "layout": {
                    **DARK_LAYOUT,
                    "title": {"text": f"'{vc_col}' over time", "font": {"color": "#cbd5e1", "size": 13}},
                    "xaxis": {**DARK_LAYOUT["xaxis"], "title": dc},
                    "yaxis": {**DARK_LAYOUT["yaxis"], "title": vc_col},
                },
            })

        # ── 6. Pie chart for first categorical column ─────────────────
        if cat_cols:
            col = cat_cols[0]
            vc = df[col].value_counts(dropna=True).head(8)
            if len(vc) >= 2:
                charts.append({
                    "title": f"'{col}' share",
                    "type": "pie",
                    "data": [{
                        "type": "pie",
                        "labels": safe(vc.index.tolist()),
                        "values": safe(vc.values.tolist()),
                        "marker": {"colors": PALETTE},
                        "textfont": {"color": "#cbd5e1"},
                        "hole": 0.45,
                    }],
                    "layout": {
                        **DARK_LAYOUT,
                        "title": {"text": f"'{col}' share", "font": {"color": "#cbd5e1", "size": 13}},
                    },
                })

        return charts
