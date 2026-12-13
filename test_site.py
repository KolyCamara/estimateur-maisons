"""Construit puis vérifie le site : python test_site.py"""
import json
import unittest
from html.parser import HTMLParser

import build


class Collect(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.scripts = [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.scripts += tag == "script" or any(k.startswith("on") for k in a)
        self.ids += [a["id"]] if "id" in a else []
        self.links += [a[k] for k in ("href", "src") if k in a]


def parse(name):
    c = Collect()
    c.feed((build.DIST / name).read_text(encoding="utf-8"))
    return c


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build()
        cls.r = json.loads((build.ROOT / "results.json").read_text(encoding="utf-8"))

    def test_links_and_no_javascript(self):
        for name, _ in build.PAGES:
            page = parse(name)
            self.assertEqual(page.scripts, 0)
            self.assertEqual(len(page.ids), len(set(page.ids)))
            for link in page.links:
                if not link.startswith("http"):
                    target, _, fragment = link.partition("#")
                    if target:
                        self.assertTrue((build.DIST / target).is_file(), link)
                    if fragment:
                        self.assertIn(fragment, page.ids, link)

    def test_every_choice_has_a_result(self):
        expected = 1
        for values in self.r["choix"].values():
            expected *= len(values)
        self.assertEqual(sum(i.startswith("r-") for i in parse("index.html").ids), expected)

    def test_estimates_are_coherent(self):
        price = {(c["s"], c["q"], c["y"], c["g"]): c for c in self.r["grille"]}
        for (s, q, y, g), c in price.items():
            self.assertTrue(0 < c["bas"] < c["prix"] < c["haut"])
            if (s, q + 1, y, g) in price:
                self.assertGreater(price[s, q + 1, y, g]["prix"], c["prix"])


if __name__ == "__main__":
    unittest.main()
