"""
Riyadh Logistics Gap-Score Prototype
Infinite PL Data & AI GDP Case Study

Two tabs:
  1. Map - gap scores per district plotted against current supply clusters
  2. Advisor Chat - RAG-grounded agent, calls the gap-score tool live
"""
import os
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"  # avoid a startup network
                                                     # call that can hang on
                                                     # restricted networks

import folium
import gradio as gr
import pandas as pd
from gap_score import compute_gap_scores, ZONES, SERVICE_RADIUS_KM, LOW_DEMAND_THRESHOLD
from gap_score import recommend_sites, MIN_SITE_PEOPLE
from data.riyadh_geo import SUPPLY_CLUSTERS
from district_boundaries import get_boundary
from agent import Advisor

import spaces
@spaces.GPU
def _warmup():
    """Unused — exists only so ZeroGPU's startup check finds a GPU function.
    This app doesn't actually need a GPU; the platform just requires one."""
    return True
       
advisor = Advisor()
_gdf = compute_gap_scores()

COMPANIES = sorted({c["company"] for c in SUPPLY_CLUSTERS})
COMPANY_CHOICES = ["All companies"] + COMPANIES
ZONE_CHOICES = ["All zones"] + ZONES

# ---------------------------------------------------------------------------
# Design tokens - palette keeps the same 3 category colors this project has
# always used (coverage_gap / capacity_opportunity / well_served), retuned
# to a softer coral / purple / green so they read together as one system
# rather than three unrelated warning colors. Supply/branch markers get
# their own blue so "existing infrastructure" is visually distinct from
# "district status" everywhere it appears (map, legend, stat cards).
# ---------------------------------------------------------------------------
COLOR_GAP = "#e2584f"
COLOR_CAPACITY = "#9b6bd6"
COLOR_SERVED = "#2ea968"
COLOR_SUPPLY = "#4a7de0"
COLOR_ACCENT = "#159c92"
COLOR_LOW = "#9aa0ab"

CATEGORY_STYLE = {
    # (marker color, folium icon) for each category, used on the map
    "coverage_gap": {"color": COLOR_GAP, "icon": "triangle-exclamation"},
    "capacity_opportunity": {"color": COLOR_CAPACITY, "icon": "arrow-up-right-dots"},
    "well_served": {"color": COLOR_SERVED, "icon": "check"},
    "low_priority": {"color": COLOR_LOW, "icon": "clock"},
}
CATEGORY_LABEL = {
    "coverage_gap": "Coverage gap - candidate for a new site",
    "capacity_opportunity": "Capacity opportunity - already reachable, demand may exceed one branch",
    "well_served": "Well served",
    "low_priority": "Low priority - far from a branch, but demand doesn't justify a new site yet",
}


def _clusters_for(company):
    if company in (None, "All companies"):
        return None  # None => gap_score uses the full SUPPLY_CLUSTERS list
    return [c for c in SUPPLY_CLUSTERS if c["company"] == company]

THEME = gr.themes.Soft(
    primary_hue="teal",
    secondary_hue="orange",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "sans-serif"],
).set(
    button_primary_background_fill="*primary_600",
    button_primary_background_fill_hover="*primary_700",
)

# Google Fonts must be loaded via a <link> in <head>, NOT an @import inside
# CUSTOM_CSS below. Gradio applies css= through document.adoptedStyleSheets
# in some browsers, and the CSSOM spec disallows @import inside constructed
# stylesheets - real Chrome doesn't just drop that one rule, it rejects the
# whole stylesheet, silently killing every class in CUSTOM_CSS (border-radius,
# flex layout, everything) while leaving inline style="" attributes working.
# That's why this could look fine in one preview surface and completely
# unstyled in another - it depends on how that surface's Chromium build
# handles the rejected sheet, not on anything about the page itself.
FONT_HEAD = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" '
    'href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&display=swap">'
)

