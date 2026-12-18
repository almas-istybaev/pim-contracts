from datetime import date

import pytest
from pydantic import ValidationError

from pim_contracts import (
    AssortmentLinkRecord,
    MasterProductRecord,
    ProductEconomicsRecord,
    ProductMediaUploadResult,
    SalesByAssortmentRecord,
)

SALES = dict(
    assortment_id="a1", name="Смеситель", period_days=90, period_from=date(2026, 9, 1),
    orders=5, customers=4, qty=7.0, revenue=100.0, cogs=60.0, gross_profit=40.0, retail_only=True,
)


def test_sales_roundtrip_and_optional():
    r = SalesByAssortmentRecord(**SALES)
    assert r.article is None and r.pim_product_id is None
    assert SalesByAssortmentRecord.model_validate_json(r.model_dump_json()) == r


def test_sales_bad_period():
    with pytest.raises(ValidationError):
        SalesByAssortmentRecord(**{**SALES, "period_days": 60})


def test_link_status():
    r = AssortmentLinkRecord(assortment_id="a1", status="no_article")
    assert r.pim_product_id is None
    with pytest.raises(ValidationError):
        AssortmentLinkRecord(assortment_id="a1", status="maybe")


def test_economics_roundtrip():
    r = ProductEconomicsRecord(product_id=1, title="T", price=10.0, in_stock=True, public=False)
    assert ProductEconomicsRecord.model_validate_json(r.model_dump_json()) == r


def test_media_result():
    r = ProductMediaUploadResult(product_id=1, kind="video", status="rejected", error="too long")
    assert r.media_id is None
    with pytest.raises(ValidationError):
        ProductMediaUploadResult(product_id=1, kind="gif", status="processing")


def test_popularity_rank_optional_and_no_cost_price_added():
    fields = MasterProductRecord.model_fields
    assert fields["popularity_rank"].default is None
    with pytest.raises(ValidationError):
        MasterProductRecord.model_validate({**_base(), "popularity_rank": 0})
    assert MasterProductRecord.model_validate(_base()).popularity_rank is None
    assert MasterProductRecord.model_validate({**_base(), "popularity_rank": 3}).popularity_rank == 3


def _base():
    return {"id": 1, "name": "Смеситель", "price": 12500.0, "stock": "в наличии"}
