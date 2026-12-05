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

CANDIDATE_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
]

CATEGORIES = ["人氣小吃", "台味合菜", "鍋物燒烤", "異國美饌", "咖啡午茶"]

def get_short_name(d):
    return d if len(d) == 2 else re.sub(r'(區|鄉|鎮|市)$', '', d)

def call_gemini_json(prompt_text, label=""):
    for model_name in CANDIDATE_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt_text,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.3,
                    ),
                )
                raw = response.text.strip()
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
                return json.loads(raw)
            except Exception as e:
                err_str = str(e)
                print(f"⚠️ [{label}] 模型 {model_name} 第 {attempt+1} 次嘗試失敗: {err_str[:160]}")
                if "404" in err_str or "NOT_FOUND" in err_str:
                    break
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    time.sleep(15)
                else:
                    time.sleep(3)
    raise RuntimeError(f"[{label}] 所有模型皆無法取得有效 JSON 資料")

def build_areas_prompt(c, d):
    return f"""你是台灣在地美食地圖資料庫專家。請為「{c}{d}」列出 9 個真實存在的在地商圈、老街、市場、車站或知名地標名稱（每個名稱字數 4~8 字）。
請輸出合法 JSON 物件，格式如下：
{{"areas": ["商圈1", "商圈2", "商圈3", "商圈4", "商圈5", "商圈6", "商圈7", "商圈8", "商圈9"]}}
"""

def build_category_prompt(c, d, cat, areas, existing_names):
    exclude_str = "、".join(existing_names[-30:]) if existing_names else "無"
    return f"""你是台灣在地美食地圖資料庫專家。請為「{c}{d}」的「{cat}」分類，精選 20 家真實存在且仍在營業的餐廳或美食店家。

【嚴格規範】：
1. 嚴禁虛構店名（禁止出現「無名、路邊攤、某路傳統XX」等拼湊假店名），每家都必須是 Google 地圖上真實登記的店家或連鎖門市。
2. 不可與已收錄店家重複（排除：{exclude_str}）。
3. 每家店必須包含以下欄位：
   - `shop`：真實店名
   - `addr`：位於「{c}{d}」的真實完整街道地址（必須包含路名與門牌號碼，例如「{c}{d}XX路XX號」）
   - `cat`：固定填寫 "{cat}"
   - `area`：從以下 9 個商圈中擇一填入：{json.dumps(areas, ensure_ascii=False)}
   - `open`：營業開始時間（24小時制小數，例如 11.0）
   - `close`：營業結束時間（24小時制小數，例如 21.5）
   - `vip`：false
   - `w`：1
   - `dishes`：剛好 5 道該店招牌菜色或飲品陣列

請輸出合法 JSON 物件，格式如下：
{{"shops": [ ...共 20 家... ]}}
"""

def generate_data(c, d):
    print(f"🔍 正在取得「{c}{d}」的 9 大在地商圈...")
    area_res = call_gemini_json(build_areas_prompt(c, d), label=f"{c}{d}-商圈")
    areas = area_res.get("areas", [])
    if len(areas) < 9:
        areas = (areas + [f"{get_short_name(d)}美食圈"] * 9)[:9]

    all_shops = []
    seen_names = set()

    for cat in CATEGORIES:
        print(f"🍽️ 正在生成「{c}{d} - {cat}」20 家真實店家...")
        cat_res = call_gemini_json(
            build_category_prompt(c, d, cat, areas, list(seen_names)),
            label=f"{c}{d}-{cat}"
        )
        raw_shops = cat_res.get("shops", [])
        valid_cat_shops = []
        for s in raw_shops:
            name = str(s.get("shop", "")).strip()
            addr = str(s.get("addr", "")).strip()
            if not name or "無名" in name or name in seen_names:
                continue
            if not addr:
                addr = f"{c}{d}"
            elif not addr.startswith(c):
                addr = f"{c}{d}{addr}" if not addr.startswith(d) else f"{c}{addr}"
            dishes = s.get("dishes", [])
            if not isinstance(dishes, list) or len(dishes) == 0:
                dishes = ["招牌特餐", "人氣主食", "經典小菜", "主廚推薦", "特製飲品"]
            dishes = (dishes + ["招牌推薦"] * 5)[:5]

            cleaned = {
                "shop": name,
                "addr": addr,
                "cat": cat,
                "area": s.get("area") if s.get("area") in areas else areas[0],
                "open": float(s.get("open", 11.0)),
                "close": float(s.get("close", 21.0)),
                "vip": False,
                "w": 1,
                "dishes": dishes,
            }
            seen_names.add(name)
            valid_cat_shops.append(cleaned)
            if len(valid_cat_shops) >= 20:
                break

        if len(valid_cat_shops) < 10:
            raise ValueError(f"{c}{d} 的 {cat} 有效店家不足（僅 {len(valid_cat_shops)} 家）")

        all_shops.extend(valid_cat_shops)
        time.sleep(4)

    return {"areas": areas[:9], "shops": all_shops}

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
    shops_lines = [f"  {json.dumps(s, ensure_ascii=False)}" for s in shops]
    shops_js = "const shopsV6 = [" + nl + ("," + nl).join(shops_lines) + nl + "];"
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
            print(f"⏳ 正在以純文字高精準模式生成：{c_name} {d}...")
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
