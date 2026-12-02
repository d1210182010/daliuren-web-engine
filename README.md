# 大六壬 Web排盤介面 (Da Liu Ren Web Engine)

![image-20260522093640246](README.assets/image-20260522093640246.png)

這是一個將傳統大六壬 Python 引擎現代化、Web 化的開源專案。
本專案基於 FastAPI 建構後端 API，並搭配高度視覺化的無框架前端介面，專為現代大六壬實戰預測與 AI 輔助分析所設計。

## 核心功能與優化

* **氣數透視**
  * 前端內建動態 DOM 解析器。開啟透視模式後，系統會自動剔除四課中的「生/比」無效資訊，專注標示引發事件矛盾的「下賊上/上剋下」箭頭，並將落入「空亡」的地支陷阱視覺化，大幅提升實戰抓取發用的直覺。
* **晝夜判定（後端計算）**
  * 由後端依起課時刻判定晝夜貴人，可選「傳統卯酉分界」（占時卯至申為晝）、「天文日出日落」（依起課地經緯度計算，處理南半球、極晝與極夜），或手動指定。
* **時間基準與流派參數**
  * 可指定時區（IANA 名稱）、經緯度、占時取法（民用時間、地方平太陽時、真太陽時）與換日規則（子初、子正）。所採用的規則會隨課式一併輸出（`time_basis`），方便回測時重現。
* **取三傳流派切換**
  * 預設為通行取法（《大六壬大全》一系）；可切換為伍劍虹《大六壬精義》的取法（涉害孟仲先見、伏吟取法、農曆初一換將）。所用流派隨課式輸出（`school`）。
* **新手介面與 Pro 進階設定**
  * 首頁只顯示起課必填欄位；地點、占時、換日、晝夜與流派收在「⚙ Pro」面板中，預設收合。任何進階設定不是預設值時，Pro 按鈕會出現紅點提示。
* **結構化數據萃取**
  * 網頁盤面與 JSON 來自同一次起課。「複製盤面給 AI」直接使用後端的結構化資料（含年命、貴人、旺衰、神煞入課傳），不再解析畫面文字，無縫對接 ChatGPT、Claude 等大語言模型進行輔助解盤。
* **回歸正統貴人訣 (底層修正)**
  * 修正了原開源引擎中關於「甲日晝占」貴人落在未(羊)的流派爭議。本專案已將底層陣列修正為《御定六壬直指》等主流經典所採用的「甲戊庚牛羊」標準法則 (甲日晝占為丑)。



## 演算法與流派考證 (For Experts)

為了讓大六壬研究者與開發者能安心將本專案用於實戰與學術回測，本引擎之底層起課邏輯皆經過嚴格校對。以下為本專案核心演算法的流派依據與參數設定：

