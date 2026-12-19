"""Surgical v7.5.0 helpers for figure-series-style-unifier (G01):
- Extended W3C CSS named colors + RGB/HSL saturation & luma analysis
- Role-separated palette harmonization (eliminating background/text/marker/fill==stroke collapse)
- Canonical-protecting idempotent term replacement & reversed-header / multi-alias terms loader
- Programmatic SVG geometry & visual parity audit (icon-text overlap, viewBox clipping, fill==stroke)
"""

from __future__ import annotations

import colorsys
import csv
import json
import math
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
from typing import Any, Callable

sys.dont_write_bytecode = True

EXTRA_CSS_NAMED_COLORS = {
    "aliceblue": "#f0f8ff", "antiquewhite": "#faebd7", "aquamarine": "#7fffd4", "azure": "#f0ffff",
    "bisque": "#ffe4c4", "blanchedalmond": "#ffebcd", "blueviolet": "#8a2be2", "burlywood": "#deb887",
    "chartreuse": "#7fff00", "cornsilk": "#fff8dc", "darkcyan": "#008b8b", "darkgoldenrod": "#b8860b",
    "darkkhaki": "#bdb76b", "darkmagenta": "#8b008b", "darkolivegreen": "#556b2f", "darkorchid": "#9932cc",
    "darksalmon": "#e9967a", "darkseagreen": "#8fbc8f", "darkslateblue": "#483d8b", "darkslategrey": "#2f4f4f",
    "darkturquoise": "#00ced1", "darkviolet": "#9400d3", "deeppink": "#ff1493", "dimgrey": "#696969",
    "floralwhite": "#fffaf0", "ghostwhite": "#f8f8ff", "greenyellow": "#adff2f", "honeydew": "#f0fff0",
    "hotpink": "#ff69b4", "indianred": "#cd5c5c", "lavenderblush": "#fff0f5", "lawngreen": "#7cfc00",
    "lemonchiffon": "#fffacd", "lightblue": "#add8e6", "lightcoral": "#f08080", "lightcyan": "#e0ffff",
    "lightgoldenrodyellow": "#fafad2", "lightgreen": "#90ee90", "lightpink": "#ffb6c1", "lightsalmon": "#ffa07a",
    "lightseagreen": "#20b2aa", "lightskyblue": "#87cefa", "lightslategrey": "#778899", "lightsteelblue": "#b0c4de",
    "lightyellow": "#ffffe0", "lime": "#00ff00", "linen": "#faf0e6", "mediumaquamarine": "#66cdaa",
    "mediumblue": "#0000cd", "mediumorchid": "#ba55d3", "mediumpurple": "#9370db", "mediumslateblue": "#7b68ee",
    "mediumspringgreen": "#00fa9a", "mediumturquoise": "#48d1cc", "mediumvioletred": "#c71585", "mintcream": "#f5fffa",
    "mistyrose": "#ffe4e1", "moccasin": "#ffe4b5", "navajowhite": "#ffdead", "oldlace": "#fdf5e6",
    "olivedrab": "#6b8e23", "orangered": "#ff4500", "orchid": "#da70d6", "palegoldenrod": "#eee8aa",
    "palegreen": "#98fb98", "paleturquoise": "#afeeee", "palevioletred": "#db7093", "papayawhip": "#ffefd5",
    "peachpuff": "#ffdab9", "plum": "#dda0dd", "powderblue": "#b0e0e6", "rebeccapurple": "#663399",
    "rosybrown": "#bc8f8f", "saddlebrown": "#8b4513", "salmon": "#fa8072", "sandybrown": "#f4a460",
    "seashell": "#fff5ee", "slateblue": "#6a5acd", "snow": "#fffafa", "springgreen": "#00ff7f",
    "thistle": "#d8bfd8", "turquoise": "#40e0d0", "wheat": "#f5deb3",
}


def hex_to_rgb(hx: str) -> tuple[int, int, int] | None:
    if not isinstance(hx, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", hx.strip()):
        return None
    s = hx.strip()
    return int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16)