CUSTOM_CSS = """
:root {
    --bg: #f7f6f2;
    --card-bg: #ffffff;
    --card-border: #e8e5dd;
    --text: #17191d;
    --text-muted: #6b7280;
    --shadow: 0 2px 14px rgba(20,20,20,0.06);
    --font-mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, monospace;
    --radius: 18px;
    --accent: """ + COLOR_ACCENT + """;
}
:is(html.dark, body.dark) {
    --bg: #0b1119;
    --card-bg: #131b29;
    --card-border: #202b3d;
    --text: #eef1f6;
    --text-muted: #8d97a8;
    --shadow: 0 2px 20px rgba(0,0,0,0.4);
}
.gradio-container { background: var(--bg) !important; }

.eyebrow { font-size: 11px; font-weight: 700; letter-spacing: 0.10em; text-transform: uppercase; color: var(--text-muted); }
#header-block h1 { margin: 4px 0 0 0; font-size: 30px; font-weight: 800; letter-spacing: -0.02em; color: var(--text) !important; }
#header-block { max-width: calc(100% - 340px); }

/* --- Top-right segmented pill nav (reference style): the tab bar sits
   pinned top-right, always visible, active tab filled solid instead of
   the plain top-border underline Gradio uses by default. The theme
   toggle sits right after it as its own small round button - same
   card/border styling, small gap - so the two read as one control
   cluster without needing to be a single DOM element. --- */
[role="tablist"] {
    position: fixed !important;
    top: 22px !important;
    right: 92px !important;
    left: auto !important;
    z-index: 1000 !important;
    flex-direction: row !important;
    align-items: center !important;
    width: auto !important;
    gap: 2px !important;
    padding: 6px !important;
    background: var(--card-bg) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 999px !important;
    box-shadow: var(--shadow) !important;
}
[role="tablist"] [role="tab"] {
    white-space: nowrap !important;
    border-radius: 999px !important;
    padding: 9px 18px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
    background: transparent !important;
    border: none !important;
    transition: background .15s, color .15s;
}
[role="tablist"] [role="tab"][aria-selected="true"] {
    background: var(--accent) !important;
    color: white !important;
}

#theme-toggle {
    position: fixed !important;
    top: 22px !important;
    right: 24px !important;
    z-index: 1000 !important;
    min-width: auto !important; width: auto !important; height: auto !important;
    border: 1px solid var(--card-border) !important;
    background: var(--card-bg) !important;
    color: var(--text) !important;
    font-size: 18px;
    padding: 13px !important;
    border-radius: 999px !important;
    box-shadow: var(--shadow) !important;
}

.stat-strip { display: flex; gap: 14px; margin: 12px 0 4px 0; flex-wrap: wrap; }
.stat-card {
    flex: 1 1 200px;
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: var(--radius);
    padding: 16px 18px;
    box-shadow: var(--shadow);
}
.stat-label {
    font-size: 11px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase;
    color: var(--text-muted); display: flex; align-items: center; gap: 6px; margin-bottom: 8px;
}
.stat-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
.stat-value { font-family: var(--font-mono); font-size: 27px; font-weight: 700; color: var(--text); line-height: 1.1; margin-bottom: 6px; }
.stat-caption { font-size: 12.5px; color: var(--text-muted); line-height: 1.4; }

.mini-stat-row { display: flex; gap: 14px; margin-bottom: 10px; }
.mini-stat { flex: 1; background: var(--card-bg); border: 1px solid var(--card-border); border-radius: 14px; padding: 12px 16px; box-shadow: var(--shadow); }
.mini-stat .stat-label { margin-bottom: 4px; }
.mini-stat .stat-value { font-size: 20px; margin-bottom: 2px; }

.breakdown-panel {
    background: var(--card-bg); border: 1px solid var(--card-border); border-radius: var(--radius);
    padding: 20px 22px; box-shadow: var(--shadow); margin-bottom: 4px;
}
.breakdown-eyebrow { font-size: 11px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--text-muted); margin-bottom: 4px; }
.breakdown-title { font-size: 19px; font-weight: 700; color: var(--text); margin: 0 0 4px 0; }
.breakdown-sub { font-size: 13.5px; color: var(--text-muted); margin-bottom: 16px; }
.breakdown-bar { display: flex; width: 100%; height: 52px; border-radius: 26px; overflow: hidden; }
.breakdown-seg { display: flex; align-items: center; justify-content: center; color: white; font-size: 12.5px; font-weight: 600; text-align: center; line-height: 1.25; padding: 4px; }
.breakdown-axis { display: flex; justify-content: space-between; font-family: var(--font-mono); font-size: 11.5px; color: var(--text-muted); margin-top: 6px; }
.breakdown-caption { font-size: 12.5px; color: var(--text-muted); margin-top: 10px; }

.panel-card { background: var(--card-bg) !important; border: 1px solid var(--card-border) !important; border-radius: var(--radius) !important; box-shadow: var(--shadow); overflow: hidden; }
.panel-card table { font-size: 13px; }
.panel-card thead th { background: var(--bg) !important; color: var(--text-muted) !important; font-weight: 600 !important; text-transform: uppercase; font-size: 10.5px !important; letter-spacing: .05em; }

.section-heading { font-size: 19px; font-weight: 700; color: var(--text); margin: 18px 0 10px 0; display: flex; align-items: center; gap: 4px; }

.info-tip { position: relative; display: inline-flex; align-items: center; justify-content: center; width: 16px; height: 16px; border-radius: 50%; border: 1.5px solid var(--text-muted); color: var(--text-muted); font-size: 10.5px; cursor: help; margin-left: 2px; flex-shrink: 0; }
.info-tip .tip-box { visibility: hidden; opacity: 0; position: absolute; bottom: 135%; left: 0; transform: translateY(4px); background: var(--card-bg); border: 1px solid var(--card-border); color: var(--text); padding: 10px 13px; border-radius: 12px; font-size: 12.5px; font-weight: 400; line-height: 1.45; width: 270px; box-shadow: var(--shadow); transition: opacity .15s, transform .15s; z-index: 30; }
.info-tip:hover .tip-box, .info-tip:focus .tip-box { visibility: visible; opacity: 1; transform: translateY(0); }

.row-list { background: var(--card-bg); border: 1px solid var(--card-border); border-radius: var(--radius); box-shadow: var(--shadow); overflow: hidden; }
.row-list-head { display: grid; grid-template-columns: 170px 90px 1fr 130px; gap: 16px; padding: 10px 20px; font-size: 10.5px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--text-muted); border-bottom: 1px solid var(--card-border); }
.row-item { display: grid; grid-template-columns: 170px 90px 1fr 130px; align-items: center; gap: 16px; padding: 13px 20px; border-bottom: 1px solid var(--card-border); }
.row-item:last-child { border-bottom: none; }
.row-item--clickable { cursor: pointer; transition: background .12s; }
.row-item--clickable:hover { background: rgba(127,127,127,0.09); }
.row-badge { display: inline-flex; align-items: center; justify-content: center; border: 1.5px solid; border-radius: 999px; padding: 5px 14px; font-size: 12.5px; font-weight: 600; white-space: nowrap; width: fit-content; }
/* Small, secondary - the badge + value carry the info that matters, this
   bar is just a glance-able relative indicator. */
.row-bar-wrap { display: flex; flex-direction: column; align-items: flex-start; gap: 3px; }
.row-bar-track { width: 100%; height: 4px; border-radius: 999px; background: var(--card-border); overflow: hidden; }
.row-bar-fill { height: 100%; border-radius: 999px; }
.row-pct { font-family: var(--font-mono); font-size: 10.5px; font-weight: 600; }
/* Nearest branch / distance and the raw score are the numbers people scan
   for, so they get the size and weight the bar used to have. */
.row-meta { font-size: 14.5px; color: var(--text); font-weight: 500; line-height: 1.35; }
.row-value { font-family: var(--font-mono); font-size: 17px; font-weight: 700; color: var(--text); text-align: right; }
.row-list-empty { padding: 24px; text-align: center; color: var(--text-muted); background: var(--card-bg); border: 1px solid var(--card-border); border-radius: var(--radius); }

#legend-note {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-left: 3px solid """ + COLOR_ACCENT + """;
    border-radius: 12px;
    padding: 12px 18px;
    font-size: 13px;
    color: var(--text-muted);
}
.gr-tabitem { padding-top: 12px; }

.rounded-filter input, .rounded-filter select, .rounded-filter textarea,
.rounded-filter [data-testid="dropdown"] {
    border-radius: 14px !important;
}

/* Visually hidden but still mounted in the DOM (unlike Gradio's own
   visible=False, which unmounts the component) - JS in the row-list
   onclick handlers needs a real <textarea> to write into and dispatch an
   'input' event on. */
#sel-trigger, #cand-sel-trigger, #site-trigger { display: none !important; }
"""


