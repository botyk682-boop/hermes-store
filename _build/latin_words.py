import glob
import io
import os
import re
from collections import Counter

for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'content', '*.py'))):
    t = io.open(f, encoding='utf-8').read()
    words = re.findall(r'[A-Za-z][A-Za-z\-]{2,}', t)
    c = Counter(w for w in words if w not in {'type', 'str', 'list', 'dict', 'SLIDES', 'UTF'})
    print(os.path.basename(f), dict(c.most_common(40)))
