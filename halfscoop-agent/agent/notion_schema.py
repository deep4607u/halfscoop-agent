"""Notion database definitions (created by `python -m agent setup-notion`)."""


def _t(): return {"title": {}}
def _r(): return {"rich_text": {}}
def _n(): return {"number": {"format": "number"}}
def _u(): return {"url": {}}
def _d(): return {"date": {}}
def _c(): return {"checkbox": {}}
def _s(*opts): return {"select": {"options": [{"name": o} for o in opts]}}


SCHEMAS = {
    "research": {
        "name": "Product Research", "title": "Name",
        "props": {
            "Name": _t(), "Brand": _r(), "Category": _r(), "Variant": _r(), "Research date": _d(),
            "Sources": _r(), "HSF price": _n(), "Official price": _n(), "Proposed price": _n(),
            "Supplier availability": _s("In stock", "Out of stock", "Not on HSF", "Unknown"),
            "Competitor price": _n(), "Popularity evidence": _r(),
            "Popularity confidence": _s("Low", "Medium", "High"), "Estimated margin": _n(),
            "Recommendation": _s("Recommend", "Maybe", "Skip", "Needs category"),
            "Approval status": _s("Pending", "Approved", "Rejected", "Not needed"),
            "Publish status": _s("Not published", "Published", "Blocked", "Failed"),
            "Source URLs": _r(), "Flags": _r(), "Pricing rule": _r(), "Payload": _r(), "Woo product ID": _n(),
        },
    },
    "changelog": {
        "name": "Product Change Log", "title": "Product",
        "props": {
            "Product": _t(), "Woo ID": _n(), "When": _d(), "Change type": {"select": {}},
            "Previous value": _r(), "New value": _r(), "Source URL": _u(), "Reason": _r(),
            "Result": _s("Success", "Failed", "Dry run"),
        },
    },
    "categories": {
        "name": "Category Proposals", "title": "Proposed category",
        "props": {
            "Proposed category": _t(), "Parent category": _r(), "Reason": _r(), "Example products": _r(),
            "Source": _r(), "Approval status": _s("Pending", "Approved", "Rejected"),
            "Creation status": _s("Not created", "Created", "Failed"), "Woo category ID": _n(),
        },
    },
    "reports": {
        "name": "Daily Reports", "title": "Report",
        "props": {
            "Report": _t(), "Type": {"select": {}}, "Date": _d(), "Research completed": _c(),
            "Products researched": _n(), "Products recommended": _n(), "Awaiting approval": _n(),
            "Products updated": _n(), "Price changes": _n(), "Stock changes": _n(), "SEO changes": _n(),
            "Category proposals": _n(), "Errors and warnings": _r(), "Summary": _r(),
        },
    },
    "notifications": {
        "name": "Notifications", "title": "Title",
        "props": {
            "Title": _t(), "Type": {"select": {}}, "When": _d(), "Details": _r(), "Link": _u(),
            "Needs attention": _c(),
        },
    },
}
