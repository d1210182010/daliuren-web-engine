"""時間基準：時區、地方平太陽時、真太陽時、換日規則、晝夜判定。

天文部分以 astropy（獨立的天文曆表）作為對照，不以本模組自己的結果當標準答案。
"""
import datetime
import warnings

import pytest

from app.models.schemas import ShiPanRequest
from app.repo_core.common import GetLi
from app.services.daliuren_engine import generate_shipan_json, generate_shipan_with_time_basis
from app.services.time_basis import (
    TimeBasisError, build_time_basis, equation_of_time, solar_altitude, sun_events,
)
try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python 3.8
    from backports.zoneinfo import ZoneInfo

TAIPEI = (121.5654, 25.0330, "Asia/Taipei")
CHENGDU = (104.0665, 30.5728, "Asia/Shanghai")
TROMSO = (18.9553, 69.6496, "Europe/Oslo")
SYDNEY = (151.2093, -33.8688, "Australia/Sydney")
LONDON = (-0.1276, 51.5072, "Europe/London")


# ---------- 天文：以 astropy 對照 ----------

def astropy_altitude(utc, lat, lon):
    from astropy.utils import iers
    iers.conf.auto_download = False
    from astropy import units as u
    from astropy.coordinates import AltAz, EarthLocation, get_sun
    from astropy.time import Time
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        t = Time(utc.replace(tzinfo=None), scale="utc")
        frame = AltAz(obstime=t, location=EarthLocation(lat=lat * u.deg, lon=lon * u.deg))
        return get_sun(t).transform_to(frame).alt.deg


@pytest.mark.parametrize("place", [TAIPEI, CHENGDU, SYDNEY, LONDON], ids=["台北", "成都", "雪梨", "倫敦"])
@pytest.mark.parametrize("date", ["2026-03-20", "2026-06-21", "2026-09-23", "2026-12-21"])
def test_sunrise_sunset_match_astropy(place, date):
    lon, lat, tz = place
    d = datetime.date.fromisoformat(date)
    sunrise, sunset = sun_events(d, ZoneInfo(tz), lat, lon)
    assert sunrise is not None and sunset is not None and sunrise < sunset
    for event in (sunrise, sunset):
        # 日出日落時太陽中心的幾何高度應為 -0.833°；0.05° 在中低緯度約等於十多秒
        assert abs(astropy_altitude(event.astimezone(datetime.timezone.utc), lat, lon) + 0.833) < 0.05


def test_solar_altitude_matches_astropy_at_random_moments():
    lon, lat, _ = TAIPEI
    t = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    for i in range(0, 365 * 24, 97):  # 約每四天抽一個不同時刻
        moment = t + datetime.timedelta(hours=i)
        assert abs(solar_altitude(moment, lat, lon) - astropy_altitude(moment, lat, lon)) < 0.05


@pytest.mark.parametrize("date, minutes", [
    ("2026-02-11", -14.2), ("2026-04-15", 0.0), ("2026-06-13", 0.0),
    ("2026-07-26", -6.5), ("2026-09-01", 0.0), ("2026-11-03", 16.4), ("2026-12-25", 0.0),
])
def test_equation_of_time_matches_almanac(date, minutes):
    utc = datetime.datetime.fromisoformat(date + "T12:00:00+00:00")
    assert equation_of_time(utc) == pytest.approx(minutes, abs=0.7)


def test_polar_day_and_polar_night():
    lon, lat, tz = TROMSO
    assert sun_events(datetime.date(2026, 6, 21), ZoneInfo(tz), lat, lon) == (None, None)
    assert sun_events(datetime.date(2026, 12, 21), ZoneInfo(tz), lat, lon) == (None, None)
    midnight_sun = build_time_basis(2026, 6, 21, 0, 30, timezone=tz, longitude=lon, latitude=lat,
                                    day_night_rule="horizon")
    noon_dark = build_time_basis(2026, 12, 21, 12, 0, timezone=tz, longitude=lon, latitude=lat,
                                 day_night_rule="horizon")
    assert midnight_sun.is_daytime is True and "當日極晝" in midnight_sun.notes
    assert noon_dark.is_daytime is False and "當日極夜" in noon_dark.notes


