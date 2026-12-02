"""起課時間基準：時區、地方平太陽時、真太陽時、天文日出日落與晝夜判定。

所有時間先換成一個確定的 UTC 時刻，再依用途分成兩條：
- 曆法時刻（節氣、月將、年柱、月柱、月宿）：一律用同一個 UTC 時刻，換成 eacal 使用的 UTC+8 表示。
- 占時時刻（日柱、時柱、占時地支）：依 zhan_shi_basis 取民用時間、地方平太陽時或真太陽時。

太陽位置採用《天文年曆》低精度公式（約 0.01°），日出日落以太陽中心幾何高度 -0.833°
（含大氣折射與太陽半徑）為準；實際日出日落還受氣壓、溫度與地形影響，約有一分鐘的不確定。
"""
import datetime
import math
from dataclasses import dataclass, field
from typing import List, Optional

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # Python 3.8
    from backports.zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# eacal 的節氣時刻，以及本引擎在未指定時區時的預設時區（與舊版行為相同）
UTC8 = datetime.timezone(datetime.timedelta(hours=8))
SUNRISE_ALTITUDE = -0.833

ZHAN_SHI_BASES = ("civil", "local_mean", "true_solar")
DAY_BOUNDARIES = ("zi_start", "zi_zheng")
DAY_NIGHT_RULES = ("manual", "maoyou", "horizon")
地支 = "子丑寅卯辰巳午未申酉戌亥"


class TimeBasisError(ValueError):
    """時間基準參數有誤（API 回 422）。"""


def resolve_timezone(name: Optional[str]) -> datetime.tzinfo:
    if name is None or name == "":
        return UTC8
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as e:
        raise TimeBasisError("無法識別的時區：{}（請用 IANA 名稱，例如 Asia/Taipei）".format(name)) from e


_J2000 = datetime.datetime(2000, 1, 1, 12, tzinfo=datetime.timezone.utc)


def _sun_position(utc: datetime.datetime):
    """回傳 (平黃經 L, 赤經 RA, 赤緯 dec, 格林威治平恆星時 GMST)，皆為度。

    《天文年曆》（Astronomical Almanac）低精度太陽位置公式，1950–2050 年精度約 0.01°。
    """
    n = (utc - _J2000).total_seconds() / 86400
    L = (280.460 + 0.9856474 * n) % 360
    g = math.radians((357.528 + 0.9856003 * n) % 360)
    lam = math.radians(L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    eps = math.radians(23.439 - 0.0000004 * n)
    ra = math.degrees(math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))) % 360
    dec = math.degrees(math.asin(math.sin(eps) * math.sin(lam)))
    gmst = (280.46061837 + 360.98564736629 * n) % 360
    return L, ra, dec, gmst


def equation_of_time(utc: datetime.datetime) -> float:
    """均時差（分鐘）＝視太陽時－平太陽時。"""
    L, ra, _, _ = _sun_position(utc)
    diff = (L - ra + 180) % 360 - 180
    return diff * 4


def solar_declination(utc: datetime.datetime) -> float:
    """太陽赤緯（弧度）。"""
    return math.radians(_sun_position(utc)[2])


def solar_altitude(utc: datetime.datetime, latitude: float, longitude: float) -> float:
    """太陽中心的幾何高度角（度），未計大氣折射。"""
    _, ra, dec, gmst = _sun_position(utc)
    hour_angle = math.radians(gmst + longitude - ra)
    lat, dec = math.radians(latitude), math.radians(dec)
    sin_alt = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(hour_angle)
    return math.degrees(math.asin(max(-1.0, min(1.0, sin_alt))))


def sun_events(local_date: datetime.date, tz: datetime.tzinfo, latitude: float, longitude: float):
    """回傳 (日出, 日落)，皆為帶時區的當地時間；該日沒有日出或日落時為 None。"""
    start = datetime.datetime.combine(local_date, datetime.time(0), tzinfo=tz).astimezone(datetime.timezone.utc)
    end = datetime.datetime.combine(local_date + datetime.timedelta(days=1), datetime.time(0), tzinfo=tz).astimezone(datetime.timezone.utc)

    def f(t):
        return solar_altitude(t, latitude, longitude) - SUNRISE_ALTITUDE

    step = datetime.timedelta(minutes=10)
    sunrise = sunset = None
    t0, v0 = start, f(start)
    while t0 < end:
        t1 = min(t0 + step, end)
        v1 = f(t1)
        if (v0 < 0) != (v1 < 0):
            lo, hi, vlo = t0, t1, v0
            while hi - lo > datetime.timedelta(seconds=1):
                mid = lo + (hi - lo) / 2
                vm = f(mid)
                if (vm < 0) == (vlo < 0):
                    lo, vlo = mid, vm
                else:
                    hi = mid
            crossing = (lo + (hi - lo) / 2).astimezone(tz)
            if v0 < 0 and sunrise is None:
                sunrise = crossing
            elif v0 >= 0 and sunset is None:
                sunset = crossing
        t0, v0 = t1, v1
    return sunrise, sunset


