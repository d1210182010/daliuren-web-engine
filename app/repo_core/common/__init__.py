import os
import datetime
import eacal, pdb
from app.repo_core.ganzhiwuxin import *

DB = os.path.dirname(os.path.realpath(__file__)) + '/data/lifa.db'
DiZHiList = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]


def GetShiChen(h):
    '''
    int((h+1)/2)+1 可以得到时辰数
    当h=23，得到13,即第二日子时
    '''
    s = (h + 1) // 2 + 1
    if s == 13:
        s = 1
    return 支(s)


# 取得占日的历法数据
# 返回 四柱 月将
def GetLi(y, m, d, h, minu, sec):
    timeString = "{0}-{1:02d}-{2:02d} {3:02d}:{4:02d}:{5:02d}".format(
        y, m, d, h, minu, sec
    )

    占时Time = datetime.datetime.strptime(timeString, "%Y-%m-%d %H:%M:%S")

    # ====== 修正：用跨年( y-1, y, y+1 )節氣表找「節/氣」，避免年初節氣跳到隔年 ======
    c = eacal.EACal(zh_t=True)

    # 收集三年的節氣（name, num, time-naive）
    terms = []
    for yy in (y - 1, y, y + 1):
        for name, num, t in c.get_annual_solar_terms(yy):
            terms.append((name, num, t.replace(tzinfo=None)))
    terms.sort(key=lambda x: x[2])

    now = 占时Time

    # 找到 now 之前最近的一個「節」（num % 2 == 0），並取其後一個作為「氣」
    jie_idx = None
    for i, (name, num, t) in enumerate(terms):
        if num % 2 == 0 and t <= now:
            jie_idx = i

    # 保底：如果 now 比最早節氣還早，就取第一個「節」
    if jie_idx is None:
        for i, (name, num, t) in enumerate(terms):
            if num % 2 == 0:
                jie_idx = i
                break

    # 再保底：理論上不會發生
    if jie_idx is None:
        jie_idx = 0

    # 取得 節/氣 時間（確保 jie_idx+1 存在；若剛好是最後一筆就往前退一格）
    if jie_idx >= len(terms) - 1:
        jie_idx = len(terms) - 2

    节_name, 节_num, 前一节Time = terms[jie_idx]
    气_name, 气_num, 气Time = terms[jie_idx + 1]

    节 = "{} {}".format(
        节_name, datetime.datetime.strftime(前一节Time, "%Y-%m-%d %H:%M:%S")
    )
    气 = "{} {}".format(
        气_name, datetime.datetime.strftime(气Time, "%Y-%m-%d %H:%M:%S")
    )
    # ====== 修正結束 ======

    __年干支, __月干支, __日干支 = c.get_cycle_ymd(datetime.datetime(y, m, d))
    年柱 = 干支(干(__年干支[0]), 支(__年干支[1]))
    月柱 = 干支(干(__月干支[0]), 支(__月干支[1]))
    日柱 = 干支(干(__日干支[0]), 支(__日干支[1]))

    # eacal 以「日」為單位換月、換年：交節當天，即使還沒到交節時刻，月柱（立春則連年柱）
    # 已經換成下一個。改以實際交節時刻為準：最近一個已過的「節」決定月支。
    # 節的 num 為 0（立春，寅月）、2（驚蟄，卯月）……22（小寒，丑月）。
    應有月支 = 支("寅") + 节_num // 2
    偏差 = 應有月支 - 月柱.支
    if 偏差 > 6:
        偏差 -= 12
    elif 偏差 < -6:
        偏差 += 12
    if 偏差 not in (-1, 0, 1):
        raise ValueError("月柱 {} 與節氣 {} 不一致".format(月柱, 节_name))
    if 偏差 != 0:
        if 月柱.支 == 支("寅") and 應有月支 == 支("丑"):
            年柱 = 年柱 + (-1)
        elif 月柱.支 == 支("丑") and 應有月支 == 支("寅"):
            年柱 = 年柱 + 1
        月柱 = 月柱 + 偏差

    # 月將：先取「月支六合之支」，再依「是否已過氣」微調（保留你原本規則）
    for i in ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]:
        if 月柱.支.六合(支(i)):
            月将 = 支(i)
            break
    if 占时Time < 气Time:
        月将 = 月将 + 1

    时辰 = GetShiChen(h)
    # 23 點起為「第二日子時」（見 GetShiChen 說明）：先換日，時干再依換日後的日干以五鼠遁推算。
    # 00:00–00:59 的子時，eacal 給的已經是當天日柱，不能再加一日。
    if h == 23:
        日柱 = 日柱 + 1
    if 日柱.干 == 干("甲") or 日柱.干 == 干("己"):
        子时天干 = 干("甲")
    if 日柱.干 == 干("乙") or 日柱.干 == 干("庚"):
        子时天干 = 干("丙")
    if 日柱.干 == 干("丙") or 日柱.干 == 干("辛"):
        子时天干 = 干("戊")
    if 日柱.干 == 干("丁") or 日柱.干 == 干("壬"):
        子时天干 = 干("庚")
    if 日柱.干 == 干("戊") or 日柱.干 == 干("癸"):
        子时天干 = 干("壬")

    时柱 = 干支(子时天干 + (时辰 - 支("子")), 时辰)

    # [7] 起課時刻之前最近的一個節氣（節或中氣），[8] 起課時刻之後的下一個中氣（下次換將）。
    # [5]、[6] 維持原意（本月的節與其後的中氣），供既有 HTML 盤面使用。
    当前_name, _, 当前Time = [term for term in terms if term[2] <= now][-1]
    下一气_name, _, 下一气Time = next(
        term for term in terms if term[1] % 2 == 1 and term[2] > now
    )
    当前节气 = "{} {}".format(
        当前_name, datetime.datetime.strftime(当前Time, "%Y-%m-%d %H:%M:%S")
    )
    下一中气 = "{} {}".format(
        下一气_name, datetime.datetime.strftime(下一气Time, "%Y-%m-%d %H:%M:%S")
    )

    return [年柱, 月柱, 日柱, 时柱, 月将, 节, 气, 当前节气, 下一中气]



class 旺衰():
    def __init__(self, w):
        self.ws = ["旺", "相", "休", "囚", "死"]
        if w not in self.ws:
            raise ValueError('{} 值错误'.format(w))
        self.__n = self.ws.index(w)

    @property
    def num(self):
        return self.__n

    def __str__(self):
        return self.ws[self.__n]

    def __eq__(self, other):
        if not isinstance(other, 旺衰):
            raise ValueError('{} 不是旺衰'.format(other))
        return self.num == other.num


def Get旺衰(yl, wx):
    if not isinstance(yl, 支):
            raise ValueError('{} 不是支'.format(yl))
    if not isinstance(wx, 五行):
            raise ValueError('{} 不是五行'.format(yl))
    if yl.wuxing.生(wx):
        return 旺衰("相")
    if yl.wuxing.克(wx):
        return 旺衰("死")
    if wx.生(yl.wuxing):
        return 旺衰("休")
    if wx.克(yl.wuxing):
        return 旺衰("囚")
    return 旺衰("旺")


if __name__ == "__main__":
    w = 五行("水")
    for i in range(1, 13):
        z = 支(i)
        print("{} {} {}".format(w, Get旺衰(z, w), z))
    # for i in range(0,24):
    #     print("{}  {}".format(i,GetShiChen(i)))
#     a=GetLi(2018, 8, 13, 23, 23, 22)
#     for i in a:
#         print(i)
