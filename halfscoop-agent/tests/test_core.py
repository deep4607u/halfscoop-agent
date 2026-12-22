import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import catalogue, hsf, llm, matcher, notion, pricing, publish, research  # noqa: E402
from agent.hsf import Variant  # noqa: E402
from agent.woo import Woo  # noqa: E402

PRICING = {"hsf_uplift": 50, "non_hsf_uplift_default": 50, "non_hsf_uplift_min": 50,
           "non_hsf_uplift_max": 100, "shipping_cost_inr": 0, "payment_fee_percent": 0.0}


class PricingTests(unittest.TestCase):
    def test_rule_a(self):
        p = pricing.propose(hsf_price=2000, pricing=PRICING)
        self.assertEqual(p.price, 2050)
        self.assertTrue(p.rule.startswith("A"))
        self.assertEqual(p.margin, 50)

    def test_rule_b_flags_default_uplift(self):
        p = pricing.propose(official_price=1500, pricing=PRICING)
        self.assertEqual(p.price, 1550)
        self.assertTrue(any("DEFAULT" in f for f in p.flags))
        self.assertIsNone(p.margin)

    def test_no_reference_price(self):
        p = pricing.propose(pricing=PRICING)
        self.assertIsNone(p.price)
        self.assertTrue(p.flags)

    def test_loss_flag(self):
        p = pricing.propose(hsf_price=1000, pricing={**PRICING, "shipping_cost_inr": 80})
        self.assertTrue(any(f.startswith("LOSS") for f in p.flags))


class MatcherTests(unittest.TestCase):
    def test_sizes(self):
        self.assertTrue(matcher.sizes_compatible("Whey 2 lb", "Whey 907g"))
        self.assertTrue(matcher.sizes_compatible("Whey 1kg", "Whey 1000 g"))
        self.assertFalse(matcher.sizes_compatible("Whey 1kg", "Whey 2kg"))
        self.assertIsNone(matcher.sizes_compatible("Whey", "Whey 2kg"))

    def test_best_variant_exact(self):
        vs = [Variant("Double Rich Chocolate / 2 lb", 100, True), Variant("Vanilla Ice Cream / 2 lb", 100, True),
              Variant("Double Rich Chocolate / 5 lb", 200, True)]
        v = matcher.best_variant(vs, "Double Rich Chocolate 2 lb", "Gold Standard Whey")
        self.assertEqual(v.name, "Double Rich Chocolate / 2 lb")

    def test_best_variant_ambiguous_returns_none(self):
        vs = [Variant("Chocolate 2 lb", 100, True), Variant("Chocolate 2 lb", 110, True)]
        self.assertIsNone(matcher.best_variant(vs, "Chocolate 2 lb"))

    def test_best_variant_wrong_size_rejected(self):
        vs = [Variant("Chocolate 5 lb", 100, True)]
        self.assertIsNone(matcher.best_variant(vs, "Chocolate 2 lb"))

    def test_different_formulation_not_merged(self):
        self.assertNotEqual(matcher.parent_key("ON", "Gold Standard 100% Whey"),
                            matcher.parent_key("ON", "Gold Standard 100% Casein"))

    def test_exists_in_catalogue(self):
        prods = [{"id": 1, "name": "Optimum Nutrition Gold Standard 100% Whey 2 lb Chocolate"}]
        self.assertIsNotNone(matcher.exists_in_catalogue("Optimum Nutrition", "Gold Standard 100% Whey", prods))
        self.assertIsNone(matcher.exists_in_catalogue("Optimum Nutrition", "Gold Standard 100% Casein", prods))


class PlanTests(unittest.TestCase):
    def test_price_and_stock_change(self):
        ch, notes, ev = catalogue.plan_price_stock("1900", "", "outofstock", False, Variant("x", 2000, True))
        self.assertEqual(ch, {"regular_price": "2050", "stock_status": "instock"})
        self.assertEqual([e[0] for e in ev], ["Price", "Stock"])

    def test_no_change_when_in_sync(self):
        ch, _, ev = catalogue.plan_price_stock("2050", "", "instock", False, Variant("x", 2000, True))
        self.assertEqual((ch, ev), ({}, []))

    def test_sale_price_not_overwritten(self):
        ch, notes, _ = catalogue.plan_price_stock("1900", "1700", "instock", False, Variant("x", 2000, True))
        self.assertNotIn("regular_price", ch)
        self.assertTrue(any("Sale" in n for n in notes))

    def test_quantity_managed_stock_untouched(self):
        ch, notes, _ = catalogue.plan_price_stock("2050", "", "instock", True, Variant("x", 2000, False))
        self.assertNotIn("stock_status", ch)

    def test_unknown_availability_not_changed(self):
        ch, _, _ = catalogue.plan_price_stock("2050", "", "instock", False, Variant("x", 2000, None))
        self.assertNotIn("stock_status", ch)


JSONLD = """<html><head><title>T</title><script type="application/ld+json">
{"@context":"https://schema.org","@type":"Product","name":"Whey 2 lb","image":["https://x/a.jpg"],
 "offers":[{"@type":"Offer","name":"Chocolate","price":"1,999.00","priceCurrency":"INR",
 "availability":"https://schema.org/InStock","sku":"W-C"},
 {"@type":"Offer","name":"Vanilla","price":"2099","availability":"https://schema.org/OutOfStock"}]}
</script></head><body><main>Hello product text</main></body></html>"""


