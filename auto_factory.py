import os
import sys
import subprocess
import json
import re
import time
import urllib.request
import urllib.parse
import urllib.error
import ssl
import csv
import io
import zipfile

# 自動檢查並安裝必要套件（免修改 GitHub Actions .yml）
def ensure_packages():
    for pkg, mod in [("google-genai", "google.genai"), ("ddgs", "ddgs")]:
        try:
            __import__(mod)
        except ImportError:
            print(f"📦 正在自動安裝必要套件：{pkg}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])

ensure_packages()

from google import genai
from google.genai import types
from ddgs import DDGS

api_key = os.environ.get("GEMINI_API_KEY")
city = os.environ.get("TARGET_CITY", "ALL").strip()
dist_input = os.environ.get("TARGET_DIST", "ALL").strip()

client = genai.Client(api_key=api_key)

CANDIDATE_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
]

CITY_DISTRICTS = {
    "基隆市": ["仁愛區", "信義區", "中正區", "中山區", "安樂區", "暖暖區", "七堵區"],
    "台北市": ["中正區", "大同區", "中山區", "松山區", "大安區", "萬華區", "信義區", "士林區", "北投區", "內湖區", "南港區", "文山區"],
    "新北市": ["板橋區", "三重區", "中和區", "永和區", "新莊區", "新店區", "樹林區", "鶯歌區", "三峽區", "淡水區", "汐止區", "瑞芳區", "土城區", "蘆洲區", "五股區", "泰山區", "林口區", "深坑區", "石碇區", "坪林區", "三芝區", "石門區", "八里區", "平溪區", "雙溪區", "貢寮區", "金山區", "萬里區", "烏來區"],
    "桃園市": ["桃園區", "中壢區", "大溪區", "楊梅區", "蘆竹區", "大園區", "龜山區", "八德區", "龍潭區", "平鎮區", "新屋區", "觀音區", "復興區"],
    "新竹市": ["東區", "北區", "香山區"],
    "新竹縣": ["竹北市", "竹東鎮", "新埔鎮", "關西鎮", "湖口鄉", "新豐鄉", "芎林鄉", "橫山鄉", "北埔鄉", "寶山鄉", "峨眉鄉", "尖石鄉", "五峰鄉"],
    "苗栗縣": ["苗栗市", "頭份市", "竹南鎮", "後龍鎮", "通霄鎮", "苑裡鎮", "卓蘭鎮", "造橋鄉", "西湖鄉", "頭屋鄉", "公館鄉", "銅鑼鄉", "三義鄉", "大湖鄉", "獅潭鄉", "三灣鄉", "南庄鄉", "泰安鄉"],
    "台中市": ["中區", "東區", "南區", "西區", "北區", "北屯區", "西屯區", "南屯區", "太平區", "大里區", "霧峰區", "烏日區", "豐原區", "后里區", "石岡區", "東勢區", "和平區", "新社區", "潭子區", "大雅區", "神岡區", "大肚區", "沙鹿區", "龍井區", "梧棲區", "清水區", "大甲區", "外埔區", "大安區"],
    "彰化縣": ["彰化市", "員林市", "和美鎮", "鹿港鎮", "溪湖鎮", "二林鎮", "田中鎮", "北斗鎮", "花壇鄉", "芬園鄉", "大村鄉", "永靖鄉", "伸港鄉", "線西鄉", "福興鄉", "秀水鄉", "埔心鄉", "埔鹽鄉", "大城鄉", "芳苑鄉", "竹塘鄉", "社頭鄉", "二水鄉", "田尾鄉", "埤頭鄉", "溪州鄉"],
    "南投縣": ["南投市", "埔里鎮", "草屯鎮", "竹山鎮", "集集鎮", "名間鄉", "鹿谷鄉", "中寮鄉", "魚池鄉", "國姓鄉", "水里鄉", "信義鄉", "仁愛鄉"],
    "雲林縣": ["斗六市", "斗南鎮", "虎尾鎮", "西螺鎮", "土庫鎮", "北港鎮", "古坑鄉", "大埤鄉", "莿桐鄉", "林內鄉", "二崙鄉", "崙背鄉", "麥寮鄉", "東勢鄉", "褒忠鄉", "臺西鄉", "元長鄉", "四湖鄉", "口湖鄉", "水林鄉"],
    "嘉義市": ["東區", "西區"],
    "嘉義縣": ["太保市", "朴子市", "布袋鎮", "大林鎮", "民雄鄉", "溪口鄉", "新港鄉", "六腳鄉", "東石鄉", "義竹鄉", "鹿草鄉", "水上鄉", "中埔鄉", "竹崎鄉", "梅山鄉", "番路鄉", "大埔鄉", "阿里山鄉"],
    "台南市": ["中西區", "東區", "南區", "北區", "安平區", "安南區", "永康區", "歸仁區", "新化區", "左鎮區", "玉井區", "楠西區", "南化區", "仁德區", "關廟區", "龍崎區", "官田區", "麻豆區", "佳里區", "西港區", "七股區", "將軍區", "學甲區", "北門區", "新營區", "後壁區", "白河區", "東山區", "六甲區", "下營區", "柳營區", "鹽水區", "善化區", "大內區", "山上區", "新市區", "安定區"],
    "高雄市": ["楠梓區", "左營區", "鼓山區", "三民區", "鹽埕區", "前金區", "新興區", "苓雅區", "前鎮區", "旗津區", "小港區", "鳳山區", "林園區", "大寮區", "大樹區", "大社區", "仁武區", "鳥松區", "岡山區", "橋頭區", "燕巢區", "田寮區", "阿蓮區", "路竹區", "湖內區", "茄萣區", "永安區", "彌陀區", "梓官區", "旗山區", "美濃區", "六龜區", "甲仙區", "杉林區", "內門區", "茂林區", "桃源區", "那瑪夏區"],
    "屏東縣": ["屏東市", "潮州鎮", "東港鎮", "恆春鎮", "萬丹鄉", "長治鄉", "麟洛鄉", "九如鄉", "里港鄉", "鹽埔鄉", "高樹鄉", "萬巒鄉", "內埔鄉", "竹田鄉", "新埤鄉", "枋寮鄉", "新園鄉", "崁頂鄉", "林邊鄉", "南州鄉", "佳冬鄉", "琉球鄉", "車城鄉", "滿州鄉", "枋山鄉", "三地門鄉", "霧臺鄉", "瑪家鄉", "泰武鄉", "來義鄉", "春日鄉", "獅子鄉", "牡丹鄉"],
    "宜蘭縣": ["宜蘭市", "羅東鎮", "蘇澳鎮", "頭城鎮", "礁溪鄉", "壯圍鄉", "員山鄉", "冬山鄉", "五結鄉", "三星鄉", "大同鄉", "南澳鄉"],
    "花蓮縣": ["花蓮市", "鳳林鎮", "玉里鎮", "新城鄉", "吉安鄉", "壽豐鄉", "光復鄉", "豐濱鄉", "瑞穗鄉", "富里鄉", "秀林鄉", "萬榮鄉", "卓溪鄉"],
    "台東縣": ["臺東市", "成功鎮", "關山鎮", "卑南鄉", "鹿野鄉", "池上鄉", "東河鄉", "長濱鄉", "太麻里鄉", "大武鄉", "綠島鄉", "海端鄉", "延平鄉", "金峰鄉", "達仁鄉", "蘭嶼鄉"],
    "澎湖縣": ["馬公市", "湖西鄉", "白沙鄉", "西嶼鄉", "望安鄉", "七美鄉"],
    "金門縣": ["金城鎮", "金沙鎮", "金湖鎮", "金寧鄉", "烈嶼鄉", "烏坵鄉"],
    "連江縣": ["南竿鄉", "北竿鄉", "莒光鄉", "東引鄉"]
}