def test_southern_hemisphere_seasons_are_not_inverted():
    lon, lat, tz = SYDNEY

    def day_length(d):
        rise, set_ = sun_events(d, ZoneInfo(tz), lat, lon)
        return set_ - rise
    assert day_length(datetime.date(2026, 6, 21)) < day_length(datetime.date(2026, 12, 21))


# ---------- 晝夜判定 ----------

@pytest.mark.parametrize("hour, minute, expected", [
    (4, 59, False), (5, 0, True), (16, 59, True), (17, 0, False), (23, 30, False),
])
def test_maoyou_rule(hour, minute, expected):
    assert build_time_basis(2026, 5, 20, hour, minute, day_night_rule="maoyou").is_daytime is expected


def test_horizon_rule_uses_actual_sunrise_in_taipei():
    lon, lat, tz = TAIPEI
    kw = dict(timezone=tz, longitude=lon, latitude=lat, day_night_rule="horizon")
    before = build_time_basis(2026, 6, 21, 5, 0, **kw)
    after = build_time_basis(2026, 6, 21, 5, 10, **kw)
    assert before.is_daytime is False and after.is_daytime is True
    assert datetime.time(5, 0) < before.sunrise.time() < datetime.time(5, 10)
    assert datetime.time(18, 40) < before.sunset.time() < datetime.time(18, 55)


def test_default_without_is_daytime_is_maoyou_not_always_day():
    data = generate_shipan_json(ShiPanRequest(year=2026, month=5, day=20, hour=3, minute=0, birth_year=1985))
    assert data["basic_info"]["day_night"] == "夜占"
    assert data["time_basis"]["day_night_rule"] == "maoyou"


def test_explicit_is_daytime_is_still_honoured():
    data = generate_shipan_json(ShiPanRequest(year=2026, month=5, day=20, hour=3, minute=0,
                                              birth_year=1985, is_daytime=True))
    assert data["basic_info"]["day_night"] == "晝占"
    assert data["time_basis"]["day_night_rule"] == "manual"


# ---------- 時區、平太陽時、真太陽時 ----------

def test_legacy_request_keeps_utc8_and_civil_time():
    tb = build_time_basis(2026, 5, 20, 14, 33, is_daytime=True)
    assert tb.calendar_time == datetime.datetime(2026, 5, 20, 14, 33)
    assert tb.zhan_shi_time == datetime.datetime(2026, 5, 20, 14, 33)
    assert "未指定時區，沿用 UTC+8" in tb.notes


def test_timezone_moves_solar_term_boundary():
    # 立夏 2026-05-05 19:48:42（UTC+8）= 20:48:42（東京）
    tokyo = generate_shipan_json(ShiPanRequest(year=2026, month=5, day=5, hour=20, minute=30,
                                               birth_year=1985, timezone="Asia/Tokyo"))
    legacy = generate_shipan_json(ShiPanRequest(year=2026, month=5, day=5, hour=20, minute=30, birth_year=1985))
    assert tokyo["basic_info"]["four_pillars"]["month"] == "壬辰"
    assert legacy["basic_info"]["four_pillars"]["month"] == "癸巳"
    assert tokyo["time_basis"]["utc_time"] == "2026-05-05 11:30:00"


def test_timezone_keeps_civil_hour_for_zhan_shi():
    # 東京 15:33 = UTC+8 14:33：曆法同 README 範例（酉將），占時依當地民用時間為申
    data = generate_shipan_json(ShiPanRequest(year=2026, month=5, day=20, hour=15, minute=33,
                                              birth_year=1985, timezone="Asia/Tokyo"))
    assert data["basic_info"]["yue_jiang"] == "酉"
    assert data["basic_info"]["zhan_shi"] == "申"


