import io
import os
from pptx import Presentation
from pptx.util import Emu

path = r'C:\Users\Sergey\Desktop\Анализ_приемов_рефлексии_в_командной_работе.pptx'
prs = Presentation(path)
print('slides', len(prs.slides))
print('size_in', prs.slide_width / 914400, prs.slide_height / 914400)
notes = 0
movies = 0
overflow = []
short = []
for i, s in enumerate(prs.slides, 1):
    if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
        notes += 1
    for sh in s.shapes:
        if sh.shape_type == 16:  # media
            movies += 1
        if sh.left < 0 or sh.top < 0 or sh.left + sh.width > prs.slide_width + 1000 or sh.top + sh.height > prs.slide_height + 1000:
            overflow.append((i, sh.shape_type, sh.name, round(sh.left / 914400, 2), round(sh.top / 914400, 2), round(sh.width / 914400, 2), round(sh.height / 914400, 2)))
        if sh.has_text_frame and sh.text_frame.text.strip() and sh.height < 100000:
            short.append((i, sh.name, sh.text_frame.text[:30]))
print('notes_with_text', notes)
print('media_shapes', movies)
print('overflow', len(overflow))
for o in overflow[:20]:
    print(' ', o)
print('tiny_textboxes', len(short))
for o in short[:10]:
    print(' ', o)
print('file_size_mb', round(os.path.getsize(path) / 1024 / 1024, 2))