def color_luma_sat(hx: str) -> tuple[float, float]:
    """Return (luma 0..255, HSV saturation 0..1)."""
    rgb = hex_to_rgb(hx)
    if not rgb:
        return 128.0, 0.0
    r, g, b = rgb
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    _, sat, _ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    return luma, sat


def nearest_hex_perceptual(src_hex: str, pool: list[str]) -> str:
    """Weighted redmean RGB distance for better hue preservation than naive Euclidean RGB."""
    s_rgb = hex_to_rgb(src_hex)
    if not s_rgb or not pool:
        return src_hex
    best = pool[0]
    best_d = float("inf")
    r1, g1, b1 = s_rgb
    for cand in pool:
        c_rgb = hex_to_rgb(cand)
        if not c_rgb:
            continue
        r2, g2, b2 = c_rgb
        rmean = 0.5 * (r1 + r2)
        dr, dg, db = r1 - r2, g1 - g2, b1 - b2
        d = (2.0 + rmean / 256.0) * dr * dr + 4.0 * dg * dg + (2.0 + (255.0 - rmean) / 256.0) * db * db
        if d < best_d:
            best_d = d
            best = cand
    return best


def build_role_palette(
    style: dict[str, Any],
    raw_pal_hexes: set[str],
    norm_color_fn: Callable[[str], str],
    style_val_fn: Callable[..., Any],
) -> dict[str, Any]:
    """Partition locked palette into strict semantic roles so chromatic/text/bg/marker never collapse."""
    bg_hex = norm_color_fn(str(style_val_fn(style, "background", default="") or ""))
    if not hex_to_rgb(bg_hex):
        bg_hex = "#ffffff"
    text_hex = norm_color_fn(str(style_val_fn(style, "text_color", "text_primary", "ink", default="") or ""))
    conn_hex = norm_color_fn(str(style_val_fn(style, "connector_color", "arrow_color", "border_color", "stroke_color", default="") or ""))
    surface_hex = norm_color_fn(str(style_val_fn(style, "card_fill", "surface", "node_fill", "panel_bg", default="") or ""))

    valid_hexes = sorted(c for c in raw_pal_hexes if hex_to_rgb(c))
    neutrals_in_pal: list[str] = []
    chromatics: list[str] = []
    for hx in valid_hexes:
        if hx == bg_hex:
            continue
        luma, sat = color_luma_sat(hx)
        if sat < 0.14 or luma < 28 or luma > 242:
            neutrals_in_pal.append(hx)
        else:
            chromatics.append(hx)

    if not hex_to_rgb(text_hex):
        dark_neuts = [c for c in neutrals_in_pal if color_luma_sat(c)[0] <= 95]
        text_hex = min(dark_neuts, key=lambda c: color_luma_sat(c)[0]) if dark_neuts else "#1f2937"
    if not hex_to_rgb(conn_hex):
        mid_neuts = [c for c in neutrals_in_pal if 35 <= color_luma_sat(c)[0] <= 155 and c != text_hex]
        conn_hex = mid_neuts[0] if mid_neuts else (text_hex if color_luma_sat(text_hex)[0] >= 35 else "#4b5563")
    if not hex_to_rgb(surface_hex):
        light_neuts = [c for c in neutrals_in_pal if 210 <= color_luma_sat(c)[0] <= 250 and c != bg_hex]
        surface_hex = light_neuts[0] if light_neuts else "#f8fafc"

    chromatic_pool = [c for c in chromatics if c not in (bg_hex, text_hex)]
    if not chromatic_pool:
        chromatic_pool = [c for c in valid_hexes if c not in (bg_hex, text_hex)]

    return {
        "background": bg_hex,
        "text_ink": text_hex,
        "connector_ink": conn_hex,
        "card_surface": surface_hex,
        "chromatic_pool": chromatic_pool,
        "allowed_all": set(valid_hexes) | {bg_hex, text_hex, conn_hex, surface_hex, "#ffffff", "#000000"},
    }