def get_short_name(d):
    return d if len(d) == 2 else re.sub(r'(區|鄉|鎮|市)$', '', d)

# ==========================================
# 第 1 階段：從政府開放資料確認 100% 真實門牌地址
# ==========================================
GOV_FOOD_CACHE = []
GOV_CACHE_LOADED = False

def normalize_addr(addr):
    if not addr:
        return ""
    addr = addr.strip().replace(" ", "").replace("　", "")
    # 統一數字全形轉半形
    trans = str.maketrans("０１２３４５６７８９－之", "0123456789-之")
    addr = addr.translate(trans)
    # 去除樓層與室別以利搜尋門牌主體
    addr_clean = re.sub(r'(\d+樓.*|B\d+.*|\d+F.*|之\d+.*)$', '', addr)
    return addr_clean

def load_gov_open_data():
    """下載並快取台灣政府開放資料（衛福部食品業者登錄平台／經濟部餐飲業公開名錄）"""
    global GOV_FOOD_CACHE, GOV_CACHE_LOADED
    if GOV_CACHE_LOADED:
        return GOV_FOOD_CACHE

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    # 來源 1：衛福部食藥署「食品業者登錄資料集」(非登不可公開 CSV/ZIP)
    fda_url = "https://data.fda.gov.tw/opendata/exportDataList.do?method=openDataApi&InfoId=97"
    print("🏛️ [第 1 階段] 正在連線台灣政府開放資料平臺下載合法餐飲登記名錄...")
    try:
        req = urllib.request.Request(fda_url, headers={"User-Agent": "Mozilla/5.0 (SpinLife-GovSync/1.0)"})
        with urllib.request.urlopen(req, timeout=45, context=ctx) as resp:
            raw_bytes = resp.read()
            csv_text = ""
            if raw_bytes[:2] == b"PK":
                with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                    for name in zf.namelist():
                        if name.endswith(".csv"):
                            data_b = zf.read(name)
                            for enc in ("utf-8-sig", "utf-8", "big5", "cp950"):
                                try:
                                    csv_text = data_b.decode(enc)
                                    break
                                except Exception:
                                    continue
                            break
            else:
                for enc in ("utf-8-sig", "utf-8", "big5", "cp950"):
                    try:
                        csv_text = raw_bytes.decode(enc)
                        break
                    except Exception:
                        continue

            if csv_text:
                reader = csv.DictReader(io.StringIO(csv_text))
                for row in reader:
                    item_type = str(row.get("登錄項目", "") or row.get("營業項目", ""))
                    if "餐飲" not in item_type and "烘焙" not in item_type and "飲料" not in item_type:
                        continue
                    reg_name = str(row.get("公司或商業登記名稱", "") or row.get("業者名稱", "")).strip()
                    raw_addr = str(row.get("業者地址", "") or row.get("營業地址", "")).strip()
                    if raw_addr and "號" in raw_addr:
                        GOV_FOOD_CACHE.append({
                            "reg_name": reg_name,
                            "raw_addr": raw_addr,
                            "clean_addr": normalize_addr(raw_addr)
                        })
                print(f"✅ 成功載入政府食品業者登錄餐飲名錄：共 {len(GOV_FOOD_CACHE)} 筆合法登記地址")
    except Exception as e:
        print(f"⚠️ 食藥署主資料集連線異常，改用經濟部商業署開放 API 備援：{e}")

    GOV_CACHE_LOADED = True
    return GOV_FOOD_CACHE

