import pytest
from pydantic import ValidationError

from pim_contracts import MasterProductRecord, MasterReviewRecord

MINIMAL = {
    "id": 1,
    "product_id": 42,
    "rating": 5,
    "author_name": "Айгерим",
    "text": "Смеситель отличный, доставили вовремя.",
    "created_at": "2026-12-10T08:00:00Z",
    "published_at": "2026-12-11T09:00:00Z",
}


def test_minimal_payload_defaults():
    r = MasterReviewRecord.model_validate(MINIMAL)
    assert r.pros is None and r.cons is None and r.reply_text is None and r.reply_at is None and r.lang is None


def test_full_roundtrip():
    payload = {**MINIMAL, "pros": "Качество", "cons": "Цена", "reply_text": "Спасибо!",
               "reply_at": "2026-12-12T10:00:00Z", "lang": "kk"}
    r = MasterReviewRecord.model_validate(payload)
    assert MasterReviewRecord.model_validate(r.model_dump(mode="json")) == r


@pytest.mark.parametrize("rating", [1, 5])
def test_rating_bounds_ok(rating):
    assert MasterReviewRecord.model_validate({**MINIMAL, "rating": rating}).rating == rating


@pytest.mark.parametrize("rating", [0, 6, -1])
def test_rating_out_of_range(rating):
    with pytest.raises(ValidationError):
        MasterReviewRecord.model_validate({**MINIMAL, "rating": rating})


def test_author_name_length():
    assert MasterReviewRecord.model_validate({**MINIMAL, "author_name": "А" * 40})
    for bad in ("А" * 41, ""):
        with pytest.raises(ValidationError):
            MasterReviewRecord.model_validate({**MINIMAL, "author_name": bad})


def test_text_length():
    assert MasterReviewRecord.model_validate({**MINIMAL, "text": "я" * 2000})
    with pytest.raises(ValidationError):
        MasterReviewRecord.model_validate({**MINIMAL, "text": "я" * 2001})


def test_lang_values():
    with pytest.raises(ValidationError):
        MasterReviewRecord.model_validate({**MINIMAL, "lang": "en"})


def test_no_personal_fields_leak():
    r = MasterReviewRecord.model_validate({**MINIMAL, "phone": "+77001234567", "order_id": 7})
    assert "phone" not in r.model_dump() and "order_id" not in r.model_dump()


def test_product_rating_fields_default_and_backward_compat():
    assert MasterProductRecord.model_fields["rating_value"].default is None
    assert MasterProductRecord.model_fields["review_count"].default == 0


# --- 1.43.0: shop-wide feed and reject reason ---
from pim_contracts import (  # noqa: E402
    MasterReviewFeedItem,
    MasterReviewFeedPage,
    ReviewRejectReason,
)

FEED_ITEM = {**MINIMAL, "product_name": "Смеситель Grohe"}


def test_feed_item_extends_review_with_optional_product_fields():
    i = MasterReviewFeedItem.model_validate(FEED_ITEM)
    assert i.product_slug is None and i.product_photo_url is None
    assert isinstance(i, MasterReviewRecord)
    assert MasterReviewRecord.model_validate(MINIMAL).model_dump().keys() <= i.model_dump().keys()
    with pytest.raises(ValidationError):
        MasterReviewFeedItem.model_validate(MINIMAL)


def test_feed_page_roundtrip_and_empty_summary():
    page = {"items": [FEED_ITEM], "total": 1, "page": 1, "per_page": 20,
            "summary": {"review_count": 1, "rating_value": 4.5}}
    p = MasterReviewFeedPage.model_validate(page)
    assert MasterReviewFeedPage.model_validate(p.model_dump(mode="json")) == p
    empty = MasterReviewFeedPage.model_validate(
        {"total": 0, "page": 1, "per_page": 20, "summary": {"review_count": 0}})
    assert empty.items == [] and empty.summary.rating_value is None
    with pytest.raises(ValidationError):
        MasterReviewFeedPage.model_validate({**page, "page": 0})


def test_reject_reason():
    assert ReviewRejectReason.model_validate({"code": "link_invalid"}).field is None
    r = ReviewRejectReason.model_validate({"field": "text", "code": "text_too_short"})
    assert r.field == "text"
    with pytest.raises(ValidationError):
        ReviewRejectReason.model_validate({"field": "text", "code": "nope"})
    with pytest.raises(ValidationError):
        ReviewRejectReason.model_validate({"field": "text"})


# --- 1.45.0: order review (store + products with photos) ---
from pim_contracts import (  # noqa: E402
    MasterStoreReviewFeedPage,
    MasterStoreReviewRecord,
    ReviewInvite,
    ReviewPhotoUpload,
    ReviewSubmission,
)

STORE = {"id": 1, "rating": 4, "author_name": "Ерлан", "created_at": "2026-12-16T08:00:00Z"}


def test_photos_default_empty_and_roundtrip():
    assert MasterReviewRecord.model_validate(MINIMAL).photos == []
    photo = {"url": "https://cdn.example/a.webp"}
    item = MasterReviewFeedItem.model_validate({**FEED_ITEM, "photos": [photo]})
    assert item.photos[0].width is None and item.photos[0].alt is None
    assert MasterReviewFeedItem.model_validate(item.model_dump(mode="json")) == item


