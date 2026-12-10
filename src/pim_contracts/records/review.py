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
