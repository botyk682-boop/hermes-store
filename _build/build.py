# -*- coding: utf-8 -*-
"""Сборка презентации: дизайн, вёрстка, встроенные видео и заметки."""
import importlib.util
import io
import math
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE = r'C:\Users\Sergey\Desktop\hermes-store\_build'
MEDIA = os.path.join(BASE, 'media')
OUT = r'C:\Users\Sergey\Desktop\Анализ_приемов_рефлексии_в_командной_работе_v2.pptx'

NAVY = RGBColor(11, 31, 50)
NAVY2 = RGBColor(23, 56, 84)
TEAL = RGBColor(32, 178, 164)
AMBER = RGBColor(246, 190, 78)
CORAL = RGBColor(232, 116, 86)
WHITE = RGBColor(255, 255, 255)
BG = RGBColor(246, 249, 251)
TEXT = RGBColor(28, 43, 60)
MUTED = RGBColor(95, 113, 129)
LINE = RGBColor(222, 231, 237)
SOFT = RGBColor(237, 244, 248)
CARD = RGBColor(255, 255, 255)
FONT = 'Segoe UI'
FS_SCALE = 0.93  # небольшой запас, чтобы текст не перекрывал соседние блоки

SW, SH = 13.333, 7.5
MARGIN = 0.62
CW = SW - 2 * MARGIN


def load(name):
    path = os.path.join(BASE, 'content', name + '.py')
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.SLIDES


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE, line=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(0.8)
    s.shadow.inherit = False
    return s


def txt(slide, text, x, y, w, h, size=14, color=TEXT, bold=False,
        align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.08,
        italic=False, margin=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    lines = str(text).split('\n')
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(2)
        for r in p.runs:
            r.font.name = FONT
            r.font.size = Pt(round(size * FS_SCALE, 1))
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color
    return box


def paras(slide, items, x, y, w, h, size=12.5, color=TEXT, gap=6,
          line_spacing=1.12, bullet_color=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0)
    tf.margin_top = tf.margin_bottom = Inches(0)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = ('• ' if bullet_color else '') + str(item)
        p.line_spacing = line_spacing
        p.space_after = Pt(gap)
        for r in p.runs:
            r.font.name = FONT
            r.font.size = Pt(round(size * FS_SCALE, 1))
            r.font.color.rgb = color
    return box


def header(slide, kicker, title, dark=False):
    c = AMBER if dark else TEAL
    t = WHITE if dark else NAVY
    txt(slide, kicker.upper(), MARGIN, 0.40, CW, 0.24, 10.5, c, True)
    tsz = choose_size([title], CW, 0.70, 26, 20, 1.02)
    txt(slide, title, MARGIN, 0.70, CW, 0.72, tsz, t, True, line_spacing=1.02)
    rect(slide, MARGIN, 1.47, 0.95, 0.045, c)


def footer(slide, num, label='АНАЛИЗ ПРИЁМОВ РЕФЛЕКСИИ', dark=False):
    col = RGBColor(140, 165, 183) if dark else MUTED
    txt(slide, label, MARGIN, 7.06, 8.5, 0.22, 8.5, col)
    txt(slide, f'{num:03d}', SW - 1.25, 7.02, 0.62, 0.28, 10, TEAL if not dark else AMBER,
        True, PP_ALIGN.RIGHT)


def light_slide(prs, num, kicker, title):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, BG)
    rect(s, 0, 0, 0.14, SH, NAVY)
    rect(s, 0.14, 0, 0.035, SH, TEAL)
    header(s, kicker, title)
    footer(s, num)
    return s


def dark_slide(prs, num, kicker='', title=''):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(s, NAVY)
    rect(s, 0, 0, 0.16, SH, TEAL)
    if kicker or title:
        header(s, kicker, title, dark=True)
        footer(s, num, dark=True)
    return s


def nlines(text, width_in, fs, factor=0.52):
    cpl = max(10, int(width_in * 72 / (fs * factor)))
    parts = str(text).split('\n')
    return sum(max(1, int(math.ceil(len(p) / cpl))) for p in parts)