def extract_term_map_extended(rows: list[dict[str, str]]) -> dict[str, str]:
    """Handle standard (source,target), reversed (canonical,aliases), and ;/| multi-aliases."""
    out: dict[str, str] = {}
    if not rows:
        return out
    headers = [h for h in rows[0].keys() if h and h.strip()]
    src_keys = {"old", "source", "variant", "variants", "alias", "aliases", "synonym", "synonyms", "from", "before", "raw", "nonstandard", "original", "term", "wrong"}
    tgt_keys = {"new", "target", "canonical", "to", "after", "standard", "preferred", "replacement", "correct", "unified", "normalized"}

    sk = next((h for h in headers if h.strip().lower() in src_keys), None)
    tk = next((h for h in headers if h.strip().lower() in tgt_keys and h != sk), None)
    if not sk and tk:
        sk = next((h for h in headers if h != tk), None)
    elif not tk and sk:
        tk = next((h for h in headers if h != sk), None)
    elif not sk and not tk and len(headers) >= 2:
        sk, tk = headers[0], headers[1]
    if not (sk and tk):
        return out

    for r in rows:
        raw_src = str(r.get(sk) or "").strip()
        dst = str(r.get(tk) or "").strip()
        if not raw_src or not dst:
            continue
        # Support ; or | separated alias lists (e.g., "ml; mls; ML" -> "mL")
        parts = [p.strip() for p in re.split(r"[;|]", raw_src) if p.strip()] if (";" in raw_src or "|" in raw_src) else [raw_src]
        for a in parts:
            if a and a != dst:
                out[a] = dst
    return out


