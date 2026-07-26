import math
import random
import tkinter as tk


THUNDER_ICONS = {15, 16, 17, 41, 42}
RAIN_ICONS = {12, 13, 14, 18, 26, 39, 40}
SNOW_ICONS = {19, 20, 21, 22, 23, 24, 25, 29, 43, 44}
FOG_ICONS = {5, 11, 37}
CLOUD_ICONS = {3, 4, 6, 7, 8, 35, 36, 38}
NIGHT_ICONS = set(range(33, 45))


def weather_mode_for(icon_number):
    if icon_number in THUNDER_ICONS:
        return "thunder"
    if icon_number in RAIN_ICONS:
        return "rain"
    if icon_number in SNOW_ICONS:
        return "snow"
    if icon_number in FOG_ICONS:
        return "fog"
    if icon_number in CLOUD_ICONS:
        return "cloudy"
    return "clear"


def _blend(start, end, ratio):
    start_rgb = tuple(int(start[index : index + 2], 16) for index in (1, 3, 5))
    end_rgb = tuple(int(end[index : index + 2], 16) for index in (1, 3, 5))
    mixed = tuple(
        round(first + (second - first) * ratio)
        for first, second in zip(start_rgb, end_rgb)
    )
    return f"#{mixed[0]:02x}{mixed[1]:02x}{mixed[2]:02x}"