def build_stat_strip(gdf, active_clusters):
    """Four headline numbers, same job as the KPI row on the reference
    dashboard: orient the viewer before they touch a filter or open the map."""
    total = len(gdf)
    gap_df = gdf[gdf["category"] == "coverage_gap"]
    gap_count = len(gap_df)
    gap_pct = round(100 * gap_count / total) if total else 0
    top = gap_df.iloc[0] if len(gap_df) else None
    avg_dist = gdf["distance_km"].mean() if total else 0

    cards = [
        ("DISTRICTS SCORED", str(total),
         f"{len(active_clusters)} branches in the current network", "#8d97a8"),
        ("COVERAGE GAPS", str(gap_count),
         f"{gap_pct}% of districts have no branch within {SERVICE_RADIUS_KM:.0f}km", COLOR_GAP),
        ("TOP PRIORITY", top["name"] if top is not None else "None",
         f"gap score {top['gap_score']}" if top is not None else "every district is within range", COLOR_GAP),
        ("AVG DISTANCE", f"{avg_dist:.1f} km",
         "to nearest branch, across all districts", COLOR_SUPPLY),
    ]
    parts = ['<div class="stat-strip">']
    for label, value, caption, dot in cards:
        parts.append(
            f'<div class="stat-card">'
            f'<div class="stat-label"><span class="stat-dot" style="background:{dot}"></span>{label}</div>'
            f'<div class="stat-value">{value}</div>'
            f'<div class="stat-caption">{caption}</div>'
            f'</div>'
        )
    parts.append("</div>")
    return "".join(parts)


def build_breakdown_bar(gdf):
    """Signature element: every district counted exactly once, split into
    the 4 action categories. Mirrors the reference's 'always the same
    length, only the cuts move' idea - here, changing the courier filter
    changes which category a district lands in (since it changes what
    counts as 'nearby'), but the district count itself never changes."""
    total = len(gdf)
    order = ["coverage_gap", "capacity_opportunity", "well_served", "low_priority"]
    counts = {cat: int((gdf["category"] == cat).sum()) for cat in order}

    segs = []
    for cat in order:
        n = counts[cat]
        if n == 0:
            continue
        pct = round(100 * n / total) if total else 0
        label = CATEGORY_LABEL[cat].split(" - ")[0]
        segs.append(
            f'<div class="breakdown-seg" style="flex:{n};background:{CATEGORY_STYLE[cat]["color"]}">'
            f'{label}<br>{n} &middot; {pct}%</div>'
        )

    return (
        '<div class="breakdown-panel">'
        '<div class="breakdown-eyebrow">DISTRICT STATUS &middot; CURRENT FILTER</div>'
        '<div class="breakdown-title">How every district lands</div>'
        f'<div class="breakdown-sub">{total} scored districts, split by distance to the nearest branch and local demand.</div>'
        f'<div class="breakdown-bar">{"".join(segs)}</div>'
        f'<div class="breakdown-axis"><span>0</span><span>{total} districts</span></div>'
        '<div class="breakdown-caption">Every district is counted exactly once &mdash; switching the courier filter only '
        'moves the cuts, since it changes which branches count as nearby coverage.</div>'
        '</div>'
    )


def candidate_stat_html(sub):
    return (
        '<div class="mini-stat-row">'
        '<div class="mini-stat">'
        '<div class="stat-label"><span class="stat-dot" style="background:' + COLOR_GAP + '"></span>CANDIDATE SITES</div>'
        f'<div class="stat-value">{len(sub)}</div>'
        '<div class="stat-caption">coverage-gap districts matching the current filters</div>'
        '</div></div>'
    )


def info_tip(text):
    """Small ⓘ badge that reveals `text` in a floating box on hover/focus -
    used to move secondary explanation out of the page body and into a
    hover, next to the heading it explains."""
    return f'<span class="info-tip" tabindex="0">i<span class="tip-box">{text}</span></span>'


def section_heading(title, tip=None):
    return f'<div class="section-heading">{title}{info_tip(tip) if tip else ""}</div>'


def _row_click_js(trigger_id, name):
    """Inline onclick JS: writes 'district:<name>::<timestamp>' into the
    hidden trigger textbox and fires a real 'input' event so Gradio's Svelte
    frontend picks it up as a value change (the timestamp suffix makes two
    consecutive clicks on the same row still register as a change)."""
    safe = str(name).replace("\\", "\\\\").replace("'", "\\'")
    return (
        "var el=document.querySelector('#" + trigger_id + " textarea,#" + trigger_id + " input');"
        "if(el){"
        "var proto=el.tagName==='TEXTAREA'?window.HTMLTextAreaElement.prototype:window.HTMLInputElement.prototype;"
        "var setter=Object.getOwnPropertyDescriptor(proto,'value');"
        "var v='district:" + safe + "::'+Date.now();"
        "if(setter&&setter.set){setter.set.call(el,v);}else{el.value=v;}"
        "el.dispatchEvent(new Event('input',{bubbles:true}));"
        "}"
    )


