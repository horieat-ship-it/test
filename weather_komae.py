#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
狛江市 天気レポートスクリプト
毎朝06:00に実行し、当日の天気情報と服装アドバイスを表示する。
外部ライブラリ不要（標準ライブラリのみ使用）
"""

import urllib.request
import urllib.parse
import json
import sys
from datetime import datetime, date

# ============================================================
# 設定
# ============================================================
# 狛江市の座標
LATITUDE = 35.6317
LONGITUDE = 139.5796

# Open-Meteo API エンドポイント
API_BASE_URL = "https://api.open-meteo.com/v1/forecast"

# 日中帯として集計する時間帯（6時〜20時）
DAYTIME_START_HOUR = 6
DAYTIME_END_HOUR = 20

# 曜日の日本語表記
WEEKDAY_JA = ["月", "火", "水", "木", "金", "土", "日"]

# WMOコード → 日本語天気概況 変換テーブル
# https://open-meteo.com/en/docs#weathervariables
WMO_CODE_JA = {
    0:  "快晴",
    1:  "ほぼ晴れ",
    2:  "晴れ時々曇り",
    3:  "曇り",
    45: "霧",
    48: "着氷性の霧",
    51: "霧雨（弱）",
    53: "霧雨",
    55: "霧雨（強）",
    56: "着氷性の霧雨（弱）",
    57: "着氷性の霧雨（強）",
    61: "小雨",
    63: "雨",
    65: "大雨",
    66: "着氷性の雨（弱）",
    67: "着氷性の雨（強）",
    71: "小雪",
    73: "雪",
    75: "大雪",
    77: "霰（あられ）",
    80: "にわか雨（弱）",
    81: "にわか雨",
    82: "にわか雨（強）",
    85: "にわか雪（弱）",
    86: "にわか雪（強）",
    95: "雷雨",
    96: "雷雨（小ひょう）",
    99: "雷雨（大ひょう）",
}


def fetch_weather_data():
    """
    Open-Meteo API から当日の気象データを取得して返す。
    取得失敗時は日本語エラーメッセージを表示して終了する。
    """
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "timezone": "Asia/Tokyo",
        # 時間ごとデータ
        "hourly": ",".join([
            "temperature_2m",
            "apparent_temperature",
            "precipitation_probability",
            "wind_speed_10m",
            "weather_code",
        ]),
        # 日別サマリーデータ
        "daily": ",".join([
            "temperature_2m_max",
            "temperature_2m_min",
            "weather_code",
        ]),
        "forecast_days": 1,
    }

    url = API_BASE_URL + "?" + urllib.parse.urlencode(params)

    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.URLError as e:
        print(f"エラー: 天気APIへの接続に失敗しました。({e})")
        sys.exit(1)
    except Exception as e:
        print(f"エラー: データ取得中に予期しない問題が発生しました。({e})")
        sys.exit(1)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"エラー: APIレスポンスの解析に失敗しました。({e})")
        sys.exit(1)

    return data


def parse_weather(data):
    """
    APIレスポンスから必要な気象値を抽出・集計して辞書で返す。
    """
    today = date.today().isoformat()  # 例: "2026-03-21"

    # ---- 日別データ ----
    daily = data.get("daily", {})
    daily_times = daily.get("time", [])

    # 今日のインデックスを探す（forecast_days=1 なので通常は 0 番目）
    try:
        day_idx = daily_times.index(today)
    except ValueError:
        # 念のためフォールバック
        day_idx = 0

    temp_max = daily["temperature_2m_max"][day_idx]
    temp_min = daily["temperature_2m_min"][day_idx]
    daily_wmo = daily["weather_code"][day_idx]

    # ---- 時間ごとデータ（日中帯のみ抽出）----
    hourly = data.get("hourly", {})
    hourly_times = hourly.get("time", [])  # 例: "2026-03-21T06:00"

    daytime_indices = [
        i for i, t in enumerate(hourly_times)
        if t.startswith(today)
        and DAYTIME_START_HOUR <= int(t[11:13]) <= DAYTIME_END_HOUR
    ]

    if not daytime_indices:
        print("エラー: 本日の時間別データが見つかりませんでした。")
        sys.exit(1)

    # 降水確率：日中帯の最大値
    precip_probs = [
        hourly["precipitation_probability"][i]
        for i in daytime_indices
        if hourly["precipitation_probability"][i] is not None
    ]
    precip_prob = max(precip_probs) if precip_probs else 0

    # 体感温度：日中帯の最大値
    apparent_temps = [
        hourly["apparent_temperature"][i]
        for i in daytime_indices
        if hourly["apparent_temperature"][i] is not None
    ]
    apparent_temp_max = max(apparent_temps) if apparent_temps else temp_max

    # 風速：日中帯の最大値
    wind_speeds = [
        hourly["wind_speed_10m"][i]
        for i in daytime_indices
        if hourly["wind_speed_10m"][i] is not None
    ]
    wind_speed_max = max(wind_speeds) if wind_speeds else 0.0

    return {
        "temp_max": temp_max,
        "temp_min": temp_min,
        "wmo_code": daily_wmo,
        "precip_prob": precip_prob,
        "apparent_temp_max": apparent_temp_max,
        "wind_speed_max": wind_speed_max,
    }


def wmo_to_ja(code):
    """WMOコードを日本語天気概況文字列に変換する。"""
    return WMO_CODE_JA.get(int(code), f"天気コード {code}")


def build_clothing_advice(temp_max, temp_min, precip_prob, apparent_temp_max, wind_speed_max):
    """
    気象条件から服装アドバイス文を生成して返す（日本語、1〜3文）。
    """
    sentences = []

    # ---- ベース服装：最高気温で判定 ----
    if temp_max >= 30:
        base = "半袖・ノースリーブで通気性の良い素材を選びましょう。"
    elif temp_max >= 25:
        base = "半袖で軽い素材の服装がおすすめです。"
    elif temp_max >= 20:
        base = "長袖か薄手のジャケットがちょうどよい陽気です。"
    elif temp_max >= 15:
        base = "ジャケットまたは薄手のコートを羽織ると快適です。"
    elif temp_max >= 10:
        base = "コートを着て、重ね着もおすすめです。"
    else:
        base = "厚手のコートが必要です。マフラーや手袋も検討してください。"
    sentences.append(base)

    # ---- 追加条件 ----
    # 寒暖差
    if (temp_max - temp_min) >= 10:
        sentences.append("朝晩の寒暖差が大きいので、脱ぎ着しやすい重ね着をおすすめします。")

    # 降水確率
    if precip_prob >= 80:
        sentences.append("傘は必須です。しっかりした傘を持っていきましょう。")
    elif precip_prob >= 50:
        sentences.append("折りたたみ傘を持参してください。")

    # 風速
    if wind_speed_max >= 6:
        sentences.append("風が強いので羽織りものがあると快適です。")

    # 体感温度
    if (temp_max - apparent_temp_max) >= 3:
        sentences.append("体感温度は低めです。実際の気温より厚着を心がけてください。")

    # 最大3文に制限（ベース1文 + 追加最大2文）
    return "\n".join(sentences[:3])


def format_date_ja(d: date) -> str:
    """date オブジェクトを「2026年3月21日（土）」形式の文字列に変換する。"""
    weekday = WEEKDAY_JA[d.weekday()]
    return f"{d.year}年{d.month}月{d.day}日（{weekday}）"


def display_report(weather, today: date):
    """
    天気情報と服装アドバイスを整形してターミナルに出力する。
    """
    date_str = format_date_ja(today)
    weather_ja = wmo_to_ja(weather["wmo_code"])
    advice = build_clothing_advice(
        weather["temp_max"],
        weather["temp_min"],
        weather["precip_prob"],
        weather["apparent_temp_max"],
        weather["wind_speed_max"],
    )

    # 天気アイコンをWMOコードで簡易判定
    wmo = int(weather["wmo_code"])
    if wmo == 0:
        icon = "☀️ "
    elif wmo in (1, 2):
        icon = "🌤 "
    elif wmo == 3:
        icon = "☁️ "
    elif wmo in range(51, 68) or wmo in (80, 81, 82):
        icon = "🌧 "
    elif wmo in range(71, 78) or wmo in (85, 86):
        icon = "🌨 "
    elif wmo in (95, 96, 99):
        icon = "⛈ "
    else:
        icon = "🌤 "

    sep = "─" * 36

    print(sep)
    print(f"{icon} 狛江市の今日の天気  {date_str}")
    print(sep)
    print(f"天気         {weather_ja}")
    print(f"降水確率     {int(weather['precip_prob'])}%")
    print(f"最低気温     {weather['temp_min']:.0f}°C  /  最高気温  {weather['temp_max']:.0f}°C")
    print(f"体感温度     最高 {weather['apparent_temp_max']:.0f}°C")
    print(f"風速         {weather['wind_speed_max']:.1f} m/s")
    print(sep)
    print("👔 服装アドバイス")
    print(advice)
    print(sep)


def main():
    """メイン処理"""
    today = date.today()

    # APIからデータ取得
    raw_data = fetch_weather_data()

    # 必要な気象値を抽出・集計
    weather = parse_weather(raw_data)

    # ターミナルに整形表示
    display_report(weather, today)


if __name__ == "__main__":
    main()
