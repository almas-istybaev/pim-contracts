import pytest
from pydantic import ValidationError

from pim_contracts import MasterBundleSetRecord, MasterProductRecord, MasterProductRoom

SET = {"slug": "s", "name": "Набор"}


def test_room_defaults():
    r = MasterProductRoom.model_validate({"role": "toilet"})
    assert r.kind is None and r.cutout is None and r.width_cm is None
    assert r.typical == [] and r.finish is None


def test_room_roundtrip():
    payload = {
        "role": "bath", "kind": "builtin", "cutout": "https://cdn.example/a.webp", "cutout_width": 800,
        "cutout_height": 400, "width_cm": 170, "height_cm": 56, "depth_cm": 70, "typical": ["height"],
        "finish": "chrome",
    }
    r = MasterProductRoom.model_validate(payload)
    assert MasterProductRoom.model_validate(r.model_dump(mode="json")) == r
    assert r.model_dump(mode="json")["typical"] == ["height"]


@pytest.mark.parametrize("bad", [{"role": "lamp"}, {"role": "sink", "kind": "x"}, {"role": "sink", "typical": ["length"]},
                                 {"role": "sink", "finish": "red"}, {"role": "sink", "width_cm": 0}])
def test_room_rejects_bad(bad):
    with pytest.raises(ValidationError):
        MasterProductRoom.model_validate(bad)


def test_product_room_null_by_default():
    assert MasterProductRecord.model_fields["room"].default is None
    assert MasterProductRecord.model_fields["room"].annotation == MasterProductRoom | None


def test_set_room_theme():
    assert MasterBundleSetRecord.model_validate(SET).room_theme is None
    assert MasterBundleSetRecord.model_validate({**SET, "room_theme": "dark"}).room_theme == "dark"
    with pytest.raises(ValidationError):
        MasterBundleSetRecord.model_validate({**SET, "room_theme": "blue"})