@dataclass
class TimeBasis:
    civil: datetime.datetime            # 使用者輸入的當地民用時間（帶時區）
    utc: datetime.datetime
    calendar_time: datetime.datetime    # 曆法用：UTC+8、不帶時區（與 eacal 節氣時刻比較）
    zhan_shi_time: datetime.datetime    # 占時、日柱、時柱用：依 zhan_shi_basis 的當地時鐘時間，不帶時區
    timezone: str
    zhan_shi_basis: str
    day_boundary: str
    day_night_rule: str
    is_daytime: bool
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    equation_of_time_minutes: Optional[float] = None
    sunrise: Optional[datetime.datetime] = None
    sunset: Optional[datetime.datetime] = None
    notes: List[str] = field(default_factory=list)

    @property
    def zhan_shi_branch(self) -> str:
        return 地支[((self.zhan_shi_time.hour + 1) // 2) % 12]

    def to_dict(self) -> dict:
        fmt = "%Y-%m-%d %H:%M:%S"
        return {
            "timezone": self.timezone,
            "civil_time": self.civil.strftime(fmt),
            "utc_offset": self.civil.strftime("%z"),
            "utc_time": self.utc.strftime(fmt),
            "calendar_time_utc8": self.calendar_time.strftime(fmt),
            "zhan_shi_basis": self.zhan_shi_basis,
            "zhan_shi_time": self.zhan_shi_time.strftime(fmt),
            "longitude": self.longitude,
            "latitude": self.latitude,
            "equation_of_time_minutes": None if self.equation_of_time_minutes is None
            else round(self.equation_of_time_minutes, 2),
            "day_boundary": self.day_boundary,
            "day_night_rule": self.day_night_rule,
            "is_daytime": self.is_daytime,
            "sunrise": self.sunrise.strftime(fmt) if self.sunrise else None,
            "sunset": self.sunset.strftime(fmt) if self.sunset else None,
            "notes": self.notes,
        }


def build_time_basis(year, month, day, hour, minute, second=0, *, timezone=None,
                     longitude=None, latitude=None, zhan_shi_basis="civil",
                     day_boundary="zi_start", day_night_rule=None, is_daytime=None) -> TimeBasis:
    if zhan_shi_basis not in ZHAN_SHI_BASES:
        raise TimeBasisError("zhan_shi_basis 只接受 {}".format("、".join(ZHAN_SHI_BASES)))
    if day_boundary not in DAY_BOUNDARIES:
        raise TimeBasisError("day_boundary 只接受 {}".format("、".join(DAY_BOUNDARIES)))
    if day_night_rule is None:
        day_night_rule = "manual" if is_daytime is not None else "maoyou"
    if day_night_rule not in DAY_NIGHT_RULES:
        raise TimeBasisError("day_night_rule 只接受 {}".format("、".join(DAY_NIGHT_RULES)))
    if zhan_shi_basis != "civil" and longitude is None:
        raise TimeBasisError("地方平太陽時或真太陽時需要經度（longitude）")
    if day_night_rule == "horizon" and (longitude is None or latitude is None):
        raise TimeBasisError("天文日出日落判定需要經度與緯度（longitude、latitude）")
    if day_night_rule == "manual" and is_daytime is None:
        raise TimeBasisError("day_night_rule 為 manual 時必須提供 is_daytime")

    tz = resolve_timezone(timezone)
    civil = datetime.datetime(year, month, day, hour, minute, second, tzinfo=tz)
    utc = civil.astimezone(datetime.timezone.utc)
    notes = []
    if timezone in (None, ""):
        notes.append("未指定時區，沿用 UTC+8")

    eot = None
    if zhan_shi_basis == "civil":
        zhan_shi_time = civil.replace(tzinfo=None)
    else:
        offset = datetime.timedelta(minutes=4 * longitude)
        if zhan_shi_basis == "true_solar":
            eot = equation_of_time(utc)
            offset += datetime.timedelta(minutes=eot)
        zhan_shi_time = (utc + offset).replace(tzinfo=None)
        # 四捨五入到秒，避免 59.96 秒被截成上一秒
        zhan_shi_time = (zhan_shi_time + datetime.timedelta(microseconds=500000)).replace(microsecond=0)
        if zhan_shi_time.date() != civil.date():
            notes.append("校正後的占時時間跨日：日柱依校正後的日期計算")

    basis = TimeBasis(
        civil=civil, utc=utc,
        calendar_time=utc.astimezone(UTC8).replace(tzinfo=None),
        zhan_shi_time=zhan_shi_time,
        timezone=timezone or "UTC+08:00",
        zhan_shi_basis=zhan_shi_basis, day_boundary=day_boundary,
        day_night_rule=day_night_rule, is_daytime=True,
        longitude=longitude, latitude=latitude,
        equation_of_time_minutes=eot, notes=notes,
    )

    if day_night_rule == "manual":
        basis.is_daytime = bool(is_daytime)
    elif day_night_rule == "maoyou":
        # 占時在卯至申為晝，酉至寅為夜
        basis.is_daytime = basis.zhan_shi_branch in "卯辰巳午未申"
    else:
        basis.sunrise, basis.sunset = sun_events(civil.date(), tz, latitude, longitude)
        basis.is_daytime = solar_altitude(utc, latitude, longitude) > SUNRISE_ALTITUDE
        if basis.sunrise is None and basis.sunset is None:
            notes.append("當日極晝" if basis.is_daytime else "當日極夜")
    return basis
