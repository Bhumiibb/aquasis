"""Shared settings for every AquaSis pipeline step and the app.

The river and city come from a region profile, regions/<id>.toml, picked by the
AQUASIS_REGION environment variable (default: pune). Nothing below is Pune-specific
except the cited biomass assumptions, which a profile may override.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aquasis.region import DEFAULT_REGION, load_region  # noqa: E402

# Paths
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

REGION = load_region(os.getenv("AQUASIS_REGION", DEFAULT_REGION))

DATA_RAW = ROOT / "data" / "raw" / REGION.data_subdir
DATA_PROCESSED = ROOT / "data" / "processed" / REGION.data_subdir
OUTPUTS = ROOT / "outputs" / REGION.data_subdir
OSMNX_CACHE = ROOT / "data" / "raw" / "osmnx"  # shared across regions
STATIC = ROOT / "static"
FONTS = STATIC / "fonts"

STRETCHES_GEOJSON = DATA_PROCESSED / "stretches.geojson"
CENTRELINES_GEOJSON = DATA_PROCESSED / "centrelines.geojson"
LABELS_CSV = DATA_PROCESSED / "labels_template.csv"
COVERAGE_PARQUET = DATA_PROCESSED / "coverage.parquet"
COVERAGE_MOCK_PARQUET = DATA_PROCESSED / "coverage_mock.parquet"
TEMP_PARQUET = DATA_RAW / "temp.parquet"
MODEL_METRICS_JSON = OUTPUTS / "model_metrics.json"
ATTRIBUTION_CSV = OUTPUTS / "attribution.csv"
FORECAST_CSV = OUTPUTS / "forecast.csv"
BRIEFS_JSON = OUTPUTS / "briefs.json"

# Area and time (from the region profile)
BBOX = REGION.bbox  # (west, south, east, north)
UTM = REGION.utm_crs  # metric CRS for this area, e.g. EPSG:32643 for Pune
YEARS = REGION.years
DRY_MONTHS = list(REGION.dry_months)
CLOUD_MAX = 20  # max CLOUDY_PIXEL_PERCENTAGE per scene
ACTION_LINE = 0.40  # coverage fraction that triggers clearing

# Editable assumptions, shown in the UI with the word "assumption"
#
# Wet (fresh) biomass of a water hyacinth mat, kg per m2.
# Lahon D. et al. (2023) "Growth of water hyacinth biomass and its impact on the floristic
# composition of aquatic plants in a wetland ecosystem of the Brahmaputra floodplain of
# Assam, India", PeerJ 11:e14811, doi:10.7717/peerj.14811. Fresh-weight biomass ranged from
# 38 t/ha (March, lowest) to 408.1 t/ha (September). We use the March value, 38 t/ha =
# 3.8 kg/m2, because our coverage is measured in the dry season; it is deliberately cautious.
WET_KG_PER_M2 = 3.8
#
# Biogas yield, m3 per tonne of fresh (wet) water hyacinth.
# Soeprijanto S. et al. (2021) "The Utilization of Water Hyacinth for Biogas Production in a
# Plug Flow Anaerobic Digester", Int. J. Renewable Energy Development 10(1):27-35,
# doi:10.14710/ijred.2021.21843. Natural water hyacinth gave 0.398 L biogas per g VS;
# Table 1: total solids 5.65% of fresh weight, volatile solids 70-85% of TS.
# 1000 kg x 0.0565 x 0.775 (VS midpoint) x 0.398 L/g = about 17 m3 per fresh tonne
# (range 16-19). Our derivation from their figures, not a number they state.
BIOGAS_M3_PER_T = 17

# Keys from .env (never print these)
EE_PROJECT = os.getenv("EE_PROJECT")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")
# Tried in order when GEMINI_MODEL is overloaded (503/504); override with a comma list in .env
GEMINI_FALLBACK_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_FALLBACK_MODELS",
    "gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-3.1-flash-lite").split(",")
    if m.strip()]
