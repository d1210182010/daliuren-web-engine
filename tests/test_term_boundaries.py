"""逐一檢查 2026 年二十四節氣交接前後一秒的月柱、年柱與月將，以及子時前後的日柱、時柱。

交接時刻取自 eacal（UTC+8）；期望值只用查表推得，不使用引擎本身的計算：
- 節 num 0 立春→寅月、2 驚蟄→卯月……22 小寒→丑月
- 中氣 num 1 雨水→亥將、3 春分→戌將……23 大寒→子將
"""
import datetime

import eacal
import pytest

from app.repo_core.common import GetLi
from app.repo_core.shipan.shipan import ShiPan, MinGPan

地支 = "子丑寅卯辰巳午未申酉戌亥"
中氣月將 = {1: "亥", 3: "戌", 5: "酉", 7: "申", 9: "未", 11: "午",
            13: "巳", 15: "辰", 17: "卯", 19: "寅", 21: "丑", 23: "子"}


def 月支(節num):
    return 地支[(2 + 節num // 2) % 12]


def 前一秒與後一秒(t):
    t = t.replace(tzinfo=None)
    before = (t - datetime.timedelta(seconds=1)).replace(microsecond=0)
    after = (t + datetime.timedelta(seconds=1)).replace(microsecond=0)
    return before, after


def call(dt):
    return GetLi(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)


TERMS = eacal.EACal(zh_t=True).get_annual_solar_terms(2026)


@pytest.mark.parametrize("name, num, t", [x for x in TERMS if x[1] % 2 == 0], ids=lambda x: str(x))
def test_month_pillar_switches_exactly_at_jie(name, num, t):
    before, after = 前一秒與後一秒(t)
    assert str(call(before)[1])[1] == 月支(num - 2 if num else 22), (name, before)
    assert str(call(after)[1])[1] == 月支(num), (name, after)


@pytest.mark.parametrize("name, num, t", [x for x in TERMS if x[1] % 2 == 1], ids=lambda x: str(x))
def test_yuejiang_switches_exactly_at_zhongqi(name, num, t):
    before, after = 前一秒與後一秒(t)
    previous = num - 2 if num > 1 else 23
    assert str(call(before)[4]) == 中氣月將[previous], (name, before)
    assert str(call(after)[4]) == 中氣月將[num], (name, after)
    assert call(after)[9]["yue_jiang_effective_at"] == t.strftime("%Y-%m-%d %H:%M:%S")


def test_year_pillar_switches_exactly_at_lichun():
    lichun = next(t for name, num, t in TERMS if num == 0)
    before, after = 前一秒與後一秒(lichun)
    assert str(call(before)[0]) == "乙巳"
    assert str(call(after)[0]) == "丙午"


@pytest.mark.parametrize("hm, day, hour", [
    ((22, 59), "己巳", "乙亥"),
    ((23, 0), "庚午", "丙子"),
    ((23, 59), "庚午", "丙子"),
])
def test_zi_hour_boundaries_on_2026_12_21(hm, day, hour):
    r = GetLi(2026, 12, 21, hm[0], hm[1], 0)
    assert (str(r[2]), str(r[3])) == (day, hour)


@pytest.mark.parametrize("hm, day, hour", [
    ((0, 0), "庚午", "丙子"),
    ((0, 59), "庚午", "丙子"),
    ((1, 0), "庚午", "丁丑"),
])
def test_zi_hour_boundaries_on_2026_12_22(hm, day, hour):
    r = GetLi(2026, 12, 22, hm[0], hm[1], 0)
    assert (str(r[2]), str(r[3])) == (day, hour)


def test_mingpan_keeps_gender_for_xingnian():
    args = (2026, 5, 20, 14, 33, 0, "酉", "未", True, "")
    female_shipan = ShiPan(*args, 性别=1, 生年=1985)
    female_mingpan = MinGPan(*args, 性别=1, 生年=1985)
    male_mingpan = MinGPan(*args, 性别=0, 生年=1985)
    assert str(female_mingpan.行年) == str(female_shipan.行年)
    assert str(female_mingpan.行年) != str(male_mingpan.行年)
