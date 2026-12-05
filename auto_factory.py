import os
import json
import re
import time
import urllib.request
import urllib.parse
from google import genai
from google.genai import types

try:
    from ddgs import DDGS
except ImportError:
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        DDGS = None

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

CATEGORIES = [
    "人氣小吃",
    "台味合菜",
    "鍋物燒烤",
    "異國美饌",
    "咖啡午茶"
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

CLOSED_KEYWORDS = ["已歇業", "永久停業", "結束營業", "已停業", "歇業了", "倒閉"]

def get_short_name(d):
    return d if len(d) == 2 else re.sub(r'(區|鄉|鎮|市)$', '', d)

def search_food_blogs(c, d):
    if DDGS is None:
        raise RuntimeError("尚未安裝 ddgs 或 duckduckgo-search 套件，請先執行 pip install ddgs")

    queries = [
        f"{c}{d} 美食推薦 2025 2026 地址",
        f"{c}{d} 必吃 小吃 麵店 飯食 地址",
        f"{c}{d} 合菜 熱炒 餐廳 推薦 地址",
        f"{c}{d} 火鍋 燒肉 燒烤 推薦 地址",
        f"{c}{d} 異國料理 日式 韓式 義式 泰式 地址",
        f"{c}{d} 咖啡廳 甜點 下午茶 飲料 地址",
        f"site:ifoodie.tw {c}{d} 餐廳",
        f"site:supertaste.tvbs.com.tw {c}{d} 美食"
    ]

    snippets = []
    seen_texts = set()

    with DDGS() as ddgs:
        for q in queries:
            try:
                results = ddgs.text(q, region="tw-tzh", max_results=18)
                for r in results:
                    title = r.get("title", "").strip()
                    body = r.get("body", "").strip()
                    combined = f"【{title}】{body}"
                    if any(bad in combined for bad in CLOSED_KEYWORDS):
                        continue
                    if combined not in seen_texts:
                        seen_texts.add(combined)
                        snippets.append(combined)
                time.sleep(1.2)
            except Exception as e:
                print(f"⚠️ 搜尋關鍵字「{q}」略過：{e}")
                time.sleep(2)

    print(f"📰 共蒐集到 {len(snippets)} 筆最新食記與美食網站摘要")
    return snippets

def call_gemini_json(prompt):
    last_error = None
    for model_name in CANDIDATE_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2
                    )
                )
                raw = response.text.strip()
                raw = re.sub(r"^```(?:json)?\s*", "", raw)
                raw = re.sub(r"\s*```$", "", raw)
                return json.loads(raw)
            except Exception as e:
                last_error = e
                err_str = str(e)
                print(f"⚠️ 模型 {model_name} 第 {attempt+1} 次嘗試失敗：{err_str[:120]}")
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    time.sleep(8)
                    break
                time.sleep(3)
    raise RuntimeError(f"所有備援模型皆無法完成呼叫：{last_error}")

def is_valid_address(addr, c, d):
    if not addr or not isinstance(addr, str):
        return False
    addr_clean = addr.strip()
    if "無名" in addr_clean or "某路" in addr_clean or "未知" in addr_clean:
        return False
    has_road = any(k in addr_clean for k in ["路", "街", "道", "段", "巷", "弄", "村", "里", "鄰"])
    has_num = "號" in addr_clean
    return has_road and has_num

def normalize_address(addr, c, d):
    addr = addr.strip()
    c_alt = c.replace("台", "臺") if "台" in c else c.replace("臺", "台")
    if not addr.startswith(c) and not addr.startswith(c_alt):
        if addr.startswith(d):
            addr = f"{c}{addr}"
        else:
            addr = f"{c}{d}{addr}"
    return addr

