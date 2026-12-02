from opencc import OpenCC
from app.repo_core.common import GetLi, GetShiChen, DiZHiList
from app.repo_core.shipan.shipan import ShiPan, MinGPan
from app.repo_core.ganzhiwuxin import 支
from app.services.time_basis import build_time_basis
from app.services import structured
from app.services.school import resolve_school, engine_settings

# OpenCC 建構時需載入字典檔，共用單一實例避免每次請求重複載入
_CC = OpenCC('s2t')

_ZHAN_SHI_BASIS_LABEL = {"civil": "民用時間", "local_mean": "地方平太陽時", "true_solar": "真太陽時"}
_DAY_NIGHT_LABEL = {"manual": "手動指定", "maoyou": "傳統卯酉", "horizon": "天文日出日落"}
_DAY_BOUNDARY_LABEL = {"zi_start": "子初換日", "zi_zheng": "子正換日"}


def _to_traditional(s) -> str:
    if not s:
        return ""
    res = _CC.convert(str(s))
    res = res.replace('後', '后')
    res = res.replace('佔', '占')
    res = res.replace('醜', '丑')
    return res


def build_request_time_basis(req_data):
    return build_time_basis(
        req_data.year, req_data.month, req_data.day,
        req_data.hour, req_data.minute, req_data.second,
        timezone=req_data.timezone,
        longitude=req_data.longitude, latitude=req_data.latitude,
        zhan_shi_basis=req_data.zhan_shi_basis,
        day_boundary=req_data.day_boundary,
        day_night_rule=req_data.day_night_rule,
        is_daytime=req_data.is_daytime,
    )


def _time_note(tb, school) -> str:
    # 注意：日期前不可有空白，前端以「名稱 空白 日期」的格式辨識節氣
    parts = ["時間基準：{}（{}）".format(_ZHAN_SHI_BASIS_LABEL[tb.zhan_shi_basis],
                                    tb.zhan_shi_time.strftime("%Y-%m-%d %H:%M:%S"))]
    parts.append("民用時間：{}（{}）".format(tb.civil.strftime("%Y-%m-%d %H:%M:%S"), tb.timezone))
    if tb.longitude is not None:
        parts.append("經度 {:.2f}°".format(tb.longitude))
    parts.append(_DAY_BOUNDARY_LABEL[tb.day_boundary])
    day_night = "晝夜判定：{}".format(_DAY_NIGHT_LABEL[tb.day_night_rule])
    if tb.day_night_rule == "horizon":
        day_night += "（日出 {}，日落 {}）".format(
            tb.sunrise.strftime("%H:%M") if tb.sunrise else "無",
            tb.sunset.strftime("%H:%M") if tb.sunset else "無")
    parts.append(day_night)
    if school["preset"] != "standard" or school["label"].endswith("（自訂）"):
        parts.append("流派：{}".format(school["label"]))
    return "；".join(parts)


def _get_engine_object(req_data):
    tb = build_request_time_basis(req_data)
    school = resolve_school(req_data)
    liupai, huanjiang = engine_settings(school)
    t = tb.zhan_shi_time
    li_data = GetLi(t.year, t.month, t.day, t.hour, t.minute, t.second,
                    节气时间=tb.calendar_time, 日界=tb.day_boundary, 换将=huanjiang)
    yuejiang_str = DiZHiList[li_data[4].num - 1]
    zhanshi_str = DiZHiList[GetShiChen(t.hour).num - 1]

    cls = MinGPan if req_data.is_mingpan else ShiPan
    sp = cls(
        t.year, t.month, t.day, t.hour, t.minute, t.second,
        yuejiang_str, zhanshi_str, tb.is_daytime,
        req_data.query_matter, req_data.gender, req_data.birth_year,
        节气时间=tb.calendar_time, 日界=tb.day_boundary, 时间说明=_time_note(tb, school),
        流派=liupai, 换将=huanjiang,
    )
    return sp, tb, school


def generate_shipan_bundle(req_data):
    """同一次起課產生 (HTML 盤面, 結構化課式資料)，兩者來自同一個 ShiPan 物件。"""
    sp, tb, school = _get_engine_object(req_data)
    return _to_traditional(sp.toHml), _build_data(sp, tb, school)


