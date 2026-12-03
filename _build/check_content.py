import glob
import io
import os
import re

for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'content', '*.py'))):
    lines = io.open(f, encoding='utf-8').read().splitlines()
    hits = []
    for i, line in enumerate(lines):
        if '? — «' in line or re.search(r'[\u4e00-\u9fff]', line):
            hits.append((i + 1, line.strip()[:220]))
    print(os.path.basename(f), 'lines:', len(lines), 'suspicious:', len(hits))
    for n, l in hits:
        print('  ', n, l)
