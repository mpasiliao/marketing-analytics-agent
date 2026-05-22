"""
Shared chart helpers — Plotly-based.
Imported by every page that needs consistent visual styling.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px


PRIMARY_COLOR = "#1F77B4"
ACCENT_COLOR = "#FF7F0E"


def funnel_bar(stages: list[str], counts: list[int], labels: list[str] | None = None) -> go.Figure:
    """
    Render a horizontal funnel bar chart (top stage at top).
    """
    labels = labels or stages
    fig = go.Figure(
        go.Funnel(
            y=labels,
            x=counts,
            textposition="inside",
            textinfo="value+percent initial",
            marker={"color": PRIMARY_COLOR},
        )
    )
    fig.update_layout(
        title="Funnel: ever-reached counts by stage",
        height=400,
        margin=dict(l=80, r=20, t=60, b=20),
    )
    return fig


def cohort_heatmap(cohort_df: pd.DataFrame, value_cols: list[str], title: str) -> go.Figure:
    """
    Render a cohort table as a heatmap.
    cohort_df rows = cohort_period; value_cols are the M30/M60/M90 columns.
    """
    matrix = cohort_df[value_cols].values
    y_labels = cohort_df["cohort_period"].astype(str).tolist()

    fig = go.Figure(
        go.Heatmap(
            z=matrix,
            x=value_cols,
            y=y_labels,
            colorscale="Blues",
            hoverongaps=False,
            text=matrix,
            texttemplate="%{text}",
        )
    )
    fig.update_layout(title=title, height=400, margin=dict(l=80, r=20, t=60, b=20))
    return fig


def channel_bar(df: pd.DataFrame, value_col: str, title: str) -> go.Figure:
    """Horizontal bar chart of channel → attributed ARR (or any value)."""
    df = df.sort_values(value_col, ascending=True)
    fig = go.Figure(
        go.Bar(
            y=df["channel"],
            x=df[value_col],
            orientation="h",
            marker={"color": PRIMARY_COLOR},
            text=df[value_col].round(0),
            textposition="auto",
        )
    )
    fig.update_layout(
        title=title,
        height=400,
        xaxis_title="Attributed ARR ($)",
        yaxis_title="Channel",
        margin=dict(l=100, r=20, t=60, b=40),
    )
    return fig


def velocity_line(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> go.Figure:
    """Line chart for velocity-over-time."""
    fig = go.Figure(
        go.Scatter(
            x=df[x_col], y=df[y_col],
            mode="lines+markers",
            marker={"color": PRIMARY_COLOR, "size": 8},
            line={"color": PRIMARY_COLOR, "width": 2},
        )
    )
    fig.update_layout(
        title=title, height=400,
        xaxis_title=x_col, yaxis_title=y_col,
        margin=dict(l=60, r=20, t=60, b=40),
    )
    return fig
