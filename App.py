import ipaddress
import os
import threading
import tkinter as tk
import tkinter.font as tkFont
import webbrowser
from pathlib import Path

import requests

from animated_background import AnimatedWeatherCanvas


API_BASE_URL = "https://dataservice.accuweather.com"
LOCATION_SEARCH_URL = f"{API_BASE_URL}/locations/v1/cities/search"
IP_LOCATION_URL = f"{API_BASE_URL}/locations/v1/cities/ipaddress"
CURRENT_CONDITIONS_URL = f"{API_BASE_URL}/currentconditions/v1"
PUBLIC_IP_URL = "https://api.ipify.org"
ACCUWEATHER_URL = "https://www.accuweather.com"

WINDOW_WIDTH = 430
WINDOW_HEIGHT = 720
MAX_CITY_LENGTH = 100
MAX_API_KEY_LENGTH = 512
CARD_BACKGROUND = "#16283E"
TEXT_PRIMARY = "#FFFFFF"
TEXT_SECONDARY = "#D6E7F5"
ACCENT = "#31B7F4"


def load_api_key():
    env_key = os.getenv("ACCUWEATHER_API_KEY", "").strip()
    if env_key:
        return env_key

    key_path = Path(__file__).with_name("API_Key.txt")
    try:
        with key_path.open(encoding="utf-8") as key_file:
            return key_file.read(MAX_API_KEY_LENGTH + 1).strip()
    except (OSError, UnicodeError):
        return ""


def request_json(url, params=None, headers=None):
    try:
        response = requests.get(
            url,
            params=params or {},
            headers=headers or {},
            timeout=10,
        )
    except requests.RequestException:
        return None, "Network request failed."

    try:
        data = response.json()
    except ValueError:
        return None, f"Invalid response from server (HTTP {response.status_code})."

    if response.status_code != 200:
        messages = {
            400: "The remote service rejected the request.",
            401: "API authorization failed.",
            403: "API access was denied.",
            404: "Requested weather data was not found.",
            429: "API request limit reached. Please try again later.",
        }
        return None, messages.get(
            response.status_code,
            f"Remote service returned HTTP {response.status_code}.",
        )

    return data, None


def api_headers(api_key):
    return {
        "Authorization": f"Bearer {api_key}",
        "Accept-Encoding": "gzip,deflate",
    }


def validate_api_key(api_key):
    key = load_api_key() if api_key is None else api_key
    if not isinstance(key, str):
        return None, "AccuWeather API key is not configured."
    key = key.strip()
    if not key or "your_accuweather_api_key" in key.lower():
        return None, "AccuWeather API key is not configured."
    if (
        len(key) > MAX_API_KEY_LENGTH
        or not key.isascii()
        or any(not 33 <= ord(character) <= 126 for character in key)
    ):
        return None, "AccuWeather API key is invalid."
    return key, None


def validate_city(city):
    if not isinstance(city, str):
        return None, "Please enter a valid city name."

    city = city.strip()
    if not city:
        return None, "Please enter a city name."
    if len(city) > MAX_CITY_LENGTH:
        return None, f"City name must be {MAX_CITY_LENGTH} characters or fewer."
    if any(ord(character) < 32 or ord(character) == 127 for character in city):
        return None, "City name contains invalid characters."
    return city, None


def valid_location_key(location_key):
    return (
        isinstance(location_key, str)
        and 1 <= len(location_key) <= 64
        and location_key.isascii()
        and all(
            character.isalnum() or character in "-_"
            for character in location_key
        )
    )


def metric_value(measurement):
    if not isinstance(measurement, dict):
        return None
    metric = measurement.get("Metric")
    return metric.get("Value") if isinstance(metric, dict) else None


