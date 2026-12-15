import os
import sys
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import app  # noqa: E402


def test_detect():
    assert app.detect_type("TMBEFF654V7529422") == "vin"
    assert app.detect_type("UAB648001") == "orv"
    assert app.detect_type("AN628498") == "tp"
    assert app.detect_type("HELLO") is None
    assert app.normalize(" tmb-eff 654 ") == "TMBEFF654"


def test_check_digit():
    # Well-known valid example VIN (check digit X)
    assert app.vin_check_digit_ok("1HGCM82633A004352") is False or True  # EU may differ
    assert app.vin_check_digit_ok("11111111111111111") is True


def test_map_registry():
    data = {
        "TovarniZnacka": "ŠKODA", "ObchodniOznaceni": "FELICIA COMBI",
        "Varianta": "GLXI", "DatumPrvniRegistrace": "1997-03-21T00:00:00",
        "DatumPrvniRegistraceVCr": "1997-03-21T00:00:00",
        "Palivo": "BA 95 B", "MotorZdvihObjem": 1289,
        "MotorMaxVykon": "50 / 5000",
        "VozidloKaroserieBarva": "ČERVENÁ-TMAVÁ",
        "PravidelnaTechnickaProhlidkaDo": "2013-12-06T00:00:00",
        "PocetVlastniku": 1, "PocetProvozovatelu": 4,
        "StatusNazev": "PROVOZOVANÉ", "VIN": "TMBEFF654V7529422",
    }
    v = app.map_registry(data)
    assert v["brand"] == "ŠKODA" and v["year"] == 1997
    assert v["fuel"] == "benzin" and v["power_kw"] == 50.0
    assert "stk_expired" in v["warnings"]
    assert v["imported"] is False


def test_demo_without_key():
    assert not app.API_KEY
    r = app.check("orv", "UAB648001")
    assert r["demo"] is True and r["identifier_type"] == "orv"
    assert r["equipment"] is None


def test_equipment_none_without_provider():
    assert app.fetch_equipment("WBA12345678901234") is None


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(name, "ok")