def choose_size(texts, width_in, max_h, start, minimum, spacing=1.12, gap_pt=0):
    """Подбирает кегль, при котором текст гарантированно помещается в max_h."""
    fs = start
    while fs > minimum:
        lines = sum(nlines(t, width_in, fs) for t in texts)
        need = lines * fs * spacing / 72 + gap_pt * max(0, len(texts) - 1) / 72
        if need <= max_h:
            return fs
        fs -= 0.5
    return minimum


def add_card(slide, col, x, y, w, h, accent):
    rect(slide, x + 0.035, y + 0.045, w, h, LINE)
    rect(slide, x, y, w, h, CARD)
    rect(slide, x, y, w, 0.065, accent)
    txt(slide, col.get('heading', ''), x + 0.22, y + 0.20, w - 0.44, 0.48, 14.5, NAVY, True,
        line_spacing=1.0)
    inner = w - 0.44
    bodies = [str(p) for p in col.get('body', [])]
    bul = ['• ' + str(b) for b in col.get('bullets', [])]
    yy = y + 0.82
    if bul:
        zs = choose_size(bul, inner, min(h * 0.34, 1.55), 12.5, 8.5, 1.10, 4)
        blines = sum(nlines(t, inner, zs) for t in bul)
        bh = blines * zs * 1.10 / 72 + 4 * (len(bul) - 1) / 72 + 0.06
    else:
        zs, bh = 12.0, 0.0
    body_avail = max(0.45, h - (yy - y) - bh - 0.22)
    bs = choose_size(bodies, inner, body_avail, 13.0, 8.0, 1.12, 5)
    for p in bodies:
        ln = nlines(p, inner, bs)
        hh = ln * bs * 1.12 / 72 + 0.05
        txt(slide, p, x + 0.22, yy, inner, hh, bs, TEXT, line_spacing=1.12)
        yy += hh + 0.07
    if bul:
        rect(slide, x + 0.22, yy, 0.28, 0.028, accent)
        yy += 0.13
        paras(slide, bul, x + 0.22, yy, inner, bh, zs, TEXT, gap=4,
              line_spacing=1.10, bullet_color=False)


def add_callout(slide, callout, x, y, w, h=0.92):
    rect(slide, x, y, w, h, SOFT)
    rect(slide, x, y, 0.07, h, AMBER)
    txt(slide, callout.get('heading', 'Ключевая идея').upper(), x + 0.22, y + 0.10,
        w - 0.4, 0.20, 9.2, TEAL, True)
    body = callout.get('text', '')
    cfs = choose_size([body], w - 0.42, h - 0.36, 12.2, 9.0, 1.06)
    txt(slide, body, x + 0.22, y + 0.32, w - 0.42, h - 0.36,
        cfs, NAVY, line_spacing=1.06)


def add_compact_callout(slide, callout, x, y, w, h=0.44):
    text = f"{callout.get('heading', 'Ключевая идея').upper()}: {callout.get('text', '')}"
    fs = choose_size([text], w - 0.42, h - 0.12, 11.0, 8.5, 1.02)
    rect(slide, x, y, w, h, SOFT)
    rect(slide, x, y, 0.06, h, AMBER)
    txt(slide, text, x + 0.20, y + 0.06, w - 0.42, h - 0.12,
        fs, NAVY, line_spacing=1.02)


def render_standard(prs, num, d):
    s = light_slide(prs, num, d['kicker'], d['title'])
    lead = d.get('lead', '')
    lsz = choose_size([lead], CW, 0.55, 13.2, 11.5, 1.10)
    txt(s, lead, MARGIN, 1.63, CW, 0.58, lsz, MUTED, line_spacing=1.10)
    cols = d.get('columns', [])
    call = d.get('callout')
    y0 = 2.28
    ch = 3.50 if call else 4.58
    n = max(1, len(cols))
    gap = 0.20
    w = (CW - gap * (n - 1)) / n
    accents = [TEAL, AMBER, CORAL]
    for i, c in enumerate(cols):
        add_card(s, c, MARGIN + i * (w + gap), y0, w, ch, accents[i % 3])
    if call:
        add_callout(s, call, MARGIN, 5.85, CW, 1.05)
    return s


