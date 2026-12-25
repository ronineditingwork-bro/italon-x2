"""Кадры puppet.py → листы 8×6 для сайта: python3 pack.py out/ ../../public/media/winter (a.webp, b.webp — компьютер; a-s.webp, b-s.webp — телефон)."""
import sys
from PIL import Image
src, dst = sys.argv[1:3]
for w in 'ab':
    for suffix, size in (('', 360), ('-s', 224)):
        sheet = Image.new('RGBA', (8 * size, 6 * size))
        for i in range(48): sheet.paste(Image.open(f'{src}/{w}-{i:02d}.png').convert('RGBA').resize((size, size), Image.LANCZOS), (i % 8 * size, i // 8 * size))
        sheet.save(f'{dst}/{w}{suffix}.webp', quality=80, method=6)