def build_row_list(df, value_col, color, value_label, trigger_id=None, show_zone=False):
    """Renders `df` as a card of colored rows (name badge, a bar showing the
    row's share of this table's max value, nearest-branch meta, raw value) -
    the same visual language as a marketing-dashboard breakdown list, instead
    of a bare data grid. If `trigger_id` is given, rows are clickable and
    write into that hidden textbox to drive the map focus (see
    focus_from_trigger / focus_candidate_from_trigger)."""
    # demand_weight is its own headline column on the capacity table
    # (value_col == "demand_weight" there) - showing it again in the meta
    # line would just repeat the number on the right. Everywhere else
    # (coverage gaps, candidate sites) it's not shown anywhere unless we
    # add it here, so it goes into the meta line instead.
    show_demand = value_col != "demand_weight"
    meta_label = "DEMAND &middot; NEAREST BRANCH" if show_demand else "NEAREST BRANCH"
    head = (
        '<div class="row-list-head"><div>DISTRICT</div><div>SHARE OF MAX</div>'
        f'<div>{meta_label}</div><div style="text-align:right">{value_label}</div></div>'
    )
    if len(df) == 0:
        return f'<div class="row-list">{head}</div><div class="row-list-empty">No districts match the current filters.</div>'

    max_val = df[value_col].max() or 1
    rows_html = [head]
    for _, row in df.iterrows():
        pct = round(100 * row[value_col] / max_val) if max_val else 0
        onclick = f' onclick="{_row_click_js(trigger_id, row["name"])}"' if trigger_id else ""
        clickable_cls = " row-item--clickable" if trigger_id else ""
        meta_parts = []
        if show_zone:
            meta_parts.append(str(row["zone"]))
        if show_demand:
            meta_parts.append(f'demand {row["demand_weight"]}')
        meta_parts.append(str(row["nearest_supply"]))
        meta_parts.append(f'{row["distance_km"]} km')
        meta = " &middot; ".join(meta_parts)
        rows_html.append(
            f'<div class="row-item{clickable_cls}"{onclick}>'
            f'<div class="row-badge" style="border-color:{color};color:{color}">{row["name"]}</div>'
            f'<div class="row-bar-wrap">'
            f'<div class="row-bar-track"><div class="row-bar-fill" style="width:{pct}%;background:{color}"></div></div>'
            f'<span class="row-pct" style="color:{color}">{pct}%</span>'
            f'</div>'
            f'<div class="row-meta">{meta}</div>'
            f'<div class="row-value">{row[value_col]}</div>'
            f'</div>'
        )
    return f'<div class="row-list">{"".join(rows_html)}</div>'


def build_coverage_rows(gdf):
    return build_row_list(coverage_gap_table(gdf), "gap_score", COLOR_GAP, "GAP SCORE", trigger_id="sel-trigger")


def build_capacity_rows(gdf):
    return build_row_list(capacity_opportunity_table(gdf), "demand_weight", COLOR_CAPACITY, "DEMAND WEIGHT", trigger_id="sel-trigger")


def build_low_priority_rows(gdf):
    return build_row_list(low_priority_table(gdf), "gap_score", COLOR_LOW, "GAP SCORE", trigger_id="sel-trigger")


def build_candidate_rows(sub):
    return build_row_list(candidate_sites_table(sub), "gap_score", COLOR_GAP, "GAP SCORE", trigger_id="cand-sel-trigger", show_zone=True)

def make_map(center, zoom):
    key = os.environ.get("CARTO_KEY")
    if key:
        m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True)
        folium.TileLayer(
            tiles=f"https://basemaps.cartocdn.com/rastertiles/light_all/{{z}}/{{x}}/{{y}}{{r}}.png?key={key}",
            attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            name="Positron",
        ).add_to(m)
        return m
    return folium.Map(location=center, zoom_start=zoom, tiles="OpenStreetMap", control_scale=True)

