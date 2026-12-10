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
