# -*- coding: utf-8 -*-
"""Окно входа HERMES.

Анимации: плавное появление окна, «встряхивание» при ошибке, живой фон.
Безопасность: пароли проверяются по PBKDF2-хэшу; после 5 неудачных попыток
вход блокируется на 20 секунд (защита от перебора).
"""
import tkinter as tk
from tkinter import messagebox

from . import theme
from .anim import ParticleField, cancel_all_afters, fade_window, shake_window, rounded_rect
from .widgets import AnimatedButton, Field

MAX_ATTEMPTS = 5
LOCK_SECONDS = 20


class LoginWindow(tk.Tk):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.result_user = None
        self._attempts = 0
        self._locked = False

        theme.setup_style(self)
        self.title("HERMES — вход в систему")
        self.configure(bg=theme.COLORS["bg"])
        self.geometry("960x640")
        self.minsize(860, 600)
        self._center()
        self.protocol("WM_DELETE_WINDOW", self._close)

        # живой фон
        self.canvas = tk.Canvas(self, bg=theme.COLORS["bg"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.particles = ParticleField(self.canvas).start()

        self._card_tag = "login_card"
        self._build_card()
        self.canvas.bind("<Configure>", self._relayout)

        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
        fade_window(self, 0.0, 1.0, 320)

    # ------------------------------------------------------------------ каркас
    def _center(self):
        self.update_idletasks()
        w, h = 960, 640
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2 - 20
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build_card(self):
        c = self.canvas
        self.card = tk.Frame(c, bg=theme.COLORS["panel"],
                             highlightthickness=1, highlightbackground=theme.COLORS["line"])
        self.card_bg = rounded_rect(
            c, 0, 0, 1, 1, r=22, fill=theme.COLORS["panel"],
            outline=theme.COLORS["line"], tags=self._card_tag)
        self.card_item = c.create_window(
            -999, -999, window=self.card, width=440, height=520,
            anchor="center", tags=self._card_tag)

        pad = {"padx": 34}
        tk.Label(self.card, text="HERMES", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["orange"], font=theme.FONTS["h1"]).pack(pady=(26, 0))
        tk.Label(self.card, text="М А Г А З И Н   О Д Е Ж Д Ы", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["muted"], font=theme.FONTS["small_b"]).pack(pady=(0, 6))
        tk.Frame(self.card, bg=theme.COLORS["gold"], height=2, width=150).pack(pady=(2, 14))
        tk.Label(self.card, text="ВХОД В СИСТЕМУ", bg=theme.COLORS["panel"],
                 fg=theme.COLORS["cream"], font=theme.FONTS["small_b"]).pack()

        self.f_login = Field(self.card, "Логин", width=26, bg=theme.COLORS["panel"])
        self.f_login.pack(fill="x", padx=34, pady=(12, 6))
        self.f_password = Field(self.card, "Пароль", show="•", width=26,
                                bg=theme.COLORS["panel"])
        self.f_password.pack(fill="x", padx=34, pady=(2, 2))
        self.f_password.entry.bind("<Return>", lambda e: self._login())

        self.error_label = tk.Label(self.card, text="", bg=theme.COLORS["panel"],
                                    fg=theme.COLORS["danger"], font=theme.FONTS["small"],
                                    wraplength=370, justify="left")
        self.error_label.pack(fill="x", padx=34, pady=(4, 2))

        self.login_btn = AnimatedButton(self.card, "Войти", self._login,
                                        kind="primary", size="lg")
        self.login_btn.pack(fill="x", padx=34, pady=(4, 8))

        hint = tk.Frame(self.card, bg=theme.COLORS["bg2"])
        hint.pack(fill="x", padx=34, pady=(4, 16))
        tk.Label(hint, text="ДЕМО-ДОСТУП", bg=theme.COLORS["bg2"],
                 fg=theme.COLORS["gold"], font=theme.FONTS["small_b"]).pack(
            anchor="w", padx=12, pady=(8, 2))
        tk.Label(hint, text="администратор:  admin / admin123\n"
                            "пользователь:   demo / demo123",
                 bg=theme.COLORS["bg2"], fg=theme.COLORS["muted"],
                 font=theme.FONTS["mono"], justify="left").pack(
            anchor="w", padx=12, pady=(0, 8))

        self.footer_text = self.canvas.create_text(
            0, 0, text="Учебный проект · Шинько Сергей Владимирович · группа 22О",
            fill=theme.COLORS["muted"], font=theme.FONTS["small"], tags=self._card_tag)

        self.f_login.focus()

    # ------------------------------------------------------------------ раскладка
    def _relayout(self, event):
        w, h = event.width, event.height
        self.particles.resize(w, h)
        c = self.canvas
        cx, cy = w / 2, h / 2
        c.coords(self.card_item, cx, cy)
        c.coords(self.card_bg, *self._round_points(cx - 222, cy - 262,
                                                   cx + 222, cy + 262))
        c.coords(self.footer_text, cx, h - 28)

    @staticmethod
    def _round_points(x1, y1, x2, y2, r=22):
        from .anim import rounded_points
        return rounded_points(x1, y1, x2, y2, r)

    # ------------------------------------------------------------------ вход
    def _login(self):
        if self._locked:
            return
        login = self.f_login.get()
        password = self.f_password.entry.get()
        if not login or not password:
            self._fail("Введите логин и пароль")
            return
        user = self.db.authenticate(login, password)
        if not user:
            self._attempts += 1
            left = MAX_ATTEMPTS - self._attempts
            if self._attempts >= MAX_ATTEMPTS:
                self._lock()
            else:
                self._fail(f"Неверный логин или пароль. Осталось попыток: {left}")
            return
        self.db.log_action(user["id"], "ВХОД", f"Вход в систему ({user['role_name']})")
        self.result_user = user
        fade_window(self, 1.0, 0.0, 240, done=self.destroy)

    def _fail(self, message):
        self.error_label.config(text=message)
        shake_window(self)
        self.f_password.entry.delete(0, "end")
        self.f_password.focus()

    def _lock(self):
        self._locked = True
        self.login_btn.configure(state="disabled", bg=theme.COLORS["panel2"],
                                 cursor="arrow")

        def countdown(seconds):
            if seconds <= 0:
                self._locked = False
                self._attempts = 0
                self.login_btn.configure(state="normal", bg=theme.COLORS["orange"],
                                         cursor="hand2")
                self.error_label.config(text="")
                return
            self.error_label.config(
                text=f"Слишком много попыток. Подождите {seconds} сек.")
            self.after(1000, lambda: countdown(seconds - 1))

        countdown(LOCK_SECONDS)

    def _close(self):
        self.result_user = None
        self.destroy()

    def destroy(self):
        cancel_all_afters(self)
        self.particles.stop()
        super().destroy()