def build_map(gdf, clusters, focus=None):
    """`focus`, if given, is {"lat", "lon", "name", "kind": "district"|"branch"} -
    the map recenters/zooms there and auto-opens that marker's popup, so
    clicking a row in one of the tables below visibly selects it on the map.
    """
    if focus:
        center, zoom = [focus["lat"], focus["lon"]], (12 if focus.get("kind") == "site" else 14)
    else:
        center, zoom = [24.71, 46.68], 10
    m = make_map(center, zoom)
    site_mode = bool(focus) and focus.get("kind") == "site"

    # Scale marker size within each category on its own metric, so a
    # capacity_opportunity district isn't sized by a distance-driven score
    # that isn't actually the reason it's flagged.
    max_gap = gdf.loc[gdf["category"] == "coverage_gap", "gap_score"].max()
    max_demand = gdf.loc[gdf["category"] == "capacity_opportunity", "demand_weight"].max()

    for _, row in gdf.iterrows():
        style = CATEGORY_STYLE[row["category"]]
        color = style["color"]
        if row["category"] == "coverage_gap" and max_gap:
            ratio = row["gap_score"] / max_gap
        elif row["category"] == "capacity_opportunity" and max_demand:
            ratio = row["demand_weight"] / max_demand
        else:
            ratio = 0.3
        is_focused = bool(focus) and (
            (focus.get("kind") == "district" and focus.get("name") == row["name"])
            or (focus.get("kind") == "site" and row["name"] in focus.get("covers", []))
        )
        show_popup = is_focused and focus.get("kind") == "district"
        popup_html = (
            f"<div style='font-family:Inter,sans-serif;min-width:190px'>"
            f"<b style='font-size:14px'>{row['name']}</b><br>"
            f"<span style='color:{color};font-weight:600'>{CATEGORY_LABEL[row['category']]}</span><br>"
            f"<span style='color:#555'>Demand weight: "
            f"<span style='font-family:monospace'>{row['demand_weight']}</span></span><br>"
            f"<span style='color:#555'>Gap score: "
            f"<span style='font-family:monospace'>{row['gap_score']}</span></span><br>"
            f"<span style='color:#555'>Nearest supply: {row['nearest_supply']}</span><br>"
            f"<span style='color:#555'>Distance: "
            f"<span style='font-family:monospace'>{row['distance_km']} km</span></span>"
            f"</div>"
        )
        boundary = get_boundary(row["name"])
        if boundary is not None:
            # Real district polygon - shape itself communicates "this is an
            # area", so no artificial size-scaling hack is needed here.
            folium.GeoJson(
                {"type": "Feature", "geometry": boundary, "properties": {}},
                style_function=lambda _f, color=color, is_focused=is_focused, site_mode=site_mode: {
                    "fillColor": color,
                    "color": color,
                    "weight": 3 if is_focused else 1.2,
                    "fillOpacity": 0.55 if is_focused else (0.05 if site_mode else 0.35),
                },
                highlight_function=lambda _f, color=color: {"fillOpacity": 0.6, "weight": 3},
                popup=folium.Popup(popup_html, max_width=260, show=show_popup),
                tooltip=f"{row['name']} — {CATEGORY_LABEL[row['category']]}",
            ).add_to(m)
        else:
            # No matched real boundary for this district (see
            # district_boundaries.py for which ones and why) - keep the
            # original point marker so it's still visible on the map.
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=8 + 10 * ratio,
                color=color, weight=3 if is_focused else 2, fill=True, fill_color=color, fill_opacity=0.65 if (is_focused or not site_mode) else 0.15,
                popup=folium.Popup(popup_html, max_width=260, show=show_popup),
                tooltip=f"{row['name']} — {CATEGORY_LABEL[row['category']]} (no boundary data, showing centroid)",
            ).add_to(m)

    for c in clusters:
        is_focused = bool(focus) and focus.get("kind") == "branch" and focus.get("name") == c["name"]
        folium.Marker(
            location=[c["lat"], c["lon"]],
            icon=folium.Icon(color="red" if is_focused else "blue", icon="warehouse", prefix="fa"),
            popup=folium.Popup(
                f"<div style='font-family:Inter,sans-serif;min-width:180px'>"
                f"<b>{c['name']}</b><br><span style='color:#555'>{c['note']}</span></div>",
                max_width=260, show=is_focused,
            ),
            tooltip=c["name"],
        ).add_to(m)

    if focus and focus.get("kind") == "site":
        # Recommended site selected in the list: draw its 5km reach and mark it.
        folium.Circle(
            location=[focus["lat"], focus["lon"]],
            radius=SERVICE_RADIUS_KM * 1000,
            color=COLOR_ACCENT, weight=2, dash_array="6 6",
            fill=True, fill_color=COLOR_ACCENT, fill_opacity=0.08,
        ).add_to(m)
        covers = focus.get("covers", [])
        folium.Marker(
            location=[focus["lat"], focus["lon"]],
            icon=folium.Icon(color="green", icon="star", prefix="fa"),
            popup=folium.Popup(
                f"<div style='font-family:Inter,sans-serif;min-width:200px'>"
                f"<b style='font-size:14px'>#{focus.get('rank')} New site near {focus['name']}</b><br>"
                f"<span style='color:#555'>Reaches {focus.get('people', 0):,} people in {len(covers)} districts "
                f"within {SERVICE_RADIUS_KM:.0f}km:</span><br>"
                f"<span style='color:#555'>{', '.join(covers)}</span></div>",
                max_width=300, show=False,
            ),
            tooltip=f"New site near {focus['name']}",
        ).add_to(m)


    legend = f"""
    <div style="position: fixed; bottom: 30px; left: 30px; z-index:9999;
                background: white; padding: 12px 16px; border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.25); font-size: 13px;
                font-family: Inter, sans-serif; line-height: 1.9;">
      <b>District status</b><br>
      <span style="color:{COLOR_GAP}">&#9679;</span> Coverage gap &mdash; candidate for a new site<br>
      <span style="color:{COLOR_CAPACITY}">&#9679;</span> Capacity opportunity &mdash; near a branch, demand may exceed it<br>
      <span style="color:{COLOR_SERVED}">&#9679;</span> Well served<br>
      <span style="color:{COLOR_LOW}">&#9679;</span> Low priority &mdash; far, but demand too thin to act on<br>
      <span style="color:{COLOR_SUPPLY}">&#9632;</span> Existing logistics branch<br>
      <span style="font-size:11px;color:#777">Candidate new-site pins are on the 📍 Candidate sites tab</span>
    </div>"""
    if not site_mode:
        m.get_root().html.add_child(folium.Element(legend))
    return m._repr_html_()


