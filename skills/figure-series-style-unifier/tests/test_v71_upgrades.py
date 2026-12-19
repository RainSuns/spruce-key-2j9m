#!/usr/bin/env python3
"""v7.1.0 surgical upgrade tests for figure-series-style-unifier (05 / G01):
Covers 01-01..01-04 real-world failure modes without v7.0.0 bloat regressions:
- Neutral text/connector protection when text_color/connector_color omitted + <marker> alignment
- Safe cluster-bounded untagged font-size (preserves <tspan> subscripts & small ticks)
- Safe filled-card corner_radius (preserves sharp fill="none" plot frames & 100% bg rect)
- Exact alpha*opacity multiplication + full 148 CSS named colors + non-zero viewBox bg insertion
- <symbol> internal stroke-width preservation + flat placeholder auto-bind + prefixed IDs
- Numbered/parenthesized labels + card-with-bottom-label zero icon-text overlap + objects/icons manifest
- Reversed terms.csv headers + ;/| multi-aliases + 1-pass canonical-safe idempotency + unit normalization
- Nested PNG parent mkdir + api_key_env preservation in _probe_environment
"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

SKILL_DIR = Path(__file__).resolve().parent.parent
ENGINE = SKILL_DIR / "scripts" / "series_style_engine.py"
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import series_style_engine as m


FINE_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<defs><linearGradient id="g1"><stop offset="0%" stop-color="#0072b2"/></linearGradient></defs>'
    '<rect x="4" y="2" width="16" height="20" rx="3" fill="url(\'#g1\')" stroke="#1c4587" stroke-width="0.9"/>'
    '</svg>'
)


class TestSeriesV71Upgrades(unittest.TestCase):
    def test_0101_0102_neutral_text_marker_safe_fonts_sharp_plot_frame_and_opacity_multiply(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="300" viewBox="0 0 500 300">'
            '<defs>'
            '  <marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="4" orient="auto">'
            '    <path d="M0,0 L8,4 L0,8 z" fill="#ff0000"/>'
            '  </marker>'
            '</defs>'
            '<rect width="100%" height="100%" fill="#ffffff"/>'
            # Sharp data plot frame (fill="none") MUST stay sharp (no rx/ry)
            '<rect id="plot_frame" x="60" y="40" width="200" height="140" fill="none" stroke="#666666" stroke-width="1"/>'
            # Hairline gridline (0.5px) MUST NOT be thickened to 2px
            '<line id="grid_1" x1="60" y1="110" x2="260" y2="110" stroke="#cccccc" stroke-width="0.5"/>'
            # Bordered filled card (no rx) SHOULD receive corner_radius=8 and implicit stroke-width=2
            '<rect id="step_card" x="300" y="60" width="140" height="80" fill="rebeccapurple" stroke="#224466"/>'
            # Combined rgba alpha * existing fill-opacity -> 0.5 * 0.8 = 0.4
            '<rect id="translucent" x="300" y="160" width="140" height="40" fill="rgba(0, 114, 178, 0.5)" fill-opacity="0.8"/>'
            # Connector with marker
            '<path id="conn_1" d="M 260 110 L 300 110" fill="none" stroke="#444444" marker-end="url(#arr)"/>'
            # Dark neutral text (#333333) with chromatic-only palette (no text_color!) MUST NOT snap to bright blue
            '<text x="370" y="95" font-size="13" fill="#333333">H<tspan font-size="9">2</tspan>O Sample</text>'
            '<text x="370" y="120" font-size="15" fill="#222222">Buffer Stage</text>'
            # Small axis tick (8px) MUST NOT be inflated to 14px
            '<text x="55" y="180" font-size="8" fill="#333333">0.0</text>'
            '</svg>'
        )
        style = {
            "font": {"font_family": "DejaVu Sans", "label_font_size": "14"},
            "colors": {"primary": "#0072B2", "secondary": "#D55E00", "accent": "#009E73"},
            "connector_color": "#4B5563",
            "stroke": {"stroke_width": "2", "connector_width": "2.5"},
            "geometry": {"corner_radius": "8"},
        }
        out = m.harmonize(svg, style, {}, {})
        root = ET.fromstring(out)

        # Background 100% rect untouched (no rx)
        bg = next(e for e in root.iter() if e.tag.endswith("rect") and e.get("width") == "100%")
        self.assertIsNone(bg.get("rx"))

        # Plot frame fill="none" stays sharp
        pf = next(e for e in root.iter() if e.get("id") == "plot_frame")
        self.assertIsNone(pf.get("rx"))

        # Hairline gridline kept at 0.5
        gl = next(e for e in root.iter() if e.get("id") == "grid_1")
        self.assertEqual(gl.get("stroke-width"), "0.5")

        # Filled bordered card gets corner_radius=8 & implicit stroke-width=2 & rebeccapurple mapped to palette
        card = next(e for e in root.iter() if e.get("id") == "step_card")
        self.assertEqual(card.get("rx"), "8")
        self.assertEqual(card.get("stroke-width"), "2")
        self.assertIn(card.get("fill"), ("#0072b2", "#d55e00", "#009e73", "#4b5563"))

        # Alpha * fill-opacity = 0.4
        tr = next(e for e in root.iter() if e.get("id") == "translucent")
        self.assertEqual(tr.get("fill-opacity"), "0.4")

        # Marker arrowhead aligned to connector_color (#4b5563)
        mk_path = next(e for e in root.iter() if e.tag.endswith("marker"))[0]
        self.assertEqual(mk_path.get("fill"), "#4b5563")

        # Dark neutral text did NOT snap to bright chromatic blue/orange/green
        texts = [e for e in root.iter() if e.tag.endswith("text")]
        for t in texts:
            self.assertNotIn(t.get("fill"), ("#0072b2", "#d55e00", "#009e73"))
        # Body cluster texts (13 & 15) unified to 14, subscript tspan kept at 9, tiny tick kept at 8
        self.assertEqual(texts[0].get("font-size"), "14")
        self.assertEqual(texts[1].get("font-size"), "14")
        self.assertEqual(texts[0][0].get("font-size"), "9")
        self.assertEqual(texts[2].get("font-size"), "8")

        # Idempotency check
        self.assertEqual(out, m.harmonize(out, style, {}, {}))

    def test_0103_flat_placeholder_prefixed_id_card_no_text_overlap_and_symbol_stroke_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            inp = Path(td)
            (inp / "sample_tube.svg").write_text(FINE_ICON_SVG, encoding="utf-8")
            # Manifest using "objects" wrapper key!
            manifest = m._parse_assets_manifest(
                {"objects": {"sample_tube": {"href": "sample_tube.svg", "label": "Sample Tube"}}},
                inp,
            )
            self.assertTrue(manifest["assets"]["sample_tube"]["resolved"])
            svg = (
                '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300" viewBox="0 0 600 300">'
                '<rect id="bg" x="0" y="0" width="600" height="300" fill="#ffffff"/>'
                # Flat <rect> placeholder with prefixed ID
                '<rect id="step1_sample_tube" x="40" y="60" width="60" height="100" fill="#cccccc"/>'
                # Bordered card <g> with numbered label inside bottom band
                '<g transform="translate(240,60)">'
                '  <rect x="0" y="0" width="140" height="140" fill="#f8fafc" stroke="#2f5d8a" stroke-width="2"/>'
                '  <text x="70" y="128" font-size="14" text-anchor="middle">1. Sample Tube (5 mL)</text>'
                '</g>'
                '</svg>'
            )
            bound, facts = m.auto_bind_assets(svg, manifest, inp, {}, {})
            self.assertEqual(len(facts), 2)
            self.assertTrue(any(f["match"] == "flat_id" for f in facts))
            card_fact = next(f for f in facts if f["match"] == "label_ancestor")
            # Icon slot trimmed strictly above text baseline y=128 (h < 108) -> zero overlap!
            slot_y, slot_h = float(card_fact["slot"][1]), float(card_fact["slot"][3])
            self.assertLess(slot_y + slot_h, 118.0)

            # Harmonize with panel stroke_width=3.0 MUST preserve <symbol> internal stroke-width=0.9!
            out = m.harmonize(bound, {"font_family": "DejaVu Sans", "stroke_width": "3.0"}, {}, {})
            root = ET.fromstring(out)
            sym = next(e for e in root.iter() if e.tag.endswith("symbol"))
            sym_rect = next(e for e in sym.iter() if e.tag.endswith("rect"))
            self.assertEqual(sym_rect.get("stroke-width"), "0.9")
            # Quoted url('#g1') inside symbol was properly prefixed
            self.assertIn("sym_sample_tube_g1", sym_rect.get("fill") or "")

    def test_0104_reversed_terms_multi_alias_idempotency_and_unit_normalization_panel_check(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            inp, work, out = root / "in", root / "work", root / "out"
            inp.mkdir(); work.mkdir(); out.mkdir()
            # Reversed columns (canonical first, aliases second with ; and | separators) + unit normalization!
            (inp / "terms.csv").write_text(
                "canonical,aliases\n"
                "Microplate reader,plate reader; ELISA reader\n"
                "OD600,OD|O.D.\n"
                "10 mL,10 ml\n"
                "37 °C,37 C\n",
                encoding="utf-8",
            )
            (inp / "case.json").write_text(json.dumps({"case_id": "G01_0104_TERMS"}), encoding="utf-8")
            (inp / "series_a.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="240" viewBox="0 0 500 240">'
                '<text x="20" y="60" font-family="Times">Microplate reader and plate reader</text>'
                '<text x="20" y="110" font-family="Times">OD600 vs OD at 37 C (10 ml)</text>'
                '</svg>',
                encoding="utf-8",
            )
            # Spec intentionally omits term_replacements to verify cmd_build auto-loads terms.csv!
            spec = {
                "case_id": "G01_0104_TERMS",
                "style_tokens": {"font_family": "DejaVu Sans", "background": "#FBFCFE"},
                "target_svgs": ["series_a.svg"],
                "delivered_figures": [],
            }
            sp = work / "spec.json"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-B", str(ENGINE), "build", "--spec", str(sp), "--case", str(inp / "case.json"), "--input", str(inp), "--work", str(work), "--output", str(out), "--strict"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out_svg = (out / "series_a.svg").read_text(encoding="utf-8")
            # No double-replacement ("Microplate reader" stayed intact, "OD600" stayed intact)
            self.assertIn("Microplate reader and Microplate reader", out_svg)
            self.assertNotIn("MicroMicroplate", out_svg)
            self.assertIn("OD600 vs OD600 at 37 °C (10 mL)", out_svg)
            self.assertNotIn("OD600600", out_svg)
            # Consistency audit reports zero false-positive remaining_source_terms!
            cfg = json.loads((out / "style_config.json").read_text(encoding="utf-8"))
            self.assertEqual(cfg["consistency_audit"]["remaining_source_terms"], {})
            self.assertIn("font_sizes_by_panel", cfg["consistency_audit"])
            self.assertIn("stroke_widths_by_panel", cfg["consistency_audit"])

    def test_nonzero_viewbox_bg_insertion_nested_png_mkdir_and_env_secret_preservation(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -20 200 100"><text x="0" y="20">Hello</text></svg>'
        out = m.harmonize(svg, {"font_family": "DejaVu Sans", "background": "#FBFCFE"}, {}, {})
        root = ET.fromstring(out)
        bg = next(e for e in root.iter() if e.get("id") == "series_canvas_bg")
        self.assertEqual((bg.get("x"), bg.get("y"), bg.get("width"), bg.get("height")), ("-50", "-20", "200", "100"))
        # panel_check ignores series_canvas_bg cleanly!
        m.panel_check(svg, out, ["Hello"])

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            # Nested PNG parent directory created automatically by render()
            nested_png = d / "deep" / "sub" / "panel.png"
            m.render(out, nested_png)
            self.assertTrue(nested_png.is_file())
            # _probe_environment preserves api_key_env and ${VAR} while redacting literal secrets
            env_dir = d / "environment"
            env_dir.mkdir()
            (env_dir / "resources.yaml").write_text(
                "image_model:\n"
                "  api_key_env: BOHRIUM_IMG_KEY\n"
                "  token: ${SESSION_TOKEN}\n"
                "  secret: super_literal_hardcoded_secret_12345\n",
                encoding="utf-8",
            )
            info = m._probe_environment(d)
            self.assertIn("BOHRIUM_IMG_KEY", info["resources_yaml_preview"])
            self.assertIn("${SESSION_TOKEN}", info["resources_yaml_preview"])
            self.assertNotIn("super_literal_hardcoded_secret_12345", info["resources_yaml_preview"])


if __name__ == "__main__":
    unittest.main()