def generate_shipan_with_time_basis(req_data):
    """回傳 (HTML 盤面, 時間基準 dict)。"""
    html, data = generate_shipan_bundle(req_data)
    return html, data["time_basis"]


def generate_shipan(req_data) -> str:
    return generate_shipan_bundle(req_data)[0]


def generate_shipan_json(req_data) -> dict:
    return generate_shipan_bundle(req_data)[1]


def _build_data(sp, tb, school) -> dict:
    clean_str = _to_traditional

    kw_list = [clean_str(k) for k in sp.空亡]

    # 動態萃取完整天地盤與十二神佈局
    tian_di_pan_data = {}
    for dz in ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]:
        dz_obj = 支(dz)
        tp_branch = sp.tp[dz_obj]
        tian_di_pan_data[dz] = {
            "tian_pan": clean_str(tp_branch),
            "tian_jiang": clean_str(sp.tianJiang[tp_branch])
        }

    return {
        "basic_info": {
            "time": tb.civil.strftime("%Y-%m-%d %H:%M:%S"),
            "four_pillars": {
                "year": clean_str(sp.四柱与节气[0]),
                "month": clean_str(sp.四柱与节气[1]),
                "day": clean_str(sp.四柱与节气[2]),
                "hour": clean_str(sp.四柱与节气[3])
            },
            "solar_terms": {
                "current": clean_str(sp.四柱与节气[7]),
                "next": clean_str(sp.四柱与节气[8]),
                **{k: clean_str(v) for k, v in sp.四柱与节气[9].items()}
            },
            "yue_jiang": clean_str(sp.yueJiang),
            "zhan_shi": clean_str(sp.zhanShi),
            "day_night": "晝占" if sp.昼占 else "夜占",
            "kong_wang": kw_list
        },
        "time_basis": tb.to_dict(),
        "school": school,
        "san_chuan": {
            "chu": {
                "liu_qin": clean_str(sp.sc.六亲[0]),
                "dun_gan": clean_str(sp.sc.遁干[0]),
                "di_zhi": clean_str(sp.sc.初),
                "tian_jiang": clean_str(sp.tianJiang[sp.sc.初]),
                "is_kong_wang": clean_str(sp.sc.初) in kw_list
            },
            "zhong": {
                "liu_qin": clean_str(sp.sc.六亲[1]),
                "dun_gan": clean_str(sp.sc.遁干[1]),
                "di_zhi": clean_str(sp.sc.中),
                "tian_jiang": clean_str(sp.tianJiang[sp.sc.中]),
                "is_kong_wang": clean_str(sp.sc.中) in kw_list
            },
            "mo": {
                "liu_qin": clean_str(sp.sc.六亲[2]),
                "dun_gan": clean_str(sp.sc.遁干[2]),
                "di_zhi": clean_str(sp.sc.末),
                "tian_jiang": clean_str(sp.tianJiang[sp.sc.末]),
                "is_kong_wang": clean_str(sp.sc.末) in kw_list
            }
        },
        "si_ke": {
            "ke1": {"ke_shang": clean_str(sp.sk.干阳神), "ke_xia": clean_str(sp.sk.干), "tian_jiang": clean_str(sp.tianJiang[sp.sk.干阳神])},
            "ke2": {"ke_shang": clean_str(sp.sk.干阴神), "ke_xia": clean_str(sp.sk.干阳神), "tian_jiang": clean_str(sp.tianJiang[sp.sk.干阴神])},
            "ke3": {"ke_shang": clean_str(sp.sk.支阳神), "ke_xia": clean_str(sp.sk.支), "tian_jiang": clean_str(sp.tianJiang[sp.sk.支阳神])},
            "ke4": {"ke_shang": clean_str(sp.sk.支阴神), "ke_xia": clean_str(sp.sk.支阳神), "tian_jiang": clean_str(sp.tianJiang[sp.sk.支阴神])}
        },
        "tian_di_pan": tian_di_pan_data,
        "格局": [clean_str(g) for g in sp.格局],
        "chart_type": "命盤" if isinstance(sp, MinGPan) else "事占",
        **structured.extras(sp, clean_str),
    }
