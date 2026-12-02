"""課式的補充結構化資料：年命、月宿、貴人、旬首、旺衰、神煞。

全部由同一個 ShiPan 物件取得，與 HTML 盤面使用相同的計算結果。
"""
from app.repo_core.common import Get旺衰
from app.repo_core.ganzhiwuxin import 干, 支
from app.repo_core.shensha import shensha

# shensha.py 中仍為 pass／TODO、尚未實作的神煞（取法待確立）
SHEN_SHA_NOT_IMPLEMENTED = [
    "月合", "天印", "成神", "福星", "天赦", "四廢", "金神", "劫殺",
    "大煞", "小煞", "遊都", "奸神", "奸私", "桃花", "繩索",
]
_SHEN_SHA_BASIS = {"年": "太歲", "月": "月建", "日": "日干支"}


def _positions(sp):
    """各地支在四課、三傳中以天盤神出現的位置。"""
    found = {}

    def add(zhi, where):
        found.setdefault(str(zhi), []).append(where)

    sk = sp.sk
    for where, (shang, _) in zip(("第一課", "第二課", "第三課", "第四課"),
                                (sk.一课, sk.二课, sk.三课, sk.四课)):
        add(shang, where)
    for where, zhi in zip(("初傳", "中傳", "末傳"), (sp.sc.初, sp.sc.中, sp.sc.末)):
        add(zhi, where)
    return found


def _branch_info(sp, zhi, clean, positions):
    """某地支在天盤上的位置：所臨地盤、所乘天將、是否入課傳。"""
    return {
        "branch": clean(zhi),
        "earth_plate_position": clean(sp.tp.临(zhi)),
        "tian_jiang": clean(sp.tianJiang[zhi]),
        "appears_in": positions.get(str(zhi), []),
    }


def nian_ming(sp, clean, positions):
    def entry(gz):
        return {
            "ganzhi": clean(gz),
            "branch": clean(gz.支),
            "shang_shen": clean(sp.tp[gz.支]),
            "appears_in": positions.get(str(gz.支), []),
        }
    return {
        "gender": "男" if sp.性别 == 0 else "女",
        "birth_year": sp.生年,
        "ben_ming": entry(sp.本命),
        "xing_nian": entry(sp.行年),
        "note": "行年以西曆年數推算（男一歲起丙寅順行，女一歲起壬申逆行）；立春前起課可能差一年",
    }


def gui_ren(sp, clean):
    tj = sp.tianJiang
    return {
        "branch": clean(tj.贵人),
        "earth_plate_position": clean(tj.贵人地盘),
        "direction": "逆" if tj.逆 else "順",
        "day_night": "晝貴" if sp.昼占 else "夜貴",
    }


def xun_shou(sp, clean):
    shou_zhi = sp.空亡[1] + 1
    return clean("甲{}".format(shou_zhi))


def wang_shuai(sp, clean):
    yue_jian = sp.四柱与节气[1].支

    def ws(x):
        return clean(Get旺衰(yue_jian, x.wuxing))

    return {
        "yue_jian": clean(yue_jian),
        "ri_gan": ws(sp.sk.干),
        "ri_zhi": ws(sp.sk.支),
        "chu": ws(sp.sc.初),
        "zhong": ws(sp.sc.中),
        "mo": ws(sp.sc.末),
    }


def shen_sha(sp, clean, positions):
    table = {"年": {}, "月": {}, "日": {}}
    for name in sorted(dir(shensha)):
        if name.startswith("do_"):
            getattr(shensha, name)(sp, table)
    items = []
    for basis, entries in table.items():
        for name, zhi in entries.items():
            item = {"name": clean(name), "basis": _SHEN_SHA_BASIS[basis]}
            item.update(_branch_info(sp, zhi, clean, positions))
            items.append(item)
    return {"items": items, "not_implemented": SHEN_SHA_NOT_IMPLEMENTED}


def extras(sp, clean):
    positions = _positions(sp)
    return {
        "query_matter": clean(sp.占测的事),
        "nian_ming": nian_ming(sp, clean, positions),
        "yue_su": clean(sp.moonMansion),
        "gui_ren": gui_ren(sp, clean),
        "xun_shou": xun_shou(sp, clean),
        "wang_shuai": wang_shuai(sp, clean),
        "shen_sha": shen_sha(sp, clean, positions),
    }