def test_store_review_stars_only_and_feed():
    r = MasterStoreReviewRecord.model_validate(STORE)
    assert r.text is None and r.reply_text is None and r.reply_at is None and r.lang is None
    page = MasterStoreReviewFeedPage.model_validate(
        {"items": [STORE], "total": 1, "page": 1, "per_page": 20, "summary": {"review_count": 1}})
    assert MasterStoreReviewFeedPage.model_validate(page.model_dump(mode="json")) == page
    with pytest.raises(ValidationError):
        MasterStoreReviewRecord.model_validate({**STORE, "rating": 6})


def test_invite_defaults_and_limits():
    old = ReviewInvite.model_validate({"product_id": 42})
    assert old.product_ids == [] and old.products == []
    assert old.store_review_expected is False and old.submitted is False
    assert ReviewInvite.model_validate({"product_ids": [1, 2, 3]})
    with pytest.raises(ValidationError):
        ReviewInvite.model_validate({"product_ids": [1, 2, 3, 4]})


def test_submission_requires_only_stars():
    base = {"store_review": {"rating": 5}}
    s = ReviewSubmission.model_validate(base)
    assert s.product_reviews == [] and s.photo_consent is False and s.store_review.text is None
    product = {"product_id": 42, "rating": 3}
    assert ReviewSubmission.model_validate({**base, "product_reviews": [product]}).product_reviews[0].photo_ids == []
    for bad in (
        {},
        {"product_reviews": []},
        {"store_review": None, "product_reviews": []},
        {**base, "store_review": {"text": "без оценки"}},
        {**base, "product_reviews": [product] * 4},
        {**base, "product_reviews": [{"product_id": 42}]},
        {**base, "product_reviews": [{**product, "photo_ids": list(range(6))}]},
    ):
        with pytest.raises(ValidationError):
            ReviewSubmission.model_validate(bad)


def test_photo_upload():
    assert ReviewPhotoUpload.model_validate({"id": 7, "url": "https://cdn.example/a.webp"}).id == 7


def test_author_name_is_optional_in_store_review():
    nameless = {k: v for k, v in STORE.items() if k != "author_name"}
    assert MasterStoreReviewRecord.model_validate(nameless).author_name is None


# --- 1.45.0: one-tap tags ---
from pim_contracts import ReviewTag, ReviewTagOption  # noqa: E402

TAG = {"code": "fast_delivery", "label": "Быстрая доставка"}


def test_tag_option():
    o = ReviewTagOption.model_validate({**TAG, "polarity": "positive", "target": "store"})
    assert o.label_kk is None and o.icon is None
    assert ReviewInvite.model_validate({"tag_options": [o.model_dump()]}).tag_options == [o]
    for bad in ({"polarity": "neutral", "target": "store"}, {"polarity": "positive", "target": "order"}):
        with pytest.raises(ValidationError):
            ReviewTagOption.model_validate({**TAG, **bad})


def test_old_payloads_have_empty_tags():
    assert MasterReviewRecord.model_validate(MINIMAL).tags == []
    assert MasterStoreReviewRecord.model_validate(STORE).tags == []
    assert ReviewInvite.model_validate({"product_id": 42}).tag_options == []
    s = ReviewSubmission.model_validate(
        {"store_review": {"rating": 5}, "product_reviews": [{"product_id": 42, "rating": 5}]})
    assert s.store_review.tags == [] and s.product_reviews[0].tags == []


def test_tags_without_text_are_valid():
    s = ReviewSubmission.model_validate({
        "store_review": {"rating": 5, "tags": ["a"]},
        "product_reviews": [{"product_id": 42, "rating": 2, "tags": ["b"]}],
    })
    assert s.store_review.text is None and s.product_reviews[0].text is None
    assert MasterStoreReviewRecord.model_validate({**STORE, "tags": [TAG]}).tags == [ReviewTag(**TAG)]
    r = MasterReviewRecord.model_validate({**MINIMAL, "text": "", "tags": [TAG]})
    assert MasterReviewRecord.model_validate(r.model_dump(mode="json")) == r


@pytest.mark.parametrize("tags", [["a", "a"], [str(i) for i in range(9)]])
def test_tag_codes_limits(tags):
    for bad in ({"store_review": {"rating": 5, "tags": tags}},
                {"store_review": {"rating": 5}, "product_reviews": [{"product_id": 1, "rating": 5, "tags": tags}]}):
        with pytest.raises(ValidationError):
            ReviewSubmission.model_validate(bad)


# --- 1.45.0: products-only form, name and city from the order ---


def test_products_only_submission():
    s = ReviewSubmission.model_validate({"product_reviews": [{"product_id": 42, "rating": 5}]})
    assert s.store_review is None and s.anonymous is False
    assert ReviewSubmission.model_validate({**s.model_dump(mode="json"), "anonymous": True}).anonymous is True
    assert "author_name" not in ReviewSubmission.model_fields


def test_invite_customer_name_and_city():
    empty = ReviewInvite.model_validate({})
    assert empty.customer_name is None and empty.customer_city is None
    assert ReviewInvite.model_validate({"customer_name": "А" * 40, "customer_city": "А" * 60})
    for field, limit in (("customer_name", 40), ("customer_city", 60)):
        with pytest.raises(ValidationError):
            ReviewInvite.model_validate({field: "А" * (limit + 1)})


@pytest.mark.parametrize("model, payload", [(MasterReviewRecord, MINIMAL), (MasterStoreReviewRecord, STORE)])
def test_author_city(model, payload):
    assert model.model_validate(payload).author_city is None
    assert model.model_validate({**payload, "author_city": "Тараз"}).author_city == "Тараз"
    with pytest.raises(ValidationError):
        model.model_validate({**payload, "author_city": "А" * 61})
