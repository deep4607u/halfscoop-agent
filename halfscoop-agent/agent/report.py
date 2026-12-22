"""One combined daily report: local markdown file + Notion report page + a notification."""
import datetime as dt

from . import notion as N
from .config import CFG, ROOT


def _now():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(CFG["schedule"]["timezone"]))
    except Exception:
        return dt.datetime.now()


def render(stats, apply):
    c = stats.c
    lines = [
        f"Mode: {'LIVE (writes applied)' if apply else 'DRY RUN (no WooCommerce changes)'}",
        f"Products researched: {c['researched']} | recommended: {c['recommended']} | awaiting approval: {c['awaiting_approval']}",
        f"Catalogue audited: {c['audited']} | updated: {c['products_updated']} | price changes: {c['price_changes']} | stock changes: {c['stock_changes']}",
        f"SEO changes: {c['seo_changes']} | category proposals: {c['category_proposals']} | categories created: {c['categories_created']} | products published: {c['published']}",
    ]
    for title, items in (("Errors", stats.errors), ("Warnings", stats.warnings), ("Needs a look", stats.flags)):
        if items:
            lines.append(f"{title} ({len(items)}):")
            lines += [f"- {x}" for x in items[:40]]
            if len(items) > 40:
                lines.append(f"- ... and {len(items) - 40} more")
    return "\n".join(lines)


def send(ctx, kind="Daily report", research_done=True):
    now, c = _now(), ctx.stats.c
    text = render(ctx.stats, ctx.apply)
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / f"report-{now:%Y%m%d-%H%M}.md").write_text(text)
    issues = "\n".join(ctx.stats.errors + ctx.stats.warnings)[:6000]
    ctx.notion.safe_create("reports", {
        "Report": N.title(f"{kind} - {now:%Y-%m-%d}"), "Type": N.select(kind), "Date": N.date(now.isoformat()),
        "Research completed": N.checkbox(research_done), "Products researched": N.number(c["researched"]),
        "Products recommended": N.number(c["recommended"]), "Awaiting approval": N.number(c["awaiting_approval"]),
        "Products updated": N.number(c["products_updated"]), "Price changes": N.number(c["price_changes"]),
        "Stock changes": N.number(c["stock_changes"]), "SEO changes": N.number(c["seo_changes"]),
        "Category proposals": N.number(c["category_proposals"]), "Errors and warnings": N.rich(issues),
        "Summary": N.rich(text[:6000])}, N.paragraphs(text))
    ctx.notion.notify("Daily report", f"{kind} ready - {now:%Y-%m-%d}",
                      f"{c['recommended']} recommended, {c['products_updated']} updated, {len(ctx.stats.errors)} errors",
                      attention=bool(ctx.stats.errors))
    return text
