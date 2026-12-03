# -*- coding: utf-8 -*-
"""Генерация двух коротких видеороликов по теме презентации."""
import io
import math
import os
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

OUT = r'C:\Users\Sergey\Desktop\hermes-store\_build\media'
os.makedirs(OUT, exist_ok=True)

W, H = 1280, 720
FPS = 24
DURATION = 22
TOTAL = FPS * DURATION

NAVY = (11, 31, 50)
NAVY2 = (17, 48, 74)
TEAL = (32, 178, 164)
AMBER = (246, 190, 78)
WHITE = (245, 249, 252)
MUTED = (156, 178, 194)

F_REG = r'C:\Windows\Fonts\segoeui.ttf'
F_BOLD = r'C:\Windows\Fonts\segoeuib.ttf'
F_LIGHT = r'C:\Windows\Fonts\segoeuil.ttf'

f_title = ImageFont.truetype(F_BOLD, 62)
f_scene = ImageFont.truetype(F_BOLD, 50)
f_body = ImageFont.truetype(F_REG, 30)
f_small = ImageFont.truetype(F_LIGHT, 24)
f_tag = ImageFont.truetype(F_BOLD, 20)


def wrap(text, font, max_w, draw):
    words = text.split()
    lines = []
    cur = ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def base_frame(idx, tag, accent=TEAL):
    img = Image.new('RGB', (W, H), NAVY)
    d = ImageDraw.Draw(img)
    # мягкие геометрические акценты
    for i in range(7):
        x = W - 420 + i * 70
        d.ellipse((x, -160 + i * 18, x + 300, 140 + i * 18), outline=(24, 64, 92), width=2)
    d.rectangle((0, 0, 14, H), fill=accent)
    d.rectangle((70, 92, 150, 98), fill=accent)
    d.text((70, 58), tag, font=f_tag, fill=accent)
    # нижняя полоса активности
    p = idx / TOTAL
    d.rectangle((70, H - 78, W - 70, H - 75), fill=(35, 70, 96))
    d.rectangle((70, H - 78, 70 + int((W - 140) * p), H - 75), fill=accent)
    return img, d


def render_video(path, tag, title, scenes, accent=TEAL):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg, '-y', '-loglevel', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    per = TOTAL / len(scenes)
    for idx in range(TOTAL):
        img, d = base_frame(idx, tag, accent)
        scene_i = min(int(idx / per), len(scenes) - 1)
        local = (idx - scene_i * per) / per
        sc = scenes[scene_i]
        if scene_i == 0:
            # титульный кадр
            a = ease(local * 2.2)
            y = int(240 + (1 - a) * 28)
            d.text((70, y), title, font=f_title, fill=WHITE)
            d.text((74, y + 96), sc['sub'], font=f_body, fill=MUTED)
            d.rectangle((74, y + 168, 74 + int(220 * a), y + 172), fill=accent)
        else:
            a = ease(local * 3)
            off = int((1 - a) * 34)
            d.text((70 + off, 208), f"{scene_i:02d}  {sc['head']}", font=f_scene, fill=WHITE)
            d.rectangle((70, 286, 70 + int(160 * a), 292), fill=accent)
            lines = wrap(sc['text'], f_body, W - 260, d)
            for j, line in enumerate(lines[:4]):
                d.text((74 + off // 2, 330 + j * 50), line, font=f_body, fill=WHITE if j == 0 else MUTED)
            # декоративный номер
            d.text((W - 250, 190), f'{scene_i:02d}', font=ImageFont.truetype(F_BOLD, 150), fill=(28, 68, 96))
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f'ffmpeg failed with {proc.returncode}')
    # постер — первый кадр титульной сцены
    poster = os.path.splitext(path)[0] + '_poster.png'
    img, d = base_frame(0, tag, accent)
    d.text((70, 240), title, font=f_title, fill=WHITE)
    d.text((74, 336), scenes[0]['sub'], font=f_body, fill=MUTED)
    d.rectangle((74, 408, 294, 412), fill=accent)
    img.save(poster)
    print('created', path, os.path.getsize(path), 'bytes')
    return poster


v1 = render_video(
    os.path.join(OUT, 'video_individual.mp4'),
    'ВИДЕО 01 · ИНДИВИДУАЛЬНАЯ РЕФЛЕКСИЯ',
    'Индивидуальная рефлексия',
    [
        {'sub': 'Четыре шага от наблюдения к действию',
         'head': '', 'text': ''},
        {'head': 'Зафиксируй факт', 'text': 'Что произошло? Без оценки, с датой и контекстом.'},
        {'head': 'Назови гипотезу', 'text': 'Как я объяснил случившееся и какие есть альтернативы?'},
        {'head': 'Сформулируй вывод', 'text': 'Что это говорит о моём подходе и о процессе работы?'},
        {'head': 'Назначь действие', 'text': 'Одно конкретное изменение, срок и способ проверки.'},
    ],
    TEAL,
)

v2 = render_video(
    os.path.join(OUT, 'video_group.mp4'),
    'ВИДЕО 02 · ГРУППОВАЯ РЕФЛЕКСИЯ',
    'Групповая рефлексия',
    [
        {'sub': 'Командный AAR в четырёх вопросах', 'head': '', 'text': ''},
        {'head': 'Что планировалось?', 'text': 'Вернитесь к исходному плану, а не к воспоминанию о нём.'},
        {'head': 'Что произошло?', 'text': 'Разделите факты и мнения. Восстановите общую хронологию.'},
        {'head': 'Почему расхождение?', 'text': 'Ищите причину в процессе и доступных данных, не в людях.'},
        {'head': 'Что дальше?', 'text': 'Владелец, срок, критерий и дата проверки на следующем цикле.'},
    ],
    AMBER,
)
