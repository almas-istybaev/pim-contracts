import pytest
from pydantic import ValidationError

from pim_contracts import ArticleStatus, MasterArticleRecord

MINIMAL = {
    "id": 1,
    "slug": "kak-vybrat-smesitel",
    "status": "draft",
    "title": "Как выбрать смеситель",
    "lead": "Смотрите на материал корпуса и картридж.",
    "body_md": "## Материал\n\nЛатунь служит дольше.",
    "updated_at": "2026-12-10T08:00:00Z",
}


def test_minimal_payload_defaults():
    a = MasterArticleRecord.model_validate(MINIMAL)
    assert a.category_ids == [] and a.product_ids == []
    assert a.published_at is None and a.meta_title is None and a.cover_image_url is None
    assert all(getattr(a, f) is None for f in ("title_kk", "meta_title_kk", "meta_description_kk", "lead_kk", "body_md_kk"))


def test_full_roundtrip():
    payload = {
        **MINIMAL,
        "status": "published",
        "meta_title": "Как выбрать смеситель — гид",
        "meta_description": "Коротко о выборе.",
        "cover_image_url": "https://cdn.santeh24.kz/guide/smesitel.webp",
        "cover_alt": "Смесители",
        "category_ids": [12, 15],
        "product_ids": [101, 102],
        "published_at": "2026-12-10T09:00:00Z",
        "title_kk": "Араластырғышты қалай таңдау керек",
        "lead_kk": "Корпус материалына қараңыз.",
        "body_md_kk": "## Материал",
    }
    a = MasterArticleRecord.model_validate(payload)
    dumped = a.model_dump(mode="json")
    assert MasterArticleRecord.model_validate(dumped) == a
    assert dumped["status"] == "published" and dumped["category_ids"] == [12, 15]


def test_invalid_status_and_missing_required():
    with pytest.raises(ValidationError):
        MasterArticleRecord.model_validate({**MINIMAL, "status": "archived"})
    for field in ("id", "slug", "status", "title", "lead", "body_md", "updated_at"):
        bad = {k: v for k, v in MINIMAL.items() if k != field}
        with pytest.raises(ValidationError):
            MasterArticleRecord.model_validate(bad)


def test_extra_ignored_and_status_alias():
    a = MasterArticleRecord.model_validate({**MINIMAL, "future_field": 1})
    assert not hasattr(a, "future_field")
    assert set(ArticleStatus.__args__) == {"draft", "published"}


NEW_FIELDS = ("author_name", "author_role", "author_role_kk", "rubric", "rubric_kk", "rubric_slug")


def test_author_and_rubric_optional_since_1_43():
    a = MasterArticleRecord.model_validate(MINIMAL)
    assert all(getattr(a, f) is None for f in NEW_FIELDS)
    payload = {**MINIMAL, **{f: f"v-{f}" for f in NEW_FIELDS}}
    b = MasterArticleRecord.model_validate(payload)
    assert all(getattr(b, f) == f"v-{f}" for f in NEW_FIELDS)
    assert MasterArticleRecord.model_validate(b.model_dump(mode="json")) == b
