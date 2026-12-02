import os
import json
import re
import time
from google import genai
from google.genai import types

api_key = os.environ.get("GEMINI_API_KEY")
city = os.environ.get("TARGET_CITY", "桃園市").strip()
dist_input = os.environ.get("TARGET_DIST", "ALL").strip()

client = genai.Client(api_key=api_key)

CITY_DISTRICTS = {
    "桃園市": ["桃園區", "中壢區", "大溪區", "楊梅區", "蘆竹區", "大園區", "龜山區", "八德區", "龍潭區", "平鎮區", "新屋區", "觀音區", "復興區"],
    "台南市": ["中西區", "東區", "南區", "北區", "安平區", "安南區", "永康區", "歸仁區", "新化區", "左鎮區", "玉井區", "楠西區", "南化區", "仁德區", "關廟區", "龍崎區", "官田區", "麻豆區", "佳里區", "西港區", "七股區", "將軍區", "學甲區", "北門區", "新營區", "後壁區", "白河區", "東山區", "六甲區", "下營區", "柳營區", "鹽水區", "善化區", "大內區", "山上區", "新市區", "安定區"],
    "高雄市": ["楠梓區", "左營區", "鼓山區", "三民區", "鹽埕區", "前金區", "新興區", "苓雅區", "前鎮區", "旗津區", "小港區", "鳳山區", "林園區", "大寮區", "大樹區", "大社區", "仁武區", "鳥松區", "岡山區", "橋頭區", "燕巢區", "田寮區", "阿蓮區", "路竹區", "湖內區", "茄萣區", "永安區", "彌陀區", "梓官區", "旗山區", "美濃區", "六龜區", "甲仙區", "杉林區", "內門區", "茂林區", "桃源區", "那瑪夏區"],
    "基隆市": ["仁愛區", "信義區", "中正區", "中山區", "安樂區", "暖暖區", "七堵區"],
    "新竹市": ["東區", "北區", "香山區"],
    "新竹縣": ["竹北市", "竹東鎮", "新埔鎮", "關西鎮", "湖口鄉", "新豐鄉", "芎林鄉", "橫山鄉", "北埔鄉", "寶山鄉", "峨眉鄉", "尖石鄉", "五峰鄉"],
    "苗栗縣": ["苗栗市", "頭份市", "竹南鎮", "後龍鎮", "通霄鎮", "苑裡鎮", "卓蘭鎮", "造橋鄉", "西湖鄉", "頭屋鄉", "公館鄉", "銅鑼鄉", "三義鄉", "大湖鄉", "獅潭鄉", "三灣鄉", "南庄鄉", "泰安鄉"],
    "彰化縣": ["彰化市", "員林市", "和美鎮", "鹿港鎮", "溪湖鎮", "二林鎮", "田中鎮", "北斗鎮", "花壇鄉", "芬園鄉", "大村鄉", "永靖鄉", "伸港鄉", "線西鄉", "福興鄉", "秀水鄉", "埔心鄉", "埔鹽鄉", "大城鄉", "芳苑鄉", "竹塘鄉", "社頭鄉", "二水鄉", "田尾鄉", "埤頭鄉", "溪州鄉"],
    "南投縣": ["南投市", "埔里鎮", "草屯鎮", "竹山鎮", "集集鎮", "名間鄉", "鹿谷鄉", "中寮鄉", "魚池鄉", "國姓鄉", "水里鄉", "信義鄉", "仁愛鄉"],
    "雲林縣": ["斗六市", "斗南鎮", "虎尾鎮", "西螺鎮", "土庫鎮", "北港鎮", "古坑鄉", "大埤鄉", "莿桐鄉", "林內鄉", "二崙鄉", "崙背鄉", "麥寮鄉", "東勢鄉", "褒忠鄉", "臺西鄉", "元長鄉", "四湖鄉", "口湖鄉", "水林鄉"],
    "嘉義市": ["東區", "西區"],
    "嘉義縣": ["太保市", "朴子市", "布袋鎮", "大林鎮", "民雄鄉", "溪口鄉", "新港鄉", "六腳鄉", "東石鄉", "義竹鄉", "鹿草鄉", "水上鄉", "中埔鄉", "竹崎鄉", "梅山鄉", "番路鄉", "大埔鄉", "阿里山鄉"],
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

def generate_data(c, d):
    prompt = f"""
請為「{c}{d}」生成百大美食拉霸機的 JSON 物件（最外層必須是 {{ }} 物件，不可為陣列）。
嚴格要求：
1. `areas` 陣列：必須剛好 9 個「{d}」真實存在且具代表性的在地商圈、老街、市場、車站或景點名稱（字數 4~8 字）。
2. `shops` 陣列：必須剛好 100 家餐廳，嚴格按照以下 5 大分類各 20 家排列：
   - 第 1~20 家：`cat` 為 "人氣小吃"
   - 第 21~40 家：`cat` 為 "台味合菜"
   - 第 41~60 家：`cat` 為 "鍋物燒烤"
   - 第 61~80 家：`cat` 為 "異國美饌"
   - 第 81~100 家：`cat` 為 "咖啡午茶"
3. 每家店必須包含：
   - `shop`: 真實在地名店或貼合當地路名/地標的特色店名（不可重複）
   - `cat`: 上述 5 大分類之一
   - `area`: 必須從你生成的 `areas` 陣列中挑選最符合的一項
   - `open`: 營業開始時間（24小時制小數，例如 6.5 代表 06:30，11.0 代表 11:00）
   - `close`: 營業結束時間（24小時制小數，例如 21.5 代表 21:30，24.0 代表 24:00）
   - `vip`: false
   - `w`: 1
   - `dishes`: 剛好 5 道該店真實且具代表性的招牌菜色陣列
請直接輸出合法 JSON 物件，不要有任何 Markdown 標記或額外說明文字。
"""
    candidates = [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "models/gemini-3.5-flash-lite",
        "models/gemini-3.5-flash"
    ]
    for attempt in range(3):
        for m in candidates:
            try:
                res = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.7
                    )
                )
                parsed = json.loads(res.text)
                if isinstance(parsed, list) and len(parsed) > 0:
                    parsed = parsed[0]
                if isinstance(parsed, dict) and "areas" in parsed and "shops" in parsed:
                    return parsed
            except Exception as e:
                print(f"⚠️ {m} 暫時受限 ({e})")
        print("⏳ 自動冷卻 25 秒後重試...")
        time.sleep(25)
    raise RuntimeError("連續重試 3 次皆失敗")
