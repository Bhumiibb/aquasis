"""Plotly template "aquasis" (DESIGN.md, Charts). Importing this module registers it as default."""

import plotly.graph_objects as go
import plotly.io as pio

from ui import theme


def _stepped_ramp():
    """Coverage ramp as a stepped colourscale over 0-1 (no continuous blend)."""
    scale, lower = [], 0.0
    for upper, colour in theme.RAMP:
        scale.append([lower, colour])
        scale.append([upper, colour])
        lower = upper
    return scale


_axis = dict(
    showgrid=False,
    zeroline=False,
    showline=False,
    ticks="",
    tickfont=dict(family=theme.FONT, size=12, color=theme.INK_3),
    title=dict(font=dict(family=theme.FONT, size=12, color=theme.INK_3)),
)

AQUASIS = go.layout.Template(
    layout=go.Layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=theme.FONT, size=12, color=theme.INK_3),
        title=dict(text=""),  # the panel heading is the title
        showlegend=False,  # turn on only for 2+ series
        legend=dict(
            orientation="h",
            x=0,
            y=1.08,
            font=dict(family=theme.FONT, size=12, color=theme.INK_2),
            bgcolor="rgba(0,0,0,0)",
        ),
        colorway=[theme.INK, theme.BLOOM, theme.RIVER],
        xaxis=_axis,
        yaxis={**_axis, "showgrid": True, "gridcolor": theme.WELL, "gridwidth": 1},
        margin=dict(l=40, r=8, t=8, b=32),
        hoverlabel=dict(
            bgcolor=theme.PANEL,
            bordercolor=theme.RULE,
            font=dict(family=theme.FONT, size=13, color=theme.INK),
        ),
        colorscale=dict(sequential=_stepped_ramp()),
    ),
    data=dict(
        scatter=[
            go.Scatter(
                mode="markers+lines",
                marker=dict(size=4, color=theme.INK),
                line=dict(color=theme.INK, width=1.5),
                connectgaps=False,
            )
        ],
        heatmap=[go.Heatmap(colorscale=_stepped_ramp(), zmin=0, zmax=1, showscale=False)],
    ),
)

pio.templates["aquasis"] = AQUASIS
pio.templates.default = "aquasis"


def forecast_style():
    """Line and band styles for a forecast: dashed bloom line, light bloom band."""
    return dict(
        line=dict(color=theme.BLOOM, width=2, dash="dash"),
        marker=dict(size=4, color=theme.BLOOM),
        band_fill=theme.bloom_rgba(0.15),
    )


def _season_window(d, dry_months):
    """Dry season that contains date d (Pune: 1 Oct to 31 May)."""
    from aquasis.timeseries import season_window

    return season_window(d, dry_months)


def stretch_chart(obs, action_line, selected_date, dry_months, forecast=None, mae=None,
                  max_gap_days=15):
    """Coverage of one stretch on every clear pass, in percent.

    obs: frame with date and pct (0-1). dry_months: the region's dry months in season
    order. forecast: dict with base_date, pct_current, forecast_date, pct_forecast (0-1),
    or None. mae: forecast MAE as a fraction for the band.
    The x range opens on the dry season of selected_date; double-click shows all years.
    """
    import pandas as pd

    obs = obs.sort_values("date")
    xs, ys, prev = [], [], None
    for d, p in zip(obs["date"], obs["pct"]):
        if prev is not None and (d - prev).days > max_gap_days:
            xs.append(None)
            ys.append(None)
        xs.append(d.to_pydatetime())
        ys.append(round(p * 100, 1))
        prev = d

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=xs, y=ys, name="Observed",
        hovertemplate="%{x|%d %b %Y}: %{y:.0f}% covered<extra></extra>",
    ))

    sel = obs[obs["date"] == pd.Timestamp(selected_date)]
    if len(sel):
        fig.add_trace(go.Scatter(
            x=[sel["date"].iloc[0].to_pydatetime()], y=[sel["pct"].iloc[0] * 100],
            mode="markers", hoverinfo="skip",
            marker=dict(size=11, color="rgba(0,0,0,0)", line=dict(color=theme.INK, width=2)),
        ))

    start, end = _season_window(selected_date, dry_months)
    in_season = obs[(obs["date"] >= start) & (obs["date"] <= end)]
    last = in_season["date"].max() if len(in_season) else end

    if forecast is not None:
        style = forecast_style()
        b, f = forecast["base_date"].to_pydatetime(), forecast["forecast_date"].to_pydatetime()
        cur, fc = forecast["pct_current"] * 100, forecast["pct_forecast"] * 100
        if mae:
            m = mae * 100
            fig.add_trace(go.Scatter(
                x=[b, f, f, b], y=[cur, min(fc + m, 100), max(fc - m, 0), cur],
                fill="toself", fillcolor=style["band_fill"], line=dict(width=0),
                mode="lines", hoverinfo="skip",
            ))
        fig.add_trace(go.Scatter(
            x=[b, f], y=[cur, fc], mode="lines+markers", name="Forecast",
            line=style["line"], marker=style["marker"],
            hovertemplate="Forecast %{x|%d %b %Y}: %{y:.0f}%<extra></extra>",
        ))
        if start <= forecast["base_date"] <= end:
            last = max(last, forecast["forecast_date"])

    fig.add_hline(y=action_line * 100, line=dict(color=theme.INK_3, width=1, dash="dash"))
    # Label in the right margin, where no observation or forecast can sit under it
    fig.add_annotation(
        xref="paper", x=1, xanchor="left", xshift=6, yref="y", y=action_line * 100,
        text=f"Action<br>line {action_line:.0%}", showarrow=False, align="left",
        font=dict(family=theme.FONT, size=12, color=theme.INK_3),
    )
    fig.update_layout(
        height=260,
        margin=dict(l=40, r=64, t=8, b=32),
        hovermode="closest",
        xaxis=dict(range=[start - pd.Timedelta(days=5), last + pd.Timedelta(days=10)],
                   tickformat="%b %Y", dtick="M1"),
        yaxis=dict(range=[0, 100], ticksuffix="%", dtick=25),
    )
    return fig


def fig_config():
    """Streamlit plotly_chart config: no mode bar."""
    return {"displayModeBar": False}
