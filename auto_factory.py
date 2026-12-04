import os
import json
import re
import time
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
city = os.environ.get("TARGET_CITY", "ALL").strip()
dist_input = os.environ.get("TARGET_DIST", "ALL").strip()

client = genai.Client(api_key=api_key)

# 官方最新替代模型（解決 gemini-2.5-flash 退役 404 錯誤）
MODEL_NAME = "gemini-3.5-flash-lite"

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

def clean_and_parse_json(raw_text):
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
        raise ValueError("回傳內容中找不到合法的 JSON 物件")
    json_str = text[start_idx:end_idx + 1]
    json_str = re.sub(r",\s*([\]}])", r"\1", json_str)
    return json.loads(json_str)

def build_areas_prompt(c, d):
    return f"""
請使用 Google 搜尋查詢「{c}{d}」的地理商圈與美食聚落，列出剛好 9 個「{d}」真實存在的在地商圈、老街、市場、車站或知名地標名稱（每個名稱字數 4~8 字）。
請直接輸出純淨 JSON 物件，格式如下，不要有任何 Markdown 標記或額外文字：
{{"areas": ["商圈1", "商圈2", "商圈3", "商圈4", "商圈5", "商圈6", "商圈7", "商圈8", "商圈9"]}}
"""

def build_category_prompt(c, d, cat, areas, existing_shops):
    exclude_str = "、".join(existing_shops) if existing_shops else "無"
    return f"""
你是台灣在地美食地圖資料庫專家。請立即使用 Google 搜尋查詢 2026 年最新資訊，為「{c}{d}」精選 20 家分類屬於【{cat}】且目前「確實仍在營業中」的真實餐廳與美食店家。

【極重要商業真實性與 Google 地圖精準定位規範】：
1. **必須即時聯網核對 2026 年營業狀態**：僅收錄 Google 地圖上顯示「營業中」、近期仍有最新顧客評論的店家；**嚴格排除任何已永久歇業、停業、搬遷或倒閉的店家**。
2. **嚴禁虛構與拼湊**：絕對禁止出現「無名、路邊攤、某路傳統XX」等拼湊假店名，每家店都必須是 Google 地圖上真實登記的完整店名（若有分店請寫出分店名，例如：八方雲集 桃園中正店）。
3. **強制填寫 Google 地圖完整門牌地址 (`addr`)**：每家店的 `addr` 欄位必須包含「{c}{d}」＋「真實路名與門牌號碼」（例如：{c}{d}中正路123號），讓使用者點擊導航時 100% 精準定位。
4. **偏鄉小鎮真實性原則**：若「{c}{d}」當地獨立名店不足 20 家，請優先收錄該鄉鎮真實存在的連鎖餐飲門市（如八方雲集、三媽臭臭鍋、五十嵐、清心福全、路易莎咖啡、星巴克、麥當勞、肯德基、摩斯漢堡、必勝客、達美樂、悟饕池上飯包、正忠排骨飯、四海遊龍、鮮茶道、迷客夏、CoCo都可、7-ELEVEN 特色門市等）以及老街／車站／市場周邊真實營業老店。
5. **不可與已收錄店家重複**：請避開以下已收錄的店名：{exclude_str}

【JSON 結構嚴格要求】：
請直接輸出合法純淨 JSON 物件（最外層為 {{ }} 物件，不可有 Markdown 標記），包含 `shops` 陣列（剛好 20 家）：
- `shop`：Google 地圖真實登記店名
- `addr`：完整真實門牌地址（必須以「{c}{d}」開頭，含路名與門牌號）
- `cat`：固定填寫 "{cat}"
- `area`：從 {json.dumps(areas, ensure_ascii=False)} 中選擇最接近該店位置的 1 個商圈名稱
- `open`：開始營業時間（24小時制小數，如 11.0；24小時營業填 0.0）
- `close`：結束營業時間（24小時制小數，如 21.5；跨夜凌晨 1 點填 25.0；24小時營業填 24.0）
- `vip`：固定填寫 false
- `w`：固定填寫 1
- `dishes`：該店真實存在的 5 道招牌菜色或飲品陣列（剛好 5 項）
"""

def fetch_json_with_retry(prompt, label, max_retries=3):
    for attempt in range(1, max_retries + 1):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[{"google_search": {}}],
                    temperature=0.1,
                ),
            )
            if not response.text:
                raise ValueError("API 回傳內容為空")
            return clean_and_parse_json(response.text)
        except Exception as e:
            print(f"⚠️ [{label}] 第 {attempt} 次 API 呼叫或解析失敗：{e}")
            if attempt < max_retries:
                time.sleep(5 * attempt)
    raise RuntimeError(f"[{label}] 連續 {max_retries} 次無法取得足夠的真實店家資料")