class AnimatedWeatherCanvas(tk.Canvas):
    FRAME_DELAY_MS = 50

    def __init__(self, master, width=430, height=720):
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
        )
        self.scene_width = width
        self.scene_height = height
        self._random = random.Random(2026)
        self._particles = []
        self._clouds = []
        self._stars = []
        self._sun_halo = None
        self._lightning = None
        self._frame = 0
        self._animation_job = None
        self._mode = "clear"
        self._is_night = False
        self.set_weather(1)
        self._animate()

    def destroy(self):
        if self._animation_job is not None:
            self.after_cancel(self._animation_job)
        super().destroy()

    def set_weather(self, icon_number):
        self._mode = weather_mode_for(icon_number)
        self._is_night = icon_number in NIGHT_ICONS
        self._particles.clear()
        self._clouds.clear()
        self._stars.clear()
        self._sun_halo = None
        self._lightning = None
        self.delete("background")
        self.delete("weather_fx")

        top, bottom = self._palette()
        self._draw_gradient(top, bottom)

        if self._is_night:
            self._draw_stars()

        if self._mode == "clear":
            if self._is_night:
                self._draw_moon(top)
            else:
                self._draw_sun()
            if icon_number in {2, 3, 34, 35}:
                self._draw_cloud(25, 170, 0.7, 0, "#F6FAFF")
        elif self._mode == "cloudy":
            self._draw_cloud(-40, 130, 1.05, 0, "#F4F7FB")
            self._draw_cloud(190, 220, 0.82, 1, "#DDE7F2")
            self._draw_cloud(40, 460, 0.62, 2, "#ECF3FA")
        elif self._mode == "fog":
            self._draw_cloud(80, 120, 0.9, 0, "#EFF3F6")
            self._draw_fog()
        elif self._mode in {"rain", "thunder"}:
            self._draw_cloud(-20, 110, 1.25, 0, "#B6C5D6")
            self._draw_cloud(190, 170, 0.9, 1, "#8FA3B8")
            self._draw_rain()
            if self._mode == "thunder":
                self._draw_lightning()
        elif self._mode == "snow":
            self._draw_cloud(-20, 110, 1.15, 0, "#EAF1F8")
            self._draw_cloud(210, 180, 0.8, 1, "#D8E4EF")
            self._draw_snow()

        self.tag_lower("weather_fx")
        self.tag_lower("background")

    def _palette(self):
        if self._is_night:
            if self._mode in {"rain", "thunder"}:
                return "#07111F", "#182D46"
            if self._mode == "snow":
                return "#101B38", "#526B8E"
            return "#07152F", "#173F73"

        palettes = {
            "clear": ("#137BD1", "#61D4F4"),
            "cloudy": ("#506C8A", "#AFC9DA"),
            "fog": ("#718392", "#C5D1D8"),
            "rain": ("#213A57", "#527D9F"),
            "thunder": ("#141E30", "#35495E"),
            "snow": ("#7189A6", "#D7EAF5"),
        }
        return palettes[self._mode]

    def _draw_gradient(self, top, bottom):
        bands = 90
        band_height = self.scene_height / bands
        for index in range(bands):
            ratio = index / (bands - 1)
            self.create_rectangle(
                0,
                index * band_height,
                self.scene_width,
                (index + 1) * band_height + 1,
                fill=_blend(top, bottom, ratio),
                outline="",
                tags=("background",),
            )

    def _draw_sun(self):
        x, y = 350, 235
        self._sun_halo = self.create_oval(
            x - 64,
            y - 64,
            x + 64,
            y + 64,
            fill="#FFD86B",
            outline="",
            stipple="gray25",
            tags=("weather_fx",),
        )
        self.create_oval(
            x - 42,
            y - 42,
            x + 42,
            y + 42,
            fill="#FFE58A",
            outline="#FFF0B8",
            width=2,
            tags=("weather_fx",),
        )

    def _draw_moon(self, sky_color):
        self.create_oval(
            307,
            187,
            393,
            273,
            fill="#FFF1B8",
            outline="",
            tags=("weather_fx",),
        )
        self.create_oval(
            335,
            170,
            410,
            250,
            fill=sky_color,
            outline="",
            tags=("weather_fx",),
        )

    def _draw_stars(self):
        for _ in range(28):
            x = self._random.randint(16, self.scene_width - 16)
            y = self._random.randint(25, 310)
            radius = self._random.choice((1, 1, 2))
            item = self.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                fill=self._random.choice(("#FFFFFF", "#BFE3FF", "#FFF2B5")),
                outline="",
                tags=("weather_fx",),
            )
            self._stars.append(item)

    def _draw_cloud(self, x, y, scale, index, color):
        tag = f"cloud_{index}"
        shapes = (
            (0, 28, 150, 72),
            (22, 5, 84, 65),
            (66, -12, 132, 65),
            (106, 14, 166, 66),
        )
        for left, top, right, bottom in shapes:
            self.create_oval(
                x + left * scale,
                y + top * scale,
                x + right * scale,
                y + bottom * scale,
                fill=color,
                outline="",
                tags=("weather_fx", tag),
            )
        self._clouds.append((tag, 0.18 + index * 0.07))

    def _draw_rain(self):
        for _ in range(42):
            x = self._random.randint(5, self.scene_width - 5)
            y = self._random.randint(210, self.scene_height)
            length = self._random.randint(10, 19)
            speed = self._random.uniform(7.0, 11.0)
            item = self.create_line(
                x,
                y,
                x - 3,
                y + length,
                fill="#8FD8FF",
                width=2,
                tags=("weather_fx",),
            )
            self._particles.append(("rain", item, speed, 0.0))

    def _draw_snow(self):
        for _ in range(38):
            x = self._random.randint(5, self.scene_width - 5)
            y = self._random.randint(200, self.scene_height)
            radius = self._random.randint(2, 5)
            speed = self._random.uniform(1.2, 3.2)
            phase = self._random.uniform(0, math.tau)
            item = self.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                fill="#FFFFFF",
                outline="",
                tags=("weather_fx",),
            )
            self._particles.append(("snow", item, speed, phase))

    def _draw_fog(self):
        for index in range(9):
            y = 230 + index * 48
            width = self._random.randint(180, 330)
            x = self._random.randint(-80, 120)
            item = self.create_line(
                x,
                y,
                x + width,
                y,
                fill="#E7EEF2",
                width=4,
                smooth=True,
                tags=("weather_fx",),
            )
            self._particles.append(("fog", item, 0.35 + index * 0.025, 0.0))

    def _draw_lightning(self):
        self._lightning = self.create_polygon(
            238,
            210,
            208,
            286,
            235,
            278,
            216,
            345,
            274,
            251,
            246,
            260,
            272,
            210,
            fill="#FFF07A",
            outline="#FFFACD",
            width=2,
            state="hidden",
            tags=("weather_fx",),
        )

    def _animate(self):
        self._frame += 1

        for tag, speed in self._clouds:
            self.move(tag, speed, 0)
            bounds = self.bbox(tag)
            if bounds and bounds[0] > self.scene_width + 30:
                self.move(tag, -(self.scene_width + bounds[2] - bounds[0] + 100), 0)

        for kind, item, speed, phase in self._particles:
            bounds = self.bbox(item)
            if not bounds:
                continue
            if kind == "rain":
                self.move(item, -1.2, speed)
                if bounds[1] > self.scene_height:
                    self.move(item, self._random.randint(50, 180), -self.scene_height)
            elif kind == "snow":
                drift = math.sin(self._frame * 0.08 + phase) * 0.7
                self.move(item, drift, speed)
                if bounds[1] > self.scene_height:
                    self.move(item, self._random.randint(-80, 80), -self.scene_height)
            elif kind == "fog":
                self.move(item, speed, 0)
                if bounds[0] > self.scene_width:
                    self.move(item, -(self.scene_width + bounds[2] - bounds[0]), 0)

        if self._sun_halo is not None:
            pulse = 64 + math.sin(self._frame * 0.08) * 5
            self.coords(
                self._sun_halo,
                350 - pulse,
                235 - pulse,
                350 + pulse,
                235 + pulse,
            )

        if self._stars and self._frame % 8 == 0:
            star = self._random.choice(self._stars)
            self.itemconfigure(
                star,
                fill=self._random.choice(("#FFFFFF", "#8ABFE8", "#FFF2B5")),
            )

        if self._lightning is not None:
            flash_frame = self._frame % 92
            self.itemconfigure(
                self._lightning,
                state="normal" if flash_frame in {0, 1, 2, 7} else "hidden",
            )

        self._animation_job = self.after(self.FRAME_DELAY_MS, self._animate)