def render_numbered(prs, num, d):
    s = light_slide(prs, num, d['kicker'], d['title'])
    lead = d.get('lead', '')
    lsz = choose_size([lead], CW, 0.55, 13.2, 11.5, 1.10)
    txt(s, lead, MARGIN, 1.63, CW, 0.58, lsz, MUTED, line_spacing=1.10)
    items = d.get('items', [])
    call = d.get('callout')
    y0 = 2.28
    avail = 3.35 if call else 4.58
    gap = 0.06
    ih = (avail - gap * (len(items) - 1)) / max(1, len(items))
    accents = [TEAL, AMBER, CORAL]
    tw = CW - 4.15
    for i, it in enumerate(items):
        y = y0 + i * (ih + gap)
        rect(s, MARGIN, y, CW, ih, CARD)
        rect(s, MARGIN + 0.14, y + 0.10, 0.48, 0.48, accents[i % 3])
        txt(s, it.get('n', str(i + 1)), MARGIN + 0.14, y + 0.20, 0.48, 0.26,
            11.5, WHITE, True, PP_ALIGN.CENTER)
        hsz = choose_size([it.get('heading', '')], 2.95, ih - 0.12, 13.2, 10.5, 1.02)
        txt(s, it.get('heading', ''), MARGIN + 0.78, y + 0.05, 2.95, ih - 0.10,
            hsz, NAVY, True, line_spacing=1.02)
        body = it.get('text', '')
        size = choose_size([body], tw, ih - 0.12, 11.8, 8.8, 1.08)
        txt(s, body, MARGIN + 3.92, y + 0.05, tw, ih - 0.10,
            size, TEXT, line_spacing=1.08)
    if call:
        add_callout(s, call, MARGIN, 5.75, CW, 1.15)
    return s


def render_table(prs, num, d):
    s = light_slide(prs, num, d['kicker'], d['title'])
    lead = d.get('lead', '')
    lsz = choose_size([lead], CW, 0.55, 13.0, 11.5, 1.10)
    txt(s, lead, MARGIN, 1.63, CW, 0.58, lsz, MUTED, line_spacing=1.10)
    headers = d.get('headers', [])
    rows = d.get('rows', [])
    call = d.get('callout')
    x0 = MARGIN
    y0 = 2.30
    avail = 3.60 if call else 4.55
    widths = []
    if headers:
        first = 2.15 if len(headers) >= 3 else CW / len(headers)
        widths.append(first)
        rest = CW - first
        widths += [rest / (len(headers) - 1)] * (len(headers) - 1)
    hh = min(0.45, avail / (len(rows) + 1))
    rh = (avail - hh) / max(1, len(rows))
    fsz = 11.2 if len(rows) <= 8 else (10.4 if len(rows) <= 10 else 9.8)
    fsz = min(fsz, max(8.2, rh * 72 / (2 * 1.03) - 0.3))
    xx = x0
    for j, h in enumerate(headers):
        rect(s, xx, y0, widths[j] - 0.03, hh, NAVY)
        txt(s, h, xx + 0.12, y0 + 0.06, widths[j] - 0.25, hh - 0.08,
            11.2, WHITE, True, line_spacing=1.0)
        xx += widths[j]
    for i, row in enumerate(rows):
        yy = y0 + hh + i * rh
        xx = x0
        for j, val in enumerate(row):
            rect(s, xx, yy, widths[j] - 0.03, rh - 0.025, CARD if i % 2 == 0 else SOFT)
            txt(s, val, xx + 0.12, yy + 0.03, widths[j] - 0.24, rh - 0.04,
                fsz, NAVY if j == 0 else TEXT, j == 0, line_spacing=1.0)
            xx += widths[j]
    if call:
        add_callout(s, call, MARGIN, 6.02, CW, 0.85)
    return s


