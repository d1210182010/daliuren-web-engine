"""流派設定：預設（通行，大六壬大全一系）結果不變；伍劍虹《大六壬精義》取法只改動涉害、伏吟與換將。

本檔案例皆依規則手算，或使用公開的曆法事實，不收錄書中課例。
"""
import datetime
import json
import os

import eacal
import pytest

from app.models.schemas import ShiPanJsonData, ShiPanRequest
from app.repo_core.common.lunar_month import lunar_month
from app.repo_core.ganzhiwuxin import 干, 支, 干支
from app.repo_core.shipan.shipan import SanChuan, SiKe, TianPan, 整理流派
from app.services.daliuren_engine import generate_shipan_json

BR = "子丑寅卯辰巳午未申酉戌亥"
GAN = "甲乙丙丁戊己庚辛壬癸"
WU = {"涉害": "孟仲先见", "伏吟乙癸": "中传支上", "伏吟自刑": "冲刑", "伏吟互刑": "取刑"}
SNAPSHOT = os.path.join(os.path.dirname(__file__), "data", "sanchuan_720_standard.json")


def chuan(day, jiang, school=None):
    """以占時子、天盤子位為 jiang 起課，回傳 (三傳, 課式)。"""
    tp = TianPan(支(jiang), 支("子"))
    sk = SiKe(tp, 干支(干(day[0]), 支(day[1])))
    sc = SanChuan(tp, sk, school) if school is not None else SanChuan(tp, sk)
    return str(sc.初) + str(sc.中) + str(sc.末), "、".join(sc.格局)


def all_720(school=None):
    out = {}
    for i in range(60):
        day = GAN[i % 10] + BR[i % 12]
        for jiang in BR:
            c, t = chuan(day, jiang, school)
            out[day + jiang] = c + "|" + t
    return out


# ---------- 預設不變 ----------

def test_default_matches_snapshot_for_all_720_lessons():
    """快照取自加入流派設定前的 main：預設與空設定都必須逐課相同（三傳與課式名稱）。"""
    snapshot = json.load(open(SNAPSHOT, encoding="utf8"))
    assert all_720() == snapshot
    assert all_720({}) == snapshot


def test_wu_only_changes_shehai_and_fuyin():
    standard = all_720()
    wu = all_720(WU)
    changed = [k for k in standard if standard[k].split("|")[0] != wu[k].split("|")[0]]
    assert len(changed) == 40
    for k in changed:
        assert any(t in standard[k] for t in ("涉害", "見機", "察微", "復等", "自任", "自信")), k


def test_invalid_setting_rejected():
    with pytest.raises(ValueError):
        整理流派({"涉害": "隨便"})


# ---------- 涉害：孟仲先見 ----------

def test_shehai_mengzhong():
    # 庚午日、申加子：天盤 = 地盤 + 8。四課 辰/庚、子/辰、寅/午、戌/寅；
    # 下克上兩課：子（臨辰，季）、戌（臨寅，孟），俱為陽、俱比庚 → 涉害。
    # 孟仲先見：取孟上之戌；戌上午、午上寅 → 戌午寅。涉歸本家則為子申辰。
    assert chuan("庚午", "申") == ("子申辰", "涉害卦")
    assert chuan("庚午", "申", WU) == ("戌午寅", "涉害卦、見機卦")


# ---------- 伏吟 ----------

def test_fuyin_yigui_zhong_from_zhishang():
    # 癸酉日伏吟：初傳干上丑（癸寄丑）；伍劍虹中傳取支上酉，酉自刑 → 末傳取沖卯。
    assert chuan("癸酉", "子")[0] == "丑戌未"
    assert chuan("癸酉", "子", WU)[0] == "丑酉卯"


@pytest.mark.parametrize("day, standard, wu", [
    ("壬午", "亥午子", "亥巳申"),   # 初亥自刑，書面中傳支上午亦自刑 → 中取沖巳、末取刑申
    ("丁酉", "酉未丑", "酉卯子"),   # 丁日支上酉自刑 → 中取沖卯、末取刑子
    ("壬子", "亥子卯", "亥子卯"),   # 書面中傳支上子不是自刑 → 不變
    ("乙酉", "辰酉卯", "辰酉卯"),   # 乙日依乙癸規則，不套用自刑沖刑
])
def test_fuyin_zixing_chong_xing(day, standard, wu):
    assert chuan(day, "子")[0] == standard
    assert chuan(day, "子", WU)[0] == wu


