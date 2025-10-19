import tkinter as tk
import tkinter.font as tkFont
import requests
import threading

API_KEY = open("API_Key.txt" , "r")

def fetch_weather(city):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": API_KEY, "units": "metric", "lang": "en"}
    try:
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
    except Exception as e:
        return {"error": str(e)}
    if r.status_code == 200:
        main = data.get("main", {})
        weather = data.get("weather", [{}])[0]
        return {
            "city": data.get("name", city),
            "temp": main.get("temp"),
            "desc": weather.get("description", "")
        }
    else:
        return {"error": data.get("message", f"HTTP {r.status_code}")}

def background_color_for(desc):
    d = desc.lower()
    if "sun" in d or "clear" in d:
        return "#FFD700" 
    elif "cloud" in d:
        return "#B0C4DE" 
    elif "rain" in d:
        return "#4682B4"
    elif "snow" in d:
        return "#F0F8FF"
    elif "mist" in d or "fog" in d:
        return "#D3D3D3"
    else:
        return "#87CEEB" 

def on_click():
    city = entry_city.get().strip()
    if not city:
        label_result.config(text="Please enter a city name.")
        return
    btn_get.config(state="disabled")
    label_result.config(text="Fetching weather data...")

    def worker():
        result = fetch_weather(city)
        def update_ui():
            btn_get.config(state="normal")
            if "error" in result:
                label_result.config(text=f"Error: {result['error']}")
            else:
                desc = result['desc']
                color = background_color_for(desc)
                root.config(bg=color)
                frame.config(bg=color)
                lbl.config(bg=color)
                label_result.config(
                    text=f"City: {result['city']}\nTemperature: {result['temp']} °C\nCondition: {desc}"
                )
        root.after(0, update_ui)
    threading.Thread(target=worker, daemon=True).start()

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

btn_get = tk.Button(frame, text="Get Weather", command=on_click, font=roman_font)
btn_get.pack(pady=6)

label_result = tk.Label(frame, text="", justify="left", anchor="nw", font=roman_font)
label_result.pack(fill="both", expand=True)

root.mainloop()
