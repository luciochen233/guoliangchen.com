#!/usr/bin/env python3
"""Shrink a picture for a post and print the <img> line to paste.

Usage: add-picture.py <source file> <post slug> "<alt text>"
Writes assets/images/<slug>.jpg (at most 1200 px wide). The page head uses it as the preview picture by itself.
"""
import html
from pathlib import Path
import re
import sys

from PIL import Image

SITE = Path('/var/www/guoliangchen.com')

if len(sys.argv) != 4 or not re.fullmatch(r'\d{4}-\d{2}-\d{2}-[\w-]+', sys.argv[2]) or not sys.argv[3].strip():
    raise SystemExit(__doc__)
source, slug, alt = sys.argv[1:]
picture = Image.open(source).convert('RGB')
picture.thumbnail((1200, 1200))
target = SITE / 'assets/images' / f'{slug}.jpg'
picture.save(target, quality=82, optimize=True, progressive=True)
print(f'<img src="/assets/images/{slug}.jpg" alt="{html.escape(alt.strip())}" '
      f'width="{picture.width}" height="{picture.height}" loading="lazy" decoding="async">')
