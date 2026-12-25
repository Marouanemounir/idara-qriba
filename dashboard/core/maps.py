"""Commune maps drawn with pydeck: filled contours on a plain background.

No public base map: their borders and labels are not ours to choose, and the map must work offline.
"""
from __future__ import annotations

import math

import pydeck as pdk

from core import reference as ref
from core.ui import BG, INK, hex_rgb

# Streamlit always adds a public base map; this plain layer covers it.
COVER = [{"polygon": [[-60, -10], [60, -10], [60, 70], [-60, 70]]}]


def _features(codes: set[str]):
    return [f for f in ref.geojson()["features"] if f["properties"]["code"] in codes]


def _bounds(features):
    xs, ys = [], []
    for f in features:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            for x, y in poly[0]:
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def fit_view(features, width=760, height=480):
    x0, y0, x1, y1 = _bounds(features)
    lon_span = max(x1 - x0, 0.05)
    y_merc = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    lat_span = max(y_merc(y1) - y_merc(y0), 0.001)
    zx = math.log2(width / 512 * 360 / lon_span)
    zy = math.log2(height / 512 * 2 * math.pi / lat_span)
    return pdk.ViewState(longitude=(x0 + x1) / 2, latitude=(y0 + y1) / 2, zoom=min(zx, zy) - 0.25, min_zoom=3, max_zoom=12)


def commune_map(fill: dict[str, str], tooltip: dict[str, str], outlined: set[str] = frozenset(), selected: str | None = None,
                height=480, width=760, line_width=0.4, ring_width=1.6, key="map", markers=None):
    """fill: code -> hex colour; tooltip: code -> html; outlined: communes drawn with a dark ring (priority)."""
    feats = []
    for f in _features(set(fill)):
        c = f["properties"]["code"]
        is_sel, is_out = c == selected, c in outlined
        feats.append({"type": "Feature", "geometry": f["geometry"],
                      "properties": {"code": c, "fill": hex_rgb(fill[c], 235),
                                     "line": hex_rgb(INK if (is_sel or is_out) else "#FFFFFF", 255 if (is_sel or is_out) else 200),
                                     "w": 3.2 if is_sel else ring_width if is_out else line_width, "tip": tooltip.get(c, "")}})
    if not feats:
        return None
    order = sorted(feats, key=lambda f: f["properties"]["w"])  # rings drawn last, on top
    layers = [pdk.Layer("PolygonLayer", id="cover", data=COVER, get_polygon="polygon", get_fill_color=hex_rgb(BG), stroked=False,
                        pickable=False),
              pdk.Layer("GeoJsonLayer", id="communes", data={"type": "FeatureCollection", "features": order},
                        pickable=True, stroked=True, filled=True, auto_highlight=True, highlight_color=[20, 32, 28, 60],
                        get_fill_color="properties.fill", get_line_color="properties.line",
                        get_line_width="properties.w", line_width_units="'pixels'")]
    if markers:
        layers.append(pdk.Layer("ScatterplotLayer", id="markers", data=markers, get_position="[lon, lat]",
                                get_radius=6, radius_units="'pixels'", get_fill_color=[255, 255, 255],
                                get_line_color=hex_rgb("#054A2C"), stroked=True, line_width_min_pixels=2.5))
    return pdk.Deck(layers=layers, initial_view_state=fit_view(order, width, height), map_provider=None, map_style=None,
                    tooltip={"html": "{tip}", "style": {"backgroundColor": "#FFFFFF", "color": INK, "border": "1px solid #C9D7CF",
                                                         "borderRadius": "8px", "fontFamily": "Alexandria, sans-serif", "fontSize": "13px"}})


def selected_code(event) -> str | None:
    try:
        objs = event.selection.objects.get("communes") or []
    except AttributeError:
        return None
    if not objs:
        return None
    o = objs[0]
    return (o.get("properties") or {}).get("code") or o.get("code")
