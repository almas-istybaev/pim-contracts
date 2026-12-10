"""
Customer review DTO — santeh24's own reviews (since 1.41.0).

After delivery the manager sends the customer a personal link to a form; the review is moderated in the
PIM admin and inventory serves only approved ones. The storefront renders them, the rating and the
Review / AggregateRating JSON-LD. Personal data never gets here: no phone, no order id, author_name is
a first name only. Consumers: santeh24.kz frontend/src/lib/pim.ts.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ReviewLang = Literal["ru", "kk"]
"""Language the customer wrote the review in. New values are a minor bump."""


class MasterReviewRecord(BaseModel):
    """One approved customer review of a product (since 1.41.0). Unapproved reviews are never exported."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int = Field(..., description="Review id in PIM")
    product_id: int = Field(..., description="MasterProductRecord.id the review belongs to")
    rating: int = Field(..., ge=1, le=5, description="Stars, 1-5")
    author_name: str = Field(
        ..., min_length=1, max_length=40, description="Customer first name only, no surname, phone or order data"
    )
    text: str = Field(..., max_length=2000, description="Review text as the customer wrote it, up to 2000 characters")
    pros: str | None = Field(default=None, description="Advantages; null — the customer left it empty")
    cons: str | None = Field(default=None, description="Disadvantages; null — the customer left it empty")
    created_at: datetime = Field(..., description="UTC moment the customer submitted the review")
    published_at: datetime = Field(
        ..., description="UTC moment of approval by the content manager (datePublished in Review JSON-LD)"
    )
    reply_text: str | None = Field(default=None, description="Store reply; null — no reply yet")
    reply_at: datetime | None = Field(default=None, description="UTC moment of the store reply; null — no reply")
    lang: ReviewLang | None = Field(default=None, description="ru | kk; null — not detected")


class MasterReviewFeedItem(MasterReviewRecord):
    """Item of the shop-wide review feed (since 1.43.0): the review plus what a link to the product needs."""

    product_name: str = Field(..., description="Product title (MasterProductRecord.name) for the feed card")
    product_slug: str | None = Field(default=None, description="Product URL slug; null — no link can be built")
    product_photo_url: str | None = Field(default=None, description="Main product photo on the CDN; null — no photo")


class MasterReviewFeedSummary(BaseModel):
    """Shop-wide review totals (since 1.43.0), over all published reviews, not only the requested page."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    review_count: int = Field(..., ge=0, description="Number of published reviews in the shop")
    rating_value: float | None = Field(
        default=None, ge=1, le=5, description="Average rating 1-5; null — no reviews yet"
    )


class MasterReviewFeedPage(BaseModel):
    """One page of the shop-wide review feed, newest first by published_at (since 1.43.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    items: list[MasterReviewFeedItem] = Field(default_factory=list, description="Reviews of this page, newest first")
    total: int = Field(..., ge=0, description="Number of reviews matching the filter, across all pages")
    page: int = Field(..., ge=1, description="Page number, from 1")
    per_page: int = Field(..., ge=1, description="Page size")
    summary: MasterReviewFeedSummary = Field(..., description="Shop-wide totals, independent of the page")


ReviewRejectCode = Literal[
    "text_empty",
    "text_too_short",
    "text_too_long",
    "rating_out_of_range",
    "content_not_allowed",
    "link_invalid",
]
"""Why a review submission was refused (since 1.43.0). New values are a minor bump; a consumer treats an unknown one as a general refusal."""


class ReviewRejectReason(BaseModel):
    """Body of the 422 answer to a review submission (since 1.43.0). The buyer text is written by the storefront."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    field: str | None = Field(
        default=None, description="Form field the reason belongs to (text, rating, pros, cons, author_name); null — the whole submission, e.g. link_invalid"
    )
    code: ReviewRejectCode = Field(..., description="Machine-readable reason")