def generate_data(c, d):
    print(f"🔍 正在聯網核對「{c}{d}」的 9 大在地商圈...")
    areas_data = fetch_json_with_retry(build_areas_prompt(c, d), f"{c}{d}-商圈")
    areas = areas_data.get("areas", [])
    if len(areas) < 9:
        raise ValueError(f"商圈數量不足 9 個：{areas}")
    areas = areas[:9]

    all_shops = []
    seen_names = set()

    for cat in CATEGORIES:
        print(f"🔍 正在聯網核對「{c}{d}」-【{cat}】最新營業店家...")
        valid_cat_shops = []

        for attempt in range(1, 4):
            prompt = build_category_prompt(c, d, cat, areas, list(seen_names))
            cat_data = fetch_json_with_retry(prompt, f"{cat}-第{attempt}輪")
            raw_shops = cat_data.get("shops", [])

            for s in raw_shops:
                name = str(s.get("shop", "")).strip()
                addr = str(s.get("addr", "")).strip()

                if not name or "無名" in name or name in seen_names:
                    continue
                if not addr or len(addr) < 6:
                    continue

                if not addr.startswith(c):
                    addr = f"{c}{d}{addr}" if not addr.startswith(d) else f"{c}{addr}"

                dishes = s.get("dishes", [])
                if not isinstance(dishes, list) or len(dishes) < 5:
                    dishes = (dishes if isinstance(dishes, list) else []) + ["招牌餐點", "人氣推薦", "主廚特餐", "經典風味", "在地必點"]

                area_val = str(s.get("area", "")).strip()
                if area_val not in areas:
                    area_val = areas[0]

                clean_shop = {
                    "shop": name,
                    "addr": addr,
                    "cat": cat,
                    "area": area_val,
                    "open": float(s.get("open", 11.0)),
                    "close": float(s.get("close", 21.0)),
                    "vip": False,
                    "w": 1,
                    "dishes": [str(x).strip() for x in dishes[:5]]
                }
                seen_names.add(name)
                valid_cat_shops.append(clean_shop)

                if len(valid_cat_shops) == 20:
                    break

            if len(valid_cat_shops) == 20:
                break
            print(f"⏳ 【{cat}】目前取得 {len(valid_cat_shops)}/20 家有效店家，自動補抓剩餘名額...")
            time.sleep(3)

        if len(valid_cat_shops) < 20:
            raise RuntimeError(f"【{cat}】僅取得 {len(valid_cat_shops)} 家有效店家，未達 20 家標準")

        all_shops.extend(valid_cat_shops)
        print(f"✅ 【{cat}】20 家最新店家核對完成（累計 {len(all_shops)}/100 家）")
        time.sleep(2)

    return {"areas": areas, "shops": all_shops}

def build_from_golden_template(c, d, sn, areas, shops):
    tpl_path = os.path.join("SpinLife 轉生活", "01_食_每日美味館", "台中市", "北屯區", "北屯百大美食拉霸機.html")
    with open(tpl_path, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. 替換 9 個在地商圈名稱（精準對應北屯樣板的 9 個席位釋出標題）
    old_areas = [
        "崇德路美食圈", "昌平路商圈", "水湳市場周邊", "松竹車站商圈",
        "大坑風景區", "東山路美食帶", "北屯一點利市場", "洲際棒球場周邊", "四張犁夜市商圈"
    ]
    for i in range(min(9, len(areas))):
        html = html.replace(f'<div class="ad-title">{old_areas[i]}</div>', f'<div class="ad-title">{areas[i]}</div>')

    # 2. 替換完整 100 家餐廳資料（含真實地址 addr）
    shops_js = "const shopsV6 = [\n" + ",\n".join([f"  {json.dumps(s, ensure_ascii=False)}" for s in shops]) + "\n];"
    html = re.sub(r"const shopsV6 = \[[\s\S]*?\];", lambda _: shops_js, html, count=1)

    # 3. 升級導航搜尋參數：優先使用「真實地址 addr + 店名」，讓 Google 地圖 100% 精準定位
    html = html.replace(
        "encodeURIComponent(`台中市北屯區 ${chosen.shop}`)",
        "encodeURIComponent((chosen.addr ? chosen.addr + ' ' : '台中市北屯區 ') + chosen.shop)"
    )

    # 4. 替換縣市、行政區與按鈕簡稱（完全保留北屯樣板的版面與防縮寫地圖語法）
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
            print(f"⏳ 正在以商業級高精準模式生成：{c_name} {d}...")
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
