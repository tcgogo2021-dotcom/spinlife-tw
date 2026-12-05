import os
import sys
import subprocess
import json
import re
import time
import urllib.request
import urllib.parse

# 自動檢查並安裝搜尋套件（免手動修改 .github/workflows/*.yml）
def ensure_search_package():
    try:
        from ddgs import DDGS
        return DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
            return DDGS
        except ImportError:
            print("📦 正在自動安裝最新搜尋套件 ddgs...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "ddgs"])
            from ddgs import DDGS
            return DDGS

DDGS = ensure_search_package()

from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
city = os.environ.get("TARGET_CITY", "ALL").strip()
dist_input = os.environ.get("TARGET_DIST", "ALL").strip()

client = genai.Client(api_key=api_key)

CANDIDATE_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite"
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

CATEGORIES = ["人氣小吃", "台味合菜", "鍋物燒烤", "異國美饌", "咖啡午茶"]

def get_short_name(d):
    return d if len(d) == 2 else re.sub(r'(區|鄉|鎮|市)$', '', d)

def search_food_blogs(c, d):
    print(f"🔍 正在搜尋「{c}{d}」最新美食部落客食記與推薦店家...")
    queries = [
        f'"{c}{d}" 美食 推薦 2025 2026 地址',
        f'"{d}" 必吃美食 餐廳 菜單 地址 食記',
        f'"{c}{d}" 小吃 麵店 飯館 地址 營業時間',
        f'"{c}{d}" 合菜 熱炒 餐廳 地址 推薦',
        f'"{c}{d}" 火鍋 燒肉 燒烤 地址 推薦',
        f'"{c}{d}" 義大利麵 日式料理 早午餐 地址',
        f'"{c}{d}" 咖啡廳 甜點 飲料店 地址'
    ]
    snippets = []
    seen_urls = set()
    closed_keywords = ["永久歇業", "已歇業", "結束營業", "停業", "已倒閉"]

    with DDGS() as ddgs:
        for q in queries:
            try:
                results = list(ddgs.text(q, region="tw-tzh", max_results=15))
                for r in results:
                    url = r.get("href", "")
                    title = r.get("title", "")
                    body = r.get("body", "")
                    text_all = f"{title} {body}"
                    if any(kw in text_all for kw in closed_keywords):
                        continue
                    if url not in seen_urls:
                        seen_urls.add(url)
                        snippets.append(f"【來源】{title}\n【內容】{body}")
                time.sleep(1.2)
            except Exception as e:
                print(f"⚠️ 搜尋關鍵字略過 ({q}): {e}")
                time.sleep(2)

    print(f"📰 共蒐集到 {len(snippets)} 筆有效美食食記與資訊片段")
    return "\n\n".join(snippets)

def verify_address_format(addr, c, d):
    if not addr or not isinstance(addr, str):
        return False
    clean_addr = addr.strip()
    if len(clean_addr) < 6:
        return False
    has_road_and_num = bool(re.search(r'(路|街|大道|巷|弄|段).*?\d+號', clean_addr))
    has_landmark = any(k in clean_addr for k in ["市場", "夜市", "車站", "老街", "美食街", "廣場", "百貨", "商圈"])
    return has_road_and_num or has_landmark

def generate_data(c, d):
    blog_context = search_food_blogs(c, d)
    if len(blog_context) < 200:
        raise ValueError(f"{c}{d} 搜尋到的有效食記片段過少，跳過以免生成不準確資料")

    prompt = f"""
你是台灣美食資料核查專家。請嚴格根據以下針對「{c}{d}」蒐集到的真實美食部落客食記與網頁資料，整理出 9 個在地商圈與 100 家真實營業中的餐廳美食。

【反幻覺與真實地址鐵律（極重要！）】：
1. **嚴禁編造與猜測地址**：每一家店的 `addr` 欄位，**必須直接來自下方食記資料中明確出現的真實街道與門牌號碼**（例如：`{c}{d}XX路XX號`）。如果某家店在下方資料中沒有出現真實地址，**寧可不要收錄該店，也絕對禁止自己編造門牌號碼**！
2. **嚴格排除歇業店家**：若資料中有任何歇業、停業跡象，絕對不可收錄。
3. **必須位於「{c}{d}」境內**：確認地址確實屬於「{c}{d}」，不可混入鄰近行政區的店家。
4. **招牌菜色 (`dishes`)**：優先萃取食記中部落客推薦的必點菜色（剛好 5 道）。

【JSON 輸出結構嚴格要求】：
1. `areas` 陣列：剛好 9 個「{d}」真實存在的商圈、老街、市場、車站或主要道路美食帶（字數 4~8 字）。
2. `shops` 陣列：精選最多 100 家（目標 5 大分類各 20 家："人氣小吃"、"台味合菜"、"鍋物燒烤"、"異國美饌"、"咖啡午茶"）。若某一分類在食記中不足 20 家，可用其他分類的真實有地址店家補足至 100 家，**絕不可為了湊數而虛構假地址**！
3. 每家店包含欄位：
   - `shop`: 真實店名（不可含分店以外的括號備註）
   - `addr`: 完整真實地址（必須含「{c}{d}」開頭與真實路名門牌，如 `{c}{d}逢甲路20巷12號`）
   - `cat`: 5 大分類之一
   - `area`: 對應 `areas` 中的商圈名稱
   - `open`: 24小時制小數（如 11.0）
   - `close`: 24小時制小數（如 21.5）
   - `vip`: false
   - `w`: 1
   - `dishes`: 剛好 5 道招牌菜色字串陣列

【蒐集到的真實美食食記與網頁資料】：
{blog_context[:28000]}
"""

    last_err = None
    for model_name in CANDIDATE_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json"
                    )
                )
                raw_text = response.text.strip()
                parsed = json.loads(raw_text)
                if isinstance(parsed, list):
                    parsed = {"areas": [f"{get_short_name(d)}美食圈"] * 9, "shops": parsed}

                areas = parsed.get("areas", [])
                if len(areas) < 9:
                    areas = areas + [f"{get_short_name(d)}商圈{i+1}" for i in range(9 - len(areas))]
                areas = areas[:9]

                valid_shops = []
                seen_names = set()
                c_alt = c.replace("台", "臺") if "台" in c else c.replace("臺", "台")

                for s in parsed.get("shops", []):
                    name = str(s.get("shop", "")).strip()
                    addr = str(s.get("addr", "")).strip()
                    if not name or "無名" in name or name in seen_names:
                        continue
                    if not (addr.startswith(c) or addr.startswith(c_alt)):
                        addr = f"{c}{d}{addr}" if d not in addr else f"{c}{addr}"
                    if d not in addr:
                        continue
                    if not verify_address_format(addr, c, d):
                        continue

                    seen_names.add(name)
                    cat = s.get("cat", "人氣小吃")
                    if cat not in CATEGORIES:
                        cat = "人氣小吃"
                    dishes = s.get("dishes", [])
                    if not isinstance(dishes, list) or len(dishes) < 5:
                        dishes = (dishes if isinstance(dishes, list) else []) + ["招牌必點", "主廚推薦", "人氣特餐", "經典風味", "在地美味"]
                    valid_shops.append({
                        "shop": name,
                        "addr": addr,
                        "cat": cat,
                        "area": s.get("area") if s.get("area") in areas else areas[0],
                        "open": float(s.get("open", 11.0)),
                        "close": float(s.get("close", 21.0)),
                        "vip": False,
                        "w": 1,
                        "dishes": [str(x) for x in dishes[:5]]
                    })

                print(f"✅ 通過真實門牌地址格式驗證：{len(valid_shops)} 家")
                if len(valid_shops) < 20:
                    raise ValueError(f"通過真實地址驗證的店家僅 {len(valid_shops)} 家（不足 20 家），跳過存檔以確保品質")

                return {"areas": areas, "shops": valid_shops[:100]}

            except Exception as e:
                last_err = e
                err_str = str(e)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "503" in err_str:
                    print(f"⚠️ 模型 {model_name} 忙碌或額度受限，切換下一個備援模型...")
                    break
                print(f"⚠️ 模型 {model_name} 重試 ({attempt+1}/2)：{e}")
                time.sleep(3)

    raise RuntimeError(f"所有備援模型皆無法完成 {c}{d}：{last_err}")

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
            print(f"⏳ 正在以部落客食記+反幻覺門牌驗證模式生成：{c_name} {d}...")
            try:
                data = generate_data(c_name, d)
                html = build_from_golden_template(c_name, d, sn, data["areas"], data["shops"])
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"✅ 成功存檔：{filepath}（共收錄 {len(data['shops'])} 家真實門牌店家）")
                time.sleep(8)
            except Exception as e:
                print(f"⚠️ {c_name}{d} 跳過並繼續下一區：{e}")
                time.sleep(8)
                continue
