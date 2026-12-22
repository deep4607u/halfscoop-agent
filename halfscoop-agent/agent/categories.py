"""Category proposals and (approved-only) creation. Never deletes."""
import json

from . import llm
from . import notion as N
from .matcher import tokens

SYSTEM = (
    "You maintain the category tree of an Indian online supplement store. From the candidate category "
    "names, propose ONLY categories that are relevant to selling supplements, are not duplicates or "
    "near-duplicates of existing ones, and fit a sensible parent. Return JSON only."
)


def _norm(s):
    return " ".join(sorted(tokens(s.replace("&amp;", "&"))))


def propose(ctx):
    existing = ctx.woo.categories()
    names = {_norm(c["name"]) for c in existing}
    cand = {}
    for pg in ctx.notion.query("research", {"property": "Approval status", "select": {"equals": "Pending"}}, limit=200):
        cat = N.get_text(pg, "Category")
        if cat and _norm(cat) not in names:
            cand.setdefault(cat, []).append(N.get_text(pg, "Name"))
    for n, u in ctx.reader.categories():
        if _norm(n) not in names:
            cand.setdefault(n, []).append(f"(HSF category: {u})")
    if not cand:
        return
    tree = [{"id": c["id"], "name": c["name"], "parent": c["parent"]} for c in existing]
    res = llm.ask_json(SYSTEM, json.dumps({"existing_categories": tree, "candidates": cand}) + (
        '\nReturn [{"name":"","parent":"existing category name or null","reason":"","example_products":[""],'
        '"source":"HSF category / research"}]'), 2500)
    created = []
    for r in res if isinstance(res, list) else []:
        if not r.get("name") or _norm(r["name"]) in names or ctx.notion.find_by_title("categories", r["name"]):
            continue
        ctx.notion.safe_create("categories", {
            "Proposed category": N.title(r["name"]), "Parent category": N.rich(r.get("parent") or ""),
            "Reason": N.rich(r.get("reason")), "Example products": N.rich(", ".join(r.get("example_products") or [])),
            "Source": N.rich(r.get("source")), "Approval status": N.select("Pending"),
            "Creation status": N.select("Not created")})
        created.append(r["name"])
    if created:
        ctx.stats.inc("category_proposals", len(created))
        ctx.notion.notify("New categories awaiting approval", f"{len(created)} category proposal(s)", "\n".join(created))


def create_approved(ctx):
    pages = ctx.notion.query("categories", {"and": [
        {"property": "Approval status", "select": {"equals": "Approved"}},
        {"property": "Creation status", "select": {"does_not_equal": "Created"}}]})
    if not pages:
        return
    by_name = {_norm(c["name"]): c for c in ctx.woo.categories()}
    for pg in pages:
        name = N.get_text(pg, "Proposed category")
        try:
            if _norm(name) in by_name:  # already exists - just mark it
                ctx.notion.update(pg["id"], {"Creation status": N.select("Created"),
                                             "Woo category ID": N.number(by_name[_norm(name)]["id"])})
                continue
            parent_name = N.get_text(pg, "Parent category")
            parent = by_name.get(_norm(parent_name))
            body = {"name": name}
            if parent:
                body["parent"] = parent["id"]
            res = ctx.woo.create_category(body)
            if ctx.apply:
                ctx.notion.update(pg["id"], {"Creation status": N.select("Created"),
                                             "Woo category ID": N.number(res["id"])})
                by_name[_norm(name)] = res
                ctx.stats.inc("categories_created")
            ctx.notion.changelog(f"Category: {name}", res.get("id"), "Category created", "", name,
                                 None, "Approved by user", "Success" if ctx.apply else "Dry run")
        except Exception as e:
            ctx.stats.err(f"Create category '{name}': {e}")
            ctx.notion.update(pg["id"], {"Creation status": N.select("Failed")})