class ParseTests(unittest.TestCase):
    def test_jsonld(self):
        p = hsf.parse_page(JSONLD, "https://s/p")
        self.assertEqual(p.status, "ok")
        self.assertEqual([(v.name, v.price, v.available) for v in p.variants],
                         [("Chocolate", 1999.0, True), ("Vanilla", 2099.0, False)])
        self.assertEqual(p.images, ["https://x/a.jpg"])

    def test_meta_fallback(self):
        html = ('<meta property="og:title" content="Creatine"><meta property="product:price:amount" content="799">'
                '<meta property="product:availability" content="out of stock">')
        p = hsf.parse_page(html, "https://s/c")
        self.assertEqual((p.variants[0].price, p.variants[0].available), (799.0, False))


class MiscTests(unittest.TestCase):
    def test_extract_json(self):
        self.assertEqual(llm.extract_json('Here:\n```json\n[{"a": 1}]\n```'), [{"a": 1}])
        self.assertEqual(llm.extract_json('text {"ok": true} more'), {"ok": True})

    def test_notion_helpers(self):
        self.assertEqual(len(notion.rich("x" * 4500)["rich_text"]), 3)
        self.assertEqual(notion.select("a,b")["select"]["name"], "a;b")

    def test_woo_never_deletes(self):
        os.environ.update(WOO_URL="https://example.com", WOO_KEY="k", WOO_SECRET="s")
        with self.assertRaises(PermissionError):
            Woo()._req("DELETE", "/products/1")


class PublishCategoryTests(unittest.TestCase):
    """Empty vs unknown category in the publish path."""

    CTX = None

    def _blocked_reason(self, payload_category, notion_category=""):
        """Run publish_one with a fake ctx; return the flag text (empty if it got past the cat check)."""
        import json as jsonlib

        calls = {}

        class FakeStats:
            def flag(self, msg):
                calls["flag"] = msg

        class FakeNotion:
            def update(self, pid, props):
                calls["update"] = props

            def notify(self, *a, **k):
                calls["notify"] = a

        class FakeCtx:
            apply = False
            notion = FakeNotion()
            stats = FakeStats()

        payload = jsonlib.dumps({
            "name": "Test Product", "brand": "B", "base_name": "Test Product",
            "category": payload_category,
            "variants": [{"attributes": {}, "match_text": "", "price": 100, "rule": "A",
                          "ref_url": "", "in_stock": True, "sku": "", "hsf_price": 90,
                          "official_price": None, "margin": 10, "flags": []}],
            "images": [], "hsf_url": "", "seo": {}})
        pg = {"id": "p1", "properties": {
            "Payload": {"rich_text": [{"plain_text": payload}]},
            "Name": {"title": [{"plain_text": "Test Product"}]},
            "Category": {"rich_text": [{"plain_text": notion_category}]} if notion_category else {}}}
        cats = {"bcaas": {"id": 47, "name": "BCAAs"}}
        ctx = FakeCtx()
        publish.publish_one(ctx, pg, cats, existing=[])
        return calls.get("flag", "")

    def test_empty_category_clear_message(self):
        reason = self._blocked_reason("", "")
        self.assertIn("Category missing in both Payload and Notion", reason)
        self.assertNotIn("''", reason)

    def test_notion_category_fallback(self):
        # If Payload has no category but Notion Category property has one, it should use that
        reason = self._blocked_reason("", "BCAAs")
        self.assertNotIn("Category missing", reason)
        self.assertNotIn("does not exist", reason)

    def test_nonempty_unknown_category_old_message(self):
        reason = self._blocked_reason("Some Unknown Cat", "")
        self.assertIn("Some Unknown Cat", reason)
        self.assertIn("does not exist in WooCommerce", reason)

    def test_valid_category_passes_gate(self):
        # With a valid category the block reason must NOT be about category;
        # next gate is the payload price re-verify, which fails with no ref_url -> still a block,
        # but a different one.
        reason = self._blocked_reason("BCAAs", "")
        self.assertNotIn("does not exist", reason)
        self.assertNotIn("Category missing", reason)


class ResearchCategoryTests(unittest.TestCase):
    def test_norm_cat(self):
        self.assertEqual(research._norm_cat("Health Food &amp; Drinks"),
                         research._norm_cat("Health Food & Drinks"))
        self.assertEqual(research._norm_cat(""), "")
        self.assertEqual(research._norm_cat(None), "")

    def test_validate_keeps_valid_and_marks_invalid(self):
        cats = ["BCAAs", "Fat Loss"]
        items = [{"base_name": "A", "category": "BCAAs"},
                 {"base_name": "B", "category": ""},
                 {"base_name": "C", "category": "Whey Proteins"}]

        class FakeStats:
            def warn(self, msg):
                pass

        # No network: retry_fn raises, so invalid items fall back to needs_category=True
        def failing_retry(*a, **k):
            raise RuntimeError("offline")

        out = research._validate_categories(items, cats, FakeStats(), "b1", retry_fn=failing_retry)
        by_name = {it["base_name"]: it for it in out}
        self.assertEqual(by_name["A"]["category"], "BCAAs")
        self.assertTrue(by_name["B"].get("needs_category"))
        self.assertEqual(by_name["B"]["category"], "")
        self.assertTrue(by_name["C"].get("needs_category"))
        self.assertEqual(by_name["C"]["category"], "")


if __name__ == "__main__":
    unittest.main()
