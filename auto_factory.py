import os
import sys
import json
import re
import time
import urllib.request
import urllib.parse
import subprocess
from google import genai
from google.genai import types

def ensure_packages():
    for pkg in ["ddgs"]:
        try:
            __import__(pkg)
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])

ensure_packages()

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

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

def stage1_fetch_gov_addresses(c, d):
    print(f"🏛️ [第 1 階段] 查詢政府開放資料平台「{c}{d}」合法登記餐飲地址...")
    c_alt = c.replace("台", "臺")
    records = []
    seen_addrs = set()

    # 來源 A：經濟部商業發展署商工登記開放資料 API（營業中餐館業 5611 / 飲料店業 5631）
    gcis_apis = [
        "https://data.gcis.nat.gov.tw/od/data/api/5F64D864-61CB-4D0D-8AD9-492047CC1EA6?$format=json&$filter=Business_Accounting_NO%20ne%20%27%27&$top=500",
    ]
    for base_url in gcis_apis:
        try:
            filter_str = urllib.parse.quote(f"Company_Location like '{c_alt}{d}%' and Company_Status_Desc eq '核准設立'")
            url = f"https://data.gcis.nat.gov.tw/od/data/api/5F64D864-61CB-4D0D-8AD9-492047CC1EA6?$format=json&$filter={filter_str}&$top=300"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8", errors="ignore")
                if raw.strip().startswith("["):
                    items = json.loads(raw)
                    for it in items:
                        cname = str(it.get("Company_Name", "")).strip()
                        caddr = str(it.get("Company_Location", "")).strip()
                        if any(k in cname for k in ["餐", "食", "飲", "茶", "咖", "鍋", "麵", "飯", "燒", "烤", "牛排", "烘焙", "小吃", "冰", "甜點", "料理", "居酒屋", "食堂"]):
                            if d in caddr and "號" in caddr and caddr not in seen_addrs:
                                seen_addrs.add(caddr)
                                records.append({"gov_name": cname, "addr": caddr})
        except Exception as e:
            print(f"⚠️ 經濟部商工 API 略過：{e}")

    # 來源 B：衛福部食藥署食品業者登錄公開資料 API（非登不可餐飲業）
    try:
        fda_url = "https://data.fda.gov.tw/opendata/exportDataList.do?method=ExportData&InfoId=20&logType=5"
        req = urllib.request.Request(fda_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            if raw.strip().startswith("["):
                items = json.loads(raw)
                for it in items:
                    addr = str(it.get("營業地址", "") or it.get("地址", "")).strip()
                    name = str(it.get("市招名稱", "") or it.get("業者名稱", "")).strip()
                    if (c in addr or c_alt in addr) and d in addr and "號" in addr:
                        if addr not in seen_addrs:
                            seen_addrs.add(addr)
                            records.append({"gov_name": name, "addr": addr})
    except Exception as e:
        print(f"⚠️ 食藥署開放資料 API 略過：{e}")

    # 來源 C：補充搜尋台灣政府資料開放平台與商工登記索引（確保偏鄉與一般行號均能取得真實門牌）
    if len(records) < 120:
        try:
            with DDGS() as ddgs:
                for kw in [f'"{c_alt}{d}" 餐飲 統一編號 地址', f'"{c}{d}" 食品業者登錄 號']:
                    for r in ddgs.text(kw, region="tw-tzh", max_results=25):
                        body = r.get("title", "") + " " + r.get("body", "")
                        matches = re.findall(rf'(?:{c}|{c_alt})?{d}[^\s,，。；;()（）]{{2,18}}?\d+號', body)
                        for m in matches:
                            full_addr = m if (m.startswith(c) or m.startswith(c_alt)) else f"{c_alt}{m}"
                            if full_addr not in seen_addrs:
                                seen_addrs.add(full_addr)
                                records.append({"gov_name": "", "addr": full_addr})
                    time.sleep(1.5)
        except Exception as e:
            print(f"⚠️ 政府登記門牌補充索引略過：{e}")

    print(f"✅ [第 1 階段完成] 共鎖定 {len(records)} 筆政府登記真實門牌地址。")
    return records[:140]

def stage2_verify_signboard_by_address(c, d, gov_records):
    print(f"🔍 [第 2 階段] 逐筆以真實門牌反查目前最新市招店名與營業狀態...")
    verified = []
    closed_keywords = ["已歇業", "永久停業", "結束營業", "已搬遷", "頂讓", "招租", "停止營業"]

    with DDGS() as ddgs:
        for idx, rec in enumerate(gov_records):
            if len(verified) >= 115:
                break
            addr = rec["addr"]
            gov_name = rec["gov_name"]
            # 清理樓層資訊以提高門牌搜尋命中率
            base_addr = re.sub(r'\d+樓.*$', '', addr).strip()
            try:
                results = list(ddgs.text(f'"{base_addr}"', region="tw-tzh", max_results=5))
                if not results:
                    results = list(ddgs.text(f'{base_addr} 美食 OR 餐廳', region="tw-tzh", max_results=4))

                snippets = []
                is_closed = False
                for r in results:
                    t = r.get("title", "")
                    b = r.get("body", "")
                    combined = f"{t} | {b}"
                    if any(ck in combined for ck in closed_keywords):
                        is_closed = True
                        break
                    snippets.append(combined)

                if is_closed:
                    continue

                if snippets or gov_name:
                    verified.append({
                        "addr": addr,
                        "gov_name": gov_name,
                        "web_evidence": " // ".join(snippets[:3])[:450]
                    })
                if (idx + 1) % 25 == 0:
                    print(f"   ...已反查 {idx + 1} 筆門牌，目前確認 {len(verified)} 家有效營業店面")
                time.sleep(0.8)
            except Exception:
                if gov_name:
                    verified.append({"addr": addr, "gov_name": gov_name, "web_evidence": ""})
                time.sleep(1.2)

    print(f"✅ [第 2 階段完成] 共確認 {len(verified)} 家真實門牌與最新招牌線索。")
    return verified

def build_stage3_prompt(c, d, verified_list):
    nl = chr(10)
    lines = []
    for i, item in enumerate(verified_list, 1):
        lines.append(f"{i}. 政府登記真實門牌: {item['addr']} | 登記名稱: {item['gov_name']} | 門牌反查網頁線索: {item['web_evidence']}")
    evidence_block = nl.join(lines)

    return f"""
你是台灣在地美食資料庫與實體對齊專家。
我們已經完成「第 1 階段：政府開放資料確認真實門牌地址」與「第 2 階段：用真實門牌反查網頁市招線索」。
現在請你執行「第 3 階段」：根據以下真實門牌與反查線索，精準判讀出每一個門牌目前懸掛的「真實市招店名」，歸納進 5 大美食分類，並為每家店列出 5 道最符合該店型態的招牌菜色，輸出合法 JSON 物件。

【政府認證真實門牌與反查線索】：
{evidence_block}

【嚴格實體對齊與反幻覺規範】：
1. **地址 (`addr`) 必須原封不動使用上方提供的「政府登記真實門牌」**，嚴禁自行編造或修改任何門牌號碼。
2. **店名 (`shop`) 判讀規則**：優先從「門牌反查網頁線索」中萃取出該門牌實際懸掛的餐廳招牌名稱（去除「- 愛食記」、「| Facebook」、「食記」等網站後綴）；若網頁線索無明確招牌，再使用「登記名稱」並去除「有限公司、企業社、商行」等登記字眼還原為市招店名。
3. **JSON 結構嚴格要求**：
   - `areas` 陣列：剛好 9 個「{d}」真實存在的在地商圈、老街、市場、車站或地標名稱（字數 4~8 字）。
   - `shops` 陣列：剛好 100 家店家，嚴格按照以下 5 大分類各 20 家排列：
     * 第 1~20 家：`cat` 為 "人氣小吃"
     * 第 21~40 家：`cat` 為 "台味合菜"
     * 第 41~60 家：`cat` 為 "鍋物燒烤"
     * 第 61~80 家：`cat` 為 "異國美饌"
     * 第 81~100 家：`cat` 為 "咖啡午茶"
   - 每家店欄位：`shop`（反查確認的真實市招店名）、`addr`（上方政府登記真實門牌）、`cat`、`area`（從 `areas` 選一）、`open`（24小時制小數如 11.0）、`close`（如 21.5）、`vip`（false）、`w`（1）、`dishes`（剛好 5 道招牌菜色陣列）。

請直接輸出純淨 JSON 物件，不要任何 Markdown 標記或額外說明文字。
"""

def parse_json_safely(raw_text):
    clean_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.IGNORECASE).strip()
    start_idx = clean_text.find("{")
    end_idx = clean_text.rfind("}")
    if start_idx != -1 and end_idx != -1:
        clean_text = clean_text[start_idx:end_idx + 1]
    return json.loads(clean_text)

