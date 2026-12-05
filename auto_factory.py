import os
import json
import re
import time
import urllib.request
import urllib.parse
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

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
    "https://overpass.nchc.org.tw/api/interpreter"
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

def get_district_coords(c, d):
    c_alt = c.replace("台", "臺")
    queries = [f"{c_alt}{d}, 台灣", f"{d}, {c_alt}, Taiwan"]
    headers = {"User-Agent": "SpinLifeFoodFactory/2.0 (contact@spinlife.tw)"}
    for q in queries:
        try:
            url = f"https://nominatim.openstreetmap.org/search?q={urllib.parse.quote(q)}&format=json&limit=1"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                if res:
                    return float(res[0]["lat"]), float(res[0]["lon"])
        except Exception:
            continue
    return None, None

def fetch_osm_restaurants(c, d):
    print(f"📖 正在定位「{c}{d}」中心座標以進行極速半徑搜尋...")
    lat, lon = get_district_coords(c, d)
    if lat and lon:
        print(f"📍 取得中心座標：({lat:.4f}, {lon:.4f})，開始輪詢多鏡像伺服器...")
        query = f"""
        [out:json][timeout:15];
        (
          node(around:4500,{lat},{lon})["amenity"~"restaurant|fast_food|cafe|food_court|ice_cream|pub|bar|bakery"];
          way(around:4500,{lat},{lon})["amenity"~"restaurant|fast_food|cafe|food_court|ice_cream|pub|bar|bakery"];
          node(around:4500,{lat},{lon})["shop"~"bakery|coffee|tea|beverages|pastry"];
        );
        out center 250;
        """
    else:
        print(f"⚠️ 無法取得精準座標，改用行政區名稱輪詢多鏡像伺服器...")
        c_alt = c.replace("台", "臺")
        query = f"""
        [out:json][timeout:18];
        area["name"~"{c}|{c_alt}"]->.city;
        area["name"="{d}"](area.city)->.dist;
        (
          node(area.dist)["amenity"~"restaurant|fast_food|cafe|food_court|ice_cream|bakery"];
          way(area.dist)["amenity"~"restaurant|fast_food|cafe|food_court|ice_cream|bakery"];
        );
        out center 250;
        """

    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "SpinLifeFoodFactory/2.0 (contact@spinlife.tw)"
    }
    data_encoded = urllib.parse.urlencode({"data": query}).encode("utf-8")

    for mirror in OVERPASS_MIRRORS:
        try:
            print(f"🔄 嘗試連線鏡像節點：{mirror}")
            req = urllib.request.Request(mirror, data=data_encoded, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                elements = raw.get("elements", [])
                shops = []
                seen = set()
                for el in elements:
                    tags = el.get("tags", {})
                    name = tags.get("name") or tags.get("name:zh") or tags.get("brand")
                    if not name or name in seen:
                        continue
                    seen.add(name)

                    street = tags.get("addr:street", "")
                    housenumber = tags.get("addr:housenumber", "")
                    full_addr = tags.get("addr:full", "")
                    if street:
                        addr = f"{c}{d}{street}{housenumber}號" if housenumber and not housenumber.endswith("號") else f"{c}{d}{street}{housenumber}"
                    elif full_addr:
                        addr = full_addr if c[:2] in full_addr else f"{c}{d}{full_addr}"
                    else:
                        addr = f"{c}{d}"

                    amenity = tags.get("amenity", "") or tags.get("shop", "")
                    cuisine = tags.get("cuisine", "")
                    shops.append({
                        "name": name.strip(),
                        "addr": addr.strip(),
                        "type": f"{amenity} {cuisine}".strip()
                    })
                if len(shops) > 0:
                    print(f"✅ 成功從鏡像伺服器取得 {len(shops)} 筆真實登記餐飲店家！")
                    return shops
                else:
                    print(f"⚠️ 此鏡像回傳 0 筆資料，切換下一個鏡像...")
        except Exception as e:
            print(f"⚠️ 鏡像連線失敗 ({mirror})：{e}")
            time.sleep(1)

    print("❌ 所有鏡像伺服器皆暫時無法取得資料，將啟動在地連鎖與地標保底模式。")
    return []

def clean_json_text(text):
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1:
        text = text[start:end+1]
    return text

def call_gemini_json(prompt):
    for model_name in CANDIDATE_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2
                )
            )
            parsed = json.loads(clean_json_text(response.text))
            if isinstance(parsed, dict) and "areas" in parsed and "shops" in parsed:
                return parsed
        except Exception as e:
            print(f"⚠️ 模型 {model_name} 呼叫失敗，切換下一個備援模型：{e}")
            time.sleep(2)
    raise RuntimeError("所有備援模型皆無法成功回應 JSON")

