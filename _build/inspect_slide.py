import sys
from pptx import Presentation

path = r'C:\Users\Sergey\Desktop\Анализ_приемов_рефлексии_в_командной_работе.pptx'
prs = Presentation(path)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
s = prs.slides[n - 1]
for sh in s.shapes:
    if sh.has_text_frame and sh.text_frame.text.strip():
        print(f"{sh.name:14s} x={sh.left/914400:5.2f} y={sh.top/914400:5.2f} w={sh.width/914400:5.2f} h={sh.height/914400:5.2f} :: {sh.text_frame.text[:90]!r}")
