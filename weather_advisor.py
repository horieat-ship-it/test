#!/usr/bin/env python3
"""
Weather Clothing Advisor for 狛江市
WeatherNews から天気を取得して今日の服装をアドバイスするツール
"""

import sys
import json
import re
import urllib.request
import urllib.error
from html.parser import HTMLParser


WEATHERNEWS_URL = (
    "https://weathernews.jp/onebox/tenki/tokyo/13219/"
    "?fm=onebox&temp=c&lang=ja"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ja,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


class WeatherParser(HTMLParser):
    """WeatherNews ページの HTML を解析して天気データを抽出する"""

    def __init__(self):
        super().__init__()
        self.data: dict = {}
        self._current_tag: str = ""
        self._current_attrs: dict = {}
        self._in_temp = False
        self._in_weather = False
        self._in_humidity = False
        self._in_wind = False
        self._raw_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attr_dict = dict(attrs)
        self._current_tag = tag
        self._current_attrs = attr_dict
        classes = attr_dict.get("class", "")

        # WeatherNews のクラス名パターンに対応
        if any(k in classes for k in ("temp", "temperature", "Temp")):
            self._in_temp = True
        if any(k in classes for k in ("pict", "weather", "icon", "Weather")):
            self._in_weather = True
        if any(k in classes for k in ("hum", "humidity", "Humidity")):
            self._in_humidity = True
        if any(k in classes for k in ("wind", "Wind")):
            self._in_wind = True

    def handle_endtag(self, tag):
        self._in_temp = False
        self._in_weather = False
        self._in_humidity = False
        self._in_wind = False

    def handle_data(self, data):
        text = data.strip()
        if text:
            self._raw_text.append(text)
        if self._in_temp and text and "temp" not in self.data:
            m = re.search(r"-?\d+(?:\.\d+)?", text)
            if m:
                self.data["temp"] = float(m.group())
        if self._in_humidity and text and "humidity" not in self.data:
            m = re.search(r"\d+", text)
            if m:
                self.data["humidity"] = int(m.group())
        if self._in_wind and text and "wind_speed" not in self.data:
            m = re.search(r"\d+(?:\.\d+)?", text)
            if m:
                self.data["wind_speed"] = float(m.group())


def fetch_page(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            charset = "utf-8"
            ct = res.headers.get_content_charset()
            if ct:
                charset = ct
            return res.read().decode(charset, errors="replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP エラー {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"接続エラー: {e.reason}")


def extract_weather(html: str) -> dict:
    """HTML から天気データを抽出する（JSON-LD → meta → 正規表現 の順で試みる）"""

    data: dict = {}

    # --- 1. JSON-LD / script 内の構造化データを探す ---
    json_blocks = re.findall(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html, re.DOTALL | re.IGNORECASE
    )
    for block in json_blocks:
        try:
            obj = json.loads(block)
            items = obj if isinstance(obj, list) else [obj]
            for item in items:
                if item.get("@type") in ("WeatherObservation", "WeatherForecast"):
                    data.update(item)
        except json.JSONDecodeError:
            pass

    # --- 2. JavaScript 変数から抽出 ---
    # 例: var weather = { temp: 18, ... }
    js_match = re.search(
        r'(?:var\s+\w*[Ww]eather\w*|window\.\w+)\s*=\s*(\{.*?\});',
        html, re.DOTALL
    )
    if js_match:
        try:
            obj = json.loads(js_match.group(1))
            if "temp" in obj or "temperature" in obj:
                data.update(obj)
        except json.JSONDecodeError:
            pass

    # --- 3. meta タグから気温を探す ---
    if "temp" not in data and "temperature" not in data:
        for m in re.finditer(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*/?>',
                             html, re.IGNORECASE):
            content = m.group(1)
            temp_m = re.match(r"(-?\d+(?:\.\d+)?)\s*°?[Cc]", content)
            if temp_m:
                data["temp"] = float(temp_m.group(1))
                break

    # --- 4. HTML ページ内の数値を正規表現で抽出 ---
    # 気温: 「18°C」「-3℃」「18度」などのパターン
    if "temp" not in data:
        m = re.search(
            r'(?:現在|今|気温)[^\d<]*?(-?\d+(?:\.\d+)?)\s*°?[Cc℃]',
            html
        )
        if not m:
            # 単独の気温表記を探す（数字＋°C）
            m = re.search(r'(-?\d{1,3}(?:\.\d)?)\s*<[^>]*>?\s*°?[Cc℃]', html)
        if not m:
            m = re.search(r'(-?\d{1,3}(?:\.\d)?)\s*°[Cc]', html)
        if m:
            data["temp"] = float(m.group(1))

    # 天気状況
    weather_keywords = [
        "晴れ", "曇り", "雨", "雪", "霧", "雷", "みぞれ",
        "快晴", "晴", "曇", "小雨", "大雨", "暴風", "霰",
    ]
    if "weather" not in data:
        for kw in weather_keywords:
            if kw in html:
                data.setdefault("weather", kw)
                break

    # 湿度: 「湿度 60%」「60%」
    if "humidity" not in data:
        m = re.search(r'湿度[^\d]*?(\d{1,3})\s*%', html)
        if m:
            data["humidity"] = int(m.group(1))

    # 風速: 「風速 3m/s」「3 m/s」
    if "wind_speed" not in data:
        m = re.search(r'(?:風速)?[^\d]*?(\d{1,2}(?:\.\d)?)\s*m/s', html)
        if m:
            data["wind_speed"] = float(m.group(1))

    # 体感温度
    if "feels_like" not in data:
        m = re.search(r'体感[^\d]*?(-?\d+(?:\.\d+)?)\s*°?[Cc℃]', html)
        if m:
            data["feels_like"] = float(m.group(1))

    return data


def weather_emoji(weather: str) -> str:
    if "快晴" in weather or "晴れ" in weather or "晴" in weather:
        return "☀️"
    if "雷" in weather:
        return "⛈️"
    if "大雨" in weather or "暴風雨" in weather:
        return "🌧️"
    if "雨" in weather or "みぞれ" in weather:
        return "🌦️"
    if "雪" in weather or "霰" in weather:
        return "❄️"
    if "霧" in weather:
        return "🌫️"
    if "曇" in weather:
        return "☁️"
    return "🌤️"


def get_clothing_advice(temp: float, feels_like: float | None,
                        weather: str, wind_speed: float | None,
                        humidity: int | None) -> list[str]:
    """服装アドバイスを3つ返す"""
    effective = feels_like if feels_like is not None else temp
    advice = []

    # トップス・ベース
    if effective >= 28:
        advice.append("半袖・ノースリーブなど薄手のトップスで快適に")
    elif effective >= 22:
        advice.append("薄手の半袖や七分袖が◎。重ね着は不要")
    elif effective >= 16:
        advice.append("長袖シャツやカットソーを基本に")
    elif effective >= 10:
        advice.append("厚手の長袖 ＋ カーディガンやジャケットを羽織って")
    elif effective >= 4:
        advice.append("セーターやフリースで中にしっかり保温を")
    else:
        advice.append("ヒートテックなど高機能インナーで防寒の土台を作って")

    # アウター・天気対応
    if any(k in weather for k in ("雨", "みぞれ", "雷")):
        advice.append("折りたたみ傘 ＋ 撥水加工のアウターが必須")
    elif "雪" in weather or "霰" in weather:
        advice.append("防水コート ＋ 防水ブーツで雪対策を万全に")
    elif effective < 10:
        advice.append("厚手のコートやダウンで外気をしっかりシャットアウト")
    elif effective < 16:
        advice.append("ライトアウターやジャケットが1枚あると安心")
    else:
        advice.append("UVカットの薄手カーディガンで日焼け対策も兼ねて")

    # 小物・その他
    if effective >= 28:
        advice.append("帽子・日焼け止め・サングラスで紫外線対策を忘れずに")
    elif wind_speed is not None and wind_speed >= 8:
        advice.append("強風対策にスカーフやネックウォーマーをプラス")
    elif humidity is not None and humidity >= 75 and effective >= 20:
        advice.append("吸湿速乾素材を選ぶと蒸し暑さが和らぎます")
    elif humidity is not None and humidity <= 35:
        advice.append("乾燥対策にリップ・ハンドクリームをお忘れなく")
    elif effective < 4:
        advice.append("手袋・マフラー・ニット帽の三点セットで完全防寒")
    else:
        advice.append("スニーカーなど歩きやすい靴で快適な一日を")

    return advice[:3]


def format_report(data: dict) -> str:
    import datetime

    temp = data.get("temp") or data.get("temperature")
    feels_like = data.get("feels_like")
    weather = data.get("weather", "不明")
    wind_speed = data.get("wind_speed")
    humidity = data.get("humidity")
    rainfall = data.get("rainfall") or data.get("precipitation")

    if temp is None:
        raise RuntimeError(
            "気温データを取得できませんでした。\n"
            "ページ構造が変わった可能性があります。\n"
            f"URL: {WEATHERNEWS_URL}"
        )

    advice = get_clothing_advice(temp, feels_like, weather, wind_speed, humidity)
    today = datetime.date.today().strftime("%Y年%-m月%-d日（%a）").replace(
        "Mon", "月").replace("Tue", "火").replace("Wed", "水").replace(
        "Thu", "木").replace("Fri", "金").replace("Sat", "土").replace(
        "Sun", "日")
    w_emoji = weather_emoji(weather)

    feels_str = f"  体感 {feels_like:.0f}°C" if feels_like is not None else ""
    wind_str = f"{wind_speed:.1f} m/s" if wind_speed is not None else "—"
    rain_str = f"{rainfall} mm" if rainfall is not None else "—"

    lines = [
        "┌─────────────────────────────────────┐",
        f"│  🗾 狛江市の今日のお天気              │",
        "└─────────────────────────────────────┘",
        "",
        f"📅  {today}",
        "",
        f"{w_emoji}  {weather}　{temp:.0f}°C{feels_str}",
        "",
        f"💨  風速 {wind_str}　　🌧️  降水量 {rain_str}",
        "",
        "👔  今日の服装アドバイス",
        "──────────────────────────────────────",
    ]
    for i, item in enumerate(advice, 1):
        lines.append(f"  {i}.  {item}")
    lines += [
        "──────────────────────────────────────",
        f"    📎 {WEATHERNEWS_URL}",
    ]

    return "\n".join(lines)


def main():
    print(f"天気情報を取得中... ({WEATHERNEWS_URL})")
    try:
        html = fetch_page(WEATHERNEWS_URL)
        data = extract_weather(html)
        print(format_report(data))
    except RuntimeError as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
