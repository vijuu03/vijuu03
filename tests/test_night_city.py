import json
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import night_city as nc
from botanical import style_snake
import render_datastory as data


class NightCityTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(data.DATA_JSON.read_text(encoding="utf-8"))
        self.profile["username"] = data.USERNAME

    def test_city_maps_every_day_including_leap_day(self):
        first = date(2024, 1, 1)
        days = {(first + timedelta(days=i)).isoformat(): i % 5 for i in range(365)}
        self.profile["contrib_days"] = days
        root = ET.fromstring(nc.city(self.profile))
        cells = root.findall('.//*[@data-day]')
        self.assertEqual(len(cells), 365)
        self.assertEqual({cell.get("data-day"):int(cell.get("data-level")) for cell in cells}, days)
        self.assertEqual(len(root.findall('.//*[@class="rise"]')), sum(bool(n) for n in days.values()))

    def test_empty_grid_is_honest(self):
        self.profile["contrib_days"] = dict.fromkeys(self.profile["contrib_days"],0)
        self.profile["total_contributions"] = None
        svg = nc.city(self.profile)
        self.assertNotIn('class="rise"',svg)
        self.assertIn('>0</text>',svg)
        self.assertNotIn('>None<',svg)

    def test_both_streaks_and_static_frame(self):
        self.profile["streaks"] = {"current":1, "longest":29}
        svg = nc.stats(self.profile)
        for s in ("Current streak","Longest streak","1","29","day","days"):
            self.assertIn(f">{s}</text>",svg)
        self.assertIn("prefers-reduced-motion:reduce",svg)

    def test_activity_calendar_matches_city_by_date_and_color(self):
        calendar = ET.fromstring(data.graph_svg(self.profile["contrib_days"]))
        city = ET.fromstring(nc.city(self.profile))
        def plots(root):
            return {plot.get("data-day"): int(plot.get("data-level"))
                    for plot in root.findall('.//*[@data-day]')}
        self.assertEqual(len(plots(calendar)), 365)
        self.assertEqual(plots(calendar), plots(city))
        for cell in calendar.findall('.//*[@data-day]'):
            self.assertEqual(cell[-1].get("fill"), nc.LEVELS[int(cell.get("data-level"))])

    def test_snake_animates_on_the_shared_grid(self):
        source = ('<svg viewBox="-16 -32 880 192"><style>'
                  ':root{--cb:#abc;--cs:#abc;--ce:#abc;--c0:#aaa;--c1:#bbb;--c2:#ccc;--c3:#ddd;--c4:#eee}'
                  '@keyframes s0{50%{transform:translate(16px,0px)}}'
                  '.c.c1{fill:var(--c2)}.s.s0{animation-name:s0}</style>'
                  '<rect class="c c1" x="2" y="2"/><rect class="s s0"/></svg>')
        themed = style_snake(source, dark=True)
        root = ET.fromstring(themed)
        self.assertEqual(root.get("width"), str(nc.W))
        self.assertEqual(root.find('.//*[@class="c c1"]').get("fill"), nc.LEVELS[2])
        self.assertIn('@keyframes s0{50%{transform:translate(16px,0px)}}', themed)
        self.assertIn('.s.s0{animation-name:s0}', themed)
        self.assertIn('prefers-reduced-motion:reduce', themed)
        for i, color in enumerate(nc.LEVELS):
            self.assertIn(f'--c{i}:{color}', themed)

    def test_offline_render_is_self_contained_and_repeatable(self):
        icons = (nc.ROOT / "profile/icons.json").read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            (tmp / "profile").mkdir()
            (tmp / "profile/icons.json").write_bytes(icons)
            with patch.object(nc,"ROOT",tmp), patch.object(nc,"ART",tmp/"assets/night"), \
                    patch.object(nc,"urlopen",side_effect=AssertionError("Unexpected network call")):
                first = nc.render(self.profile, data.USERNAME, True, data.graph_svg)
                second = nc.render(self.profile, data.USERNAME, True, data.graph_svg)
                self.assertEqual(first,second)
                for path, svg in first.items():
                    ET.fromstring(svg)
                    self.assertNotRegex(svg,r'<script|href="https?://')
                    self.assertEqual(path.read_text(encoding="utf-8"),svg)
                readme = data.README.read_text(encoding="utf-8")
                for src in re.findall(r'<img src="([^"]+)"',readme):
                    if not src.startswith("https://"):
                        self.assertIn(tmp/src,first)
                self.assertNotIn("xi3ju",readme)
                self.assertIn("contribution-grid-snake",readme)
                self.assertNotIn("contribution-graph.svg",readme)
                self.assertIn("assets/night/city.svg",readme)
                for repo in data.PROJECT_REPOS:
                    self.assertIn(f"github.com/{data.USERNAME}/{repo}", readme)