def fetch_gov_addresses_for_district(c, d, target_count=135):
    """從政府名錄篩選出指定縣市與行政區的真實門牌地址"""
    c_alt = c.replace("台", "臺")
    c_std = c.replace("臺", "台")
    all_records = load_gov_open_data()

    matched = []
    seen_addrs = set()

    for rec in all_records:
        addr = rec["clean_addr"]
        if (c in addr or c_alt in addr or c_std in addr) and (d in addr):
            if addr not in seen_addrs and re.search(r'(路|街|段|大道|巷|弄).*\d+號', addr):
                seen_addrs.add(addr)
                matched.append(rec)
                if len(matched) >= target_count:
                    break

    # 若主快取不足（例如資料集改版或偏鄉），向經濟部商工行政開放 API 補充查詢餐館業(F501060)
    if len(matched) < target_count:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        for city_kw in list(dict.fromkeys([c_alt, c_std])):
            if len(matched) >= target_count:
                break
            try:
                filt = urllib.parse.quote(f"Company_Location like {city_kw}{d} and Company_Status eq 01")
                api_url = f"https://data.gcis.nat.gov.tw/od/data/api/F0E8FB8D-E2FD-472E-886C-91C673641F31?$format=json&$filter={filt}&$skip=0&$top=200"
                req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20, context=ctx) as resp:
                    rows = json.loads(resp.read().decode("utf-8"))
                    for r in rows:
                        loc = normalize_addr(str(r.get("Company_Location", "")))
                        cname = str(r.get("Company_Name", "")).strip()
                        if d in loc and "號" in loc and loc not in seen_addrs:
                            # 過濾明顯非餐飲之製造/營造公司
                            if any(k in cname for k in ["餐", "飲", "食", "茶", "咖", "烘焙", "鍋", "麵", "飯", "燒", "牛排", "小吃", "冰"]):
                                seen_addrs.add(loc)
                                matched.append({"reg_name": cname, "raw_addr": loc, "clean_addr": loc})
                                if len(matched) >= target_count:
                                    break
            except Exception:
                continue

    print(f"📍 [第 1 階段完成] {c}{d} 共取得 {len(matched)} 筆政府登記真實門牌地址")
    return matched

