"""Validate the GitHub profile art and its README references offline."""
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"


def svg_files():
    return (p for p in ASSETS.rglob("*") if p.suffix.lower() == ".svg" and p.is_file())


class ProfileAssetsTests(unittest.TestCase):
    def test_readme_references_resolve_with_exact_case(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        paths = set(re.findall(r'assets/[^"\s<>)]*?\.svg', text, re.IGNORECASE))
        self.assertTrue(any(path.startswith("assets/marks/") for path in paths))
        files = {p.relative_to(ROOT).as_posix() for p in svg_files()}
        self.assertFalse(paths - files, sorted(paths - files))

    def test_svg_geometry_and_paint_references(self):
        for path in svg_files():
            with self.subTest(asset=path.name):
                svg = ET.parse(path).getroot()
                self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                _, _, width, height = map(float, svg.attrib["viewBox"].split())
                self.assertGreater(min(width, height), 0)
                ids = [node.get("id") for node in svg.iter() if node.get("id")]
                self.assertEqual(len(ids), len(set(ids)))
                refs = set(re.findall(r"url\(#([^)]+)\)", path.read_text(encoding="utf-8")))
                self.assertFalse(refs - set(ids))

    def test_theme_variants_do_not_shift_layout(self):
        pairs = {p.with_name(p.stem.rsplit("-", 1)[0]) for p in svg_files()
                 if p.stem.endswith(("-dark", "-light"))}
        self.assertIn(ASSETS / "cover", pairs)
        for base in pairs:
            with self.subTest(asset=base.name):
                dark, light = [ET.parse(base.with_name(f"{base.name}-{theme}.svg")).getroot()
                               for theme in ("dark", "light")]
                self.assertEqual(dark.attrib["viewBox"], light.attrib["viewBox"])
