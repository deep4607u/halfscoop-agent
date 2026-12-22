"""Pricing engine. Inputs must be VERIFIED selling prices (not MRP) for the exact variant."""
from dataclasses import dataclass, field

from .config import CFG


@dataclass
class PriceProposal:
    price: int | None
    rule: str
    reference_price: float | None = None
    reference_source: str = ""
    uplift: int | None = None
    margin: float | None = None
    flags: list = field(default_factory=list)


def propose(hsf_price=None, official_price=None, market_price=None, official_url="", hsf_url="", market_url="", pricing=None):
    c = pricing or CFG["pricing"]
    flags = []
    if hsf_price:
        uplift = int(c["hsf_uplift"])
        price = round(hsf_price + uplift)
        margin = price - hsf_price - c["shipping_cost_inr"] - price * c["payment_fee_percent"] / 100
        if margin <= 0:
            flags.append("LOSS: margin after shipping/fees is zero or negative")
        return PriceProposal(price, "A: HSF price + uplift", hsf_price, hsf_url, uplift, round(margin, 2), flags)
    if official_price:
        uplift = int(c["non_hsf_uplift_default"])
        if not (c["non_hsf_uplift_min"] <= uplift <= c["non_hsf_uplift_max"]):
            raise ValueError("non_hsf_uplift_default must be within the configured min/max")
        flags.append(
            f"Uplift Rs {uplift} is the DEFAULT; the final Rs 50-100 selection rule is not configured - review"
        )
        flags.append("No supplier cost data: margin cannot be estimated")
        return PriceProposal(round(official_price + uplift), "B: official price + default uplift",
                             official_price, official_url, uplift, None, flags)
    if market_price:
        uplift = int(c.get("marketplace_uplift", c["non_hsf_uplift_default"]))
        if not (c["non_hsf_uplift_min"] <= uplift <= c["non_hsf_uplift_max"]):
            uplift = c["non_hsf_uplift_default"]
        flags.append(f"Marketplace price used with uplift Rs {uplift}")
        return PriceProposal(round(market_price + uplift), "C: marketplace price + uplift",
                             market_price, market_url, uplift, None, flags)
    return PriceProposal(None, "none", flags=["No verifiable reference price"])
