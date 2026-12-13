from app.charting import merge_sip_boats


def test_overlap_prefers_sip_volume_not_summed():
    sip = [
        {"time": 100, "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 1000},
    ]
    boats = [
        {"time": 100, "open": 1.1, "high": 1.2, "low": 1.0, "close": 1.1, "volume": 50},
        {"time": 160, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 10},
    ]
    out = merge_sip_boats(sip, boats)
    assert out["stats"]["overlap_prefer_sip"] == 1
    assert out["stats"]["boats_only"] == 1
    assert out["bars"][0]["volume"] == 1000
    assert out["bars"][0]["feed"] == "sip"
    assert out["bars"][0]["sources"] == ["sip", "boats"]
    assert out["bars"][1]["feed"] == "boats"
    assert out["bars"][1]["volume"] == 10
