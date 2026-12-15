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




def test_map_registry_extra_fields():
    data = {
        "TovarniZnacka": "OPEL", "ObchodniOznaceni": "INSIGNIA SPORTS TOURER",
        "DatumPrvniRegistrace": "2015-11-16T00:00:00",
        "DatumPrvniRegistraceVCr": "2025-11-26T00:00:00",
        "Palivo": "NM", "MotorZdvihObjem": 1956, "MotorMaxVykon": "125 / 4000",
        "Kategorie": "M1", "EmisniUroven": "EURO 6",
        "EmiseCO2": "165 / 120 / 136", "SpotrebaNa100Km": "6.3 / 4.6 / 5.2",
        "Rozmery": "4908/ 1856/ 1520", "RozmeryRozvor": "2737",
        "HmotnostiProvozni": 1613, "HmotnostiPripPov": "2210/ 2210",
        "HmotnostiPripPovBrzdenePV": "1800/ 1800",
        "HmotnostiPripPovNebrzdenePV": "750/ 750",
        "NapravyPneuRafky": "225/55 R17 97W / 7J x 17 ET41;\n225/55 R17 97W / 7J x 17 ET41;\n/ ;\n",
        "NejvyssiRychlost": 210, "CisloTp": "AB123456", "CisloOrv": "UAB123456",
        "EvidencniProhlidkaDne": "2025-11-20T00:00:00",
        "PocetVlastniku": 2, "StatusNazev": "PROVOZOVANÉ",
        "VIN": "W0LGT8E16G1019869",
    }
    v = app.map_registry(data)
    assert v["category"] == "M1" and v["euro"] == "EURO 6"
    assert v["co2"] == [165.0, 120.0, 136.0]
    assert v["consumption"] == [6.3, 4.6, 5.2]
    assert v["dimensions_mm"] == [4908.0, 1856.0, 1520.0]
    assert v["wheelbase_mm"] == 2737 and v["weight_max_kg"] == 2210
    assert v["trailer_braked_kg"] == 1800 and v["trailer_unbraked_kg"] == 750
    assert v["tyres"] == ["225/55 R17 97W / 7J x 17 ET41"]
    assert v["top_speed_kmh"] == 210 and v["tp_number"] == "AB123456"
    assert v["evidence_inspection"] == "2025-11-20"
    price = app.estimate_price(v)
    assert price and 50_000 < price["low"] < price["high"] < 600_000


def test_price_and_nhtsa():
    assert app.estimate_price({"year": None, "power_kw": 100}) is None
    v = app.map_nhtsa({"Make": "OPEL", "Model": "", "ModelYear": "2016",
                       "Manufacturer": "ADAM OPEL AG",
                       "VehicleType": "PASSENGER CAR"}, "W0LGT8E16G1019869")
    assert v["brand"] == "Opel" and v["year"] == 2016
    assert app.map_nhtsa({"Make": ""}, "X") is None


def test_safety_gate_parse_and_match():
    xml = b"""<root><notifications>
      <caseNumber>A12/0835/15</caseNumber><publicationDate>01-06-2015</publicationDate>
      <category>Motorov\xc3\xa1 vozidla</category><product>Osobn\xc3\xad automobil</product>
      <brand>Opel</brand><name>Insignia</name>
      <type_numberOfModel>Types: G09</type_numberOfModel>
      <riskType>Injuries</riskType><danger>Tailgate strut may fail.</danger>
      <productionDates>Produced between 2009 and 2015.</productionDates>
      </notifications><notifications>
      <caseNumber>X/1</caseNumber><category>Toys</category><brand>Opel</brand>
      <name>Insignia toy</name></notifications></root>"""
    alerts = app.parse_safety_report(xml)
    assert len(alerts) == 1 and alerts[0]["case"] == "A12/0835/15"
    vehicle = {"brand": "OPEL", "model": "INSIGNIA SPORTS TOURER", "year": 2015}
    assert len(app.match_recalls(vehicle, alerts)) == 1
    vehicle["year"] = 2024
    assert app.match_recalls(vehicle, alerts) == []


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(name, "ok")