def render_process(prs, num, d):
    s = light_slide(prs, num, d['kicker'], d['title'])
    lead = d.get('lead', '')
    lsz = choose_size([lead], CW, 0.55, 13.2, 11.5, 1.10)
    txt(s, lead, MARGIN, 1.63, CW, 0.58, lsz, MUTED, line_spacing=1.10)
    steps = d.get('steps', [])
    call = d.get('callout')
    n = max(1, len(steps))
    grid = n >= 5
    gap = 0.16
    if grid:
        cols = 3
        w = (CW - gap * (cols - 1)) / cols
        h = 2.02 if call else 2.20
        row_gap = 0.16
        y0 = 2.16
    else:
        cols = n
        w = (CW - gap * (n - 1)) / n
        h = 3.05 if call else 4.55
        row_gap = 0
        y0 = 2.30
    accents = [TEAL, AMBER, CORAL]
    for i, st in enumerate(steps):
        row, col = divmod(i, cols)
        x = MARGIN + col * (w + gap)
        y = y0 + row * (h + row_gap)
        a = accents[i % 3]
        rect(s, x + 0.03, y + 0.04, w, h, LINE)
        rect(s, x, y, w, h, CARD)
        rect(s, x, y, w, 0.06, a)
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.18), Inches(y + 0.16),
                                  Inches(0.42), Inches(0.42))
        circ.fill.solid()
        circ.fill.fore_color.rgb = a
        circ.line.fill.background()
        circ.shadow.inherit = False
        txt(s, f'{i + 1:02d}', x + 0.18, y + 0.24, 0.42, 0.24, 11, WHITE, True, PP_ALIGN.CENTER)
        hh = st.get('heading', '')
        hy = 0.64 if grid else 0.72
        hbox = 0.54 if grid else 0.66
        hfs = choose_size([hh], w - 0.36, hbox, 12.8 if n <= 5 else 12.2, 10.0, 1.02)
        txt(s, hh, x + 0.18, y + hy, w - 0.36, hbox,
            hfs, NAVY, True, line_spacing=1.02)
        body = st.get('text', '')
        by = 1.20 if grid else 1.44
        bavail = h - by - 0.08
        fs = choose_size([body], w - 0.36, bavail, 11.5, 8.4, 1.06)
        txt(s, body, x + 0.18, y + by, w - 0.36, bavail,
            fs, TEXT, line_spacing=1.06)
        if col < cols - 1 and i < n - 1:
            ar = s.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x + w + 0.01),
                                    Inches(y + h / 2 - 0.12), Inches(0.14), Inches(0.24))
            ar.fill.solid()
            ar.fill.fore_color.rgb = LINE
            ar.line.fill.background()
            ar.shadow.inherit = False
    if call:
        if grid:
            add_compact_callout(s, call, MARGIN, 6.52, CW, 0.42)
        else:
            add_callout(s, call, MARGIN, 5.55, CW, 1.10)
    return s


def render_quote(prs, num, d):
    s = dark_slide(prs, num)
    rect(s, 0, 0, 0.16, SH, AMBER)
    txt(s, '“', 0.55, 0.45, 1.2, 1.4, 120, AMBER, True)
    txt(s, d.get('title', ''), 1.55, 0.62, 10.8, 0.45, 11, AMBER, True)
    q = d.get('quote', '')
    qs = choose_size([q], 10.6, 2.15, 25, 17, 1.14)
    txt(s, q, 1.55, 1.25, 10.6, 2.15, qs, WHITE, line_spacing=1.14)
    rect(s, 1.57, 3.52, 0.9, 0.04, TEAL)
    txt(s, d.get('author', ''), 1.55, 3.66, 10.5, 0.35, 13.5, TEAL, True)
    comm = d.get('commentary', [])
    n = max(1, len(comm))
    gap = 0.22
    w = (CW - 1.0 - gap * (n - 1)) / n
    for i, c in enumerate(comm):
        x = 1.55 + i * (w + gap)
        rect(s, x, 4.22, w, 2.0, NAVY2)
        rect(s, x, 4.22, w, 0.05, [TEAL, AMBER, CORAL][i % 3])
        cfs = choose_size([c], w - 0.36, 1.65, 12.2, 9.5, 1.12)
        txt(s, c, x + 0.18, 4.42, w - 0.36, 1.65, cfs, WHITE, line_spacing=1.12)
    footer(s, num, dark=True)
    return s


