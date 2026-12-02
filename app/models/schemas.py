from pydantic import BaseModel, Field
from typing import Any, Optional, List, Dict

try:
    from typing import Literal
except ImportError:  # pragma: no cover
    from typing_extensions import Literal

class ShiPanRequest(BaseModel):
    year: int = Field(..., ge=1920, le=2100, description="起課年份")
    month: int = Field(..., ge=1, le=12, description="起課月份")
    day: int = Field(..., ge=1, le=31, description="起課日期")
    hour: int = Field(..., ge=0, le=23, description="起課小時")
    minute: int = Field(..., ge=0, le=59, description="起課分鐘")
    second: int = Field(0, ge=0, le=59, description="起課秒數")
    
    # 專屬參數
    gender: int = Field(0, description="0: 男, 1: 女")
    birth_year: int = Field(..., ge=1920, le=2100, description="求測者出生年 (本命)")
    is_daytime: Optional[bool] = Field(None, description="手動指定晝占 (True) 或夜占 (False)；提供時預設採用 manual 晝夜判定")
    is_mingpan: bool = Field(False, description="是否為命局 (False為事占)")
    query_matter: str = Field("", description="占測之事 (捕捉意念)")

    # 時間基準與流派
    timezone: Optional[str] = Field(None, description="輸入時間所屬時區（IANA 名稱，例如 Asia/Taipei）；未填沿用 UTC+8")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="起課地經度，東經為正")
    latitude: Optional[float] = Field(None, ge=-90, le=90, description="起課地緯度，北緯為正")
    zhan_shi_basis: Literal["civil", "local_mean", "true_solar"] = Field(
        "civil", description="占時取法：civil 民用時間、local_mean 地方平太陽時、true_solar 真太陽時（後兩者需要經度）")
    day_boundary: Literal["zi_start", "zi_zheng"] = Field(
        "zi_start", description="換日：zi_start 子初換日（23 點）、zi_zheng 子正換日（午夜，晚子時依次日日干起時）")
    # 取三傳與換將的流派（預設為現行通行取法，結果與舊版相同）
    school: Literal["standard", "wu_jianhong"] = Field(
        "standard", description="流派預設組合：standard 通行（大六壬大全）、wu_jianhong 伍劍虹《大六壬精義》")
    shehai_rule: Optional[Literal["shegui_benjia", "mengzhong_xianjian"]] = Field(
        None, description="覆寫涉害取法：shegui_benjia 涉歸本家、mengzhong_xianjian 孟仲先見")
    fuyin_yigui_rule: Optional[Literal["xing_chain", "zhi_shang"]] = Field(
        None, description="覆寫乙癸日伏吟中傳：xing_chain 迤邐刑之、zhi_shang 中傳取支上")
    fuyin_zixing_rule: Optional[Literal["written", "chong_xing"]] = Field(
        None, description="覆寫伏吟初傳自刑時的中傳：written 陽日支上陰日干上、chong_xing 中傳取沖末傳取刑")
    fuyin_huxing_rule: Optional[Literal["chong", "xing"]] = Field(
        None, description="覆寫伏吟初中子卯互刑時的末傳：chong 取中傳之沖、xing 取中傳之刑（回到初傳）")
    yue_jiang_rule: Optional[Literal["zhongqi", "lunar_first"]] = Field(
        None, description="覆寫換將時點：zhongqi 過中氣、lunar_first 農曆初一（月將取月建之六合）")
    day_night_rule: Optional[Literal["manual", "maoyou", "horizon"]] = Field(
        None, description="晝夜判定：manual 用 is_daytime、maoyou 占時卯至申為晝、horizon 依經緯度計算日出日落。"
                          "未填時：有 is_daytime 用 manual，否則用 maoyou")

class ShiPanResponse(BaseModel):
    status: str
    message: str
    html_content: Optional[str] = None 
    time_basis: Optional[Dict[str, Any]] = None
    data: Optional["ShiPanJsonData"] = None

# ==========================================================
# 強型別 JSON-First 回傳模型
# ==========================================================

class FourPillars(BaseModel):
    year: str = Field(..., description="年柱干支")
    month: str = Field(..., description="月柱干支")
    day: str = Field(..., description="日柱干支")
    hour: str = Field(..., description="時柱干支")

class SolarTerms(BaseModel):
    current: str = Field(..., description="起課時刻之前最近的節氣（節或中氣）與交接時間")
    next: str = Field(..., description="起課時刻之後的下一個中氣（下次換月將）與交接時間")
    previous_solar_term: Optional[str] = Field(None, description="最近一個已交接的節或中氣")
    next_solar_term: Optional[str] = Field(None, description="下一個節或中氣")
    previous_jie: Optional[str] = Field(None, description="最近一個已交接的節（決定月建）")
    next_jie: Optional[str] = Field(None, description="下一個節")
    previous_zhongqi: Optional[str] = Field(None, description="最近一個已交接的中氣（決定月將）")
    next_zhongqi: Optional[str] = Field(None, description="下一個中氣")
    yue_jiang_effective_at: Optional[str] = Field(None, description="目前月將開始生效的時刻（UTC+8）")

