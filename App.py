import os
import threading
import tkinter as tk
import tkinter.font as tkFont
from pathlib import Path

import requests


API_URL = "https://api.openweathermap.org/data/2.5/weather"
DEFAULT_BACKGROUND = "#87CEEB"
WEATHER_COLORS = {
    "clear": "#FFD700",
    "clouds": "#B0C4DE",
    "rain": "#4682B4",
    "drizzle": "#4682B4",
    "thunderstorm": "#4F5D75",
    "snow": "#F0F8FF",
    "mist": "#D3D3D3",
    "fog": "#D3D3D3",
    "haze": "#D3D3D3",
    "smoke": "#D3D3D3",
    "dust": "#D2B48C",
    "sand": "#D2B48C",
    "squall": "#778899",
    "tornado": "#708090",
}


def load_api_key():
    env_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if env_key:
        return env_key

    key_path = Path(__file__).with_name("API_Key.txt")
    try:
        return key_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


def fetch_weather(city, api_key=None):
    api_key = api_key or load_api_key()
    if not api_key or "YOUR_OPENWEATHER_API_KEY" in api_key:
        return {"error": "OpenWeather API key is not configured."}

    params = {"q": city, "appid": api_key, "units": "metric", "lang": "en"}
    try:
        response = requests.get(API_URL, params=params, timeout=10)
    except requests.RequestException as error:
        return {"error": f"Network error: {error}"}

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError:
        return {"error": f"Invalid response from server (HTTP {response.status_code})."}

    if not isinstance(data, dict):
        return {"error": "Invalid response from server."}

    if response.status_code != 200:
        return {"error": data.get("message") or f"HTTP {response.status_code}"}

    main_data = data.get("main") or {}
    weather_items = data.get("weather") or []
    if (
        not isinstance(main_data, dict)
        or not isinstance(weather_items, list)
        or not weather_items
        or not isinstance(weather_items[0], dict)
        or "temp" not in main_data
    ):
        return {"error": "Incomplete weather data received."}

    weather = weather_items[0]
    return {
        "city": data.get("name", city),
        "temp": main_data["temp"],
        "desc": weather.get("description", ""),
        "condition": weather.get("main", ""),
    }


def background_color_for(condition):
    return WEATHER_COLORS.get(condition.casefold(), DEFAULT_BACKGROUND)


def main():
    root = tk.Tk()
    root.title("Weather App")
    root.geometry("400x250")
    root.resizable(False, False)

    roman_font = tkFont.Font(family="Arial", size=12, slant=tkFont.ROMAN)
    frame = tk.Frame(root, padx=10, pady=10)
    frame.pack(fill="both", expand=True)

    lbl = tk.Label(frame, text="City Name:", font=roman_font)
    lbl.pack(fill="x")

    entry_city = tk.Entry(frame, font=roman_font)
    entry_city.pack(fill="x", pady=6)

    btn_get = tk.Button(frame, text="Get Weather", font=roman_font)
    btn_get.pack(pady=6)

    label_result = tk.Label(
        frame, text="", justify="left", anchor="nw", font=roman_font
    )
    label_result.pack(fill="both", expand=True)

    def set_background(color):
        for widget in (root, frame, lbl, label_result):
            widget.config(bg=color)

    def update_ui(result):
        btn_get.config(state="normal")
        if "error" in result:
            label_result.config(text=f"Error: {result['error']}")
        else:
            set_background(background_color_for(result["condition"]))
            label_result.config(
                text=(
                    f"City: {result['city']}\n"
                    f"Temperature: {result['temp']:.1f} °C\n"
                    f"Condition: {result['desc']}"
                )
            )

    def on_click(_event=None):
        city = entry_city.get().strip()
        if not city:
            label_result.config(text="Please enter a city name.")
            return

        btn_get.config(state="disabled")
        label_result.config(text="Fetching weather data...")

        def worker():
            result = fetch_weather(city)
            root.after(0, update_ui, result)

        threading.Thread(target=worker, daemon=True).start()

    btn_get.config(command=on_click)
    entry_city.bind("<Return>", on_click)
    entry_city.focus_set()
    set_background(DEFAULT_BACKGROUND)
    root.mainloop()


if __name__ == "__main__":
    main()
