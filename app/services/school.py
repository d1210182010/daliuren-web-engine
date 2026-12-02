"""取三傳與換將的流派設定。

預設（standard）為現行通行取法（《大六壬大全》一系），結果與舊版完全相同；
wu_jianhong 為伍劍虹《大六壬精義》的取法。五個細項可在預設組合之上個別覆寫。
"""

PRESETS = {
    "standard": {
        "shehai_rule": "shegui_benjia",
        "fuyin_yigui_rule": "xing_chain",
        "fuyin_zixing_rule": "written",
        "fuyin_huxing_rule": "chong",
        "yue_jiang_rule": "zhongqi",
    },
    "wu_jianhong": {
        "shehai_rule": "mengzhong_xianjian",
        "fuyin_yigui_rule": "zhi_shang",
        "fuyin_zixing_rule": "chong_xing",
        "fuyin_huxing_rule": "xing",
        "yue_jiang_rule": "lunar_first",
    },
}

LABELS = {
    "standard": "通行（大六壬大全）",
    "wu_jianhong": "伍劍虹《大六壬精義》",
    "shegui_benjia": "涉歸本家",
    "mengzhong_xianjian": "孟仲先見",
    "xing_chain": "迤邐刑之",
    "zhi_shang": "中傳取支上",
    "written": "陽日支上、陰日干上",
    "chong_xing": "中傳取沖、末傳取刑",
    "chong": "互刑末取沖",
    "xing": "互刑末取刑",
    "zhongqi": "過中氣換將",
    "lunar_first": "農曆初一換將",
}

# API 值 → 引擎（shipan.py）的設定值
_ENGINE = {
    "shehai_rule": ("涉害", {"shegui_benjia": "涉归本家", "mengzhong_xianjian": "孟仲先见"}),
    "fuyin_yigui_rule": ("伏吟乙癸", {"xing_chain": "迤逦刑", "zhi_shang": "中传支上"}),
    "fuyin_zixing_rule": ("伏吟自刑", {"written": "书面", "chong_xing": "冲刑"}),
    "fuyin_huxing_rule": ("伏吟互刑", {"chong": "取冲", "xing": "取刑"}),
}


def resolve_school(req):
    preset = getattr(req, "school", None) or "standard"
    rules = dict(PRESETS[preset])
    for key in rules:
        value = getattr(req, key, None)
        if value is not None:
            rules[key] = value
    custom = rules != PRESETS[preset]
    return {
        "preset": preset,
        "label": LABELS[preset] + ("（自訂）" if custom else ""),
        **rules,
        "labels": {k: LABELS[v] for k, v in rules.items()},
    }


def engine_settings(school):
    """回傳 (shipan 流派 dict, GetLi 換將值)。"""
    liupai = {cn: mapping[school[key]] for key, (cn, mapping) in _ENGINE.items()}
    return liupai, school["yue_jiang_rule"]