def build_candidate_map(cand_rows, clusters, focus=None):
    """Map for the Candidate sites tab: flag pins only, for the (already
    filtered) coverage-gap rows in `cand_rows`, plus the demand-point circle
    they're derived from and the existing branches for context."""
    if focus:
        center, zoom = [focus["lat"], focus["lon"]], (12 if focus.get("kind") == "site" else 14)
    else:
        center, zoom = [24.71, 46.68], 10
    m = make_map(center, zoom)

    max_gap = cand_rows["gap_score"].max() if len(cand_rows) else None
    for _, row in cand_rows.iterrows():
        ratio = (row["gap_score"] / max_gap) if max_gap else 0.5
        is_focused = bool(focus) and (
            (focus.get("kind") == "district" and focus.get("name") == row["name"])
            or (focus.get("kind") == "site" and row["name"] in focus.get("covers", []))
        )
        show_popup = is_focused and focus.get("kind") == "district"
        boundary = get_boundary(row["name"])
        if boundary is not None:
            folium.GeoJson(
                {"type": "Feature", "geometry": boundary, "properties": {}},
                style_function=lambda _f, is_focused=is_focused: {
                    "fillColor": COLOR_GAP, "color": COLOR_GAP,
                    "weight": 3 if is_focused else 1.2,
                    "fillOpacity": 0.35,
                },
                tooltip=f"{row['name']} — gap score {row['gap_score']}",
            ).add_to(m)
        else:
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=6 + 6 * ratio,
                color=COLOR_GAP, weight=2, fill=True, fill_color=COLOR_GAP, fill_opacity=0.35,
                tooltip=f"{row['name']} demand point — gap score {row['gap_score']} (no boundary data, showing centroid)",
            ).add_to(m)
        if pd.notna(row.get("candidate_lat")):
            folium.Marker(
                location=[row["candidate_lat"], row["candidate_lon"]],
                icon=folium.Icon(color="darkred", icon="flag", prefix="fa"),
                popup=folium.Popup(
                    f"<div style='font-family:Inter,sans-serif;min-width:190px'>"
                    f"<b style='font-size:14px'>Candidate site — {row['name']}</b><br>"
                    f"<span style='color:#555'>Zone: {row['zone']}</span><br>"
                    f"<span style='color:#555'>Demand weight: {row['demand_weight']}</span><br>"
                    f"<span style='color:#555'>Gap score: {row['gap_score']}</span><br>"
                    f"<span style='color:#555'>Pushed away from {row['nearest_supply']} "
                    f"(nearest existing branch, {row['distance_km']} km from the district).</span>"
                    f"</div>", max_width=260, show=is_focused,
                ),
                tooltip=f"Candidate site — {row['name']}",
            ).add_to(m)

    for c in clusters:
        folium.Marker(
            location=[c["lat"], c["lon"]],
            icon=folium.Icon(color="blue", icon="warehouse", prefix="fa"),
            popup=folium.Popup(
                f"<div style='font-family:Inter,sans-serif;min-width:180px'>"
                f"<b>{c['name']}</b><br><span style='color:#555'>{c['note']}</span></div>",
                max_width=260,
            ),
            tooltip=c["name"],
        ).add_to(m)

    legend = f"""
    <div style="position: fixed; bottom: 30px; left: 30px; z-index:9999;
                background: white; padding: 12px 16px; border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.25); font-size: 13px;
                font-family: Inter, sans-serif; line-height: 1.9;">
      <b>Candidate sites</b><br>
      <span style="color:{COLOR_GAP}">&#9873;</span> Candidate new-site pin<br>
      <span style="color:{COLOR_GAP}">&#9675;</span> Underlying demand point (size = gap score)<br>
      <span style="color:{COLOR_SUPPLY}">&#9632;</span> Existing logistics branch
    </div>"""
    m.get_root().html.add_child(folium.Element(legend))
    return m._repr_html_()


def candidate_sites_table(cand_rows):
    cols = ["name", "zone", "demand_weight", "nearest_supply", "distance_km", "gap_score"]
    return cand_rows[cols].reset_index(drop=True)


def filtered_candidates(company, zone, search):
    gdf, active_clusters = _current(company)
    sub = gdf[gdf["category"] == "coverage_gap"]
    if zone and zone != "All zones":
        sub = sub[sub["zone"] == zone]
    if search:
        sub = sub[sub["name"].str.contains(search, case=False, na=False)]
    return sub.reset_index(drop=True), active_clusters


def update_candidates(company, zone, search):
    sub, active_clusters = filtered_candidates(company, zone, search)
    return build_candidate_map(sub, active_clusters), candidate_stat_html(sub), build_candidate_rows(sub)


def focus_candidate_from_trigger(company, zone, search, value):
    sub, active_clusters = filtered_candidates(company, zone, search)
    name = value.split(":", 1)[1].split("::")[0] if value and ":" in value else None
    row = sub[sub["name"] == name] if name else sub.iloc[0:0]
    if row.empty:
        return build_candidate_map(sub, active_clusters)
    row = row.iloc[0]
    focus = {"lat": row["lat"], "lon": row["lon"], "name": row["name"], "kind": "district"}
    return build_candidate_map(sub, active_clusters, focus=focus)


def coverage_gap_table(gdf):
    cols = ["name", "demand_weight", "nearest_supply", "distance_km", "gap_score"]
    return gdf[gdf["category"] == "coverage_gap"][cols].reset_index(drop=True)


def capacity_opportunity_table(gdf):
    cols = ["name", "demand_weight", "nearest_supply", "distance_km", "gap_score"]
    return gdf[gdf["category"] == "capacity_opportunity"][cols].reset_index(drop=True)


def low_priority_table(gdf):
    cols = ["name", "demand_weight", "nearest_supply", "distance_km", "gap_score"]
    return gdf[gdf["category"] == "low_priority"][cols].reset_index(drop=True)


def branches_table(clusters):
    return pd.DataFrame([{"name": c["name"], "company": c["company"], "note": c["note"]} for c in clusters])


