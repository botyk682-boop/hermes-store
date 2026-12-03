import math
from pptx import Presentation
from pptx.util import Pt

path = r'C:\Users\Sergey\Desktop\Анализ_приемов_рефлексии_в_командной_работе.pptx'
prs = Presentation(path)
bad = []
for i, s in enumerate(prs.slides, 1):
    for sh in s.shapes:
        if not sh.has_text_frame or not sh.text_frame.text.strip():
            continue
        w = sh.width / 914400
        h = sh.height / 914400
        sizes = []
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size:
                    sizes.append(r.font.size.pt)
        fs = max(sizes) if sizes else 14
        cpl = max(8, int(w * 72 / (fs * 0.52)))
        total_lines = 0
        for p in sh.text_frame.paragraphs:
            for part in p.text.split('\n'):
                total_lines += max(1, math.ceil(len(part) / cpl))
        need = total_lines * fs * 1.18 / 72
        if need > h * 1.22 and h > 0.15:
            bad.append((round(need / h, 2), i, sh.name, round(w, 2), round(h, 2), fs,
                        sh.text_frame.text[:70].replace('\n', ' ')))
bad.sort(reverse=True)
print('potentially overflowing:', len(bad))
for b in bad[:60]:
    print(b)
