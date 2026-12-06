"""Everything the page shows for one selected pass, worked out once. No Streamlit here,
so tests can build a Page from small frames and check every number the UI prints."""

from dataclasses import dataclass, field

import pandas as pd

import ui  # noqa: F401  (puts src/ on the import path)
from aquasis.biomass import wet_tonnes
from aquasis.coverage_math import channel_coverage


@dataclass
class Page:
    cfg: object  # the config module: ACTION_LINE, WET_KG_PER_M2, BIOGAS_M3_PER_T, ROOT
    region: object  # aquasis.region.Region
    stretches: pd.DataFrame
    lines: pd.DataFrame
    cov: pd.DataFrame
    is_sample: bool
    sel_date: pd.Timestamp
    fc: pd.DataFrame | None = None
    att: pd.DataFrame | None = None
    metrics: dict = field(default_factory=dict)
    # Derived in build_page
    day: pd.DataFrame | None = None
    pct_by_id: dict = field(default_factory=dict)
    area_by_id: dict = field(default_factory=dict)
    names: dict = field(default_factory=dict)
    fc_latest: pd.DataFrame | None = None
    fc_base: pd.Timestamp | None = None
    fc_target: pd.Timestamp | None = None
    on_fc_pass: bool = False
    fc_meta: dict = field(default_factory=dict)
    mae: float | None = None

    # Figures for the selected pass
    @property
    def covered(self):
        """Floating area over clear channel area, all stretches together."""
        return channel_coverage(self.day)

    @property
    def n_past(self):
        return int((self.day["pct"] >= self.cfg.ACTION_LINE).sum())

    @property
    def n_measured(self):
        return len(self.day)

    @property
    def action_pct(self):
        return f"{self.cfg.ACTION_LINE:.0%}"

    def tonnes(self, m2):
        """Wet tonnes for a floating area (assumption in config.WET_KG_PER_M2)."""
        return wet_tonnes(m2, self.cfg.WET_KG_PER_M2)

    def biogas(self, tonnes):
        return tonnes * self.cfg.BIOGAS_M3_PER_T

    @property
    def crossing_ids(self):
        """Stretches forecast to cross the action line, shown only on the forecast pass."""
        if not self.on_fc_pass:
            return set()
        f = self.fc_latest
        return set(f.loc[f["crosses_action_line"].astype(bool), "stretch_id"])

    @property
    def hotspot_body(self):
        """The body the hotspot sits in (Pune: PMC)."""
        return self.region.jurisdiction_for(self.region.hotspot_ids[0])

    def forecast_row(self, sid):
        if self.fc_latest is None:
            return None
        hit = self.fc_latest[self.fc_latest["stretch_id"] == sid]
        return hit.iloc[0].to_dict() if len(hit) else None


def pass_dates(cov):
    """Clear-pass dates, newest first."""
    return sorted(cov["date"].unique(), reverse=True)


def day_table(cov, stretches, sel_date):
    """Coverage rows of one pass joined to the stretch table."""
    cols = ["stretch_id", "place", "jurisdiction", "area_m2", "order"]
    return cov[cov["date"] == sel_date].merge(stretches[cols], on="stretch_id")


def latest_forecast(fc):
    """(rows of the latest forecast, its base date, its target date), or Nones."""
    if fc is None or not len(fc):
        return None, None, None
    base = fc["base_date"].max()
    latest = fc[fc["base_date"] == base].copy()
    return latest, base, latest["forecast_date"].iloc[0]


def default_stretch(day, stretches):
    """Highest coverage on the pass, else the first stretch."""
    if len(day):
        return day.loc[day["pct"].idxmax(), "stretch_id"]
    return stretches["stretch_id"].iloc[0]


def build_page(cfg, region, stretches, lines, cov, is_sample, sel_date, fc=None, att=None,
               metrics=None):
    sel_date = pd.Timestamp(sel_date)
    page = Page(cfg=cfg, region=region, stretches=stretches, lines=lines, cov=cov,
                is_sample=is_sample, sel_date=sel_date, fc=fc, att=att,
                metrics=metrics or {})
    page.day = day_table(cov, stretches, sel_date)
    page.pct_by_id = dict(zip(page.day["stretch_id"], page.day["pct"]))
    page.area_by_id = dict(zip(stretches["stretch_id"], stretches["area_m2"]))
    page.names = dict(zip(stretches["stretch_id"], stretches["place"]))
    page.fc_latest, page.fc_base, page.fc_target = latest_forecast(fc)
    page.on_fc_pass = page.fc_latest is not None and sel_date == page.fc_base
    page.fc_meta = page.metrics.get("forecast", {})
    page.mae = page.fc_meta.get("mae_xgb_pts", 0) / 100 or None
    return page