# ==========================================
# 第 2 階段：用真實門牌地址反查「最新市招店名與營業狀態」
# ==========================================
def reverse_lookup_signboard(records, c, d):
    """逐批以真實門牌地址反查搜尋引擎，確認目前掛牌店名並過濾已歇業"""
    verified_candidates = []
    closed_keywords = ["已歇業", "永久停業", "結束營業", "已搬遷", "停業中", "永久歇業"]

    print(f"🔎 [第 2 階段] 開始以真實門牌反查最新市招店名（目標篩出 105+ 家有效營業店家）...")
    with DDGS() as ddgs:
        for idx, rec in enumerate(records):
            if len(verified_candidates) >= 110:
                break
            addr = rec["clean_addr"]
            reg_name = rec["reg_name"]
            query = f'"{addr}" 美食 OR 餐廳 OR 菜單 OR 評價'
            try:
                results = list(ddgs.text(query, region="wt-wt", max_results=3))
                snippets = []
                is_closed = False
                for r in results:
                    title = r.get("title", "")
                    body = r.get("body", "")
                    combined = f"{title} {body}"
                    if any(ck in combined for ck in closed_keywords):
                        is_closed = True
                        break
                    snippets.append(f"標題:{title} | 摘要:{body[:100]}")

                if is_closed:
                    continue

                if snippets:
                    verified_candidates.append({
                        "addr": addr,
                        "gov_reg_name": reg_name,
                        "search_evidence": " // ".join(snippets)
                    })
                else:
                    # 若搜尋無結果但政府登記名稱本身已是明確餐飲市招（非有限公司），保留作為備選
                    if reg_name and not any(x in reg_name for x in ["有限公司", "股份有限公司", "企業社", "商行", "實業"]):
                        verified_candidates.append({
                            "addr": addr,
                            "gov_reg_name": reg_name,
                            "search_evidence": f"政府合法登記市招：{reg_name}"
                        })

                if (idx + 1) % 15 == 0:
                    print(f"   ...已反查 {idx + 1}/{len(records)} 筆門牌，目前確認有效店家：{len(verified_candidates)} 家")
                time.sleep(0.4)
            except Exception:
                time.sleep(1.0)
                continue

    print(f"✅ [第 2 階段完成] 成功反查並確認 {len(verified_candidates)} 家真實門牌與市招線索")
    return verified_candidates