class BasicInfo(BaseModel):
    time: str = Field(..., description="西元起課標準時間")
    four_pillars: FourPillars = Field(..., description="四柱八字資訊")
    solar_terms: SolarTerms = Field(..., description="曆法節氣數據")
    yue_jiang: str = Field(..., description="當前月將")
    zhan_shi: str = Field(..., description="起課占時")
    day_night: str = Field(..., description="晝夜占判定結果")
    kong_wang: List[str] = Field(..., description="旬落空亡之地支清單")

class ChuanState(BaseModel):
    liu_qin: str = Field(..., description="六親 (財/官/父/兄/子)")
    dun_gan: str = Field(..., description="天盤遁干")
    di_zhi: str = Field(..., description="傳遞地支")
    tian_jiang: str = Field(..., description="所乘十二天將")
    is_kong_wang: bool = Field(..., description="該傳地支是否落入空亡")

class SanChuanData(BaseModel):
    chu: ChuanState = Field(..., description="初傳 (發用)")
    zhong: ChuanState = Field(..., description="中傳")
    mo: ChuanState = Field(..., description="末傳")

class KeState(BaseModel):
    ke_shang: str = Field(..., description="課上神 (天盤)")
    ke_xia: str = Field(..., description="課下神 (地盤)")
    tian_jiang: str = Field(..., description="所乘天將")

class SiKeData(BaseModel):
    ke1: KeState = Field(..., description="第一課 (日干陽神)")
    ke2: KeState = Field(..., description="第二課 (日干陰神)")
    ke3: KeState = Field(..., description="第三課 (日支陽神)")
    ke4: KeState = Field(..., description="第四課 (日支陰神)")

class TianDiPanState(BaseModel):
    tian_pan: str = Field(..., description="天盤落宮地支")
    tian_jiang: str = Field(..., description="天盤地支所乘之天將")

class BranchPosition(BaseModel):
    branch: str = Field(..., description="地支")
    earth_plate_position: str = Field(..., description="此支在天盤上所臨的地盤地支")
    tian_jiang: str = Field(..., description="此支所乘天將")
    appears_in: List[str] = Field(..., description="以天盤神出現在哪些課傳（第一課…第四課、初傳、中傳、末傳）")

class ShenShaItem(BranchPosition):
    name: str = Field(..., description="神煞名稱")
    basis: str = Field(..., description="取法依據：太歲、月建或日干支")

class ShenShaData(BaseModel):
    items: List[ShenShaItem]
    not_implemented: List[str] = Field(..., description="取法尚未確立、目前未計算的神煞")

class NianMingEntry(BaseModel):
    ganzhi: str
    branch: str
    shang_shen: str = Field(..., description="此支地盤上的天盤神（年命上神）")
    appears_in: List[str] = Field(..., description="此支以天盤神出現在哪些課傳")

class NianMing(BaseModel):
    gender: str
    birth_year: int
    ben_ming: NianMingEntry = Field(..., description="本命")
    xing_nian: NianMingEntry = Field(..., description="行年")
    note: str

class GuiRen(BaseModel):
    branch: str = Field(..., description="貴人所乘的天盤地支")
    earth_plate_position: str = Field(..., description="貴人所臨的地盤地支")
    direction: str = Field(..., description="天將順布或逆布")
    day_night: str = Field(..., description="晝貴或夜貴")

class WangShuai(BaseModel):
    yue_jian: str = Field(..., description="月建（依實際交節時刻）")
    ri_gan: str
    ri_zhi: str
    chu: str
    zhong: str
    mo: str

class ShiPanJsonData(BaseModel):
    basic_info: BasicInfo = Field(..., description="基本曆法與空亡資訊")
    time_basis: Optional[Dict[str, Any]] = Field(None, description="本課採用的時間基準、換日與晝夜規則")
    school: Optional[Dict[str, Any]] = Field(None, description="本課採用的流派與各項取法")
    san_chuan: SanChuanData = Field(..., description="三傳事態軌跡數據")
    si_ke: SiKeData = Field(..., description="四課主客現狀數據")
    tian_di_pan: Dict[str, TianDiPanState] = Field(..., description="完整天地盤與十二神佈局 (地盤十二宮映射)")
    格局: List[str] = Field(..., description="觸發之大六壬卦體格局清單")
    chart_type: Optional[str] = Field(None, description="事占或命盤")
    query_matter: Optional[str] = Field(None, description="占測之事")
    nian_ming: Optional[NianMing] = Field(None, description="本命與行年")
    yue_su: Optional[str] = Field(None, description="月宿：月亮所在宮（以地支表示）")
    gui_ren: Optional[GuiRen] = Field(None, description="貴人位置與天將順逆")
    xun_shou: Optional[str] = Field(None, description="旬首")
    wang_shuai: Optional[WangShuai] = Field(None, description="以月建論日干、日支與三傳的旺相休囚死")
    shen_sha: Optional[ShenShaData] = Field(None, description="神煞：名稱、取法依據、位置與是否入課傳")

class ShiPanJsonResponse(BaseModel):
    status: str
    message: str
    data: Optional[ShiPanJsonData] = None

ShiPanResponse.model_rebuild()
