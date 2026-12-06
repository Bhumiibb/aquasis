"""Floating area to wet tonnes and biogas. The constants live in config.py with citations."""


def wet_tonnes(area_m2, kg_per_m2):
    """Wet (fresh) tonnes of a mat covering area_m2."""
    return area_m2 * kg_per_m2 / 1000


def tonnes_for_stretch(pct, stretch_area_m2, kg_per_m2):
    """Wet tonnes when a fraction pct (0-1) of a stretch is covered."""
    return wet_tonnes(pct * stretch_area_m2, kg_per_m2)


def biogas_m3(tonnes, m3_per_tonne):
    """Biogas from wet tonnes, rounded to the nearest 10 m3."""
    return int(round(tonnes * m3_per_tonne, -1))
