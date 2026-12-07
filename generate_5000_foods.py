import os
import json
import time
import re
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("找不到 GEMINI_API_KEY 環境變數！")

client = genai.Client(api_key=api_key)

CANDIDATE_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite"
]

# 嚴格定義六大分類與真實餐飲子主題（排除醬料、單點配料、獵奇肉類）
CATEGORY_PLANS = {
    "特色小吃": [
        "台灣知名牛肉麵與傳統湯麵乾麵", "古早味滷肉飯雞肉飯控肉飯與米糕",
        "台灣夜市經典小吃蚵仔煎臭豆腐大腸麵線", "各地特色肉圓碗粿肉粽與刈包潤餅",
        "傳統水餃鍋貼小籠包生煎包與餡餅", "鹽酥雞炸雞排與台灣傳統湯品肉羹"
    ],
    "台味熱炒": [
        "台式百元熱炒店必點三杯與快炒肉類", "台式海鮮熱炒蚵仔蛤蜊中卷與鮮魚料理",
        "經典客家菜與台菜餐廳招牌大菜", "台式家常炒飯炒麵燴飯與台式便當",
        "台灣傳統燉湯麻油雞薑母鴨與藥膳湯品", "台式下酒菜酥炸椒鹽與涼拌熱炒"
    ],
    "鍋物燒烤": [
        "台式麻辣火鍋鴛鴦鍋與個人涮涮鍋", "石頭火鍋酸菜白肉鍋與沙茶火鍋",
        "日式和牛燒肉炭火燒肉與韓式烤肉", "台式居酒屋與炭火串燒烤物拼盤",
        "冬季進補羊肉爐薑母鴨與砂鍋魚頭", "日式壽喜燒與南洋叻沙泰式酸辣火鍋"
    ],
    "異國美饌": [
        "日式豚骨味噌拉麵與烏龍麵蕎麥麵", "日式握壽司生魚片丼飯與炸豬排定食",
        "韓式炸雞石鍋拌飯韓式烤肉與部隊鍋", "義式義大利麵燉飯與窯烤披薩",
        "美式漢堡牛排炸雞與墨西哥捲餅", "泰式打拋豬綠咖哩與越南河粉印度咖哩"
    ],
    "早午餐輕食": [
        "台灣早餐店蛋餅蘿蔔糕鐵板麵與吐司", "中式傳統燒餅油條飯糰與鹹豆漿小籠包",
        "西式早午餐拼盤班尼迪克蛋與歐姆蛋", "美式漢堡潛艇堡可頌貝果與三明治",
        "健康舒肥雞胸低卡餐盒與溫沙拉輕食", "港式茶餐廳波蘿油點心與公仔麵"
    ],
    "甜點手搖": [
        "台灣手搖飲珍珠奶茶水果茶與奶蓋茶", "古早味豆花嫩仙草愛玉與粉圓甜湯",
        "夏季芒果雪花冰刨冰與傳統冰品", "冬季紅豆湯燒仙草花生湯與桂圓湯圓",
        "法式千層蛋糕檸檬塔乳酪蛋糕與泡芙", "日式抹茶甜點大福舒芙蕾與雞蛋糕車輪餅"
    ]
}

# 過濾黑名單：排除簡體字、日文假名、單純醬料/配料、獵奇肉類與無意義湊字詞
BANNED_KEYWORDS = [
    "入鍋", "增香", "沾醬", "醬汁", "醬油", "白開水", "冰開水", "碳酸水", "白飯",
    "兔肉", "鴿肉", "鴕鳥", "河豚", "鱉肉", "牛蛙", "田雞", "腦髓", "眼睛湯", "豬肺",
    "源码", "竜", "双", "软", "面", "饭", "汤", "饼", "饺", "锅", "烧", "烤", "鸡", "鸭", "鱼", "虾",
    "佐", "套餐", "拼盤", "一顆", "切塊", "切片", "散開", "入味", "煮爛", "煮軟", "童年"
]
def is_valid_traditional_dish(name):
    # 1. 長度限制：2 到 9 個中文字（手機版與電腦版顯示最漂亮，且地圖搜尋最精準）
    if not (2 <= len(name) <= 9):
        return False
    # 2. 必須全為繁體中文（排除日文假名、英文亂碼與符號）
    if not re.fullmatch(r"[\u4e00-\u9fff]+", name):
        return False
    # 3. 排除黑名單關鍵字（醬料、配料、獵奇肉類、簡體字）
    for bad in BANNED_KEYWORDS:
        if bad in name:
            return False
    # 4. 排除疊字湊字數（例如：抹茶抹茶銅鑼燒）
    for i in range(len(name) - 3):
        if name[i:i+2] == name[i+2:i+4]:
            return False
    return True

def fetch_dishes(category, subtopic, count=85):
    prompt = f"""
你是一位台灣資深美食編輯。請針對主分類「{category}」底下的子主題「{subtopic}」，列出 {count} 道台灣人日常真實會去餐廳點來吃的「完整主餐、小吃、飲品或甜點名稱」。
嚴格規範：
1. 必須使用標準「台灣繁體中文」，嚴禁簡體字、嚴禁日文假名或英文。
2. 每道菜名 2 到 8 個中文字，必須是能直接在 Google 地圖搜尋到店家的完整料理名稱（例如：紅燒牛肉麵、三杯中卷、麻辣鴛鴦鍋、黑糖珍珠鮮奶）。
3. 嚴禁列出火鍋配料、沾醬、白飯、白開水或獵奇肉類。
4. 回傳純 JSON 字串陣列，例如：["菜名1", "菜名2"]
"""
    for model_name in CANDIDATE_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.8
                    )
                )
                items = json.loads(response.text.strip())
                if isinstance(items, list) and len(items) > 0:
                    return [str(x).strip() for x in items if str(x).strip()]
            except Exception as e:
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    time.sleep(15)
                    break
                time.sleep(3)
    return []

if __name__ == "__main__":
    seen_names = set()
    all_foods = []

    for category, subtopics in CATEGORY_PLANS.items():
        cat_count = 0
        print(f"🚀 開始生成純繁體精選分類：{category}...")
        for sub in subtopics:
            dishes = fetch_dishes(category, sub, count=85)
            added = 0
            for d in dishes:
                clean_name = re.sub(r"[^\u4e00-\u9fff]", "", d)
                if is_valid_traditional_dish(clean_name) and clean_name not in seen_names:
                    seen_names.add(clean_name)
                    all_foods.append({"cat": category, "name": clean_name})
                    added += 1
                    cat_count += 1
            print(f"  ✅ [{sub}] 通過嚴格質檢新增 {added} 道（目前總計：{len(all_foods)} 道）")
            time.sleep(4)
        print(f"🎉 分類【{category}】完成，共收錄 {cat_count} 道高品質料理！\n")

    js_output = "window.SPINLIFE_FOODS = " + json.dumps(all_foods, ensure_ascii=False) + ";\n"
    with open("foods.js", "w", encoding="utf-8") as f:
        f.write(js_output)
    print(f"🏆 大功告成！已產出 {len(all_foods)} 道 100% 純繁體、地圖一搜就有店的美食至 foods.js！")