def generate_data(c, d):
    gov_records = stage1_fetch_gov_addresses(c, d)
    if not gov_records:
        raise RuntimeError(f"無法從政府開放資料取得 {c}{d} 的門牌紀錄")

    verified_list = stage2_verify_signboard_by_address(c, d, gov_records)
    if len(verified_list) < 20:
        raise RuntimeError(f"{c}{d} 有效門牌反查結果過少（僅 {len(verified_list)} 筆）")

    prompt = build_stage3_prompt(c, d, verified_list)
    print(f"🤖 [第 3 階段] 交由 AI 依確認店名匹配分類與 5 道招牌菜色...")

    for model_name in CANDIDATE_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )
            if not response or not response.text:
                continue
            data = parse_json_safely(response.text)
            if isinstance(data, dict) and "areas" in data and "shops" in data:
                valid_shops = []
                for s in data["shops"]:
                    if not isinstance(s, dict):
                        continue
                    shop_name = str(s.get("shop", "")).strip()
                    addr = str(s.get("addr", "")).strip()
                    if not shop_name or not addr:
                        continue
                    dishes = s.get("dishes", [])
                    if not isinstance(dishes, list):
                        dishes = []
                    while len(dishes) < 5:
                        dishes.append("招牌人氣餐點")
                    s["dishes"] = dishes[:5]
                    valid_shops.append(s)

                if len(valid_shops) >= 60:
                    data["shops"] = valid_shops[:100]
                    print(f"✅ 使用模型 {model_name} 成功完成三階段整合（共 {len(data['shops'])} 家精準店家）！")
                    return data
        except Exception as e:
            print(f"⚠️ 模型 {model_name} 呼叫失敗，切換下一個備援模型：{e}")
            time.sleep(3)

    raise RuntimeError(f"{c}{d} 第 3 階段所有備援模型皆無法產出完整資料")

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

    shops_js = "const shopsV6 = [" + chr(10) + ("," + chr(10)).join([f"  {json.dumps(s, ensure_ascii=False)}" for s in shops]) + chr(10) + "];"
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
            print(f"⏳ 正在以三階段政府門牌反查流水線生成：{c_name} {d}...")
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