def render_section(prs, num, d):
    s = dark_slide(prs, num)
    txt(s, d.get('number', ''), 0.75, 0.55, 4.0, 2.2, 120, NAVY2, True)
    rect(s, 0.8, 2.72, 1.05, 0.05, TEAL)
    st = d.get('title', '')
    sts = choose_size([st], 11.6, 1.05, 38, 28, 1.0)
    txt(s, st, 0.8, 2.88, 11.6, 1.10, sts, WHITE, True, line_spacing=1.0)
    sub = d.get('subtitle', '')
    subs = choose_size([sub], 10.6, 0.70, 16.5, 13.5, 1.12)
    txt(s, sub, 0.8, 4.05, 10.6, 0.72, subs, RGBColor(176, 196, 210),
        line_spacing=1.12)
    themes = d.get('themes', [])
    y = 5.02
    for t in themes:
        rect(s, 0.8, y, 0.10, 0.10, AMBER)
        txt(s, t, 1.05, y - 0.05, 10.9, 0.32, 12.8, WHITE)
        y += 0.38
    if d.get('quote'):
        txt(s, d['quote'], 0.8, 6.65, 11.5, 0.32, 11.5, TEAL, italic=True)
    footer(s, num, dark=True)
    return s


def render_title(prs, num, d):
    s = dark_slide(prs, num)
    for i in range(6):
        x = 8.4 + i * 0.72
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(0.8 + i * 0.55),
                                  Inches(2.0), Inches(2.0))
        circ.fill.background()
        circ.line.color.rgb = RGBColor(26, 62, 90)
        circ.line.width = Pt(1)
        circ.shadow.inherit = False
    txt(s, d.get('kicker', ''), 0.85, 1.05, 10.0, 0.35, 13, AMBER, True)
    rect(s, 0.85, 1.55, 1.1, 0.05, TEAL)
    txt(s, d.get('title', ''), 0.85, 1.95, 11.2, 1.75, 38, WHITE, True, line_spacing=1.03)
    txt(s, d.get('subtitle', ''), 0.85, 4.05, 10.3, 0.7, 16.5,
        RGBColor(176, 196, 210), line_spacing=1.15)
    yy = 5.05
    for m in d.get('meta', []):
        rect(s, 0.88, yy + 0.09, 0.08, 0.08, TEAL)
        txt(s, m, 1.12, yy, 8.2, 0.3, 12.5, WHITE)
        yy += 0.38
    if d.get('footer_note'):
        txt(s, d['footer_note'], 0.85, 6.75, 11.4, 0.28, 10.5, MUTED)
    footer(s, num, dark=True)
    return s


def render_closing(prs, num, d):
    s = dark_slide(prs, num)
    txt(s, 'ЗАВЕРШЕНИЕ', 0.85, 0.85, 6.0, 0.3, 12, AMBER, True)
    rect(s, 0.85, 1.35, 1.15, 0.06, TEAL)
    txt(s, d.get('title', ''), 0.85, 1.70, 11.3, 1.0, 34, WHITE, True, line_spacing=1.02)
    txt(s, d.get('subtitle', ''), 0.85, 2.85, 11.2, 0.85, 15.5,
        RGBColor(176, 196, 210), line_spacing=1.15)
    rect(s, 0.85, 3.90, 11.6, 0.02, NAVY2)
    yy = 4.12
    for b in d.get('bullets', []):
        rect(s, 0.88, yy + 0.10, 0.10, 0.10, AMBER)
        txt(s, b, 1.15, yy, 11.1, 0.36, 12.8, WHITE, line_spacing=1.05)
        yy += 0.44
    if d.get('footer_note'):
        txt(s, d['footer_note'], 0.85, 6.72, 11.5, 0.3, 10.5, TEAL)
    footer(s, num, dark=True)
    return s