def build_html(c, d, short_name, areas, shops):
    left_ads = "\n".join([
        f'    <a class="ad-card vacant" href="https://lin.ee" target="_blank"><span class="ad-tag">席位釋出</span><div class="ad-title">{a}</div><div class="ad-sub">限額 10 席洽談</div></a>'
        for a in areas[:4]
    ])
    right_ads = "\n".join([
        f'    <a class="ad-card vacant" href="https://lin.ee" target="_blank"><span class="ad-tag">席位釋出</span><div class="ad-title">{a}</div><div class="ad-sub">限額 10 席洽談</div></a>'
        for a in areas[4:9]
    ])
    shops_js = ",\n".join([f'  {json.dumps(s, ensure_ascii=False)}' for s in shops])

    s1 = f'''<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SpinLife 轉生活｜{c}{d}・百大美食拉霸機</title>
<style>
  * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Microsoft JhengHei", sans-serif; }}
  body {{ margin: 0; padding: 12px 6px; background: linear-gradient(135deg, #141424 0%, #1a2238 100%); color: #fff; display: flex; flex-direction: column; align-items: center; min-height: 100vh; overflow-x: hidden; }}
  .top-bar {{ width: 100%; max-width: 960px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; padding: 0 6px; gap: 4px; }}
  .home-btn {{ background: #ffd700; color: #1a1a2e; font-size: 12px; font-weight: 900; padding: 4px 10px; border-radius: 20px; text-decoration: none; white-space: nowrap; }}
  .clock-badge {{ background: rgba(255,255,255,0.12); border: 1px solid rgba(255,215,0,0.4); color: #ffe066; font-size: 12px; font-weight: bold; padding: 4px 10px; border-radius: 20px; }}
  .snd-btn {{ background: rgba(255,255,255,0.15); border: 1px solid #ffd700; color: #fff; font-size: 12px; padding: 4px 10px; border-radius: 20px; cursor: pointer; white-space: nowrap; }}
  .header {{ text-align: center; margin-bottom: 10px; }}
  .header h1 {{ margin: 0; font-size: 20px; color: #ffd700; text-shadow: 0 2px 10px rgba(255,215,0,0.4); }}
  .header p {{ margin: 3px 0 0; font-size: 11px; color: #b0b8d1; }}
  .main-arena {{ display: flex; flex-direction: row; align-items: stretch; justify-content: center; gap: 6px; width: 100%; max-width: 960px; }}
  .ad-column {{ flex: 0 0 21%; max-width: 175px; min-width: 72px; display: flex; flex-direction: column; justify-content: space-between; gap: 6px; }}
  .ad-card {{ flex: 1; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,215,0,0.4); border-radius: 10px; padding: 6px 4px; text-align: center; display: flex; flex-direction: column; justify-content: center; align-items: center; text-decoration: none; color: #fff; min-height: 72px; }}
  .ad-card.vacant {{ border: 1px dashed rgba(255,255,255,0.3); background: rgba(255,255,255,0.03); cursor: pointer; }}
  .ad-tag {{ font-size: 9px; font-weight: bold; padding: 1px 5px; border-radius: 6px; margin-bottom: 3px; background: #ffd700; color: #1a1a2e; }}
  .ad-card.vacant .ad-tag {{ background: rgba(255,255,255,0.15); color: #bbb; }}
  .ad-title {{ font-size: 11px; font-weight: bold; line-height: 1.2; margin-bottom: 2px; }}
  .ad-sub {{ font-size: 9px; color: #ffe066; }}
  .center-stage {{ flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: center; }}
  .filter-panel {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,215,0,0.3); border-radius: 12px; padding: 10px; width: 100%; margin-bottom: 10px; }}
  select {{ width: 100%; padding: 8px; border-radius: 8px; border: none; background: #fff; color: #1a1a2e; font-size: 13px; font-weight: bold; outline: none; }}
  .open-row {{ margin-top: 8px; display: flex; flex-direction: column; align-items: flex-start; gap: 5px; }}
  .machine {{ background: #e94560; padding: 14px 8px; border-radius: 18px; width: 100%; border: 3px solid #ffd700; box-shadow: 0 8px 20px rgba(0,0,0,0.5); }}
  .machine.win-glow {{ animation: winPulse 0.6s ease-in-out 3; }}
  @keyframes winPulse {{ 0%, 100% {{ box-shadow: 0 0 15px #ffd700; }} 50% {{ box-shadow: 0 0 38px #fff, 0 0 55px #ffd700; }} }}
  .slots {{ display: flex; gap: 5px; background: #0f3460; padding: 10px 6px; border-radius: 10px; }}
  .slot-win {{ flex: 1; background: #fff; color: #1a1a2e; border-radius: 8px; height: 106px; position: relative; overflow: hidden; box-shadow: inset 0 8px 10px -6px rgba(0,0,0,0.4), inset 0 -8px 10px -6px rgba(0,0,0,0.4); }}
  .slot-label {{ font-size: 9px; color: #fff; background: rgba(15,52,96,0.9); padding: 1px 6px; border-radius: 6px; position: absolute; top: 4px; left: 50%; transform: translateX(-50%); font-weight: bold; z-index: 5; white-space: nowrap; }}
  .reel-strip {{ position: absolute; top: 0; left: 0; width: 100%; will-change: transform; }}
  .reel-item {{ height: 106px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; padding: 16px 3px 4px; font-size: 13px; font-weight: 900; line-height: 1.2; color: #1a1a2e; }}
  .btn-spin {{ width: 100%; margin-top: 14px; padding: 14px; font-size: 16px; font-weight: bold; color: #1a1a2e; background: #ffd700; border: none; border-radius: 50px; cursor: pointer; box-shadow: 0 4px 0 #b39700; }}
  .btn-spin:disabled {{ background: #888; box-shadow: none; color: #ccc; }}
  .result-card {{ display: none; margin-top: 12px; background: rgba(255,255,255,0.12); border: 1.5px solid #ffd700; border-radius: 12px; padding: 12px; width: 100%; text-align: center; }}
  .result-card.closed {{ border-color: #ff6b6b; background: rgba(255,75,75,0.15); }}
  .dish-tags {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 4px; margin: 8px 0; }}
  .dtag {{ background: rgba(255,255,255,0.15); padding: 2px 7px; border-radius: 10px; font-size: 11px; }}
  .dtag.hit {{ background: #ffd700; color: #1a1a2e; font-weight: bold; }}
  .act-row {{ display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin-top: 8px; }}
  .btn-map {{ display: inline-block; background: #00b894; color: #fff; text-decoration: none; padding: 8px 14px; border-radius: 20px; font-size: 12px; font-weight: bold; }}
  .btn-share {{ background: #0984e3; color: #fff; border: none; padding: 8px 14px; border-radius: 20px; font-size: 12px; font-weight: bold; cursor: pointer; }}
  .footer-biz {{ margin-top: 16px; text-align: center; font-size: 11px; color: #8c96b5; }}
  .footer-biz a {{ color: #ffd700; text-decoration: underline; font-weight: bold; }}
  #confettiCanvas {{ position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 999; }}
</style>
</head>'''
    s2 = f'''
<body>
<canvas id="confettiCanvas"></canvas>
<div class="top-bar">
  <a class="home-btn" href="../../../../index.html">🏠 回總部大廳</a>
  <span class="clock-badge" id="liveClock">🕒 --:--</span>
  <button class="snd-btn" id="sndBtn" onclick="togSnd()">🔊 音效開</button>
</div>
<div class="header">
  <h1>🎰 {c}{d}・百大美食拉霸機</h1>
  <p>5 大精選分類 × 每類限量 20 席 × 嚴選 500 道招牌菜</p>
</div>
<div class="main-arena">
  <div class="ad-column">
    <a class="ad-card" href="https://lin.ee" target="_blank" style="background:linear-gradient(135deg,#2c1e05,#1a1a2e); border:1.5px solid #ffd700; padding:4px;"><div style="background:#ffd700;color:#1a1a2e;font-size:10px;font-weight:900;padding:2px 6px;border-radius:6px;margin-bottom:3px;line-height:1.15;">🔥 旺鋪<br>招商中</div><div class="ad-title" style="color:#ffd700;">{short_name}創始席位</div><div class="ad-sub">點擊加LINE洽談</div></a>
{left_ads}
  </div>
  <div class="center-stage">
    <div class="filter-panel">
      <select id="catSelect" onchange="updateCount()">
        <option value="all">🎲 1. 美食隨機抽（全區 100 家總池）</option>
        <option value="人氣小吃">🥢 2. 人氣小吃（限量 20 家）</option>
        <option value="台味合菜">🇹🇼 3. 台味合菜（限量 20 家）</option>
        <option value="鍋物燒烤">🍲 4. 鍋物燒烤（限量 20 家）</option>
        <option value="異國美饌">🌍 5. 異國美饌（限量 20 家）</option>
        <option value="咖啡午茶">☕ 6. 咖啡午茶（限量 20 家）</option>
      </select>
      <div class="open-row">
        <label style="display:flex; align-items:center; gap:5px; font-size:12px; color:#ffe066; font-weight:bold; cursor:pointer;"><input type="checkbox" id="openCheck" onchange="updateCount()" style="width:15px;height:15px;"> 🟢 僅抽目前營業中</label>
        <span id="countText" style="font-size:11px; color:#b0b8d1; align-self:flex-end;">統計中...</span>
      </div>
    </div>
    <div class="machine" id="machineBox">
      <div class="slots">
        <div class="slot-win"><span class="slot-label">第一軸・菜色</span><div class="reel-strip" id="st1"><div class="reel-item">🍽️<br>準備開轉</div></div></div>
        <div class="slot-win"><span class="slot-label">第二軸・店家</span><div class="reel-strip" id="st2"><div class="reel-item">🏪<br>{short_name}好店</div></div></div>
        <div class="slot-win"><span class="slot-label">第三軸・狀態</span><div class="reel-strip" id="st3"><div class="reel-item">⏰<br>即時對時</div></div></div>
      </div>
      <button class="btn-spin" id="spinBtn" onclick="spinV6()">{short_name}美食，開轉！</button>
    </div>
    <div class="result-card" id="resBox">
      <div id="resText" style="font-weight:bold;font-size:14px;"></div>
      <div id="resHours" style="font-size:12px;color:#ccc;margin-top:4px;"></div>
      <div class="dish-tags" id="resTags"></div>
      <div class="act-row" id="resAction"></div>
    </div>
  </div>
  <div class="ad-column">
{right_ads}
  </div>
</div>
<div class="footer-biz">營運示範站：{c}{d}｜<a href="javascript:void(0)" onclick="location.href=encodeURI('../../../99_公司總部與招商資料/轉生活創業與招商簡報.html')">📊 查看創始商家招商簡報</a></div>
<script>
const shopsV6 = [
{shops_js}
];'''
    s3 = f'''
let audioCtx = null, soundOn = true, isSpinning = false;
function initAudio() {{ if (!audioCtx) {{ const AC = window.AudioContext || window.webkitAudioContext; if (AC) audioCtx = new AC(); }} if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume(); }}
function togSnd() {{ soundOn = !soundOn; document.getElementById('sndBtn').textContent = soundOn ? '🔊 音效開' : '🔇 音效關'; if (soundOn) {{ initAudio(); playTone(523.25, 'sine', 0.08, 0.15); }} }}
function playTone(freq, type, dur, vol = 0.2, delay = 0) {{ if (!soundOn) return; initAudio(); if (!audioCtx) return; const osc = audioCtx.createOscillator(), gain = audioCtx.createGain(); osc.type = type; osc.frequency.setValueAtTime(freq, audioCtx.currentTime + delay); gain.gain.setValueAtTime(vol, audioCtx.currentTime + delay); gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + delay + dur); osc.connect(gain); gain.connect(audioCtx.destination); osc.start(audioCtx.currentTime + delay); osc.stop(audioCtx.currentTime + delay + dur); }}
function playTickSound() {{ playTone(800, 'triangle', 0.03, 0.08); }}
function playStopSound(s) {{ const f = [330, 392, 523.25]; playTone(f[s] || 440, 'sine', 0.14, 0.22); }}
function playJackpotSound() {{ [523.25, 659.25, 783.99, 1046.50, 783.99, 1046.50].forEach((f, i) => playTone(f, 'triangle', 0.18, 0.25, i * 0.1)); }}
function playWahLose() {{ playTone(311.13, 'sawtooth', 0.25, 0.15, 0); playTone(293.66, 'sawtooth', 0.25, 0.15, 0.22); playTone(277.18, 'sawtooth', 0.45, 0.15, 0.44); }}
function fireConfetti() {{ const c = document.getElementById('confettiCanvas'), ctx = c.getContext('2d'); c.width = window.innerWidth; c.height = window.innerHeight; const cols = ['#ffd700','#e94560','#00b894','#0984e3','#ffe066','#ffffff']; const ps = Array.from({{length:90}},()=>({{x:Math.random()*c.width,y:Math.random()*c.height-c.height,w:Math.random()*8+5,h:Math.random()*5+3,color:cols[Math.floor(Math.random()*cols.length)],vy:Math.random()*3+2.5,vx:Math.random()*2-1,rot:Math.random()*360,vrot:Math.random()*6-3}})); let f=0; function loop(){{ ctx.clearRect(0,0,c.width,c.height); ps.forEach(p=>{{p.y+=p.vy;p.x+=p.vx;p.rot+=p.vrot;ctx.save();ctx.translate(p.x,p.y);ctx.rotate(p.rot*Math.PI/180);ctx.fillStyle=p.color;ctx.fillRect(-p.w/2,-p.h/2,p.w,p.h);ctx.restore();}}); if(++f<130) requestAnimationFrame(loop); else ctx.clearRect(0,0,c.width,c.height); }} loop(); }}
function nowH() {{ const d = new Date(); return d.getHours() + d.getMinutes() / 60; }}
function fmtH(h) {{ return `${{String(Math.floor(h)%24).padStart(2,'0')}}:${{String(Math.round((h-Math.floor(h))*60)).padStart(2,'0')}}`; }}
function isOpenNow(s) {{ const cur = nowH(); return s.close > s.open ? (cur >= s.open && cur < s.close) : (cur >= s.open || cur < s.close); }}
function updateClock() {{ const d = new Date(); document.getElementById('liveClock').textContent = `🕒 ${{String(d.getHours()).padStart(2,'0')}}:${{String(d.getMinutes()).padStart(2,'0')}}`; updateCount(); }}
function getPool() {{ const cat = document.getElementById('catSelect').value, onlyOpen = document.getElementById('openCheck').checked; return shopsV6.filter(s => (cat === 'all' || s.cat === cat) && (!onlyOpen || isOpenNow(s))); }}
function updateCount() {{ const p = getPool(); document.getElementById('countText').textContent = `符合條件：${{p.length}} 家名店（${{p.length * 5}} 道菜）`; }}
function pickWeighted(pool) {{ const t = pool.reduce((a,s)=>a+(s.w||1),0); let r = Math.random()*t; for(const s of pool){{ r-=(s.w||1); if(r<=0) return s; }} return pool[pool.length-1]; }}
function buildReel(id, items, fin) {{ const st = document.getElementById(id), list = [...items, fin]; st.innerHTML = list.map(h=>`<div class="reel-item">${{h}}</div>`).join(''); st.style.transition='none'; st.style.transform='translateY(0px)'; return list.length-1; }}
function animateReel(id, idx, dur, step) {{ return new Promise(res=>{{ const st = document.getElementById(id); let tc=0; const tm = setInterval(()=>{{ if(++tc%2===0) playTickSound(); }},85); requestAnimationFrame(()=>requestAnimationFrame(()=>{{ st.style.transition=`transform ${{dur}}ms cubic-bezier(0.15,0.85,0.25,1)`; st.style.transform=`translateY(-${{idx*106}}px)`; }})); setTimeout(()=>{{ clearInterval(tm); playStopSound(step); res(); }}, dur); }}); }}
async function spinV6() {{
  if (isSpinning) return; const pool = getPool(); if (!pool.length) {{ alert('目前時段沒有符合條件的營業中店家！'); return; }}
  initAudio(); isSpinning = true; const btn = document.getElementById('spinBtn'), mac = document.getElementById('machineBox'), box = document.getElementById('resBox');
  btn.disabled = true; btn.textContent = '🎰 命運轉動中...'; mac.classList.remove('win-glow'); box.style.display = 'none';
  const chosen = pickWeighted(pool), hitDish = chosen.dishes[Math.floor(Math.random()*chosen.dishes.length)], openSt = isOpenNow(chosen);
  const d1 = Array.from({{length:14}},()=>{{ const r=shopsV6[Math.floor(Math.random()*shopsV6.length)]; return `🍽️<br>${{r.dishes[Math.floor(Math.random()*r.dishes.length)]}}`; }});
  const d2 = Array.from({{length:18}},()=>`🏪<br>${{shopsV6[Math.floor(Math.random()*shopsV6.length)].shop}}`);
  const d3 = Array.from({{length:22}},(_,i)=>i%2===0?'🟢<br>營業中':'🔴<br>休息中');
  const i1 = buildReel('st1',d1,`🍽️<br>${{hitDish}}`), i2 = buildReel('st2',d2,`🏪<br>${{chosen.shop}}`), i3 = buildReel('st3',d3,openSt?'🟢<br>營業中':'🔴<br>休息中');
  await Promise.all([animateReel('st1',i1,1300,0), animateReel('st2',i2,1800,1), animateReel('st3',i3,2300,2)]);
  box.style.display='block'; box.className = openSt ? 'result-card' : 'result-card closed';
  document.getElementById('resText').innerHTML = openSt ? `🎉 恭喜抽中：【${{chosen.shop}}】的「<span style="color:#ffd700;">${{hitDish}}</span>」！` : `😅 抽中【${{chosen.shop}}】的「${{hitDish}}」，但目前非營業時間`;
  document.getElementById('resHours').textContent = `${{chosen.cat}}｜${{chosen.area}}｜營業時間：${{fmtH(chosen.open)}} - ${{fmtH(chosen.close)}}`;
  document.getElementById('resTags').innerHTML = chosen.dishes.map(d=>`<span class="dtag ${{d===hitDish?'hit':''}}">${{d===hitDish?'★ '+d:d}}</span>`).join('');
  const mq = encodeURIComponent(`{c}{d} ${{chosen.shop}}`), sm = `我剛在【SpinLife 轉生活・{short_name}百大美食拉霸機】抽中「${{chosen.shop}}」的招牌菜【${{hitDish}}】！`;
  document.getElementById('resAction').innerHTML = `<a class="btn-map" href="https://google.com{{mq}}" target="_blank">📍 Google 地圖導航</a><button class="btn-share" onclick="copyShareText('${{sm.replace(/'/g,"\\\\'")}}')">📤 分享給朋友</button>`;
  if (openSt) {{ mac.classList.add('win-glow'); playJackpotSound(); fireConfetti(); }} else playWahLose();
  btn.disabled = false; btn.textContent = '{short_name}美食，再轉一次！'; isSpinning = false;
}}
function copyShareText(t) {{ if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(()=>alert('✅ 已複製美食戰果！')).catch(()=>fallbackCopy(t)); else fallbackCopy(t); }}
function fallbackCopy(t) {{ const ta=document.createElement('textarea'); ta.value=t; document.body.appendChild(ta); ta.select(); try{{document.execCommand('copy');alert('✅ 已複製美食戰果！');}}catch(e){{alert(t);}} document.body.removeChild(ta); }}
updateClock(); setInterval(updateClock, 15000);
</script>
</body>
</html>'''
    return s1 + s2 + s3

if __name__ == "__main__":
    targets = CITY_DISTRICTS.get(city, []) if dist_input.upper() == "ALL" else [dist_input]
    for d in targets:
        sn = get_short_name(d)
        folder = os.path.join("SpinLife 轉生活", "01_食_每日美味館", city, d)
        os.makedirs(folder, exist_ok=True)
        filepath = os.path.join(folder, f"{sn}百大美食拉霸機.html")
        if os.path.exists(filepath):
            print(f"⏭️ 已存在跳過：{filepath}")
            continue
        print(f"⏳ 正在生成：{city} {d}...")
        try:
            data = generate_data(city, d)
            html = build_html(city, d, sn, data["areas"], data["shops"])
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"✅ 成功存檔：{filepath}")
            time.sleep(10)
        except Exception as e:
            print(f"⚠️ {city}{d} 跳過並繼續下一區：{e}")
            time.sleep(10)
            continue