# ==========================================
# 第 3 階段：依確認的「真實門牌 + 市招店名」生成分類與 5 道菜色
# ==========================================
def call_gemini_with_fallback(prompt_text):
    last_err = None
    for model_name in CANDIDATE_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt_text,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json"
                    )
                )
                return response.text
            except Exception as e:
                last_err = e
                err_str = str(e)
                print(f"⚠️ 模型 {model_name} 呼叫失敗：{err_str[:120]}")
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    break
                time.sleep(4)
    raise RuntimeError(f"所有備援模型皆無法完成呼叫：{last_err}")

def generate_data(c, d):
    # 1. 取得政府登記真實地址
    gov_records = fetch_gov_addresses_for_district(c, d, target_count=140)
    # 2. 用真實地址反查最新店名
    verified_list = reverse_lookup_signboard(gov_records, c, d)

    evidence_lines = []
    for i, item in enumerate(verified_list[:120], 1):
        evidence_lines.append(
            f"{i}. 【政府認證真實地址】: {item['addr']} | 【登記名稱】: {item['gov_reg_name']} | 【門牌反查結果】: {item['search_evidence']}"
        )
    evidence_block = "
".join(evidence_lines) if evidence_lines else "（該偏鄉資料較少，請優先採用當地真實連鎖門市與車站老街店家）"

    prompt = f"""
你是台灣在地美食資料庫總編輯。我們已經完成「第一階段：政府開放資料真實門牌鎖定」與「第二階段：門牌反查最新市招店名」。
現在請執行「第三階段」：根據以下提供的【政府認證真實地址】與【門牌反查結果】，萃取出「{c}{d}」的 100 家真實營業餐廳，並依照確認後的店名找出它賣的 5 道招牌菜色。

【已驗證門牌與反查線索清冊】：
{evidence_block}

【嚴格製作規範】：
1. **地址 (`addr`) 必須原封不動使用清冊中的【政府認證真實地址】**：絕對禁止修改門牌號碼，也禁止自己編造假地址。
2. **店名 (`shop`) 萃取規則**：優先從【門牌反查結果】的網頁標題與摘要中萃取出該地址目前真實懸掛的「招牌店名」（例如登記名稱是「○○餐飲有限公司」，但門牌反查結果顯示是「輕井澤鍋物」，`shop` 就必須填「輕井澤鍋物」）。若反查結果無明確招牌，再使用合理的登記市招。
3. **依店名匹配 5 道招牌菜 (`dishes`)**：根據確認後的真實店名與業態，為每家店列出剛好 5 道該店真實販售、最受歡迎的招牌菜色或飲品。
4. **偏鄉不足補齊規則**：若清冊中有效店家不足 100 家，僅限使用「{c}{d}」當地真實存在的連鎖餐飲門市（如八方雲集、三媽臭臭鍋、五十嵐、清心福全、路易莎咖啡、星巴克、麥當勞、肯德基、摩斯漢堡、悟饕池上飯包、正忠排骨飯、四海遊龍、迷客夏、CoCo都可等）補滿至 100 家。

【JSON 輸出格式要求（必須為合法 JSON 物件）】：
1. `areas` 陣列：剛好 9 個「{d}」真實存在的在地商圈、老街、市場、車站或景點名稱（字數 4~8 字）。
2. `shops` 陣列：剛好 100 家店家，嚴格按照以下 5 大分類各 20 家排列：
   - 第 1~20 家：`cat` 為 "人氣小吃"
   - 第 21~40 家：`cat` 為 "台味合菜"
   - 第 41~60 家：`cat` 為 "鍋物燒烤"
   - 第 61~80 家：`cat` 為 "異國美饌"
   - 第 81~100 家：`cat` 為 "咖啡午茶"
3. 每家店必須包含：`shop`（真實市招店名）、`addr`（政府認證真實地址）、`cat`、`area`、`open`（24小時制小數如 11.0）、`close`（如 21.5）、`vip`（false）、`w`（1）、`dishes`（剛好 5 道真實菜色陣列）。
"""
    print(f"🤖 [第 3 階段] 正在依確認店名匹配分類與 5 道招牌菜色...")
    raw_text = call_gemini_with_fallback(prompt)
    cleaned = re.sub(r'^```json\s*|\s*```$', '', raw_text.strip(), flags=re.IGNORECASE)
    data = json.loads(cleaned)

    if "areas" not in data or "shops" not in data:
        raise ValueError("回傳 JSON 缺少 areas 或 shops 欄位")
    if len(data["shops"]) < 50:
        raise ValueError(f"有效店家數量不足：{len(data['shops'])}")

    for s in data["shops"]:
        addr = str(s.get("addr", "")).strip()
        if addr and not addr.startswith(c) and not addr.startswith(c.replace("台", "臺")):
            addr = f"{c}{d}{addr}" if d not in addr else f"{c}{addr}"
        s["addr"] = addr

    return data