@pytest.mark.parametrize("day", ["丁卯", "己卯", "辛卯"])
def test_fuyin_zi_mao_huxing(day):
    # 陰日伏吟支上卯發用，卯刑子為中傳；子卯互刑：通行末取子之沖午，伍劍虹末仍取子之刑卯
    assert chuan(day, "子")[0] == "卯子午"
    assert chuan(day, "子", WU)[0] == "卯子卯"
    assert chuan(day, "子", {"伏吟互刑": "取刑"})[0] == "卯子卯"


# ---------- 農曆初一換將 ----------

def terms_around(year):
    c = eacal.EACal(zh_t=True)
    out = []
    for y in (year - 1, year, year + 1):
        out += [(n, num, t.replace(tzinfo=None)) for n, num, t in c.get_annual_solar_terms(y)]
    return sorted(out, key=lambda x: x[2])


@pytest.mark.parametrize("when, num, leap, first", [
    ("2026-02-16 23:00", 23, False, "2026-01-19"),   # 除夕仍是十二月
    ("2026-02-17 00:30", 1, False, "2026-02-17"),    # 2026 年正月初一
    ("2025-07-24 12:00", 11, False, "2025-06-25"),   # 六月
    ("2025-07-25 08:00", 11, True, "2025-07-25"),    # 閏六月初一：無中氣，沿用六月
    ("2023-03-22 12:00", 3, True, "2023-03-22"),     # 閏二月
    ("2023-04-20 12:00", 5, False, "2023-04-20"),    # 三月
])
def test_lunar_month(when, num, leap, first):
    t = datetime.datetime.strptime(when, "%Y-%m-%d %H:%M")
    got = lunar_month(t, terms_around(t.year))
    assert (got[0], got[1], got[2].isoformat()) == (num, leap, first)


def request(**kw):
    base = dict(year=2026, month=11, day=15, hour=10, minute=0, birth_year=1985, is_daytime=True)
    base.update(kw)
    return ShiPanRequest(**base)


def test_yue_jiang_lunar_first():
    # 2026-11-15：已過十月初一（11-09），未到小雪（11-22）
    standard = generate_shipan_json(request())
    wu = generate_shipan_json(request(school="wu_jianhong"))
    assert standard["basic_info"]["yue_jiang"] == "卯"      # 霜降後卯將
    assert wu["basic_info"]["yue_jiang"] == "寅"            # 十月建亥，六合寅
    assert wu["basic_info"]["solar_terms"]["yue_jiang_effective_at"] == "2026-11-09 00:00:00"
    # 正月初一當天、雨水之前：初一換將已用亥將，過中氣法仍是子將
    newyear = dict(year=2026, month=2, day=17, hour=12)
    assert generate_shipan_json(request(**newyear))["basic_info"]["yue_jiang"] == "子"
    assert generate_shipan_json(request(**newyear, yue_jiang_rule="lunar_first"))["basic_info"]["yue_jiang"] == "亥"


# ---------- API ----------

def test_school_recorded_in_json():
    data = generate_shipan_json(request())
    ShiPanJsonData(**data)
    assert data["school"]["preset"] == "standard"
    assert data["school"]["label"] == "通行（大六壬大全）"
    wu = generate_shipan_json(request(school="wu_jianhong"))
    assert wu["school"]["shehai_rule"] == "mengzhong_xianjian"
    assert wu["school"]["labels"]["yue_jiang_rule"] == "農曆初一換將"
    custom = generate_shipan_json(request(shehai_rule="mengzhong_xianjian"))
    assert custom["school"]["label"] == "通行（大六壬大全）（自訂）"
    assert custom["school"]["yue_jiang_rule"] == "zhongqi"


def test_api_rejects_unknown_school():
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import main
    body = dict(year=2026, month=5, day=20, hour=14, minute=33, birth_year=1985, school="unknown")
    assert TestClient(main.app).post("/api/v1/shipan/json", json=body).status_code == 422
