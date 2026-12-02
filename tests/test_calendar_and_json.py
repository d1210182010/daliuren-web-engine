"""曆法邊界與 JSON 端點的回歸測試。

期望值依五虎遁、五鼠遁與 2026 年實際交節時刻（UTC+8）推得，
例如 2026-11-07 17:51:52 立冬、2026-02-04 04:01:54 立春、2026-02-18 23:51:43 雨水。
"""
import pytest

from app.repo_core.common import GetLi
from app.models.schemas import ShiPanRequest
from app.services.daliuren_engine import generate_shipan_json


def li(*args):
    r = GetLi(*args)
    return {
        "年": str(r[0]), "月": str(r[1]), "日": str(r[2]), "時": str(r[3]),
        "將": str(r[4]),
    }


@pytest.mark.parametrize("args, day, hour", [
    ((2026, 12, 21, 22, 30, 0), "己巳", "乙亥"),
    # 23 點起為第二日子時：日柱換成庚午，時柱依庚日五鼠遁為丙子
    ((2026, 12, 21, 23, 30, 0), "庚午", "丙子"),
    # 00:00–00:59 仍是同一個子時，日柱不可再加一日
    ((2026, 12, 22, 0, 30, 0), "庚午", "丙子"),
    ((2026, 12, 22, 1, 30, 0), "庚午", "丁丑"),
])
def test_zi_hour_day_and_hour_pillars(args, day, hour):
    r = li(*args)
    assert (r["日"], r["時"]) == (day, hour)


@pytest.mark.parametrize("args, year, month, jiang", [
    # 立冬當天、交節前：仍是戌月，月將仍是霜降後的卯
    ((2026, 11, 7, 10, 0, 0), "丙午", "戊戌", "卯"),
    ((2026, 11, 7, 20, 0, 0), "丙午", "己亥", "卯"),
    # 立春當天、交節前：年柱仍是乙巳、丑月，月將仍是大寒後的子
    ((2026, 2, 4, 3, 0, 0), "乙巳", "己丑", "子"),
    ((2026, 2, 4, 5, 0, 0), "丙午", "庚寅", "子"),
    # 雨水（中氣）前後換將
    ((2026, 2, 18, 22, 0, 0), "丙午", "庚寅", "子"),
    ((2026, 2, 19, 0, 30, 0), "丙午", "庚寅", "亥"),
])
def test_month_pillar_and_yuejiang_follow_exact_term_time(args, year, month, jiang):
    r = li(*args)
    assert (r["年"], r["月"], r["將"]) == (year, month, jiang)


def test_solar_terms_current_and_next():
    r = GetLi(2026, 12, 2, 10, 0, 0)
    assert r[7] == "小雪 2026-11-22 15:23:07"
    assert r[8] == "冬至 2026-12-22 04:49:59"


def request(**kw):
    base = dict(year=2026, month=5, day=20, hour=14, minute=33, birth_year=1985, is_daytime=True)
    base.update(kw)
    return ShiPanRequest(**base)


def test_json_endpoint_matches_readme_example():
    data = generate_shipan_json(request())
    info = data["basic_info"]
    assert info["four_pillars"] == {"year": "丙午", "month": "癸巳", "day": "甲午", "hour": "辛未"}
    assert info["yue_jiang"] == "酉" and info["zhan_shi"] == "未"
    assert info["kong_wang"] == ["辰", "巳"]
    assert info["solar_terms"] == {
        "current": "立夏 2026-05-05 19:48:42",
        "next": "小滿 2026-05-21 08:36:44",
        "previous_solar_term": "立夏 2026-05-05 19:48:42",
        "next_solar_term": "小滿 2026-05-21 08:36:44",
        "previous_jie": "立夏 2026-05-05 19:48:42",
        "next_jie": "芒種 2026-06-05 23:48:23",
        "previous_zhongqi": "穀雨 2026-04-20 09:39:03",
        "next_zhongqi": "小滿 2026-05-21 08:36:44",
        "yue_jiang_effective_at": "2026-04-20 09:39:03",
    }
    sc = data["san_chuan"]
    assert (sc["chu"]["di_zhi"], sc["chu"]["tian_jiang"], sc["chu"]["is_kong_wang"]) == ("辰", "合", True)
    assert (sc["zhong"]["di_zhi"], sc["zhong"]["tian_jiang"]) == ("午", "龍")
    assert (sc["mo"]["di_zhi"], sc["mo"]["tian_jiang"]) == ("申", "虎")
    assert len(data["tian_di_pan"]) == 12


def test_json_endpoint_uses_corrected_zi_hour_day():
    data = generate_shipan_json(request(month=12, day=22, hour=0, minute=30, is_daytime=False))
    assert data["basic_info"]["four_pillars"]["day"] == "庚午"
    assert data["basic_info"]["four_pillars"]["hour"] == "丙子"