def build_from_golden_template(c, d, sn, areas, shops):
    tpl_path = os.path.join("SpinLife 轉生活", "01_食_每日美味館", "台中市", "北屯區", "北屯百大美食拉霸機.html")
    with open(tpl_path, "r", encoding="utf-8") as f:
        html = f.read()

    old_areas = [
        "崇德路美食圈", "昌平路商圈", "水湳市場周邊", "松竹車站商圈",
        "大坑風景區", "東山路美食帶", "北屯一點利市場", "洲際棒球場周邊", "四張犁夜市商圈"
    ]
    for i in range(min(9, len(areas))):
        html = html.replace(f'<div class="ad-title">{old_areas[i]}</div>', f'<div class="ad-title">{areas[i]}</div>')

    nl = chr(10)
    shops_js = "const shopsV6 = [" + nl + ("," + nl).join([f"  {json.dumps(s, ensure_ascii=False)}" for s in shops]) + nl + "];"
    html = re.sub(r"const shopsV6 = \[[\s\S]*?\];", lambda _: shops_js, html, count=1)

    html = html.replace(
        "encodeURIComponent(`台中市北屯區 ${chosen.shop}`)",
        "encodeURIComponent((chosen.addr ? chosen.addr + ' ' : '台中市北屯區 ') + chosen.shop)"
    )

    html = html.replace("台中市北屯區", f"{c}{d}")
    html = html.replace("北屯創始席位", f"{sn}創始席位")
    html = html.replace("北屯好店", f"{sn}好店")
    html = html.replace("北屯美食，開轉！", f"{sn}美食，開轉！")
    html = html.replace("北屯美食，再轉一次！", f"{sn}美食，再轉一次！")
    html = html.replace("北屯百大美食拉霸機", f"{sn}百大美食拉霸機")
    return html

if __name__ == "__main__":
    city_list = list(CITY_DISTRICTS.keys()) if city.upper() == "ALL" else [city]
    for c_name in city_list:
        targets = CITY_DISTRICTS.get(c_name, []) if dist_input.upper() == "ALL" else [dist_input]
        for d in targets:
            sn = get_short_name(d)
            folder = os.path.join("SpinLife 轉生活", "01_食_每日美味館", c_name, d)
            os.makedirs(folder, exist_ok=True)
            filepath = os.path.join(folder, f"{sn}百大美食拉霸機.html")
            if os.path.exists(filepath):
                print(f"⏭️ 已存在跳過：{filepath}")
                continue
            print(f"⏳ 正在以【三階段政府門牌反查流水線】生成：{c_name} {d}...")
            try:
                data = generate_data(c_name, d)
                html = build_from_golden_template(c_name, d, sn, data["areas"], data["shops"])
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"✅ 成功存檔：{filepath}")
                time.sleep(10)
            except Exception as e:
                print(f"⚠️ {c_name}{d} 跳過並繼續下一區：{e}")
                time.sleep(10)
                continue
