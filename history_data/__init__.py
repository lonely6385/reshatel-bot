"""
Пакет материалов по истории России для 8 класса.
Пересказы написаны самостоятельно; это учебные справки, а не копия учебника.
"""
from .chapter_1 import CHAPTER as _C1, PARAGRAPHS as _P1
from .chapter_2 import CHAPTER as _C2, PARAGRAPHS as _P2
from .chapter_3 import CHAPTER as _C3, PARAGRAPHS as _P3
from .chapter_4 import CHAPTER as _C4, PARAGRAPHS as _P4
from .chapter_5 import CHAPTER as _C5, PARAGRAPHS as _P5

CHAPTERS = {}
for part in (_C1, _C2, _C3, _C4, _C5):
    CHAPTERS.update(part)

PARAGRAPHS = {}
for part in (_P1, _P2, _P3, _P4, _P5):
    PARAGRAPHS.update(part)