def build_site_rows(clusters):
    """Ranked list of recommended new sites (see gap_score.recommend_sites)."""
    sites, total = recommend_sites(clusters)
    head = (
        '<div class="row-list-head"><div>NEW SITE NEAR</div><div>SHARE REACHED</div>'
        '<div>DISTRICTS IT COVERS (WITHIN 5KM)</div><div style="text-align:right">PEOPLE REACHED</div></div>'
    )
    if sites.empty:
        return f'<div class="row-list">{head}</div><div class="row-list-empty">No new site would reach {MIN_SITE_PEOPLE:,} people or more.</div>'
    rows = [head]
    for _, s in sites.iterrows():
        pct = round(100 * s["cumulative_share"])
        covers = list(s["covers"])
        shown = ", ".join(covers[:4]) + (f" +{len(covers) - 4} more" if len(covers) > 4 else "")
        rows.append(
            f'<div class="row-item row-item--clickable" onclick="{_row_click_js("site-trigger", s["site"])}'
            "var mm=document.getElementById('main-map');if(mm){mm.scrollIntoView({behavior:'smooth',block:'center'});}\">"
            f'<div class="row-badge" style="border-color:{COLOR_ACCENT};color:{COLOR_ACCENT}">#{s["rank"]} {s["site"]}</div>'
            f'<div class="row-bar-wrap">'
            f'<div class="row-bar-track"><div class="row-bar-fill" style="width:{pct}%;background:{COLOR_ACCENT}"></div></div>'
            f'<span class="row-pct" style="color:{COLOR_ACCENT}">{pct}% total</span>'
            f'</div>'
            f'<div class="row-meta">{shown}</div>'
            f'<div class="row-value">{s["people"]:,}</div>'
            f'</div>'
        )
    summary = (
        f'<div class="stat-caption" style="margin:0 0 10px 2px">{len(sites)} sites reach '
        f'{round(100 * sites["cumulative_share"].iloc[-1])}% of the {total:,} people in coverage-gap districts. '
        f'Sites stop once the next one would reach fewer than {MIN_SITE_PEOPLE:,} people. '
        f'<b>Click a site to see its 5km reach on the map.</b></div>'
    )
    return summary + f'<div class="row-list">{"".join(rows)}</div>'


def focus_site(company, value):
    """Handler for the hidden #site-trigger textbox: shows a recommended site's
    5km reach on the map and highlights the districts it covers."""
    gdf, active_clusters = _current(company)
    name = value.split(":", 1)[1].split("::")[0] if value and ":" in value else None
    sites, _ = recommend_sites(_clusters_for(company))
    row = sites[sites["site"] == name] if (name and not sites.empty) else sites.iloc[0:0]
    if row.empty:
        return build_map(gdf, active_clusters)
    s = row.iloc[0]
    focus = {"lat": s["lat"], "lon": s["lon"], "name": s["site"], "kind": "site",
             "covers": list(s["covers"]), "people": int(s["people"]), "rank": int(s["rank"])}
    return build_map(gdf, active_clusters, focus=focus)


def update_view(company):
    clusters = _clusters_for(company)
    gdf = compute_gap_scores(clusters)
    active_clusters = clusters if clusters is not None else SUPPLY_CLUSTERS
    return (
        build_map(gdf, active_clusters),
        build_stat_strip(gdf, active_clusters),
        build_breakdown_bar(gdf),
        build_coverage_rows(gdf),
        build_capacity_rows(gdf),
        build_low_priority_rows(gdf),
        branches_table(active_clusters),
        build_site_rows(clusters),
    )


def _current(company):
    clusters = _clusters_for(company)
    gdf = compute_gap_scores(clusters)
    active_clusters = clusters if clusters is not None else SUPPLY_CLUSTERS
    return gdf, active_clusters


def focus_from_trigger(company, value):
    """Handler for the hidden #sel-trigger textbox (see _row_click_js):
    parses 'district:<name>::<ts>' and recenters the map on that district."""
    gdf, active_clusters = _current(company)
    name = value.split(":", 1)[1].split("::")[0] if value and ":" in value else None
    row = gdf[gdf["name"] == name] if name else gdf.iloc[0:0]
    if row.empty:
        return build_map(gdf, active_clusters)
    row = row.iloc[0]
    focus = {"lat": row["lat"], "lon": row["lon"], "name": row["name"], "kind": "district"}
    return build_map(gdf, active_clusters, focus=focus)


def focus_branch(company, evt: gr.SelectData):
    gdf, active_clusters = _current(company)
    c = active_clusters[evt.index[0]]
    focus = {"lat": c["lat"], "lon": c["lon"], "name": c["name"], "kind": "branch"}
    return build_map(gdf, active_clusters, focus=focus)


def chat_fn(message, history):
    answer, sources = advisor.answer(message)
    cite = "\n\n**Sources used:** " + ", ".join(s["source"] for s in sources) if sources else ""
    return answer + cite


TOGGLE_JS = (
    "() => {"
    "document.documentElement.classList.toggle('dark');"
    "document.body.classList.toggle('dark');"
    "var btn=document.getElementById('theme-toggle');"
    "if(btn){btn.textContent=document.body.classList.contains('dark')?'\\u2600\\ufe0f':'\\ud83c\\udf19';}"
    "}"
)

