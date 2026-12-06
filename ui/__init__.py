"""AquaSis UI: theme, components, charts, map, page context, text and page sections.

src/ goes on the import path here, so every ui module can use config and the pure
aquasis package (region profile, season windows, biomass) the same way the pipeline does.
"""

import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
