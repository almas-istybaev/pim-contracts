"""
Customer review DTO — santeh24's own reviews (since 1.41.0).

Since 1.45.0 one link covers a whole order: up to 3 product reviews with photos, optionally a store review.

After delivery the manager sends the customer a personal link to a form; the review is moderated in the
PIM admin and inventory serves only approved ones. The storefront renders them, the rating and the
Review / AggregateRating JSON-LD. Personal data never gets here: no phone, no order id, author_name is
a first name only and author_city a city, both taken from the order. Consumers: santeh24.kz frontend/src/lib/pim.ts.
"""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

ReviewLang = Literal["ru", "kk"]
"""Language the customer wrote the review in. New values are a minor bump."""


def _unique(codes: list[str]) -> list[str]:
    if len(set(codes)) != len(codes):
        raise ValueError("duplicate tag codes")
    return codes


ReviewTagCodes = Annotated[list[str], Field(max_length=8), AfterValidator(_unique)]
"""Codes of the one-tap tags the customer chose: at most 8, no repeats. The set is owned by inventory."""


class ReviewTag(BaseModel):
    """A one-tap tag of an approved review (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    code: str = Field(..., description="Machine-readable tag code, set owned by inventory")
    label: str = Field(..., description="Chip text, RU")
    label_kk: str | None = Field(default=None, description="Chip text, KK; null — show the RU one")


class ReviewTagOption(BaseModel):
    """A tag the review form offers as a chip with an icon (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    code: str = Field(..., description="Code to send back in tags")
    label: str = Field(..., description="Chip text, RU")
    label_kk: str | None = Field(default=None, description="Chip text, KK; null — show the RU one")
    icon: str | None = Field(default=None, description="Icon key, the storefront draws it; null — no icon")
    polarity: Literal["positive", "negative"] = Field(..., description="positive — 4-5 stars, negative — 1-3 stars")
    target: Literal["store", "product"] = Field(..., description="Which block of the form offers the tag")


class ReviewPhoto(BaseModel):
    """A customer photo attached to an approved review (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    url: str = Field(..., description="Photo on the PIM CDN")
    width: int | None = Field(default=None, ge=1, description="Width in px; null — unknown")
    height: int | None = Field(default=None, ge=1, description="Height in px; null — unknown")
    alt: str | None = Field(default=None, description="Alt text; null — the storefront writes its own")


class MasterReviewRecord(BaseModel):
    """One approved customer review of a product (since 1.41.0). Unapproved reviews are never exported."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int = Field(..., description="Review id in PIM")
    product_id: int = Field(..., description="MasterProductRecord.id the review belongs to")
    rating: int = Field(..., ge=1, le=5, description="Stars, 1-5")
    author_name: str = Field(
        ..., min_length=1, max_length=40, description="Customer first name only, no surname, phone or order data"
    )
    text: str = Field(
        ..., max_length=2000, description="Review text as the customer wrote it, up to 2000 characters; empty — stars and tags only"
    )
    pros: str | None = Field(default=None, description="Advantages; null — the customer left it empty")
    cons: str | None = Field(default=None, description="Disadvantages; null — the customer left it empty")
    author_city: str | None = Field(
        default=None, max_length=60, description="Customer city from the order; null — not shown (since 1.45.0)"
    )
    created_at: datetime = Field(..., description="UTC moment the customer submitted the review")
    published_at: datetime = Field(
        ..., description="UTC moment of approval by the content manager (datePublished in Review JSON-LD)"
    )
    reply_text: str | None = Field(default=None, description="Store reply; null — no reply yet")
    reply_at: datetime | None = Field(default=None, description="UTC moment of the store reply; null — no reply")
    lang: ReviewLang | None = Field(default=None, description="ru | kk; null — not detected")
    photos: list[ReviewPhoto] = Field(
        default_factory=list, description="Customer photos in display order; empty when none (since 1.45.0)"
    )
    tags: list[ReviewTag] = Field(
        default_factory=list, description="One-tap tags the customer chose; empty when none (since 1.45.0)"
    )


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
        default=None, description="Form field the reason belongs to (text, rating, pros, cons); null — the whole submission, e.g. link_invalid"
    )
    code: ReviewRejectCode = Field(..., description="Machine-readable reason")


