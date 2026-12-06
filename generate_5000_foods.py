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

# 支援免費版的高速模型備援清單（純文字生成，不消耗聯網搜尋額度）
CANDIDATE_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash"
]

# 六大分類與 48 個子主題規劃（每類生成約 850 道，總計超過 5,000 道不重複美食）
CATEGORY_PLANS = {
    "特色小吃": [
        "台灣各地傳統麵食與米粉冬粉", "經典滷肉飯雞肉飯與古早味飯類",
        "夜市炸物鹽酥雞與碳烤串燒小吃", "台灣傳統湯品羹湯與黑白切",
        "各地知名肉圓碗粿米糕與粽子", "煎餅蔥油餅蚵仔煎與鐵板小吃",
        "臭豆腐大腸麵線與潤餅割包", "眷村水餃鍋貼餡餅與麵點"
    ],
    "台味熱炒": [
        "百元熱炒店必點經典快炒肉類", "台式海鮮熱炒三杯與蒜泥料理",
        "客家菜與台菜餐廳經典招牌大菜", "台式藥膳燉湯與暖胃砂鍋料理",
        "炒飯炒麵燴飯與台式蓋飯料理", "辦桌經典手路菜與冷盤料理",
        "下酒菜酥炸與椒鹽熱炒料理", "素食與蔬食台式家常熱炒料理"
    ],
    "鍋物燒烤": [
        "台式麻辣鍋鴛鴦鍋與個人小火鍋", "日式涮涮鍋壽喜燒與昆布鍋物",
        "冬天必吃薑母鴨羊肉爐與砂鍋魚頭", "石頭火鍋酸菜白肉鍋與海鮮鍋",
        "日式和牛燒肉與炭火燒肉單品", "台式居酒屋與炭火串燒烤物",
        "韓式烤五花肉銅盤烤肉與部隊鍋", "泰式酸辣鍋南洋叻沙鍋與異國鍋物"
    ],
    "異國美饌": [
        "日式拉麵烏龍麵與蕎麥麵料理", "日式生魚片握壽司與海鮮丼飯",
        "日式炸豬排咖哩飯與洋食定食", "韓式炸雞石鍋拌飯與韓式湯鍋",
        "義式義大利麵燉飯與窯烤披薩", "美式漢堡牛排炸雞與墨西哥料理",
        "泰式打拋豬綠咖哩與南洋料理", "越式河粉法式麵包與印度咖哩料理"
    ],
    "早午餐輕食": [
        "台式早餐店蛋餅鐵板麵與蘿蔔糕", "傳統中式燒餅油條飯糰與豆漿點心",
        "西式吐司漢堡三明治與貝果料理", "網美早午餐拼盤班尼迪克蛋與歐姆蛋",
        "健康舒肥雞胸餐盒與低卡水煮餐", "清爽沙拉溫沙拉與輕食冷麵捲餅",
        "港式飲茶點心波蘿油與茶餐廳早午餐", "潛艇堡可頌三明治與歐式麵包輕食"
    ],
    "甜點手搖": [
        "台灣手搖飲珍珠奶茶與水果茶飲", "古早味豆花仙草愛玉與粉圓甜湯",
        "夏季刨冰雪花冰與芒果冰品甜點", "紅豆湯燒仙草湯圓與冬季熱甜湯",
        "法式甜點蛋糕塔類與千層蛋糕", "日式抹茶甜點大福銅鑼燒與舒芙蕾",
        "雞蛋糕車輪餅甜甜圈與街頭甜食", "精品咖啡拿鐵與下午茶鬆餅點心"
    ]
}
def fetch_dishes(category, subtopic, count=115):
    prompt = f"""
你是一位精通台灣與各國美食的餐飲專家。
請針對主分類「{category}」底下的子主題「{subtopic}」，列出 {count} 道台灣人日常真實吃得到、具體明確且不重複的美食菜名或飲品名稱。
嚴格規則：
1. 每道名稱長度控制在 2 到 10 個中文字之間，直接寫具體料理名稱（例如：紅燒半筋半肉牛肉麵、炙燒鮭魚親子丼、黑糖珍珠鮮奶），不要包含餐廳店名、不要加編號、不要加括號備註。
2. 必須是真實存在且大眾熟悉的菜色，不可杜撰怪異名稱。
3. 回傳純 JSON 字串陣列格式，例如：["菜名1", "菜名2", ...]
"""
    for model_name in CANDIDATE_MODELS:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.85
                    )
                )
                raw = response.text.strip()
                items = json.loads(raw)
                if isinstance(items, list) and len(items) > 0:
                    return [str(x).strip() for x in items if str(x).strip()]
            except Exception as e:
                err_str = str(e)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    print(f"⚠️ {model_name} 觸發限速，等待 15 秒後切換模型...")
                    time.sleep(15)
                    break
                time.sleep(3)
    return []

if __name__ == "__main__":
    seen_names = set()
    all_foods = []

    for category, subtopics in CATEGORY_PLANS.items():
        cat_count = 0
        print(f"🚀 開始生成分類：{category}...")
        for sub in subtopics:
            dishes = fetch_dishes(category, sub, count=115)
            added = 0
            for d in dishes:
                clean_name = re.sub(r"[\d\.\、\(\)（）\s]+", "", d)
                if 2 <= len(clean_name) <= 12 and clean_name not in seen_names:
                    seen_names.add(clean_name)
                    all_foods.append({"cat": category, "name": clean_name})
                    added += 1
                    cat_count += 1
            print(f"  ✅ [{sub}] 新增 {added} 道（目前總計：{len(all_foods)} 道）")
            time.sleep(4)
        print(f"🎉 分類【{category}】完成，共收錄 {cat_count} 道！\n")

    js_output = "window.SPINLIFE_FOODS = " + json.dumps(all_foods, ensure_ascii=False) + ";\n"
    with open("foods.js", "w", encoding="utf-8") as f:
        f.write(js_output)
    print(f"🏆 大功告成！已成功生成 {len(all_foods)} 道不重複美食至 foods.js！")
