"""Offline end-to-end tests of the monitor + research grouping using fake services."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import catalogue, research  # noqa: E402
from agent.ctx import Ctx  # noqa: E402
from agent.hsf import Page, Variant  # noqa: E402
from agent.stats import Stats  # noqa: E402


class FakeWoo:
    dry_run = False

    def __init__(self, products, variations=None):
        self.products_ = {p["id"]: p for p in products}
        self.vars = variations or {}
        self.writes = []

    def product(self, pid):
        return self.products_[pid]

    def variations(self, pid):
        return self.vars.get(pid, [])

    def get(self, path, params=None):
        _, pid, _, vid = path.strip("/").split("/")
        return next(v for v in self.vars[int(pid)] if v["id"] == int(vid))

    def update_product(self, pid, data):
        self.writes.append(("product", pid, data))
        p = self.products_[pid]
        for k, v in data.items():
            if k != "meta_data":
                p[k] = v
        for m in data.get("meta_data", []):
            p["meta_data"] = [x for x in p.get("meta_data", []) if x["key"] != m["key"]] + [m]

    def update_variation(self, pid, vid, data):
        self.writes.append(("variation", vid, data))
        self.get(f"/products/{pid}/variations/{vid}").update(data)


class FakeNotion:
    def __init__(self):
        self.log, self.notes = [], []

    def changelog(self, *a):
        self.log.append(a)

    def notify(self, *a, **k):
        self.notes.append(a)


class FakeReader:
    def __init__(self, pages):
        self.pages = pages

    def fetch(self, url):
        return self.pages[url]

    def search(self, q):
        return []


def product(**kw):
    base = {"id": 1, "name": "Brand Whey 2 lb", "type": "simple", "regular_price": "1900", "sale_price": "",
            "stock_status": "outofstock", "manage_stock": False, "images": [{"id": 1}], "description": "d",
            "categories": [{"slug": "protein"}], "meta_data": [{"key": "_hsf_url", "value": "https://h/p"}]}
    base.update(kw)
    return base


class MonitorTests(unittest.TestCase):
    def ctx(self, woo, pages):
        return Ctx(woo, None, FakeNotion(), FakeReader(pages), Stats(), apply=True)

    def test_simple_price_and_back_in_stock(self):
        woo = FakeWoo([product()])
        ctx = self.ctx(woo, {"https://h/p": Page("ok", "https://h/p", "Brand Whey 2 lb",
                                                  [Variant("Brand Whey 2 lb", 2000, True)])})
        catalogue.process_product(ctx, woo.product(1))
        p = woo.product(1)
        self.assertEqual((p["regular_price"], p["stock_status"]), ("2050", "instock"))
        self.assertEqual(ctx.stats.c["price_changes"], 1)
        self.assertEqual(ctx.stats.c["stock_changes"], 1)
        self.assertTrue(any(n[0] == "Back in stock" for n in ctx.notion.notes))
        self.assertEqual(len(ctx.notion.log), 2)

    def test_pack_size_mismatch_is_flagged_not_changed(self):
        woo = FakeWoo([product()])
        ctx = self.ctx(woo, {"https://h/p": Page("ok", "https://h/p", "Brand Whey 5 lb",
                                                  [Variant("Brand Whey 5 lb", 4000, True)])})
        catalogue.process_product(ctx, woo.product(1))
        self.assertEqual(woo.writes, [])
        self.assertTrue(ctx.stats.flags)

    def test_not_found_marks_out_of_stock_then_notifies_discontinued(self):
        woo = FakeWoo([product(stock_status="instock", meta_data=[
            {"key": "_hsf_url", "value": "https://h/p"}, {"key": "_hsf_missing_count", "value": "2"}])])
        ctx = self.ctx(woo, {"https://h/p": Page("not_found", "https://h/p", evidence="HTTP 404")})
        catalogue.process_product(ctx, woo.product(1))
        self.assertEqual(woo.product(1)["stock_status"], "outofstock")
        self.assertTrue(any(n[0] == "Possible discontinued product" for n in ctx.notion.notes))
        self.assertNotIn("status", [k for w in woo.writes for k in w[2]])  # never unpublished/deleted

    def test_variable_product_matches_variations(self):
        parent = product(id=2, type="variable")
        vs = [{"id": 10, "attributes": [{"option": "Chocolate"}, {"option": "2 lb"}], "regular_price": "1900",
               "sale_price": "", "stock_status": "instock", "manage_stock": False},
              {"id": 11, "attributes": [{"option": "Mango"}, {"option": "2 lb"}], "regular_price": "1900",
               "sale_price": "", "stock_status": "instock", "manage_stock": False}]
        woo = FakeWoo([parent], {2: vs})
        page = Page("ok", "https://h/p", "Brand Whey", [Variant("Chocolate / 2 lb", 2000, True),
                                                       Variant("Vanilla / 2 lb", 2100, True)])
        ctx = self.ctx(woo, {"https://h/p": page})
        catalogue.process_product(ctx, parent)
        self.assertEqual(vs[0]["regular_price"], "2050")
        self.assertEqual(vs[1]["regular_price"], "1900")  # Mango has no exact HSF match -> untouched
        self.assertTrue(any("Mango" in f for f in ctx.stats.flags))


class ResearchTests(unittest.TestCase):
    def test_grouping_merges_variants_not_formulations(self):
        items = [
            {"brand": "ON", "base_name": "Gold Standard 100% Whey", "flavour": "Chocolate", "size": "2 lb",
             "popularity_evidence": "a", "popularity_confidence": "medium"},
            {"brand": "ON", "base_name": "Gold Standard 100% Whey", "flavour": "Vanilla", "size": "2 lb",
             "popularity_evidence": "b", "popularity_confidence": "high"},
            {"brand": "ON", "base_name": "Gold Standard 100% Casein", "flavour": "Chocolate", "size": "2 lb"},
            {"brand": "ON", "base_name": "Gold Standard 100% Whey", "flavour": "Chocolate", "size": "2lb"},
        ]
        groups = research.group_items(items)
        self.assertEqual(len(groups), 2)
        whey = next(g for g in groups if "Whey" in g["base_name"])
        self.assertEqual(len(whey["items"]), 2)
        self.assertEqual(whey["conf"], "high")


if __name__ == "__main__":
    unittest.main()