def render_overview(prs, num):
    d = {
        'type': 'process',
        'kicker': 'НАВИГАЦИЯ',
        'title': 'Как устроена презентация',
        'lead': 'Материал последовательно переходит от теории к инструментам, затем к сравнению, метрикам и практическим шаблонам. Завершают презентацию контрольные вопросы и два видеофрагмента.',
        'steps': [
            {'heading': 'Блок 01 · Основы', 'text': 'Определения, функции, уровни, механизмы и условия рефлексии.'},
            {'heading': 'Блок 02 · Индивидуально', 'text': 'Дневник, «Пять почему», Гиббс, Колб, критический инцидент.'},
            {'heading': 'Блок 03 · В группе', 'text': 'AAR, ретроспективы, фасилитация, онлайн-форматы.'},
            {'heading': 'Блок 04 · Анализ', 'text': 'Матрица выбора, метрики, антипаттерны, внедрение.'},
            {'heading': 'Блок 05 · Практика', 'text': 'Кейсы, шаблоны, чек-листы и работа с конфликтом.'},
            {'heading': 'Финал', 'text': '22 вопроса с вариантами ответов и два видео по теме.'},
        ],
        'callout': {'heading': 'Принцип чтения', 'text': 'Каждый раздел отвечает на один вопрос: что это, как делать, когда применять и как понять, что изменение действительно произошло.'},
    }
    return render_process(prs, num, d)


def render_quiz(prs, num, d, total):
    s = light_slide(prs, num, f"КОНТРОЛЬНЫЙ ВОПРОС {d['num']:02d} / {total}", d['topic'])
    # прогресс-точки
    dots = 22
    dx = SW - 0.65 - dots * 0.115
    for i in range(dots):
        col = TEAL if i == d['num'] - 1 else (LINE if i > d['num'] - 1 else RGBColor(160, 205, 199))
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(dx + i * 0.115), Inches(0.50),
                                  Inches(0.065), Inches(0.065))
        circ.fill.solid()
        circ.fill.fore_color.rgb = col
        circ.line.fill.background()
        circ.shadow.inherit = False
    txt(s, d['question'], MARGIN, 1.62, CW, 1.05, 20.5, NAVY, True, line_spacing=1.12)
    y = 2.85
    letters = ['А', 'Б', 'В', 'Г']
    accents = [TEAL, AMBER, CORAL, NAVY2]
    for i, opt in enumerate(d['options']):
        h = 0.80
        rect(s, MARGIN + 0.03, y + 0.04, CW, h, LINE)
        rect(s, MARGIN, y, CW, h, CARD)
        rect(s, MARGIN, y, 0.06, h, accents[i])
        rect(s, MARGIN + 0.20, y + 0.16, 0.48, 0.48, accents[i])
        txt(s, letters[i], MARGIN + 0.20, y + 0.25, 0.48, 0.28, 14, WHITE, True, PP_ALIGN.CENTER)
        fs = 13.5 if len(opt) < 95 else 12.6
        txt(s, opt, MARGIN + 0.85, y + 0.13, CW - 1.1, h - 0.2, fs, TEXT,
            valign=MSO_ANCHOR.MIDDLE, line_spacing=1.08)
        y += 0.94
    rect(s, MARGIN, 6.85, CW, 0.02, LINE)
    txt(s, 'Правильный ответ и краткое пояснение — в заметках слайда', MARGIN, 6.93,
        CW, 0.24, 9.5, MUTED)
    notes = s.notes_slide.notes_text_frame
    correct = d['options'][d['correct']]
    notes.text = (f"Правильный вариант: {letters[d['correct']]}) {correct}\n\n"
                  f"Пояснение: {d.get('explanation', '')}")
    return s