class MasterStoreReviewRecord(BaseModel):
    """One approved review of the shop itself, not of a product (since 1.45.0).

    Shown on /otzyvy only, never in Review / AggregateRating JSON-LD.
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int = Field(..., description="Store review id in PIM")
    rating: int = Field(..., ge=1, le=5, description="Stars, 1-5")
    text: str | None = Field(default=None, max_length=2000, description="Review text; null — no text")
    tags: list[ReviewTag] = Field(default_factory=list, description="One-tap tags the customer chose")
    author_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=40,
        description="Customer first name only, no surname, phone or order data; null — show the review without a name",
    )
    author_city: str | None = Field(
        default=None, max_length=60, description="Customer city from the order; null — not shown (since 1.45.0)"
    )
    created_at: datetime = Field(..., description="UTC moment the customer submitted the review")
    reply_text: str | None = Field(default=None, description="Store reply; null — no reply yet")
    reply_at: datetime | None = Field(default=None, description="UTC moment of the store reply; null — no reply")
    lang: ReviewLang | None = Field(default=None, description="ru | kk; null — not detected")


class MasterStoreReviewFeedPage(BaseModel):
    """One page of the store review feed, newest first by created_at (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    items: list[MasterStoreReviewRecord] = Field(default_factory=list, description="Reviews of this page, newest first")
    total: int = Field(..., ge=0, description="Number of reviews matching the filter, across all pages")
    page: int = Field(..., ge=1, description="Page number, from 1")
    per_page: int = Field(..., ge=1, description="Page size")
    summary: MasterReviewFeedSummary = Field(
        ..., description="Totals over all published store reviews only, product reviews not counted"
    )


class ReviewInviteProduct(BaseModel):
    """A product of the order as the review form shows it (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int = Field(..., description="MasterProductRecord.id")
    name: str = Field(..., description="Product title, RU")
    name_kk: str | None = Field(default=None, description="Product title, KK; null — show the RU one")
    slug: str | None = Field(default=None, description="Product URL slug; null — no link can be built")
    photo_url: str | None = Field(default=None, description="Main product photo on the CDN; null — no photo")


class ReviewInvite(BaseModel):
    """What the form behind a personal review link needs (since 1.45.0). No phone, order id or token.

    Under the stars the storefront shows the tag_options of the block's target: positive ones for 4-5 stars,
    negative ones for 1-3 stars.
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    product_id: int | None = Field(default=None, description="The only product of a single-product invite")
    product_ids: list[int] = Field(
        default_factory=list, max_length=3, description="Products of an order invite, at most 3"
    )
    products: list[ReviewInviteProduct] = Field(
        default_factory=list, max_length=3, description="Product cards for the form, in display order"
    )
    store_review_expected: bool = Field(default=False, description="The form asks for a store review")
    submitted: bool = Field(default=False, description="The form of this link has already been sent")
    customer_name: str | None = Field(
        default=None, max_length=60, description="First name only, filled by inventory from the order; null — unknown"
    )
    customer_city: str | None = Field(
        default=None, max_length=60, description="City, filled by inventory from the order; null — unknown"
    )
    tag_options: list[ReviewTagOption] = Field(
        default_factory=list, description="One-tap tags to offer, in display order; empty — no chips"
    )


class ReviewSubmissionStore(BaseModel):
    """Store part of an order review form (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    rating: int = Field(..., ge=1, le=5, description="Stars, 1-5")
    text: str | None = Field(default=None, max_length=2000, description="What the customer liked or not")
    tags: ReviewTagCodes = Field(default_factory=list, description="ReviewTagOption.code chosen for the store")


class ReviewSubmissionProduct(BaseModel):
    """One product of an order review form; its text belongs to this product only (since 1.45.0).

    The whole block is optional: without stars the storefront does not send it, so rating is required.
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    product_id: int = Field(..., description="One of ReviewInvite.product_ids")
    rating: int = Field(..., ge=1, le=5, description="Stars, 1-5")
    text: str | None = Field(default=None, max_length=2000, description="Review of this product")
    tags: ReviewTagCodes = Field(default_factory=list, description="ReviewTagOption.code chosen for this product")
    photo_ids: list[int] = Field(
        default_factory=list, max_length=5, description="ReviewPhotoUpload.id of the uploaded photos, at most 5"
    )


class ReviewSubmission(BaseModel):
    """Body of an order review form submission (since 1.45.0).

    Name and city are not typed in the form: inventory takes them from the order. At least one of
    store_review and product_reviews must be present.
    """

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    store_review: ReviewSubmissionStore | None = Field(
        default=None, description="Store review; null — the form asks about products only"
    )
    product_reviews: list[ReviewSubmissionProduct] = Field(
        default_factory=list, max_length=3, description="Reviews of the products the customer chose to rate"
    )
    anonymous: bool = Field(default=False, description="true — publish neither the name nor the city")
    photo_consent: bool = Field(
        default=False, description="The customer allows showing the photos in the shop's social media"
    )
    lang: ReviewLang | None = Field(default=None, description="ru | kk — form language")

    @model_validator(mode="after")
    def _not_empty(self) -> "ReviewSubmission":
        if self.store_review is None and not self.product_reviews:
            raise ValueError("product_reviews is empty and there is no store_review")
        return self


class ReviewPhotoUpload(BaseModel):
    """Answer to a photo upload from the review form (since 1.45.0)."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int = Field(..., description="Photo id to send back in ReviewSubmissionProduct.photo_ids")
    url: str = Field(..., description="Uploaded photo URL for the preview")
