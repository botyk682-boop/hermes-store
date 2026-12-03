# -*- coding: utf-8 -*-
"""Движок анимаций HERMES.

    ParticleField  — живой фон: частицы-«искры» и мягкие световые пятна,
                    движется сам, без участия пользователя;
    animate        — универсальный тайминг-хелпер (after + easing);
    slide_item     — анимация скольжения элементов canvas (переходы экранов);
    fade_window    — плавное появление/исчезание окна (alpha);
    shake_window   — «встряхивание» окна при ошибке входа;
    count_up       — анимированный счётчик чисел (статистика).
"""
import math
import random
import tkinter as tk


def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    return t * t * (3 - 2 * t)


def animate(widget, ms: int, step, done=None, fps: int = 60):
    """Универсальная анимация: step(k) вызывается с k от 0 до 1 (easing снаружи).

    Возвращает функцию cancel(). Безопасна для уничтоженных виджетов.
    """
    state = {"cancelled": False}
    frames = max(1, int(ms / (1000 / fps)))
    delay = max(1, int(ms / frames))

    def frame(i):
        if state["cancelled"]:
            return
        try:
            step(i / frames)
        except tk.TclError:
            return
        if i >= frames:
            if done:
                try:
                    done()
                except tk.TclError:
                    pass
            return
        widget.after(delay, lambda: frame(i + 1))

    widget.after(delay, lambda: frame(1))
    return lambda: state.update(cancelled=True)


