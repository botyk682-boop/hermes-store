import importlib.util

p = r'C:\Users\Sergey\Desktop\hermes-store\_build\content\quiz.py'
spec = importlib.util.spec_from_file_location('q', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
letters = ['А', 'Б', 'В', 'Г']
for q in m.SLIDES:
    print(f"{q['num']:2d}. {letters[q['correct']]} — {q['options'][q['correct']]}")