with gr.Blocks(title="Riyadh Logistics Gap Score", head=FONT_HEAD, theme=THEME, css=CUSTOM_CSS) as demo:
    gr.HTML(
        "<div id='header-block'>"
        "<div class='eyebrow'>RIYADH &middot; LAST-MILE COVERAGE</div>"
        "<h1>Riyadh micro-fulfillment site selection</h1>"
        "</div>"
    )
    # Docked above the liquid nav pill (see CSS) rather than in the header -
    # the two are separate Gradio components (Tabs owns its tablist markup,
    # nothing else can be injected inside it) but are positioned and
    # revealed together so they read as one nav element.
    theme_btn = gr.Button("🌙", elem_id="theme-toggle")
    theme_btn.click(None, [], [], js=TOGGLE_JS)

    with gr.Tabs():
        with gr.Tab("🗺️ Map"):
            stat_strip = gr.HTML(build_stat_strip(_gdf, SUPPLY_CLUSTERS))
            breakdown = gr.HTML(build_breakdown_bar(_gdf))

            company_filter = gr.Dropdown(
                choices=COMPANY_CHOICES,
                value="All companies",
                label="Filter by courier / fulfillment company",
                info="Recomputes distances and every table below as if only this company's branches were live supply.",
                elem_classes=["rounded-filter"],
            )
            map_html = gr.HTML(build_map(_gdf, SUPPLY_CLUSTERS), elem_id="main-map")
            sel_trigger = gr.Textbox(elem_id="sel-trigger", container=False, show_label=False)
            gr.HTML(section_heading(
                "Recommended new sites — the fewest sites that bring a branch within 5km of the most people",
                "One site reaches every district centre within 5km, so neighbouring coverage gaps share a site. "
                "Each round picks the district centre that reaches the most people still without a branch nearby. "
                "Population: Kontur Population (Dec 2026, CC BY 4.0). The airport and industrial districts are left out.",
            ))
            sites_rows = gr.HTML(build_site_rows(None))
            site_trigger = gr.Textbox(elem_id="site-trigger", container=False, show_label=False)
            site_trigger.change(focus_site, inputs=[company_filter, site_trigger], outputs=map_html)

            gr.HTML(section_heading(
                "Coverage gaps — no branch within 5km, and enough demand to justify a new site",
                f"Ranked by gap score (demand weight × distance to nearest branch). Highest = strongest candidate. "
                f"Requires demand weight ≥ {LOW_DEMAND_THRESHOLD} — a district can't be a coverage gap on distance "
                f"alone if there's barely any demand there; see Low priority below for that case.",
            ))
            coverage_rows = gr.HTML(build_coverage_rows(_gdf))

            gr.HTML(section_heading(
                "Capacity opportunities — already near a branch, demand may exceed it",
                "Ranked by demand weight, not distance — these districts are reachable, so the question is "
                "whether the existing branch has enough capacity, not whether a new one is needed.",
            ))
            capacity_rows = gr.HTML(build_capacity_rows(_gdf))

            gr.HTML(section_heading(
                "Low priority — far from a branch, but not enough demand to act on",
                f"Distance-only would flag these as coverage gaps (no branch within 5km), but demand weight is "
                f"below {LOW_DEMAND_THRESHOLD} — too thin to justify a new site on its own. Kept visible rather "
                f"than dropped, in case demand grows here later.",
            ))
            low_priority_rows = gr.HTML(build_low_priority_rows(_gdf))

            gr.HTML(section_heading("Courier branches — current supply network"))
            branches_df = gr.Dataframe(branches_table(SUPPLY_CLUSTERS), wrap=True, elem_classes=["panel-card"])

            company_filter.change(
                update_view,
                inputs=company_filter,
                outputs=[map_html, stat_strip, breakdown, coverage_rows, capacity_rows, low_priority_rows, branches_df, sites_rows],
            )
            sel_trigger.change(focus_from_trigger, inputs=[company_filter, sel_trigger], outputs=map_html)
            branches_df.select(focus_branch, inputs=company_filter, outputs=map_html)

        with gr.Tab("📍 Candidate sites"):
            gr.Markdown("### Candidate new-site pins")
            gr.Markdown(
                f"One proposed point per coverage-gap district (no branch within "
                f"{SERVICE_RADIUS_KM:.0f}km, and demand weight ≥ {LOW_DEMAND_THRESHOLD}) — see the 🗺️ Map tab for "
                f"how a district lands in that category in the first place, and why some far districts don't "
                f"qualify (Low priority there instead). Filter by courier network and by city zone/name to "
                f"narrow the list."
            )
            cand_sub0, _cc0 = filtered_candidates("All companies", "All zones", "")
            cand_stat = gr.HTML(candidate_stat_html(cand_sub0))
            with gr.Row():
                cand_company = gr.Dropdown(
                    choices=COMPANY_CHOICES, value="All companies",
                    label="Filter by courier / fulfillment company",
                    elem_classes=["rounded-filter"],
                )
                cand_zone = gr.Dropdown(
                    choices=ZONE_CHOICES, value="All zones",
                    label="Filter by location (city zone)",
                    elem_classes=["rounded-filter"],
                )
                cand_search = gr.Textbox(
                    label="Search district name", placeholder="e.g. Nadheem",
                    elem_classes=["rounded-filter"],
                )
            cand_map = gr.HTML(build_candidate_map(cand_sub0, _cc0))
            cand_sel_trigger = gr.Textbox(elem_id="cand-sel-trigger", container=False, show_label=False)
            cand_rows = gr.HTML(build_candidate_rows(cand_sub0))

            cand_inputs = [cand_company, cand_zone, cand_search]
            for ctrl in cand_inputs:
                ctrl.change(update_candidates, inputs=cand_inputs, outputs=[cand_map, cand_stat, cand_rows])
            cand_sel_trigger.change(
                focus_candidate_from_trigger, inputs=cand_inputs + [cand_sel_trigger], outputs=cand_map
            )

        with gr.Tab("💬 Advisor chat"):
            gr.HTML(
                '<div class="mini-stat-row">'
                '<div class="mini-stat">'
                '<div class="stat-label"><span class="stat-dot" style="background:' + COLOR_ACCENT + '"></span>GROUNDING</div>'
                f'<div class="stat-value">{len(advisor.rag.documents)}</div>'
                '<div class="stat-caption">sourced market documents (RAG)</div>'
                '</div>'
                '<div class="mini-stat">'
                '<div class="stat-label"><span class="stat-dot" style="background:' + COLOR_SUPPLY + '"></span>LIVE TOOLS</div>'
                '<div class="stat-value">3</div>'
                '<div class="stat-caption">gap-score functions the model can call</div>'
                '</div></div>'
            )
            gr.Markdown(
                "Ask a general question like *\"where do we most need to build?\"*, "
                "or ask the advisor to score a specific candidate site (e.g. "
                "*\"score a site at 24.80, 46.70\"*). Supply points are real "
                "courier branches (Naqel, Aramex, SMSA, DHL), not government "
                "industrial zones - see the Map tab for the full list."
            )
            gr.ChatInterface(chat_fn)
            gr.HTML(
                "<div id='legend-note'>Powered by retrieval-augmented generation over "
                "9 sourced market documents, plus a live gap-score tool call.</div>"
            )

if __name__ == "__main__":
    print("Starting server... a local URL will appear below shortly.")
    demo.launch(server_name="0.0.0.0", server_port=7860)