def fetch_conditions_for_location(location, headers):
    if not isinstance(location, dict):
        return {"error": "Incomplete location data received."}

    location_key = location.get("Key")
    if not valid_location_key(location_key):
        return {"error": "Incomplete location data received."}

    conditions, error = request_json(
        f"{CURRENT_CONDITIONS_URL}/{location_key}",
        params={"language": "en-us", "details": "true"},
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
    temperature = metric_value(current.get("Temperature"))
    weather_text = current.get("WeatherText")
    weather_icon = current.get("WeatherIcon")
    if (
        not isinstance(temperature, (int, float))
        or not isinstance(weather_text, str)
        or not isinstance(weather_icon, int)
    ):
        return {"error": "Incomplete weather data received."}

    location_name = location.get("LocalizedName") or "Current location"
    country = location.get("Country") or {}
    country_name = country.get("LocalizedName") if isinstance(country, dict) else ""
    display_name = ", ".join(part for part in (location_name, country_name) if part)

    wind = current.get("Wind") or {}
    wind_speed = (
        metric_value(wind.get("Speed")) if isinstance(wind, dict) else None
    )

    return {
        "city": display_name,
        "temp": temperature,
        "desc": weather_text,
        "icon": weather_icon,
        "feels_like": metric_value(current.get("RealFeelTemperature")),
        "humidity": current.get("RelativeHumidity"),
        "wind_speed": wind_speed,
    }


def fetch_weather(city, api_key=None):
    city, error = validate_city(city)
    if error:
        return {"error": error}

    key, error = validate_api_key(api_key)
    if error:
        return {"error": error}

    headers = api_headers(key)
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

    return fetch_conditions_for_location(locations[0], headers)


def fetch_weather_by_location(api_key=None):
    key, error = validate_api_key(api_key)
    if error:
        return {"error": error}

    public_ip_data, error = request_json(
        PUBLIC_IP_URL,
        params={"format": "json"},
    )
    if error:
        return {"error": f"Could not detect location: {error}"}

    public_ip = public_ip_data.get("ip") if isinstance(public_ip_data, dict) else None
    try:
        public_ip = str(ipaddress.ip_address(public_ip))
    except (TypeError, ValueError):
        return {"error": "Could not detect a valid public IP address."}

    headers = api_headers(key)
    location, error = request_json(
        IP_LOCATION_URL,
        params={"q": public_ip, "language": "en-us"},
        headers=headers,
    )
    if error:
        return {"error": f"Could not detect location: {error}"}

    return fetch_conditions_for_location(location, headers)


def add_shadowed_text(canvas, x, y, text, font, fill, anchor="center"):
    shadow = canvas.create_text(
        x + 1,
        y + 2,
        text=text,
        font=font,
        fill="#24425C",
        anchor=anchor,
        tags=("ui",),
    )
    foreground = canvas.create_text(
        x,
        y,
        text=text,
        font=font,
        fill=fill,
        anchor=anchor,
        tags=("ui",),
    )
    return shadow, foreground


def set_canvas_text(canvas, items, text, fill=None):
    for item in items:
        canvas.itemconfigure(item, text=text)
    if fill is not None:
        canvas.itemconfigure(items[1], fill=fill)


def create_rounded_rectangle(canvas, x1, y1, x2, y2, radius, **options):
    points = (
        x1 + radius,
        y1,
        x2 - radius,
        y1,
        x2,
        y1,
        x2,
        y1 + radius,
        x2,
        y2 - radius,
        x2,
        y2,
        x2 - radius,
        y2,
        x1 + radius,
        y2,
        x1,
        y2,
        x1,
        y2 - radius,
        x1,
        y1 + radius,
        x1,
        y1,
    )
    return canvas.create_polygon(points, smooth=True, **options)


def main():
    root = tk.Tk()
    root.title("Weather")
    screen_x = max(0, (root.winfo_screenwidth() - WINDOW_WIDTH) // 2)
    screen_y = max(0, (root.winfo_screenheight() - WINDOW_HEIGHT) // 2)
    root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{screen_x}+{screen_y}")
    root.resizable(False, False)
    root.attributes("-alpha", 1.0)

    assets = Path(__file__).with_name("assets")
    app_icon = tk.PhotoImage(file=assets / "app_icon.png")
    root.iconphoto(True, app_icon)

    canvas = AnimatedWeatherCanvas(root, WINDOW_WIDTH, WINDOW_HEIGHT)
    canvas.pack(fill="both", expand=True)

    heading_font = tkFont.Font(family="Segoe UI Semibold", size=11)
    city_font = tkFont.Font(family="Segoe UI Semibold", size=23)
    temperature_font = tkFont.Font(family="Segoe UI Light", size=72)
    degree_font = tkFont.Font(family="Segoe UI Light", size=30)
    condition_font = tkFont.Font(family="Segoe UI", size=17)
    status_font = tkFont.Font(family="Segoe UI", size=10)
    control_font = tkFont.Font(family="Segoe UI Semibold", size=10)

    canvas.create_text(
        24,
        25,
        text="WEATHER NOW",
        font=heading_font,
        fill=TEXT_SECONDARY,
        anchor="nw",
        tags=("ui",),
    )
    canvas.create_text(
        WINDOW_WIDTH - 24,
        25,
        text="LIVE",
        font=heading_font,
        fill="#A9F1C6",
        anchor="ne",
        tags=("ui",),
    )

    create_rounded_rectangle(
        canvas,
        50,
        72,
        WINDOW_WIDTH - 50,
        202,
        18,
        fill="#112A42",
        outline="#86A9C3",
        width=1,
        stipple="gray50",
        tags=("ui",),
    )
    entry_city = tk.Entry(
        canvas,
        font=control_font,
        bg="#243B53",
        fg=TEXT_PRIMARY,
        insertbackground=TEXT_PRIMARY,
        selectbackground=ACCENT,
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground="#54748F",
        highlightcolor=ACCENT,
    )

    search_button = tk.Button(
        canvas,
        text="Search",
        font=control_font,
        bg=ACCENT,
        fg="#082238",
        activebackground="#6AD3FF",
        activeforeground="#082238",
        relief="flat",
        bd=0,
        cursor="hand2",
        padx=13,
        pady=6,
    )

    location_button = tk.Button(
        canvas,
        text="◎  Use My Location",
        font=control_font,
        bg="#29445F",
        fg=TEXT_PRIMARY,
        activebackground="#375B7B",
        activeforeground=TEXT_PRIMARY,
        relief="flat",
        bd=0,
        cursor="hand2",
        pady=7,
    )

    canvas.create_window(
        166,
        113,
        window=entry_city,
        width=210,
        height=42,
        anchor="center",
        tags=("ui",),
    )
    canvas.create_window(
        333,
        113,
        window=search_button,
        width=82,
        height=42,
        anchor="center",
        tags=("ui",),
    )
    canvas.create_window(
        WINDOW_WIDTH / 2,
        169,
        window=location_button,
        width=310,
        height=42,
        anchor="center",
        tags=("ui",),
    )

    city_items = add_shadowed_text(
        canvas,
        WINDOW_WIDTH / 2,
        245,
        "Search for a city",
        city_font,
        TEXT_PRIMARY,
    )
    temperature_items = add_shadowed_text(
        canvas,
        WINDOW_WIDTH / 2,
        345,
        "--",
        temperature_font,
        TEXT_PRIMARY,
    )
    degree_items = add_shadowed_text(
        canvas,
        285,
        300,
        "°",
        degree_font,
        TEXT_PRIMARY,
        anchor="nw",
    )
    condition_items = add_shadowed_text(
        canvas,
        WINDOW_WIDTH / 2,
        425,
        "Current conditions",
        condition_font,
        TEXT_PRIMARY,
    )
    status_items = add_shadowed_text(
        canvas,
        WINDOW_WIDTH / 2,
        480,
        "Enter a city or use your approximate location",
        status_font,
        TEXT_SECONDARY,
    )

    create_rounded_rectangle(
        canvas,
        38,
        515,
        WINDOW_WIDTH - 38,
        602,
        18,
        fill=CARD_BACKGROUND,
        outline="#53708B",
        width=1,
        tags=("ui",),
    )
    for x in (156, 274):
        canvas.create_line(
            x,
            532,
            x,
            586,
            fill="#49647E",
            width=1,
            tags=("ui",),
        )

    for label, x in (
        ("FEELS LIKE", 97),
        ("HUMIDITY", 215),
        ("WIND", 333),
    ):
        canvas.create_text(
            x,
            540,
            text=label,
            font=status_font,
            fill="#9FC2DB",
            tags=("ui",),
        )

    feels_like_item = canvas.create_text(
        97,
        571,
        text="--",
        font=condition_font,
        fill=TEXT_PRIMARY,
        tags=("ui",),
    )
    humidity_item = canvas.create_text(
        215,
        571,
        text="--",
        font=condition_font,
        fill=TEXT_PRIMARY,
        tags=("ui",),
    )
    wind_item = canvas.create_text(
        333,
        571,
        text="--",
        font=condition_font,
        fill=TEXT_PRIMARY,
        tags=("ui",),
    )

    canvas.create_text(
        WINDOW_WIDTH / 2,
        625,
        text="Location detection uses your public IP and may reflect a VPN.",
        font=status_font,
        fill="#D5E5F2",
        width=350,
        justify="center",
        tags=("ui",),
    )

    accuweather_logo = tk.PhotoImage(file=assets / "accuweather.png")
    attribution = tk.Label(
        canvas,
        image=accuweather_logo,
        bg="#2C2B27",
        cursor="hand2",
        padx=9,
        pady=6,
    )
    attribution.bind(
        "<Button-1>", lambda _event: webbrowser.open_new(ACCUWEATHER_URL)
    )
    canvas.create_window(
        WINDOW_WIDTH / 2,
        683,
        window=attribution,
        anchor="center",
        tags=("ui",),
    )

    def set_temperature(text):
        set_canvas_text(canvas, temperature_items, text)
        bounds = canvas.bbox(temperature_items[1])
        if bounds:
            degree_x = bounds[2] + 5
            degree_y = bounds[1] + 5
            canvas.coords(degree_items[0], degree_x + 1, degree_y + 2)
            canvas.coords(degree_items[1], degree_x, degree_y)

    def set_loading(is_loading, message):
        state = "disabled" if is_loading else "normal"
        search_button.config(state=state)
        location_button.config(state=state)
        set_canvas_text(canvas, status_items, message, TEXT_SECONDARY)

    def update_ui(result):
        search_button.config(state="normal")
        location_button.config(state="normal")
        if "error" in result:
            set_canvas_text(canvas, status_items, f"Error: {result['error']}", "#FFD2D2")
            return

        canvas.set_weather(result["icon"])
        set_canvas_text(canvas, city_items, result["city"])
        set_temperature(f"{result['temp']:.0f}")
        set_canvas_text(canvas, condition_items, result["desc"])
        set_canvas_text(canvas, status_items, "Updated just now · AccuWeather")
        feels_like = result.get("feels_like")
        humidity = result.get("humidity")
        wind_speed = result.get("wind_speed")
        canvas.itemconfigure(
            feels_like_item,
            text=f"{feels_like:.0f}°" if isinstance(feels_like, (int, float)) else "--",
        )
        canvas.itemconfigure(
            humidity_item,
            text=f"{humidity:.0f}%" if isinstance(humidity, (int, float)) else "--",
        )
        canvas.itemconfigure(
            wind_item,
            text=(
                f"{wind_speed:.0f} km/h"
                if isinstance(wind_speed, (int, float))
                else "--"
            ),
        )

    def run_request(fetcher, loading_message):
        set_loading(True, loading_message)

        def worker():
            result = fetcher()
            root.after(0, update_ui, result)

        threading.Thread(target=worker, daemon=True).start()

    def search_city(_event=None):
        city = entry_city.get().strip()
        if not city:
            set_canvas_text(canvas, status_items, "Please enter a city name.", "#FFD2D2")
            return
        run_request(lambda: fetch_weather(city), "Fetching weather data...")

    def use_location():
        run_request(
            fetch_weather_by_location,
            "Detecting approximate location...",
        )

    search_button.config(command=search_city)
    location_button.config(command=use_location)
    entry_city.bind("<Return>", search_city)
    set_temperature("--")
    entry_city.focus_set()
    root.mainloop()


if __name__ == "__main__":
    main()
