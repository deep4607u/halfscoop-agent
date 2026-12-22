"""Summarises real customer reviews from WooCommerce. Never generates reviews."""
import datetime as dt
import json

from bs4 import BeautifulSoup

from . import llm
from .notion import checkbox, date, number, paragraphs, rich, select, title

SYSTEM = (
    "You summarise real customer reviews for a supplement store owner. Use only the reviews given. "
    "Return JSON only."
)


def run(ctx, days=7):
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
    reviews = ctx.woo.reviews(after)
    if not reviews:
        ctx.stats.warn(f"No new customer reviews in the last {days} days")
        return
    items = [{"product": r.get("product_name"), "rating": r.get("rating"),
              "text": BeautifulSoup(r.get("review", ""), "html.parser").get_text(" ", strip=True)[:500]}
             for r in reviews[:200]]
    s = llm.ask_json(SYSTEM, json.dumps(items) + (
        '\nReturn {"positive":[""],"negative":[""],"common_complaints":[""],"quality_concerns":[""],'
        '"packaging_issues":[""],"delivery_issues":[""],"repeated_questions":[""],'
        '"sentiment_change":"describe only if the data supports it, else null","average_rating":number}'), 2500)
    body = "\n".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in s.items())
    ctx.notion.safe_create("reports", {
        "Report": title(f"Review summary - last {days} days - {dt.date.today()}"),
        "Type": select("Review summary"), "Date": date(), "Research completed": checkbox(False),
        "Products researched": number(None), "Summary": rich(body[:6000])},
        children=paragraphs(body))
