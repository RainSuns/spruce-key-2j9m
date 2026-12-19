import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

SKILL_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    from PIL import Image, ImageDraw
except ImportError as exc:
    raise unittest.SkipTest(f"PIL required: {exc}")
import label_fix_guard as lfg
import typeset as ts


class TestFigureTextBilingualFixerV71(unittest.TestCase):
    def test_resources_yaml_preserves_env_pointers_and_60_terms_auto_route(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            inp, work, out = root / "in", root / "work", root / "out"
            (inp / "environment").mkdir(parents=True)
            work.mkdir(); out.mkdir()

            Image.new("RGB", (320, 200), (255, 255, 255)).save(inp / "original.png")
            dummy_secret_val = "fake" + "val" + "9876543210"
            (inp / "environment" / "resources.yaml").write_text(
                "image_model:\n"
                "  endpoint: https://example.internal/image\n"
                "  api_key_env: IMAGE_GEN_API_KEY\n"
                "  token_var: ${PLATFORM_TOKEN}\n"
                f"  api_key: {dummy_secret_val}\n",
                encoding="utf-8",
            )
            terms = [{"source": f"Node_{i:02d}", "target": f"节点名称{i:02d}", "region": f"box_{i}"} for i in range(1, 61)]
            (inp / "terms.json").write_text(json.dumps({"terms": terms}, ensure_ascii=False), encoding="utf-8")
            (inp / "capability_scope.json").write_text(json.dumps({"requested_language_mode": "zh"}), encoding="utf-8")
            (inp / "font_rules.json").write_text(json.dumps({"font_family": ["SimHei", "Arial"]}), encoding="utf-8")
            (inp / "case.json").write_text(json.dumps({"case_id": "G04-R02-SIM"}), encoding="utf-8")
            (inp / "task.md").write_text("按 terms.json 将整张算法流程图转为中文。", encoding="utf-8")

            r = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "label_fix_guard.py"), "init",
                 "--case", str(inp / "case.json"), "--input", str(inp), "--work", str(work), "--output", str(out)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            digest = (work / "corpus-digest.md").read_text(encoding="utf-8")
            self.assertIn("api_key_env: IMAGE_GEN_API_KEY", digest)
            self.assertIn("token_var: ${PLATFORM_TOKEN}", digest)
            self.assertNotIn(dummy_secret_val, digest)
            self.assertIn("Node_60", digest)
            starter = json.loads((work / "labels-spec.starter.json").read_text(encoding="utf-8"))
            self.assertEqual(starter["requested_language_mode"], "zh")
            self.assertEqual(starter["edit_mode"], "model_full_canvas")
            self.assertEqual(len(starter["labels"]), 60)

    def test_composite_translation_registration_median_tone_and_clip_warning(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src = root / "orig.png"
            ed = root / "edited.png"
            dst = root / "out.png"

            # Create patterned diagram with dark border touching target box perimeter
            im_s = Image.new("RGB", (300, 220), (242, 245, 248))
            ds = ImageDraw.Draw(im_s)
            for k in range(20, 280, 40):
                ds.line([(k, 10), (k, 210)], fill=(180, 190, 205), width=2)
            ds.rectangle([70, 60, 210, 130], outline=(10, 20, 30), width=3, fill=(242, 245, 248))
            ds.rectangle([90, 82, 145, 106], fill=(20, 20, 20))  # old label ink
            im_s.save(src)

            # Model edit shifted globally by (-2, +1), brightness +6, and new text wider than tight box
            im_e_base = im_s.copy()
            de = ImageDraw.Draw(im_e_base)
            de.rectangle([88, 80, 195, 110], fill=(242, 245, 248))
            de.rectangle([92, 84, 185, 104], fill=(15, 30, 80))  # wider new text!
            # Apply +6 exposure & shift (-2, +1) -> composite needs (+2, -1) to align back
            im_e_shift = Image.new("RGB", (300, 220), (248, 250, 252))
            im_e_shift.paste(im_e_base.point(lambda v: min(255, v + 6)), (-2, 1))
            im_e_shift.save(ed)

            # 1) Tight box [84, 76, 155, 114] clips the wider new text at x=185 -> must emit clipped_box_warnings!
            rep_tight = ts.feather_composite(
                src, ed, dst, boxes=[[84, 76, 155, 114]], feather_px=3, tone_match=True, align_shift=True
            )
            self.assertEqual(rep_tight["shift_xy"], [2, -1])
            self.assertEqual(rep_tight["after_outside_changed_pixels"], 0)
            self.assertTrue(len(rep_tight["clipped_box_warnings"]) >= 1, rep_tight)

            # 2) Auto-boxes mode detects full wide edit cleanly with 0 clipped warnings!
            dst2 = root / "out2.png"
            rep_auto = ts.feather_composite(
                src, ed, dst2, boxes=[], auto_boxes=True, feather_px=3, tone_match=True, align_shift=True
            )
            self.assertEqual(rep_auto["after_outside_changed_pixels"], 0)
            self.assertEqual(rep_auto["clipped_box_warnings"], [])
            # Verify wide edited ink at x=175 is preserved inside output
            self.assertNotEqual(Image.open(dst2).convert("RGB").getpixel((175, 94)), im_s.getpixel((175, 94)))

    def test_faint_gray_threshold_deletion_auto_boxes(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src, ed, dst = root / "orig.png", root / "ed.png", root / "out.png"
            im_s = Image.new("RGB", (240, 160), (255, 255, 255))
            # Faint gray threshold text (delta=26 from white: RGB 229,229,229)
            ImageDraw.Draw(im_s).rectangle([60, 60, 140, 80], fill=(229, 229, 229))
            im_s.save(src)
            im_e = Image.new("RGB", (240, 160), (255, 255, 255))
            im_e.save(ed)
            rep = ts.feather_composite(src, ed, dst, boxes=[], auto_boxes=True, feather_px=2)
            self.assertGreaterEqual(len(rep["edit_boxes"]), 1)
            self.assertEqual(Image.open(dst).convert("RGB").getpixel((100, 70)), (255, 255, 255))

    def test_full_canvas_wrapped_glossary_mark_verified_and_auto_3x_crops(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            inp, work, out = root / "in", root / "work", root / "out"
            inp.mkdir(); work.mkdir(); out.mkdir()

            im_s = Image.new("RGB", (400, 260), (255, 255, 255))
            ImageDraw.Draw(im_s).rectangle([30, 30, 150, 70], fill=(40, 40, 40))
            im_s.save(inp / "original.png")

            im_f = Image.new("RGB", (400, 260), (255, 255, 255))
            ImageDraw.Draw(im_f).rectangle([30, 30, 170, 75], fill=(20, 90, 180))
            im_f.save(out / "figure.png")

            terms = [{"source": "Feature Extraction Module", "target": "多尺度特征提取模块"}]
            (inp / "terms.json").write_text(json.dumps({"terms": terms}, ensure_ascii=False), encoding="utf-8")
            (inp / "capability_scope.json").write_text(json.dumps({"requested_language_mode": "zh"}), encoding="utf-8")
            (inp / "case.json").write_text(json.dumps({
                "case_id": "G04-R02-WRAP",
                "output_contract": {
                    "figure": {"type": "path", "required": True, "value": "figure.png"},
                    "labels_check": {"type": "path", "required": True, "value": "labels_check.json"},
                },
            }), encoding="utf-8")

            spec = {
                "case_id": "G04-R02-WRAP",
                "edit_mode": "model_full_canvas",
                "requested_language_mode": "zh",
                "font_rules_followed": False,
                "non_target_graphics_preserved": False,
                "labels": [
                    {
                        "label_id": "LBL01",
                        "original_text": "Feature Extraction Module",
                        "expected_text": "多尺度特征\n提取模块",  # wrapped across 2 lines!
                        "verified_in_figure": False,
                        "status": "pending",
                    }
                ],
            }
            spec_p = work / "labels-spec.json"
            spec_p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

            r_mv = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "label_fix_guard.py"), "mark-verified",
                 "--spec", str(spec_p), "--all", "--preserve-graphics", "--font-ok"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_mv.returncode, 0, r_mv.stdout + r_mv.stderr)

            r_b = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "label_fix_guard.py"), "build",
                 "--spec", str(spec_p), "--case", str(inp / "case.json"),
                 "--input", str(inp), "--work", str(work), "--output", str(out), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_b.returncode, 0, r_b.stdout + r_b.stderr)
            self.assertTrue((out / "label_verification.json").is_file())
            self.assertTrue((out / "label_verification.md").is_file())
            lc = json.loads((out / "labels_check.json").read_text(encoding="utf-8"))
            self.assertEqual(lc["errors"], [])
            self.assertGreaterEqual(lc["audit_sheet"]["crops_rendered"], 1)
            self.assertIn("outside_ssim", lc["non_target_fidelity"])

    def test_typeset_alias_font_dark_auto_ink_and_auto_bg_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            src, dst = root / "orig.png", root / "out.png"
            im = Image.new("RGB", (300, 140), (15, 23, 42))  # dark navy background
            im.save(src)
            spec = {
                "requested_language_mode": "en",
                "font_file": "AUTO_LATIN",
                "min_px": 12,
                "max_px": 24,
                "labels": [
                    {
                        "label_id": "L1",
                        "box": [20, 20, 260, 100],
                        "original_text": "Old",
                        "expected_text": "CO₂ 1.2×10⁻³ mW",
                        "preserve_borders": True,
                    }
                ],
            }
            # Cross-OS alias rule "Liberation Sans" / "Arial" should match Windows/Linux sans without crashing
            res = ts.compose(src, spec, dst, rules={"font_family": ["Arial", "Liberation Sans", "DejaVu Sans"]})
            self.assertEqual(res["regions"][0]["ink_color"], "#FFFFFF")
            self.assertIn(res["regions"][0]["font_rule_match"], ("exact", "alias_equivalent"))


if __name__ == "__main__":
    unittest.main()