def render_video(prs, num, idx, title, desc, bullets, movie, poster):
    s = dark_slide(prs, num)
    txt(s, f'ВИДЕО {idx:02d} · ДОПОЛНИТЕЛЬНЫЙ МАТЕРИАЛ', MARGIN, 0.42, CW, 0.26, 10.5, AMBER, True)
    txt(s, title, MARGIN, 0.74, CW, 0.6, 26, WHITE, True)
    rect(s, MARGIN, 1.46, 0.95, 0.045, AMBER)
    vw = 8.72
    vh = vw * 9 / 16
    s.shapes.add_movie(movie, Inches(MARGIN), Inches(1.78), Inches(vw), Inches(vh),
                       poster_frame_image=poster, mime_type='video/mp4')
    px = MARGIN + vw + 0.32
    pw = SW - px - MARGIN
    rect(s, px, 1.78, pw, vh, NAVY2)
    rect(s, px, 1.78, pw, 0.06, AMBER)
    txt(s, desc, px + 0.22, 2.05, pw - 0.44, 1.35, 14, WHITE, True, line_spacing=1.14)
    yy = 3.55
    for b in bullets:
        rect(s, px + 0.22, yy + 0.08, 0.08, 0.08, TEAL)
        txt(s, b, px + 0.42, yy, pw - 0.62, 0.62, 11.5,
            RGBColor(196, 213, 224), line_spacing=1.1)
        yy += 0.68
    txt(s, 'Нажмите на кадр, чтобы воспроизвести ролик', px + 0.22, 6.12,
        pw - 0.44, 0.35, 9.5, MUTED)
    notes = s.notes_slide.notes_text_frame
    notes.text = ('Видео встроено в слайд и воспроизводится в PowerPoint. '
                  'Ролик создан специально для презентации и иллюстрирует ключевые шаги практики.')
    footer(s, num, dark=True)
    return s


def main():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    prs.core_properties.title = 'Анализ приёмов индивидуальной и групповой рефлексии в командной работе'
    prs.core_properties.subject = 'Исследовательский обзор, практикум и контрольные вопросы'
    prs.core_properties.author = 'Командная практика'

    all_slides = []
    for name in ('s1', 's2', 's3', 's4', 's5'):
        all_slides.extend(load(name))
    quiz = load('quiz')

    n = 0
    dispatch = {
        'title': render_title,
        'section': render_section,
        'standard': render_standard,
        'numbered': render_numbered,
        'table': render_table,
        'process': render_process,
        'quote': render_quote,
        'closing': render_closing,
    }
    for d in all_slides:
        n += 1
        typ = d.get('type')
        if typ not in dispatch:
            raise ValueError(f'Unknown slide type: {typ}')
        dispatch[typ](prs, n, d)
        if n == 1:
            n += 1
            render_overview(prs, n)

    for d in quiz:
        n += 1
        render_quiz(prs, n, d, len(quiz))

    n += 1
    render_video(prs, n, 1, 'Индивидуальная рефлексия: от наблюдения к действию',
                 'Четыре шага, которые превращают рабочий эпизод в вывод и конкретное изменение.',
                 ['Зафиксируйте факт без оценки.',
                  'Отделите гипотезу от наблюдения.',
                  'Сформулируйте вывод о процессе.',
                  'Назначьте действие, срок и проверку.'],
                 os.path.join(MEDIA, 'video_individual.mp4'),
                 os.path.join(MEDIA, 'video_individual_poster.png'))
    n += 1
    render_video(prs, n, 2, 'Групповая рефлексия: командный AAR',
                 'Четыре вопроса, которые помогают команде разобрать расхождение между планом и фактом.',
                 ['Что должно было произойти?',
                  'Что произошло на самом деле?',
                  'Почему появилось расхождение?',
                  'Что сделаем в следующий раз?'],
                 os.path.join(MEDIA, 'video_group.mp4'),
                 os.path.join(MEDIA, 'video_group_poster.png'))

    prs.save(OUT)
    print('Saved:', OUT)
    print('Slides:', n, '| main:', len(all_slides), '| quiz:', len(quiz))


if __name__ == '__main__':
    main()
