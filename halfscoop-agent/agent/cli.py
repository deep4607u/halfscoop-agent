import argparse
import json
import sys

from . import catalogue, categories, publish, research, reviews, seo
from . import report
from .config import env
from .ctx import Ctx
from .hsf import Reader
from .notion import Notion
from .notion_schema import SCHEMAS
from .runlock import run_lock
from .stats import Stats
from .woo import Woo
from .wp import WP


def make_ctx(a, need_wp=False):
    wp = None
    if env("WP_USER") and env("WP_APP_PASSWORD"):
        wp = WP(dry_run=not a.apply)
    elif need_wp:
        raise RuntimeError("WP_USER / WP_APP_PASSWORD are required for this command")
    return Ctx(Woo(dry_run=not a.apply), wp, Notion(enabled=not a.no_notion), Reader(), Stats(), a.apply, a.manual_llm)


def finish(ctx, kind, research_done=True):
    print(report.send(ctx, kind, research_done))
    return 1 if ctx.stats.errors else 0


def step(ctx, label, fn):
    print(f"--- {label}")
    try:
        fn()
    except Exception as e:
        ctx.stats.err(f"{label}: {e}")
        ctx.notion.notify("Failed operation", f"{label} failed", str(e))


def cmd_check(a):
    ctx, ok = make_ctx(a), True

    def t(label, fn):
        nonlocal ok
        try:
            print(f"OK    {label}: {fn()}")
        except Exception as e:
            ok = False
            print(f"FAIL  {label}: {e}")

    t("WooCommerce read", lambda: f"{len(ctx.woo.get('/products', {'per_page': 1}))} product(s) readable")
    t("WooCommerce categories", lambda: f"{len(ctx.woo.categories())} categories")
    if ctx.wp:
        def yoast():
            first = ctx.woo.get("/products", {"per_page": 1})
            return ctx.wp.product_seo(first[0]["id"]) if first else "no products to test"
        t("Yoast bridge plugin", yoast)
    else:
        print("SKIP  Yoast bridge: WP_USER / WP_APP_PASSWORD not set")
    for k in SCHEMAS:
        t(f"Notion DB '{k}'", lambda k=k: f"{len(ctx.notion.query(k, limit=1))} row(s) readable"
          if ctx.notion.db.get(k) else (_ for _ in ()).throw(RuntimeError(f"NOTION_DB_{k.upper()} not set")))
    from . import llm
    t("Claude API", lambda: llm.ask_json("Return JSON only", 'Return {"ok": true}', 50))
    return 0 if ok else 1


def cmd_setup_notion(a):
    n = Notion()
    if not a.parent_page_id:
        sys.exit("Usage: setup-notion --parent-page-id <id>  (share that page with your integration first)")
    for k in SCHEMAS:
        db = n.create_database(a.parent_page_id, k)
        print(f"NOTION_DB_{k.upper()}={db['id']}")
    print("\nPaste these lines into .env")
    return 0


def cmd_probe(a):
    r = Reader()
    print("Categories:", json.dumps(r.categories()[:15], indent=1))
    res = r.search("whey protein")
    print("Search 'whey protein':", json.dumps(res, indent=1))
    if res:
        p = r.fetch(res[0][1])
        print("First result parsed:", json.dumps({**p.__dict__, "text": p.text[:300],
                                                  "variants": [v.__dict__ for v in p.variants]}, indent=1))
    else:
        print("\nSearch returned nothing - adapt Reader.search() in agent/hsf.py to the site's real layout.")
    return 0


def cmd_research(a):
    ctx = make_ctx(a)
    step(ctx, "Research", lambda: research.run(ctx, a.count or None))
    return finish(ctx, "Research report")


def cmd_monitor(a):
    ctx = make_ctx(a)
    step(ctx, "Catalogue monitoring", lambda: catalogue.run(ctx, a.limit))
    return finish(ctx, "Monitoring report", research_done=False)


def cmd_seo(a):
    ctx = make_ctx(a, need_wp=True)
    step(ctx, "SEO", lambda: seo.run(ctx, a.limit or None))
    return finish(ctx, "SEO report", research_done=False)


def cmd_reviews(a):
    ctx = make_ctx(a)
    step(ctx, "Review summary", lambda: reviews.run(ctx))
    return 0


def cmd_categories(a):
    ctx = make_ctx(a)
    step(ctx, "Create approved categories", lambda: categories.create_approved(ctx))
    step(ctx, "Propose categories", lambda: categories.propose(ctx))
    return finish(ctx, "Category report", research_done=False)


def cmd_publish(a):
    ctx = make_ctx(a, need_wp=True)
    step(ctx, "Create approved categories", lambda: categories.create_approved(ctx))
    step(ctx, "Publish approved products", lambda: publish.run(ctx))
    return finish(ctx, "Publish report", research_done=False)


def cmd_daily(a):
    import datetime as dt
    ctx = make_ctx(a, need_wp=True)
    with run_lock():
        replayed = ctx.notion.replay_pending()
        if replayed:
            print(f"Replayed {replayed} Notion entries that failed earlier")
        step(ctx, "Create approved categories", lambda: categories.create_approved(ctx))
        step(ctx, "Publish approved products", lambda: publish.run(ctx))
        step(ctx, "Catalogue monitoring", lambda: catalogue.run(ctx, a.limit))
        step(ctx, "SEO", lambda: seo.run(ctx))
        n_before = len(ctx.stats.errors)
        step(ctx, "Product research", lambda: research.run(ctx, a.count or None))
        research_ok = len(ctx.stats.errors) == n_before
        step(ctx, "Category proposals", lambda: categories.propose(ctx))
        if dt.date.today().weekday() == 0:  # Mondays
            step(ctx, "Review summary", lambda: reviews.run(ctx))
        return finish(ctx, "Daily report", research_ok)


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--apply", action="store_true",
                        help="actually write to WooCommerce/WordPress (default: dry run)")
    common.add_argument("--no-notion", action="store_true", help="do not write to Notion")
    common.add_argument("--limit", type=int, default=0, help="limit products processed (testing)")
    common.add_argument("--manual-llm", action="store_true", help="read/write LLM prompts to files instead of calling API")
    ap = argparse.ArgumentParser(prog="python -m agent", description="HalfScoop WooCommerce agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    cmds = {"check": cmd_check, "setup-notion": cmd_setup_notion, "probe-hsf": cmd_probe,
            "research": cmd_research, "monitor": cmd_monitor, "seo": cmd_seo, "reviews": cmd_reviews,
            "categories": cmd_categories, "publish-approved": cmd_publish, "daily": cmd_daily}
    for name, fn in cmds.items():
        p = sub.add_parser(name, parents=[common])
        p.set_defaults(fn=fn)
        if name in ("research", "daily"):
            p.add_argument("--count", type=int, default=0, help="products to research (default from config)")
        if name == "setup-notion":
            p.add_argument("--parent-page-id", default="")
    a = ap.parse_args()
    sys.exit(a.fn(a))