def slide_item(canvas, item, dx: float, dy: float, ms=180, done=None):
    """Скольжение элемента canvas на (dx, dy) за ms миллисекунд."""
    steps = 14
    progress = {"i": 0}
    state = {"cancelled": False}

    def tick():
        if state["cancelled"]:
            return
        progress["i"] += 1
        k = ease_out_cubic(min(1.0, progress["i"] / steps))
        canvas.move(item, dx / steps, dy / steps)
        if progress["i"] < steps:
            canvas.after(ms // steps, tick)
        elif done:
            done()

    canvas.after(ms // steps, tick)
    return lambda: state.update(cancelled=True)


def fade_window(window, start=0.0, finish=1.0, ms=280, done=None):
    """Плавное изменение прозрачности окна (Windows поддерживает -alpha)."""
    try:
        window.attributes("-alpha", start)
    except tk.TclError:
        if done:
            done()
        return

    def step(k):
        window.attributes("-alpha", start + (finish - start) * k)

    animate(window, ms, step, done=done)


def shake_window(window, ms=420):
    """Горизонтальное «встряхивание» окна (ошибка входа)."""
    if window.winfo_rootx() == 0 and window.winfo_rooty() == 0:
        window.update_idletasks()
    base_x, base_y = window.winfo_x(), window.winfo_y()
    offsets = [10, -10, 8, -8, 5, -5, 2, -2, 0]

    def step(k):
        idx = min(len(offsets) - 1, int(k * len(offsets)))
        window.wm_geometry(f"+{base_x + offsets[idx]}+{base_y}")

    animate(window, ms, step)
    window.after(ms, lambda: window.wm_geometry(f"+{base_x}+{base_y}"))


def cancel_all_afters(window):
    """Отменить все запланированные after-колбэки перед закрытием окна.

    Используется «сырой» after cancel: команды колбэков остаются в реестре
    виджетов и корректно удаляются штатным destroy (иначе — двойное удаление).
    """
    try:
        ids = window.tk.call("after", "info")
    except Exception:  # noqa: BLE001
        return
    for after_id in ids:
        try:
            window.tk.call("after", "cancel", after_id)
        except Exception:  # noqa: BLE001
            pass


def count_up(label, target: float, formatter=None, ms=900):
    """Число «набегает» от 0 до target (для статистики на главном экране)."""
    formatter = formatter or (lambda v: str(int(v)))

    def step(k):
        label.config(text=formatter(target * ease_out_cubic(k)))

    animate(label, ms, step)


def stagger_windows(canvas, items, dy=18, step=45, ms=260):
    """Каскадное появление: элементы «всплывают» снизу друг за другом."""
    for i, item in enumerate(items):
        x, y = canvas.coords(item)
        canvas.move(item, 0, dy)

        def restore(item=item, y=y, x=x):
            animate(canvas, ms, lambda k: canvas.coords(item, x, y - dy * (1 - ease_out_cubic(k))))

        canvas.after(i * step, restore)


def rounded_points(x1, y1, x2, y2, r=14):
    """Точки для скруглённого прямоугольника (polygon + smooth=True)."""
    return [
        x1 + r, y1, x2 - r, y1, x2, y1,
        x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2,
        x1, y2 - r, x1, y1 + r, x1, y1,
    ]


def rounded_rect(canvas, x1, y1, x2, y2, r=14, fill="#1B2028", outline="", width=1, **kw):
    """Скруглённая «карточка» на canvas."""
    return canvas.create_polygon(
        rounded_points(x1, y1, x2, y2, r), smooth=True, fill=fill,
        outline=outline, width=width, **kw
    )


# --------------------------------------------------------------------- фон окна
class ParticleField:
    """Живой фон: дрейфующие искры + пульсирующие световые пятна.

    Работает сам по себе после start(); останавливается вместе с окном
    (каждый тик проверяет существование canvas).
    """

    def __init__(self, canvas, spark_count=26, glow_count=4, tag="bgfx"):
        self.canvas = canvas
        self.tag = tag
        self.sparks = []
        self.glows = []
        self.w = 1000
        self.h = 600
        self._job = None
        self._time = 0.0

        spark_palette = ["#F37021", "#F37021", "#C9A227", "#8A5A2B", "#5A6473"]
        for _ in range(spark_count):
            self.sparks.append(
                {
                    "x": random.uniform(0, self.w), "y": random.uniform(0, self.h),
                    "r": random.uniform(1.2, 3.2),
                    "vy": random.uniform(0.25, 0.9), "vx": random.uniform(-0.15, 0.15),
                    "phase": random.uniform(0, math.tau),
                    "color": random.choice(spark_palette),
                }
            )
        glow_palette = [("#231509", 150), ("#1E1A0D", 130), ("#121A22", 170), ("#251206", 120)]
        for i in range(glow_count):
            color, radius = glow_palette[i % len(glow_palette)]
            self.glows.append(
                {
                    "x": random.uniform(0, self.w), "y": random.uniform(0, self.h),
                    "r": radius, "dx": random.uniform(-0.12, 0.12),
                    "dy": random.uniform(-0.08, 0.08),
                    "phase": random.uniform(0, math.tau),
                    "color": color,
                }
            )
        canvas.tag_lower(tag)

    # -------------------------------------------------------------- управление
    def start(self, interval_ms=30):
        self._tick()
        return self

    def stop(self):
        if self._job:
            try:
                self.canvas.after_cancel(self._job)
            except (tk.TclError, ValueError):
                pass
            self._job = None

    def resize(self, w, h):
        self.w, self.h = max(50, w), max(50, h)
        for s in self.sparks:
            s["x"] = min(s["x"], self.w)
            s["y"] = min(s["y"], self.h)
        for g in self.glows:
            g["x"] = min(g["x"], self.w)
            g["y"] = min(g["y"], self.h)

    # -------------------------------------------------------------------- тик
    def _tick(self):
        try:
            if not self.canvas.winfo_exists():
                return
        except tk.TclError:
            return
        self._time += 0.05
        c = self.canvas
        c.delete(self.tag)

        # мягкие «световые пятна» — медленно дрейфуют и пульсируют
        for g in self.glows:
            g["x"] += g["dx"]
            g["y"] += g["dy"]
            if not (-g["r"] < g["x"] < self.w + g["r"]):
                g["dx"] *= -1
            if not (-g["r"] < g["y"] < self.h + g["r"]):
                g["dy"] *= -1
            pulse = 1 + 0.18 * math.sin(self._time * 0.8 + g["phase"])
            r = g["r"] * pulse
            c.create_oval(
                g["x"] - r, g["y"] - r, g["x"] + r, g["y"] + r,
                fill=g["color"], outline="", tags=self.tag,
            )

        # искры — всплывают вверх с лёгким покачиванием
        for s in self.sparks:
            s["y"] -= s["vy"]
            sway = math.sin(self._time + s["phase"]) * s["vx"] * 3
            if s["y"] < -8:
                s["y"] = self.h + 8
                s["x"] = random.uniform(0, self.w)
            c.create_oval(
                s["x"] - s["r"] + sway, s["y"] - s["r"],
                s["x"] + s["r"] + sway, s["y"] + s["r"],
                fill=s["color"], outline="", tags=self.tag,
            )

        c.tag_lower(self.tag)
        self._job = self.canvas.after(30, self._tick)
