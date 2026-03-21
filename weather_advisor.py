#!/usr/bin/env python3
"""
Weather Clothing Advisor
現在地の天気を取得して、今日の服装をアドバイスするツール
"""

import sys
import json
import urllib.request
import urllib.error
import urllib.parse
from typing import Optional


def get_location_by_ip() -> dict:
    """IPアドレスから現在地を取得する"""
    url = "http://ip-api.com/json/?fields=status,city,regionName,country,lat,lon,query"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode())
        if data.get("status") == "success":
            return data
        raise RuntimeError("位置情報の取得に失敗しました")
    except urllib.error.URLError as e:
        raise RuntimeError(f"位置情報APIへの接続に失敗しました: {e}")


def get_weather(lat: float, lon: float, api_key: str) -> dict:
    """OpenWeatherMap APIから天気情報を取得する"""
    params = urllib.parse.urlencode({
        "lat": lat,
        "lon": lon,
        "appid": api_key,
        "units": "metric",
        "lang": "ja",
    })
    url = f"https://api.openweathermap.org/data/2.5/weather?{params}"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise RuntimeError("APIキーが無効です。OPENWEATHER_API_KEY を確認してください。")
        raise RuntimeError(f"天気APIエラー (HTTP {e.code}): {e.reason}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"天気APIへの接続に失敗しました: {e}")


def get_clothing_advice(temp: float, feels_like: float, weather_main: str,
                        wind_speed: float, humidity: int) -> list[str]:
    """天気情報から服装アドバイスを生成する"""
    advice = []

    # 体感温度ベースのベース服装
    if feels_like >= 28:
        advice.append("半袖・ノースリーブなど薄着で十分です")
        advice.append("日焼け止めや帽子で紫外線対策を")
    elif feels_like >= 22:
        advice.append("薄手の半袖や七分袖が快適です")
    elif feels_like >= 16:
        advice.append("長袖シャツや薄手のトップスがおすすめです")
    elif feels_like >= 10:
        advice.append("ジャケットやカーディガンなど羽織るものを用意しましょう")
    elif feels_like >= 4:
        advice.append("コートや厚手のジャケットが必要です")
        advice.append("セーターなど保温性の高い重ね着を")
    else:
        advice.append("厚手のコートが必須です")
        advice.append("マフラー・手袋・帽子など防寒グッズをフル活用しましょう")

    # 天気状況に応じた追加アドバイス
    weather_lower = weather_main.lower()
    if weather_lower in ("rain", "drizzle", "thunderstorm"):
        advice.append("傘や撥水性のアウターを持参してください")
        advice.append("滑りにくい靴がおすすめです")
    elif weather_lower == "snow":
        advice.append("防水・防寒の靴で足元をしっかり守りましょう")
        advice.append("傘か防水アウターを用意してください")
    elif weather_lower == "mist" or weather_lower == "fog":
        advice.append("視界が悪いため反射材付きの明るい服装が安全です")

    # 強風対応
    if wind_speed >= 10:
        advice.append("風が強いので、飛ばされにくいしっかりしたアウターを")
    elif wind_speed >= 6:
        advice.append("風があるので一枚羽織ると体感温度が下がります")

    # 湿度対応
    if humidity >= 80 and feels_like >= 22:
        advice.append("湿度が高く蒸し暑いです。吸湿速乾素材がおすすめです")
    elif humidity <= 30:
        advice.append("空気が乾燥しています。保湿ケアをお忘れなく")

    return advice


def format_weather_report(location: dict, weather: dict) -> str:
    """天気情報と服装アドバイスをフォーマットして返す"""
    city = location.get("city", "不明")
    region = location.get("regionName", "")
    country = location.get("country", "")

    temp = weather["main"]["temp"]
    feels_like = weather["main"]["feels_like"]
    humidity = weather["main"]["humidity"]
    weather_desc = weather["weather"][0]["description"]
    weather_main = weather["weather"][0]["main"]
    wind_speed = weather["wind"]["speed"]

    advice_list = get_clothing_advice(temp, feels_like, weather_main, wind_speed, humidity)

    lines = [
        "=" * 50,
        f"  現在地: {city}, {region}, {country}",
        "=" * 50,
        f"  天気:     {weather_desc}",
        f"  気温:     {temp:.1f}°C  (体感: {feels_like:.1f}°C)",
        f"  湿度:     {humidity}%",
        f"  風速:     {wind_speed} m/s",
        "-" * 50,
        "  今日の服装アドバイス:",
    ]
    for item in advice_list:
        lines.append(f"   • {item}")
    lines.append("=" * 50)

    return "\n".join(lines)


def main():
    import os
    import argparse

    parser = argparse.ArgumentParser(
        description="現在地の天気を取得して服装をアドバイスします"
    )
    parser.add_argument(
        "--api-key", "-k",
        default=os.environ.get("OPENWEATHER_API_KEY", ""),
        help="OpenWeatherMap APIキー (環境変数 OPENWEATHER_API_KEY でも指定可)",
    )
    parser.add_argument(
        "--city", "-c",
        help="都市名で直接指定する場合 (例: Tokyo)",
    )
    args = parser.parse_args()

    if not args.api_key:
        print("エラー: OpenWeatherMap APIキーが必要です。")
        print("  --api-key オプション か 環境変数 OPENWEATHER_API_KEY で指定してください。")
        print("  APIキーは https://openweathermap.org/api で無料取得できます。")
        sys.exit(1)

    try:
        # 位置情報を取得
        if args.city:
            # 都市名指定の場合は都市名で天気を取得
            params = urllib.parse.urlencode({
                "q": args.city,
                "appid": args.api_key,
                "units": "metric",
                "lang": "ja",
            })
            url = f"https://api.openweathermap.org/data/2.5/weather?{params}"
            try:
                with urllib.request.urlopen(url, timeout=10) as response:
                    weather = json.loads(response.read().decode())
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    raise RuntimeError("APIキーが無効です。")
                if e.code == 404:
                    raise RuntimeError(f"都市 '{args.city}' が見つかりません。")
                raise RuntimeError(f"天気APIエラー (HTTP {e.code})")

            location = {
                "city": weather.get("name", args.city),
                "regionName": "",
                "country": weather.get("sys", {}).get("country", ""),
            }
        else:
            print("位置情報を取得中...")
            location = get_location_by_ip()
            print("天気情報を取得中...")
            weather = get_weather(location["lat"], location["lon"], args.api_key)

        print(format_weather_report(location, weather))

    except RuntimeError as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