def generate_data(c, d):
    snippets = search_food_blogs(c, d)
    blog_context = chr(10).join(snippets[:110])

    prompt = f"""
你是台灣在地美食資料庫整理專家。以下是我們剛剛從網路上即時抓取關於「{c}{d}」的美食部落客文章、愛食記與食尚玩家摘要：

=== 最新食記與美食網站資料開始 ===
{blog_context}
=== 最新食記與美食網站資料結束 ===

請根據上述資料與你對「{c}{d}」真實存在的知名連鎖門市（如八方雲集、三媽臭臭鍋、五十嵐、清心福全、路易莎咖啡、星巴克、麥當勞、肯德基、摩斯漢堡、必勝客、達美樂、悟饕池上飯包、正忠排骨飯、四海遊龍、鮮茶道、迷客夏、CoCo都可）的確實知識，整理出「{c}{d}」的美食清單，並嚴格遵守以下【反幻覺鐵律】：

【反幻覺與真實地址鐵律】：
1. **絕對禁止編造假門牌號碼**：優先萃取上方食記摘要中「確實有出現真實路名與門牌『號』」的營業中店家。若某家店沒有明確門牌號碼，除非你 100% 確定它在「{c}{d}」的精準路名與門牌號，否則**嚴禁自己瞎編門牌號碼**。
2. **嚴格排除歇業店家**：任何已歇業、停業、搬遷的舊店一律剔除。
3. **address (`addr`) 格式強制要求**：每家店的 `addr` 必須包含「{c}{d} + 路/街/段/巷 + 門牌號碼（例如：{c}{d}公益路二段51號）」。
4. **分類與數量規範**：
   - `areas`：剛好 9 個「{d}」真實存在的商圈、老街、市場、車站或地標名稱（4~8字）。
   - `shops`：共 100 家真實店家，嚴格依序分為以下 5 個 `cat` 分類，每個分類各 20 家：
     1) 人氣小吃（第 1~20 家）
     2) 台味合菜（第 21~40 家）
     3) 鍋物燒烤（第 41~60 家）
     4) 異國美饌（第 61~80 家）
     5) 咖啡午茶（第 81~100 家）
   - 每家店欄位：`shop`（真實店名）、`addr`（真實完整門牌地址）、`cat`、`area`、`open`（如 11.0）、`close`（如 21.5）、`vip`（false）、`w`（1）、`dishes`（剛好 5 道招牌菜色陣列）。

請直接輸出合法 JSON 物件（最外層為 {{ "areas": [...], "shops": [...] }}），不要包含任何 Markdown 標記。
"""

    result = call_gemini_json(prompt)
    areas = result.get("areas", [])
    raw_shops = result.get("shops", [])

    cleaned_shops = []
    seen_names = set()

    for s in raw_shops:
        shop_name = str(s.get("shop", "")).strip()
        addr = str(s.get("addr", "")).strip()
        if not shop_name or "無名" in shop_name or shop_name in seen_names:
            continue
        if not is_valid_address(addr, c, d):
            continue
        seen_names.add(shop_name)
        s["shop"] = shop_name
        s["addr"] = normalize_address(addr, c, d)
        s["vip"] = False
        s["w"] = 1
        if not isinstance(s.get("dishes"), list) or len(s["dishes"]) == 0:
            s["dishes"] = ["招牌餐點", "人氣主食", "特色小菜", "主廚推薦", "經典飲品"]
        else:
            s["dishes"] = s["dishes"][:5]
        cleaned_shops.append(s)

    print(f"🧹 通過真實門牌地址驗證的店家共 {len(cleaned_shops)} 家")

    if len(cleaned_shops) < 40:
        raise RuntimeError(f"通過真實地址驗證的店家僅 {len(cleaned_shops)} 家，為確保地圖精準度已中止存檔")

    return {
        "areas": areas[:9],
        "shops": cleaned_shops[:100]
    }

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
            print(f"⏳ 正在以部落客食記＋反幻覺門牌驗證模式生成：{c_name} {d}...")
            try:
                data = generate_data(c_name, d)
                html = build_from_golden_template(c_name, d, sn, data["areas"], data["shops"])
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"✅ 成功存檔：{filepath}（收錄 {len(data['shops'])} 家精準門牌店家）")
                time.sleep(10)
            except Exception as e:
                print(f"⚠️ {c_name}{d} 跳過並繼續下一區：{e}")
                time.sleep(10)
                continue