| 核心排盤要素  | 本專案採用之邏輯                                             | 流派依據與考證說明                                           |
| :------------ | :----------------------------------------------------------- | :----------------------------------------------------------- |
| 晝夜貴人判定  | 後端判定，三種模式 (`day_night_rule`)：<br>1. `maoyou` 傳統卯酉分界（預設）<br>2. `horizon` 天文日出日落<br>3. `manual` 手動指定 | 兼顧宋代後約定俗成的「卯酉捷法」，以及《吳越春秋》古課中嚴格遵循的「星出星沒 (真實天象)」實證派古法。天文模式以《天文年曆》低精度太陽位置公式計算（與 astropy 比對誤差約 0.01°），日出日落以太陽中心高度 −0.833° 為準。 |
| 時間基準      | 時區 + 占時取法 (`zhan_shi_basis`)：民用時間（預設）、地方平太陽時、真太陽時 | 節氣、月將、年柱、月柱、月宿一律依起課的實際時刻（換成 UTC+8 與節氣表比對）；日柱、時柱與占時依所選的當地時間。未指定時區時視為 UTC+8。 |
| 換日          | 子初換日（23 點，預設）／子正換日 (`day_boundary`)          | 子初：23 點起為次日子時，時干依次日日干。子正：午夜換日，23 點的晚子時日柱不變、時干依次日日干起。 |
| 十干貴人訣    | 甲戊庚牛羊<br>(甲日：晝占丑、夜占未)<br>完整對照（晝／夜）：甲戊庚 丑／未，乙己 子／申，丙丁 亥／酉，壬癸 巳／卯，辛 午／寅 | 壬癸日另有晝貴卯、夜貴巳的取法，本專案採晝貴巳、夜貴卯。原開源庫[daliurenpython](https://github.com/wlhyl/dalurenpython)採用了小眾的「陰陽旦暮派」(甲日晝占為未)，本專案已將底層 `shipan.py` 陣列修正，全面回歸《御定六壬直指》等主流經典派法則。 |
| 節氣與月將    | 精確天文計算，過「中氣」換將                                 | 月將直接由起課時刻之前最近一個已交接的中氣查表（雨水→亥……大寒→子），到秒切換；年柱、月柱同樣以立春與十二節的實際交接時刻為準。 |
| 四課排法      | 常規標準四課<br>(一課干、二課干陰、三課支、四課支陰)         | 遵循《大六壬大全》標準天地盤寄宮與上神提取邏輯。             |
| 九宗門 (三傳) | 完整實作九宗法<br>(賊剋、比用、涉害、遙剋、昴星、別責、八專、伏吟、返吟) | 嚴格依循傳統九宗法遞進邏輯。涉害法預設遵循「歷歸本家」之深度計算，並完善孟、仲發用之「見機」、「察微」等判定；可切換為孟仲先見（見下節）。 |

### 流派設定

預設（`school: "standard"`）為現行通行取法，結果與加入此設定前完全相同。切換為 `wu_jianhong` 時，採伍劍虹《大六壬精義》的取法；五個細項也可個別覆寫（API 參數見下方）。

| 項目 | 通行（預設） | 伍劍虹《大六壬精義》 | 影響範圍（720 課） |
| :--- | :--- | :--- | :--- |
| 涉害 (`shehai_rule`) | 涉歸本家：比較克的深淺 | 孟仲先見：所臨地盤孟先、仲次、季不取；同位時從寅順數先見者；皆季則陽日干上、陰日支上 | 23 課 |
| 乙癸日伏吟中傳 (`fuyin_yigui_rule`) | 迤邐刑之：初傳干上，中末依刑遞取 | 「六乙六癸克發用，中傳支上末刑沖」 | 6 課（癸日） |
| 伏吟初傳自刑時的中傳 (`fuyin_zixing_rule`) | 陽日取支上、陰日取干上 | 丁己辛日、或依前法所得中傳亦自刑（壬辰、壬午）時，中傳取沖、末傳取刑 | 8 課 |
| 伏吟子卯互刑的末傳 (`fuyin_huxing_rule`) | 取中傳之沖（如卯子午） | 仍取中傳之刑，回到初傳（如卯子卯，依書中判例） | 3 課（丁卯、己卯、辛卯） |
| 換將時點 (`yue_jiang_rule`) | 過中氣換將 | 農曆初一換將：月將取月建（農曆月）之六合，閏月沿用上月 | 每月初一至中氣之間 |

* 兩派在其餘課式（賊克、比用、遙克、昴星、別責、八專、返吟）取法相同。
* 農曆月以 UTC+8 計：朔所在日為初一，朔望月內所含中氣定月份，不含中氣者為閏月。
### 重大底層 Bug 修正 (曆法與月將)

除了修正貴人訣的流派爭議外，本專案針對原開源庫[daliurenpython](https://github.com/wlhyl/dalurenpython)的曆法引擎進行了關鍵修復：
* 跨年節氣錯置修正：修正了 `GetLi` 函數在「小寒」到「大寒」節氣區間內，會錯誤將年度 +1 的邏輯問題。此修復徹底解決了在年初時段起課，會導致「月將錯置」與「節氣判定越界」的嚴重計算偏差，確保了排盤的絕對精準度。
* 子時換日修正：00:00–00:59 起課時日柱被多加一日；23 點起課時，時干依換日前的日干推算（例如庚午日得到甲子時，應為丙子）。
* 交節當天修正：曆法套件以「日」為單位換月，交節當天、交節時刻之前，月柱（立春則連年柱）已提早換成下一個，月將也因此錯一位。在 2025–2027 年 72 個節氣交接前後一秒的檢查中，修正前月將錯 36 處，修正後 0 處。
* 其他：JSON 端點匯入錯誤、命盤模式性別被固定為男、`solar_terms.next` 可能指向已過去的中氣、`pyproject.toml` 的 eacal 版本不存在。

## 專案結構

```text
daliuren-web-engine/
│
├── app/                  # FastAPI 後端引擎
│   ├── main.py           # API 路由入口
│   ├── models/           # 請求與回應的資料模型 (Pydantic)
│   ├── services/
│   │   ├── daliuren_engine.py  # 起課、HTML 盤面與結構化資料
│   │   ├── time_basis.py       # 時區、平太陽時、真太陽時、日出日落、晝夜判定
│   │   ├── school.py           # 流派設定（通行／伍劍虹）
│   │   └── structured.py       # 年命、月宿、貴人、旬首、旺衰、神煞
│   └── repo_core/        # 大六壬排盤核心演算法 (已修正貴人訣)
│       └── common/lunar_month.py  # 農曆月判定（初一換將用）
│
├── main.py               # API 入口（含 GZip，部署用）
├── tests/                # 回歸測試
├── index.html            # 觀測站前端介面 (SPA)
├── requirements.txt      # 專案依賴套件清單
└── README.md             # 專案說明文檔

```

## 快速啟動指南

### 1. 環境準備

請確保你的系統已安裝 Python 3.8 或以上版本。建議使用虛擬環境進行安裝：

```bash
python -m venv env
source env/bin/activate
```

### 2. 安裝依賴套件

```bash
pip install -r requirements.txt
```

### 3. 啟動後端引擎

在專案根目錄下執行以下指令啟動 FastAPI 伺服器：

```bash
uvicorn app.main:app --reload
```

看到 `Application startup complete.` 提示後，代表後端引擎已在 `http://127.0.0.1:8000` 成功運行。

### 4. 開啟前端介面

本專案前端採用純粹的 HTML/JS/CSS 撰寫，無需額外編譯。後端啟動後，以瀏覽器 (推薦 Chrome 或 Edge) 開啟 `http://127.0.0.1:8000/` 即可開始起課。（前端以相對路徑呼叫 API，直接以檔案方式開啟 `index.html` 無法起課。）

### 5. 執行測試

```bash
pip install pytest httpx
python -m pytest
```

`tests/` 內含：

* 曆法邊界：子時換日、24 個節氣交接前後一秒的年柱、月柱與月將。
* 時間基準：時區、地方平太陽時、真太陽時、子初／子正換日，以及以 astropy 對照的日出日落與太陽高度。
* 結構化資料：年命、貴人、旬首、旺衰與神煞的手算案例；六十甲子日各起一課，檢查資料可建立，且 HTML 與 JSON 一致。
* 流派：預設設定下 720 課的三傳與課式名稱與快照完全相同（`tests/data/sanchuan_720_standard.json`）；伍劍虹設定只改動涉害與伏吟共 40 課；各規則的手算案例；農曆初一與閏月判定。
* API：JSON 端點、參數錯誤回 422（需要 `httpx`，未安裝時自動略過）。

## 致謝

本專案的大六壬排盤核心演算法基於[daliurenpython-zh-tw](https://github.com/d1210182010/daliurenpython-zh-tw)，修改自開源專案 [daliurenpython](https://github.com/wlhyl/dalurenpython)。特此致謝原作者在底層曆法與九宗法上的基礎貢獻。

## 開發者進階指引：結構化 JSON 數據萃取 (For Developers)

本專案不僅提供視覺化的 Web 介面，其底層建構的大六壬宇宙模型亦具備高度的物件化與擴充性。您可以輕鬆地越過前端渲染，將複雜的氣數、神煞與四課三傳邏輯，完整導出為標準的結構化 JSON 格式。

這使得本引擎非常適合用於大數據歷史回測、機器學習特徵萃取或串接大型語言模型 (LLM) 進行自動化解盤。系統已預先處理好繁簡轉換、六壬專屬術語防呆，並將實戰關鍵參數（如「是否空亡」）直接量化為 Boolean 值，大幅降低後續的資料清洗成本。

### API 端點

| 端點 | 回傳 |
| :--- | :--- |
| `POST /api/v1/shipan/json` | 結構化課式資料（下方範例） |
| `POST /api/v1/shipan/generate` | `html_content`（網頁盤面）、`time_basis`，以及與 `/json` 相同的 `data` |

### 請求參數

| 參數 | 必填 | 說明 |
| :--- | :--- | :--- |
| `year` `month` `day` `hour` `minute` `second` | 是（`second` 預設 0） | 起課的當地民用時間 |
| `birth_year` | 是 | 求測者出生年（本命） |
| `gender` | 否 | `0` 男（預設）、`1` 女，影響行年 |
| `query_matter` | 否 | 占測之事 |
| `is_mingpan` | 否 | `true` 為命盤，預設 `false`（事占） |
| `timezone` | 否 | 輸入時間所屬時區，IANA 名稱（例如 `Asia/Taipei`、`Asia/Tokyo`）；未填視為 UTC+8 |
| `longitude` `latitude` | 視情況 | 起課地經緯度（東經、北緯為正）；平太陽時、真太陽時需要經度，天文晝夜需要經緯度 |
| `zhan_shi_basis` | 否 | `civil` 民用時間（預設）、`local_mean` 地方平太陽時、`true_solar` 真太陽時 |
| `day_boundary` | 否 | `zi_start` 子初換日（預設）、`zi_zheng` 子正換日 |
| `day_night_rule` | 否 | `maoyou` 卯酉、`horizon` 天文日出日落、`manual` 手動；未填時，有 `is_daytime` 用 `manual`，否則用 `maoyou` |
| `is_daytime` | 否 | 手動指定晝占（`true`）或夜占（`false`） |
| `school` | 否 | 流派預設組合：`standard` 通行（預設）、`wu_jianhong` 伍劍虹《大六壬精義》 |
| `shehai_rule` | 否 | 覆寫涉害取法：`shegui_benjia` 涉歸本家、`mengzhong_xianjian` 孟仲先見 |
| `fuyin_yigui_rule` | 否 | 覆寫乙癸日伏吟中傳：`xing_chain` 迤邐刑之、`zhi_shang` 中傳取支上 |
| `fuyin_zixing_rule` | 否 | 覆寫伏吟初傳自刑時的中傳：`written` 陽日支上陰日干上、`chong_xing` 中傳取沖末傳取刑 |
| `fuyin_huxing_rule` | 否 | 覆寫伏吟子卯互刑時的末傳：`chong` 取中傳之沖、`xing` 取中傳之刑 |
| `yue_jiang_rule` | 否 | 覆寫換將時點：`zhongqi` 過中氣、`lunar_first` 農曆初一 |

時間參數有誤（例如要求真太陽時卻未提供經度、時區名稱錯誤）或參數值不在允許範圍內時，回傳 HTTP 422。

```bash
curl -X POST http://127.0.0.1:8000/api/v1/shipan/json \
  -H "Content-Type: application/json" \
  -d '{"year": 2026, "month": 5, "day": 20, "hour": 14, "minute": 33, "birth_year": 1985,
       "timezone": "Asia/Taipei", "longitude": 121.5654, "latitude": 25.0330,
       "day_night_rule": "horizon", "query_matter": "求職"}'
```

### 回應欄位

| 欄位 | 內容 |
| :--- | :--- |
| `basic_info` | 起課時間、四柱、節氣（含前後的節與中氣、月將生效時刻）、月將、占時、晝夜、空亡 |
| `time_basis` | 本課採用的時區、UTC 時刻、占時取法與實際占時時間、均時差、換日與晝夜規則、日出日落、附註 |
| `school` | 本課採用的流派（`preset`、`label`）與五項取法；`labels` 為各項的中文名稱 |
| `san_chuan` `si_ke` `tian_di_pan` | 三傳（六親、遁干、地支、天將、是否空亡）、四課、完整天地盤 |
| `格局` | 九宗門課式與卦體 |
| `chart_type` `query_matter` | 事占或命盤、占事 |
| `nian_ming` | 本命與行年：干支、年命上神、是否入課傳 |
| `yue_su` | 月宿 |
| `gui_ren` | 貴人所乘天盤支、所臨地盤支、天將順逆、晝貴或夜貴 |
| `xun_shou` | 旬首 |
| `wang_shuai` | 以月建論日干、日支與三傳的旺相休囚死 |
| `shen_sha` | 神煞：名稱、取法依據（太歲、月建、日干支）、地支、所臨地盤、所乘天將、是否入課傳；`not_implemented` 列出取法尚未確立、目前未計算的神煞 |

JSON 數據輸出範例（為節省篇幅，`tian_di_pan` 只列兩宮、`shen_sha.items` 只列三項）：
```json
{
  "basic_info": {
    "time": "2026-05-20 14:33:00",
    "four_pillars": {
      "year": "丙午",
      "month": "癸巳",
      "day": "甲午",
      "hour": "辛未"
    },
    "solar_terms": {
      "current": "立夏 2026-05-05 19:48:42",
      "next": "小滿 2026-05-21 08:36:44",
      "previous_solar_term": "立夏 2026-05-05 19:48:42",
      "next_solar_term": "小滿 2026-05-21 08:36:44",
      "previous_jie": "立夏 2026-05-05 19:48:42",
      "next_jie": "芒種 2026-06-05 23:48:23",
      "previous_zhongqi": "穀雨 2026-04-20 09:39:03",
      "next_zhongqi": "小滿 2026-05-21 08:36:44",
      "yue_jiang_effective_at": "2026-04-20 09:39:03"
    },
    "yue_jiang": "酉",
    "zhan_shi": "未",
    "day_night": "晝占",
    "kong_wang": [
      "辰",
      "巳"
    ]
  },
  "time_basis": {
    "timezone": "Asia/Taipei",
    "civil_time": "2026-05-20 14:33:00",
    "utc_offset": "+0800",
    "utc_time": "2026-05-20 06:33:00",
    "calendar_time_utc8": "2026-05-20 14:33:00",
    "zhan_shi_basis": "civil",
    "zhan_shi_time": "2026-05-20 14:33:00",
    "longitude": 121.5654,
    "latitude": 25.033,
    "equation_of_time_minutes": null,
    "day_boundary": "zi_start",
    "day_night_rule": "horizon",
    "is_daytime": true,
    "sunrise": "2026-05-20 05:07:19",
    "sunset": "2026-05-20 18:33:28",
    "notes": []
  },
  "school": {
    "preset": "standard",
    "label": "通行（大六壬大全）",
    "shehai_rule": "shegui_benjia",
    "fuyin_yigui_rule": "xing_chain",
    "fuyin_zixing_rule": "written",
    "yue_jiang_rule": "zhongqi",
    "labels": {
      "shehai_rule": "涉歸本家",
      "fuyin_yigui_rule": "迤邐刑之",
      "fuyin_zixing_rule": "陽日支上、陰日干上",
      "yue_jiang_rule": "過中氣換將"
    }
  },
  "san_chuan": {
    "chu": {
      "liu_qin": "財",
      "dun_gan": "",
      "di_zhi": "辰",
      "tian_jiang": "合",
      "is_kong_wang": true
    },
    "zhong": {
      "liu_qin": "子",
      "dun_gan": "甲",
      "di_zhi": "午",
      "tian_jiang": "龍",
      "is_kong_wang": false
    },
    "mo": {
      "liu_qin": "官",
      "dun_gan": "丙",
      "di_zhi": "申",
      "tian_jiang": "虎",
      "is_kong_wang": false
    }
  },
  "si_ke": {
    "ke1": {
      "ke_shang": "辰",
      "ke_xia": "甲",
      "tian_jiang": "合"
    },
    "ke2": {
      "ke_shang": "午",
      "ke_xia": "辰",
      "tian_jiang": "龍"
    },
    "ke3": {
      "ke_shang": "申",
      "ke_xia": "午",
      "tian_jiang": "虎"
    },
    "ke4": {
      "ke_shang": "戌",
      "ke_xia": "申",
      "tian_jiang": "玄"
    }
  },
  "tian_di_pan": {
    "子": {
      "tian_pan": "寅",
      "tian_jiang": "蛇"
    },
    "丑": {
      "tian_pan": "卯",
      "tian_jiang": "雀"
    }
  },
  "格局": [
    "涉害卦",
    "三陽卦",
    "六儀卦",
    "羅網卦"
  ],
  "chart_type": "事占",
  "query_matter": "求職",
  "nian_ming": {
    "gender": "男",
    "birth_year": 1985,
    "ben_ming": {
      "ganzhi": "乙丑",
      "branch": "丑",
      "shang_shen": "卯",
      "appears_in": []
    },
    "xing_nian": {
      "ganzhi": "丁未",
      "branch": "未",
      "shang_shen": "酉",
      "appears_in": []
    },
    "note": "行年以西曆年數推算（男一歲起丙寅順行，女一歲起壬申逆行）；立春前起課可能差一年"
  },
  "yue_su": "未",
  "gui_ren": {
    "branch": "丑",
    "earth_plate_position": "亥",
    "direction": "順",
    "day_night": "晝貴"
  },
  "xun_shou": "甲午",
  "wang_shuai": {
    "yue_jian": "巳",
    "ri_gan": "休",
    "ri_zhi": "旺",
    "chu": "相",
    "zhong": "旺",
    "mo": "死"
  },
  "shen_sha": {
    "items": [
      {
        "name": "驛馬",
        "basis": "太歲",
        "branch": "申",
        "earth_plate_position": "午",
        "tian_jiang": "虎",
        "appears_in": [
          "第三課",
          "末傳"
        ]
      },
      {
        "name": "三丘",
        "basis": "月建",
        "branch": "辰",
        "earth_plate_position": "寅",
        "tian_jiang": "合",
        "appears_in": [
          "第一課",
          "初傳"
        ]
      },
      {
        "name": "五墓",
        "basis": "月建",
        "branch": "戌",
        "earth_plate_position": "申",
        "tian_jiang": "玄",
        "appears_in": [
          "第四課"
        ]
      }
    ],
    "not_implemented": [
      "月合",
      "天印",
      "成神",
      "福星",
      "天赦",
      "四廢",
      "金神",
      "劫殺",
      "大煞",
      "小煞",
      "遊都",
      "奸神",
      "奸私",
      "桃花",
      "繩索"
    ]
  }
}
```

## 如何使用 Python 進行程式化調用?

如果您對如何直接在 Python 環境中呼叫核心引擎，並提取上述純淨的 JSON 結構感興趣，請直接參考本專案根目錄下的 **`developer_guide.ipynb`**。該 Jupyter Notebook 詳細示範了底層 `ShiPan` 物件的解構方法與序列化腳本，助您快速上手。

