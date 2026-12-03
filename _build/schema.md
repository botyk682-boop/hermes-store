Формат данных слайдов (Python-файл, переменная SLIDES = [ ... ]).

Общие правила:
- Все тексты на русском языке, содержательные, без воды.
- Не использовать Markdown-разметку, только обычный текст. Перенос строки — '\n'.
- Для каждого слайда ключ 'type' обязателен.
- НеTransportation: не добавлять ключи, не описанные ниже (лишние игнорируются, но лучше не надо).
- Рекомендуемый объём: standard — 150–260 слов, numbered/process/table — 120–220 слов.

Типы слайдов:

1) title
   kicker: str, title: str, subtitle: str, meta: list[str], footer_note: str

2) section
   number: str (например '01'), title: str, subtitle: str, themes: list[str] (3–4 строки), quote: str (опционально)

3) standard  (1–3 колонки с карточками)
   kicker, title, lead: str,
   columns: list[dict] — от 1 до 3, каждый:
       heading: str
       body: list[str] (абзацы; может быть пусто)
       bullets: list[str] (короткие тезисы; может быть пусто)
   callout: dict {'heading': str, 'text': str} (опционально)

4) numbered  (вертикальный нумерованный список 4–6 пунктов)
   kicker, title, lead, items: list[dict]: {'n': str, 'heading': str, 'text': str}
   callout: dict (опционально)

5) table
   kicker, title, lead, headers: list[str] (3–5), rows: list[list[str]]
   callout: dict (опционально)

6) quote
   kicker, title, quote: str (до 350 символов), author: str, commentary: list[str] (2–4 абзаца)
   callout: dict (опционально)

7) process  (горизонтальный конвейер 4–6 шагов)
   kicker, title, lead, steps: list[dict]: {'heading': str, 'text': str}
   callout: dict (опционально)

8) closing
   title, subtitle, bullets: list[str], footer_note: str

Пример:
SLIDES = [
  {"type":"standard","kicker":"БЛОК 1 · ОСНОВЫ","title":"Что такое рефлексия","lead":"...",
   "columns":[{"heading":"Определение","body":["..."],"bullets":["..."]},
              {"heading":"Функции","body":[],"bullets":["...","..."]}],
   "callout":{"heading":"Ключевая идея","text":"..."}}
]
