"""
Data exchange between services: sales, product economics, assortment links, media upload (since 1.46.0).

finance -> inventory: ``SalesByAssortmentRecord`` (sales from MoySklad).
inventory -> finance: ``AssortmentLinkRecord`` (which PIM card an assortment item is).
inventory -> olx / finance: ``ProductEconomicsRecord`` (closed, never public).
inventory -> santeh24-instagram: ``ProductMediaUploadResult`` (answer of the media intake).
All fields beyond the listed required ones are optional; the payloads are internal and never reach the storefront.
"""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AssortmentLinkStatus = Literal["matched", "unknown_id", "no_article"]
MediaKind = Literal["photo", "video"]
MediaUploadStatus = Literal["pending_review", "processing", "rejected"]


class SalesByAssortmentRecord(BaseModel):
    """Sales of one MoySklad assortment item for a period (since 1.46.0). finance -> inventory.

    Sales are counted only from 2026-09-01 (``period_from`` is never earlier). ``qty`` is net of returns.
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    assortment_id: str = Field(..., min_length=1, description="MoySklad assortment id")
    code: str | None = Field(default=None, description="MoySklad code of the item")
    article: str | None = Field(default=None, description="MoySklad article; by agreement it is the PIM product id")
    pim_product_id: int | None = Field(
        default=None, description="article as an int; null when article is empty or not a number"
    )
    name: str = Field(..., description="Item name in MoySklad")
    period_days: Literal[30, 90, 365] = Field(..., description="Length of the period ending today, in days")
    period_from: date = Field(..., description="First day counted: the period start, not earlier than 2026-09-01")
    orders: int = Field(..., ge=0, description="Number of shipment documents")
    customers: int = Field(..., ge=0, description="Number of distinct customers")
    qty: float = Field(..., description="Quantity net of returns")
    revenue: float = Field(..., description="Revenue net of returns, KZT")
    cogs: float = Field(..., description="Cost of goods sold, KZT")
    gross_profit: float = Field(..., description="revenue - cogs, KZT")
    retail_only: bool = Field(
        ...,
        description="true — wholesale customers (manual / opt-customers lists) are excluded from the figures",
    )


class AssortmentLinkRecord(BaseModel):
    """Result of matching a MoySklad assortment item to a PIM card (since 1.46.0). inventory -> finance.

    Only inventory matches; finance never does. ``status``: ``matched`` — the card is found;
    ``unknown_id`` — article is a number but no such card; ``no_article`` — article is empty or not a number.
    Fields after ``status`` are null unless ``matched``.
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    assortment_id: str = Field(..., min_length=1, description="MoySklad assortment id")
    article: str | None = Field(default=None, description="MoySklad article as received")
    status: AssortmentLinkStatus = Field(..., description="Matching result")
    pim_product_id: int | None = Field(default=None, description="PIM product id; null unless matched")
    slug: str | None = Field(default=None, description="Product slug in PIM")
    category_id: int | None = Field(default=None, description="PIM category id of the product")
    category_name: str | None = Field(default=None, description="PIM category name (ru)")
    brand: str | None = Field(default=None, description="Brand name in PIM")
    supplier: str | None = Field(default=None, description="Main supplier name in PIM")


class ProductEconomicsRecord(BaseModel):
    """Unit economics of a product (since 1.46.0). inventory -> olx / finance. CLOSED.

    Contains the purchase price and margins: never put it into public APIs, feeds, the storefront cache
    or logs. Holders: services with an explicit key (olx, finance).
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    product_id: int = Field(..., description="PIM product id")
    slug: str | None = Field(default=None, description="Product slug in PIM")
    title: str = Field(..., description="Product title")
    price: float = Field(..., description="Retail price, KZT")
    supplier_price: float | None = Field(default=None, description="Purchase price, KZT; null — unknown")
    markup_pct: float | None = Field(default=None, description="Markup over the purchase price, percent")
    margin_kzt: float | None = Field(default=None, description="price - supplier_price, KZT")
    orders_90d: int | None = Field(default=None, ge=0, description="Shipments over 90 days; null — no sales data")
    qty_90d: float | None = Field(default=None, description="Net quantity over 90 days")
    gross_profit_90d: float | None = Field(default=None, description="Gross profit over 90 days, KZT")
    gross_profit_365d: float | None = Field(default=None, description="Gross profit over 365 days, KZT")
    in_stock: bool = Field(..., description="Available now")
    public: bool = Field(..., description="Published on the storefront")


class ProductMediaUploadResult(BaseModel):
    """Answer of the PIM media intake to santeh24-instagram (since 1.46.0).

    New media lies hidden in the card (``pending_review``) until a content manager enables it.
    ``rejected`` comes with a readable ``error`` (limits: 200 MB, 180 s, 10 videos; photo >= 500 px).
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    product_id: int = Field(..., description="PIM product id the media is attached to")
    media_id: int | None = Field(default=None, description="Media id in PIM; null when rejected")
    kind: MediaKind = Field(..., description="photo or video")
    status: MediaUploadStatus = Field(..., description="pending_review — waits for the content manager")
    error: str | None = Field(default=None, description="Readable reason, set when status is rejected")
