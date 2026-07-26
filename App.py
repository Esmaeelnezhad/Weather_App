import os
import threading
import tkinter as tk
import tkinter.font as tkFont
import webbrowser
from pathlib import Path

import requests


API_BASE_URL = "https://dataservice.accuweather.com"
LOCATION_SEARCH_URL = f"{API_BASE_URL}/locations/v1/cities/search"
CURRENT_CONDITIONS_URL = f"{API_BASE_URL}/currentconditions/v1"
ACCUWEATHER_URL = "https://www.accuweather.com"
DEFAULT_BACKGROUND = "#87CEEB"
WEATHER_COLOR_GROUPS = (
    ((1, 2, 30, 33, 34), "#FFD700"),
    ((3, 4, 6, 7, 8, 35, 36, 38), "#B0C4DE"),
    ((5, 11, 37), "#D3D3D3"),
    ((12, 13, 14, 18, 26, 39, 40), "#4682B4"),
    ((15, 16, 17, 41, 42), "#4F5D75"),
    ((19, 20, 21, 22, 23, 24, 25, 29, 31, 43, 44), "#F0F8FF"),
    ((32,), "#778899"),
)


def load_api_key():
    env_key = os.getenv("ACCUWEATHER_API_KEY", "").strip()
    if env_key:
        return env_key

    key_path = Path(__file__).with_name("API_Key.txt")
    try:
        return key_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


def request_json(url, params, headers):
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
    except requests.RequestException as error:
        return None, f"Network error: {error}"

    try:
        data = response.json()
    except ValueError:
        return None, f"Invalid response from server (HTTP {response.status_code})."

    if response.status_code != 200:
        message = ""
        if isinstance(data, dict):
            message = data.get("Message") or data.get("message") or data.get("title")
        return None, message or f"HTTP {response.status_code}"

    return data, None


def fetch_weather(city, api_key=None):
    api_key = api_key or load_api_key()
    if not api_key or "YOUR_ACCUWEATHER_API_KEY" in api_key:
        return {"error": "AccuWeather API key is not configured."}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept-Encoding": "gzip,deflate",
    }
    locations, error = request_json(
        LOCATION_SEARCH_URL,
        params={"q": city, "language": "en-us"},
        headers=headers,
    )
    if error:
        return {"error": error}
    if not isinstance(locations, list):
        return {"error": "Invalid location response received."}
    if not locations:
        return {"error": "City not found."}

    location = locations[0]
    if not isinstance(location, dict) or not location.get("Key"):
        return {"error": "Incomplete location data received."}

    conditions, error = request_json(
        f"{CURRENT_CONDITIONS_URL}/{location['Key']}",
        params={"language": "en-us", "details": "false"},
        headers=headers,
    )
    if error:
        return {"error": error}
    if (
        not isinstance(conditions, list)
        or not conditions
        or not isinstance(conditions[0], dict)
    ):
        return {"error": "Incomplete weather data received."}

    current = conditions[0]
    temperature_data = current.get("Temperature") or {}
    metric_data = (
        temperature_data.get("Metric")
        if isinstance(temperature_data, dict)
        else None
    )
    temperature = metric_data.get("Value") if isinstance(metric_data, dict) else None
    weather_text = current.get("WeatherText")
    weather_icon = current.get("WeatherIcon")
    if (
        not isinstance(temperature, (int, float))
        or not isinstance(weather_text, str)
        or not isinstance(weather_icon, int)
    ):
        return {"error": "Incomplete weather data received."}

    location_name = location.get("LocalizedName") or city
    country = location.get("Country") or {}
    country_name = country.get("LocalizedName") if isinstance(country, dict) else ""
    display_name = ", ".join(part for part in (location_name, country_name) if part)

    return {
        "city": display_name,
        "temp": temperature,
        "desc": weather_text,
        "icon": weather_icon,
    }


def background_color_for(icon_number):
    for icon_numbers, color in WEATHER_COLOR_GROUPS:
        if icon_number in icon_numbers:
            return color
    return DEFAULT_BACKGROUND


def main():
    root = tk.Tk()
    root.title("Weather App")
    root.geometry("400x300")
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

    logo_path = Path(__file__).with_name("assets") / "accuweather.png"
    accuweather_logo = tk.PhotoImage(file=logo_path)
    attribution = tk.Label(
        frame,
        image=accuweather_logo,
        bg="#2C2B27",
        cursor="hand2",
        padx=8,
        pady=4,
    )
    attribution.pack(pady=(6, 0))
    attribution.bind(
        "<Button-1>", lambda _event: webbrowser.open_new(ACCUWEATHER_URL)
    )

    def set_background(color):
        for widget in (root, frame, lbl, label_result):
            widget.config(bg=color)

    def update_ui(result):
        btn_get.config(state="normal")
        if "error" in result:
            label_result.config(text=f"Error: {result['error']}")
        else:
            set_background(background_color_for(result["icon"]))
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