def generate_data(c, d):
    osm_shops = fetch_osm_restaurants(c, d)
    osm_summary = json.dumps(osm_shops[:180], ensure_ascii=False)

    prompt = f"""
你是台灣在地美食地圖資料整理專家。請根據以下從 OpenStreetMap 真實地圖資料庫撈取的「{c}{d}」餐廳清單，整理並輸出一個合法的 JSON 物件。

【OpenStreetMap 真實地圖原始資料】：
{osm_summary}

【極重要真實性與整理規範】：
1. **優先 100% 採用上述真實清單店家**：只要上述原始資料中有真實店名，必須優先選入，不可擅自竄改店名；若原始資料中已有明確路名門牌（`addr`），請完整保留；若僅有 `{c}{d}`，請根據該店位於「{c}{d}」的實際位置補上真實路名。
2. **不足 100 家時的補齊原則**：若上述清單不足 100 家，請僅補入「{c}{d}」當地真實存在的連鎖餐飲門市（如八方雲集、三媽臭臭鍋、五十嵐、清心福全、路易莎咖啡、星巴克、麥當勞、肯德基、摩斯漢堡、必勝客、達美樂、悟饕池上飯包、正忠排骨飯、四海遊龍、鮮茶道、迷客夏、CoCo都可）及當地著名老街/市場老店，嚴禁虛構不存在的店名。
3. **JSON 結構嚴格要求**：
   - `areas` 陣列：剛好 9 個「{d}」真實存在的在地商圈、老街、市場、車站或景點名稱（字數 4~8 字）。
   - `shops` 陣列：剛好 100 家真實店家，嚴格按照以下 5 大分類各 20 家排列：
     * 第 1~20 家：`cat` 為 "人氣小吃"
     * 第 21~40 家：`cat` 為 "台味合菜"
     * 第 41~60 家：`cat` 為 "鍋物燒烤"
     * 第 61~80 家：`cat` 為 "異國美饌"
     * 第 81~100 家：`cat` 為 "咖啡午茶"
   - 每家店必須包含：`shop`（真實店名）、`addr`（包含「{c}{d}」的完整真實街道地址）、`cat`、`area`（必須屬於 `areas` 之一）、`open`（24小時制小數如 11.0）、`close`（如 21.5）、`vip`（false）、`w`（1）、`dishes`（剛好 5 道符合該店類型的招牌菜色陣列）。

請直接輸出純淨 JSON 物件，不要包含任何 Markdown 標記或額外說明文字。
"""
    data = call_gemini_json(prompt)
    valid_shops = []
    seen_names = set()
    for s in data.get("shops", []):
        name = str(s.get("shop", "")).strip()
        if not name or "無名" in name or name in seen_names:
            continue
        seen_names.add(name)
        addr = str(s.get("addr", "")).strip()
        if c[:2] not in addr:
            addr = f"{c}{d}{addr}"
        s["addr"] = addr
        s["vip"] = False
        s["w"] = 1
        if not isinstance(s.get("dishes"), list) or len(s["dishes"]) == 0:
            s["dishes"] = ["招牌特餐", "人氣主食", "經典小菜", "主廚推薦", "特製飲品"]
        valid_shops.append(s)

    if len(valid_shops) < 20:
        raise ValueError(f"{c}{d} 有效真實店家數量不足（僅 {len(valid_shops)} 家）")

    data["shops"] = valid_shops[:100]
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
            print(f"⏳ 正在以多鏡像極速真實地圖模式生成：{c_name} {d}...")
            try:
                data = generate_data(c_name, d)
                html = build_from_golden_template(c_name, d, sn, data["areas"], data["shops"])
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(html)
                print(f"✅ 成功存檔：{filepath}")
                time.sleep(8)
            except Exception as e:
                print(f"⚠️ {c_name}{d} 跳過並繼續下一區：{e}")
                time.sleep(8)
                continue