def load_terms_from_input_dir(input_dir: pathlib.Path) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Auto-discover terms.csv / glossary.csv / terms.json in input_dir."""
    rows: list[dict[str, str]] = []
    tmap: dict[str, str] = {}
    for p in sorted(input_dir.rglob("*")):
        if not p.is_file():
            continue
        nl = p.name.lower()
        if not any(tok in nl for tok in ("term", "gloss")):
            continue
        if p.suffix.lower() in (".csv", ".tsv"):
            try:
                delim = "\t" if p.suffix.lower() == ".tsv" else ","
                with p.open("r", encoding="utf-8-sig", newline="") as fh:
                    cur = list(csv.DictReader(fh, delimiter=delim))
                rows.extend(cur)
                tmap.update(extract_term_map_extended(cur))
            except Exception:
                pass
        elif p.suffix.lower() == ".json":
            try:
                d = json.loads(p.read_text(encoding="utf-8-sig"))
                if isinstance(d, dict):
                    for k, v in d.items():
                        if isinstance(v, str) and k.strip() and v.strip() and k.strip() != v.strip():
                            tmap[k.strip()] = v.strip()
                        elif isinstance(v, list):
                            for item in v:
                                if isinstance(item, dict):
                                    tmap.update(extract_term_map_extended([item]))
                elif isinstance(d, list):
                    tmap.update(extract_term_map_extended([x for x in d if isinstance(x, dict)]))
            except Exception:
                pass
    return rows, tmap


def apply_terms_canonical_safe(
    text: str | None,
    terms: dict[str, str],
    changes: list[tuple[str, str]] | None = None,
) -> str | None:
    """Single-pass canonical-protecting replacement: never double-replaces 'PBS' inside 'PBS buffer'."""
    if not text or not terms:
        return text
    active = {k: v for k, v in terms.items() if k and v and k != v}
    if not active:
        return text
    # Include canonical targets that contain a source key so they match verbatim first (no-op protection!)
    protected_canonicals = {
        v for v in active.values()
        if any(k in v for k in active)
    }
    all_tokens = sorted(set(active.keys()) | protected_canonicals, key=len, reverse=True)
    pat = "|".join(
        (r"(?<![A-Za-z0-9_])" if tok[0].isascii() and tok[0].isalnum() else "")
        + re.escape(tok)
        + (r"(?![A-Za-z0-9_])" if tok[-1].isascii() and tok[-1].isalnum() else "")
        for tok in all_tokens
    )

    def _repl(m: re.Match[str]) -> str:
        hit = m.group(0)
        if hit in protected_canonicals and hit not in active:
            return hit
        dst = active.get(hit, hit)
        if changes is not None and hit != dst:
            changes.append((hit, dst))
        return dst

    return re.sub(pat, _repl, text)


def find_remaining_source_terms(raw_txt: str, term_map: dict[str, str]) -> list[str]:
    """Check for truly unreplaced source terms while ignoring occurrences already inside canonical target terms."""
    active = {k: v for k, v in (term_map or {}).items() if k and v and k != v}
    if not active or not raw_txt:
        return []
    # Mask out already-canonical occurrences containing any source token before checking leaks
    masked = raw_txt
    for canon in sorted({v for v in active.values() if any(k in v for k in active)}, key=len, reverse=True):
        c_pat = (
            (r"(?<![A-Za-z0-9_])" if canon[0].isascii() and canon[0].isalnum() else "")
            + re.escape(canon)
            + (r"(?![A-Za-z0-9_])" if canon[-1].isascii() and canon[-1].isalnum() else "")
        )
        masked = re.sub(c_pat, " ", masked)
    leaked = []
    for k in active:
        k_pat = (
            (r"(?<![A-Za-z0-9_])" if k[0].isascii() and k[0].isalnum() else "")
            + re.escape(k)
            + (r"(?![A-Za-z0-9_])" if k[-1].isascii() and k[-1].isalnum() else "")
        )
        if re.search(k_pat, masked):
            leaked.append(k)
    return leaked


def is_literal_secret_line(line: str) -> bool:
    """Return True ONLY for raw hardcoded secrets; preserve api_key_env and ${ENV_VAR} lines."""
    s = line.strip()
    if not s or s.startswith("#"):
        return False
    m = re.match(r"^([A-Za-z0-9_.-]+)\s*[:=]\s*(.+)$", s)
    if not m:
        return False
    k, val = m.group(1).strip().lower(), m.group(2).strip().strip("\"'")
    if k.endswith(("_env", "_var", "_name")):
        return False
    if not any(tok in k for tok in ("api_key", "apikey", "token", "secret", "password", "passwd")):
        return False
    if not val or val.startswith(("$", "${", "<", "YOUR_", "REPLACE_")) or re.fullmatch(r"[A-Z][A-Z0-9_]{2,}", val):
        return False
    return len(val) >= 8


def programmatic_svg_visual_audit(
    svg_paths: list[tuple[str, pathlib.Path]],
    parse_num_fn: Callable[[Any, float], float],
    norm_color_fn: Callable[[str], str],
) -> dict[str, Any]:
    """Deterministic visual/geometry audit replacing fake visual PNG checks in text-only containers."""
    issues: list[str] = []
    per_panel: dict[str, Any] = {}
    all_fonts: set[str] = set()
    all_stroke_widths: set[str] = set()
    all_viewboxes: dict[str, str] = {}

    for rel, path in svg_paths:
        if not path.is_file():
            continue
        try:
            root = ET.fromstring(path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            issues.append(f"{rel}: svg_parse_error ({exc})")
            continue
        vb_raw = (root.get("viewBox") or "").replace(",", " ").split()
        vb_x, vb_y, vb_w, vb_h = (float(vb_raw[0]), float(vb_raw[1]), float(vb_raw[2]), float(vb_raw[3])) if len(vb_raw) == 4 else (0.0, 0.0, parse_num_fn(root.get("width"), 0.0), parse_num_fn(root.get("height"), 0.0))
        all_viewboxes[rel] = root.get("viewBox") or f"0 0 {vb_w:g} {vb_h:g}"

        # Identify <symbol> descendants so icon internals aren't miscounted as main canvas
        sym_nodes: set[ET.Element] = set()
        for el in root.iter():
            if el.tag.split("}")[-1] == "symbol":
                for d in el.iter():
                    sym_nodes.add(d)

        fill_eq_stroke = 0
        clipped_texts = 0
        use_text_overlaps = 0
        panel_fonts: set[str] = set()
        panel_fs: set[str] = set()
        panel_sw: set[str] = set()

        # Check fill==stroke and text clipping
        for el in root.iter():
            if el in sym_nodes:
                continue
            tag = el.tag.split("}")[-1]
            if tag in ("rect", "circle", "ellipse", "polygon", "path"):
                fl = norm_color_fn(el.get("fill") or "")
                st = norm_color_fn(el.get("stroke") or "")
                sw = parse_num_fn(el.get("stroke-width"), 0.0)
                if fl.startswith("#") and st.startswith("#") and fl == st and sw > 0:
                    fill_eq_stroke += 1
                if el.get("stroke-width"):
                    panel_sw.add(str(el.get("stroke-width")).strip())
                    all_stroke_widths.add(str(el.get("stroke-width")).strip())
            elif tag == "text":
                if el.get("font-family"):
                    panel_fonts.add(str(el.get("font-family")).strip())
                    all_fonts.add(str(el.get("font-family")).strip())
                if el.get("font-size"):
                    panel_fs.add(str(el.get("font-size")).strip())
                if vb_w > 0 and vb_h > 0 and el.get("x") and el.get("y"):
                    tx, ty = parse_num_fn(el.get("x"), 0.0), parse_num_fn(el.get("y"), 0.0)
                    if tx < vb_x - 8 or tx > vb_x + vb_w + 8 or ty < vb_y - 4 or ty > vb_y + vb_h + 8:
                        clipped_texts += 1

        # Check icon (<use>) vs direct sibling <text> overlap inside asset groups
        for g in root.iter():
            if g.tag.split("}")[-1] != "g" or g in sym_nodes:
                continue
            uses = [ch for ch in g if ch.tag.split("}")[-1] == "use"]
            texts = [ch for ch in g if ch.tag.split("}")[-1] == "text"]
            if not (uses and texts):
                continue
            for u in uses:
                tf = u.get("transform") or ""
                m_mat = re.search(r"matrix\(\s*([-0-9.eE+]+)\s+0\s+0\s+([-0-9.eE+]+)\s+([-0-9.eE+]+)\s+([-0-9.eE+]+)\s*\)", tf)
                if not m_mat:
                    continue
                sx, sy, tx_u, ty_u = map(float, m_mat.groups())
                uw, uh = parse_num_fn(u.get("width"), 0.0) * sx, parse_num_fn(u.get("height"), 0.0) * sy
                uy1, uy2 = ty_u, ty_u + uh
                for t_el in texts:
                    if t_el.get("y") is None:
                        continue
                    ty_t = parse_num_fn(t_el.get("y"), 0.0)
                    fs_t = parse_num_fn(t_el.get("font-size"), 14.0)
                    # Text baseline sits inside icon vertical span with >4px overlap
                    if (uy1 + 4.0) < (ty_t - fs_t * 0.75) < (uy2 - 4.0) or (uy1 + 4.0) < ty_t < (uy2 - 4.0):
                        use_text_overlaps += 1

        if fill_eq_stroke:
            issues.append(f"{rel}: {fill_eq_stroke} element(s) have fill==stroke")
        if clipped_texts:
            issues.append(f"{rel}: {clipped_texts} text node(s) outside viewBox")
        if use_text_overlaps:
            issues.append(f"{rel}: {use_text_overlaps} icon-vs-text vertical overlap(s)")

        per_panel[rel] = {
            "fonts": sorted(panel_fonts),
            "font_sizes": sorted(panel_fs),
            "stroke_widths": sorted(panel_sw),
            "fill_eq_stroke": fill_eq_stroke,
            "clipped_texts": clipped_texts,
            "use_text_overlaps": use_text_overlaps,
        }

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "series_fonts": sorted(all_fonts),
        "series_stroke_widths": sorted(all_stroke_widths),
        "viewBoxes": all_viewboxes,
        "panels": per_panel,
    }
