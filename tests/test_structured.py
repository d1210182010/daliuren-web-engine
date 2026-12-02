"""P2：年命、月宿、貴人、旬首、旺衰、神煞的結構化輸出，以及 HTML 與 JSON 一致。

期望值依規則手算（README 範例：2026-05-20 14:33，甲午日、巳月、酉將加未時、晝占）：
- 旺衰：月建巳屬火 → 甲木休、午火旺、辰土相、午火旺、申金死
- 貴人：甲日晝貴丑；酉加未 → 天盤丑臨地盤亥，亥不在巳至戌 → 順布
- 旬首甲午，空亡辰巳；本命 1985 乙丑；男行年丙寅起順行 41 年為丁未，女壬申起逆行 41 年為辛卯
- 太歲午 → 驛馬申（寅午戌馬在申），申為第三課上神與末傳，乘白虎
"""
import datetime
import re

import pytest

from app.models.schemas import ShiPanJsonData, ShiPanRequest
from app.services.daliuren_engine import generate_shipan_bundle, generate_shipan_json


def request(**kw):
    base = dict(year=2026, month=5, day=20, hour=14, minute=33, birth_year=1985, is_daytime=True)
    base.update(kw)
    return ShiPanRequest(**base)


@pytest.fixture(scope="module")
def readme():
    return generate_shipan_json(request(query_matter="求職"))


def test_validates_against_schema(readme):
    ShiPanJsonData(**readme)


def test_wang_shuai(readme):
    assert readme["wang_shuai"] == {"yue_jian": "巳", "ri_gan": "休", "ri_zhi": "旺",
                                    "chu": "相", "zhong": "旺", "mo": "死"}


def test_gui_ren_day_and_night(readme):
    assert readme["gui_ren"] == {"branch": "丑", "earth_plate_position": "亥", "direction": "順", "day_night": "晝貴"}
    night = generate_shipan_json(request(is_daytime=False))
    assert night["gui_ren"]["branch"] == "未" and night["gui_ren"]["day_night"] == "夜貴"


def test_xun_shou_and_kong_wang(readme):
    assert readme["xun_shou"] == "甲午"
    assert readme["basic_info"]["kong_wang"] == ["辰", "巳"]


def test_nian_ming(readme):
    n = readme["nian_ming"]
    assert (n["gender"], n["ben_ming"]["ganzhi"], n["xing_nian"]["ganzhi"]) == ("男", "乙丑", "丁未")
    # 酉加未：天盤比地盤順移兩位，丑上卯、未上酉
    assert (n["ben_ming"]["shang_shen"], n["xing_nian"]["shang_shen"]) == ("卯", "酉")
    female = generate_shipan_json(request(gender=1))
    assert female["nian_ming"]["xing_nian"]["ganzhi"] == "辛卯"


def test_query_matter_and_chart_type(readme):
    assert readme["query_matter"] == "求職" and readme["chart_type"] == "事占"
    assert generate_shipan_json(request(is_mingpan=True))["chart_type"] == "命盤"


def test_shen_sha_positions(readme):
    items = readme["shen_sha"]["items"]
    yima = next(i for i in items if i["name"] == "驛馬" and i["basis"] == "太歲")
    assert yima == {"name": "驛馬", "basis": "太歲", "branch": "申", "earth_plate_position": "午",
                    "tian_jiang": "虎", "appears_in": ["第三課", "末傳"]}
    by_name = {i["name"]: i["branch"] for i in items}
    assert by_name["日祿"] == "寅"      # 甲祿在寅
    assert by_name["月破"] == "亥"      # 巳月衝亥
    assert by_name["歲破"] == "子"      # 午年衝子
    assert "天赦" in readme["shen_sha"]["not_implemented"]


def test_generate_and_json_share_one_source():
    html, data = generate_shipan_bundle(request())
    assert data == generate_shipan_json(request())
    fp = data["basic_info"]["four_pillars"]
    assert "四柱：{} {} {} {}".format(fp["year"], fp["month"], fp["day"], fp["hour"]) in html


@pytest.mark.parametrize("offset", range(0, 60, 1))
def test_all_sixty_days_build_and_html_matches_json(offset):
    """六十甲子日各起一課（時辰輪替、晝夜交替）：結構化資料可建立，且 HTML 與 JSON 的四柱、月將、占時、三傳一致。"""
    day = datetime.date(2026, 1, 1) + datetime.timedelta(days=offset)
    html, data = generate_shipan_bundle(request(month=day.month, day=day.day, hour=(offset * 2 + 1) % 24,
                                                minute=10, is_daytime=offset % 2 == 0))
    ShiPanJsonData(**data)
    b = data["basic_info"]
    fp = b["four_pillars"]
    assert "四柱：{} {} {} {}".format(fp["year"], fp["month"], fp["day"], fp["hour"]) in html
    # 盤面以 &nbsp 分隔欄位
    assert re.search(r"月將：{}(?:&nbsp|\s)".format(b["yue_jiang"]), html)
    assert re.search(r"占時：{}(?:&nbsp|\s)".format(b["zhan_shi"]), html)
    sc = data["san_chuan"]
    text = re.sub(r"<[^>]+>", " ", html)
    for k in ("chu", "zhong", "mo"):
        assert sc[k]["di_zhi"] in text
    assert len(data["shen_sha"]["items"]) >= 38


# 本專案採用的十干貴人（晝, 夜）。壬癸採晝巳夜卯（另有晝卯夜巳的取法，本專案不採用）。
GUI_REN = {"甲": ("丑", "未"), "乙": ("子", "申"), "丙": ("亥", "酉"), "丁": ("亥", "酉"),
           "戊": ("丑", "未"), "己": ("子", "申"), "庚": ("丑", "未"), "辛": ("午", "寅"),
           "壬": ("巳", "卯"), "癸": ("巳", "卯")}


@pytest.mark.parametrize("offset", range(10))
@pytest.mark.parametrize("daytime", [True, False], ids=["晝", "夜"])
def test_gui_ren_table_for_all_ten_stems(offset, daytime):
    day = datetime.date(2026, 1, 1) + datetime.timedelta(days=offset)  # 連續十日涵蓋十干
    data = generate_shipan_json(request(month=day.month, day=day.day, hour=10, minute=0, is_daytime=daytime))
    stem = data["basic_info"]["four_pillars"]["day"][0]
    assert data["gui_ren"]["branch"] == GUI_REN[stem][0 if daytime else 1]