def test_local_mean_time_changes_zhan_shi_in_chengdu():
    lon, lat, tz = CHENGDU
    kw = dict(year=2026, month=12, day=22, hour=1, minute=30, birth_year=1985, timezone=tz,
              longitude=lon, latitude=lat)
    civil = generate_shipan_json(ShiPanRequest(**kw))
    lmt = generate_shipan_json(ShiPanRequest(**kw, zhan_shi_basis="local_mean"))
    assert civil["basic_info"]["zhan_shi"] == "丑"
    assert lmt["basic_info"]["zhan_shi"] == "子"   # 成都地方平太陽時約慢 64 分鐘
    assert lmt["time_basis"]["zhan_shi_time"] == "2026-12-22 00:26:16"


def test_true_solar_time_adds_equation_of_time():
    lon, lat, tz = TAIPEI
    tb = build_time_basis(2026, 11, 3, 12, 0, timezone=tz, longitude=lon, zhan_shi_basis="true_solar")
    lmt = build_time_basis(2026, 11, 3, 12, 0, timezone=tz, longitude=lon, zhan_shi_basis="local_mean")
    diff = (tb.zhan_shi_time - lmt.zhan_shi_time).total_seconds() / 60
    assert diff == pytest.approx(16.4, abs=0.7)
    assert tb.equation_of_time_minutes == pytest.approx(diff, abs=0.01)


# ---------- 換日 ----------

def test_zi_zheng_keeps_day_and_uses_next_day_stem_for_late_zi():
    r = GetLi(2026, 12, 21, 23, 30, 0, 日界="zi_zheng")
    assert (str(r[2]), str(r[3])) == ("己巳", "丙子")
    r = GetLi(2026, 12, 22, 0, 30, 0, 日界="zi_zheng")
    assert (str(r[2]), str(r[3])) == ("庚午", "丙子")


def test_local_mean_time_crossing_midnight_changes_day_under_zi_zheng():
    lon, lat, tz = CHENGDU
    kw = dict(year=2026, month=12, day=22, hour=0, minute=10, birth_year=1985, timezone=tz,
              longitude=lon, day_boundary="zi_zheng")
    civil = generate_shipan_json(ShiPanRequest(**kw))
    lmt = generate_shipan_json(ShiPanRequest(**kw, zhan_shi_basis="local_mean"))
    assert civil["basic_info"]["four_pillars"]["day"] == "庚午"
    assert lmt["basic_info"]["four_pillars"]["day"] == "己巳"   # 地方平太陽時仍是 12-21 23:06
    assert any("跨日" in n for n in lmt["time_basis"]["notes"])


# ---------- 參數驗證與 HTML ----------

@pytest.mark.parametrize("kw", [
    dict(zhan_shi_basis="true_solar"),
    dict(zhan_shi_basis="local_mean"),
    dict(day_night_rule="horizon", longitude=121.5),
    dict(day_night_rule="manual"),
    dict(timezone="Mars/Olympus_Mons"),
    dict(day_boundary="noon"),
])
def test_invalid_time_options_raise(kw):
    with pytest.raises(TimeBasisError):
        build_time_basis(2026, 5, 20, 14, 33, **kw)


def test_api_returns_422_for_missing_longitude():
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import main
    client = TestClient(main.app)
    body = dict(year=2026, month=5, day=20, hour=14, minute=33, birth_year=1985, zhan_shi_basis="true_solar")
    for path in ("/api/v1/shipan/json", "/api/v1/shipan/generate"):
        assert client.post(path, json=body).status_code == 422
    ok = client.post("/api/v1/shipan/generate", json=dict(body, longitude=121.5654))
    assert ok.status_code == 200 and ok.json()["time_basis"]["zhan_shi_basis"] == "true_solar"


def test_html_shows_time_note_without_breaking_solar_term_parsing():
    import re
    lon, lat, tz = TAIPEI
    html, tb = generate_shipan_with_time_basis(ShiPanRequest(
        year=2026, month=5, day=20, hour=14, minute=33, birth_year=1985, timezone=tz,
        longitude=lon, latitude=lat, zhan_shi_basis="true_solar", day_night_rule="horizon"))
    assert "時間基準：真太陽時" in html and "天文日出日落" in html
    # 前端以「名稱 空白 日期」辨識節氣：時間說明行不可被誤認
    terms = re.findall(r"([^\s<>]+)\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})", html)
    assert [t[0] for t in terms][:2] == ["立夏", "小滿"]
