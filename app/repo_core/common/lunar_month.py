"""農曆月（朔望月）判定，供「初一換將」使用。

規則（現行農曆）：
- 以 UTC+8 計，朔（新月）所在的日期為初一，當日 00:00 起算。
- 一個朔望月內含哪一個中氣，就是幾月：雨水→正月（寅）、春分→二月（卯）……大寒→十二月（丑）。
- 不含中氣的朔望月為閏月，月建同上一個月。
"""
import datetime

import ephem

UTC8 = datetime.timedelta(hours=8)


def _utc8_date(ephem_date):
    return (ephem.Date(ephem_date).datetime() + UTC8).date()


def _new_moon_dates_around(now_utc8):
    """回傳 now 所在朔望月的初一日期，以及下一個初一日期（UTC+8）。"""
    utc = now_utc8 - UTC8
    prev_nm = ephem.previous_new_moon(utc)
    next_nm = ephem.next_new_moon(utc)
    if _utc8_date(next_nm) <= now_utc8.date():
        # 朔在今天、但時刻晚於起課時刻：今天仍算初一
        start_nm, end_nm = next_nm, ephem.next_new_moon(ephem.Date(next_nm) + 1)
    else:
        start_nm, end_nm = prev_nm, next_nm
    return _utc8_date(start_nm), _utc8_date(end_nm), start_nm


def lunar_month(now_utc8, terms):
    """回傳 (中氣 num, 是否閏月, 初一日期)。

    now_utc8：不帶時區的 UTC+8 時間。
    terms：[(名稱, num, 不帶時區的 UTC+8 時刻)]，需涵蓋 now 前後至少兩個月。
    """
    start, end, start_nm = _new_moon_dates_around(now_utc8)
    inside = [t for t in terms if t[1] % 2 == 1 and start <= t[2].date() < end]
    if inside:
        return inside[0][1], False, start
    # 閏月：沿用上一個朔望月所含的中氣
    before = [t for t in terms if t[1] % 2 == 1 and t[2].date() < start]
    return before[-1][1], True, start
