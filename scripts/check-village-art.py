"""Check image motion, fallback coverage, and local links from the Markdown entry point."""
from pathlib import Path
import re
from PIL import Image, ImageChops
root = Path(__file__).resolve().parents[1]
out = root/'assets'/'village3d'
animated = [p for p in out.glob('*.webp') if not p.stem.endswith('-still')]
assert len(animated) == 17, len(animated)
for item in animated:
    with Image.open(item) as img, Image.open(item.with_stem(item.stem+'-still')) as still:
        assert img.n_frames > 1 and img.info.get('loop') == 0, item
        assert img.size == still.size and still.n_frames == 1, item
        first = img.convert('RGB')
        assert any((img.seek(i) is None and ImageChops.difference(first, img.convert('RGB')).getbbox())
                   for i in range(1,img.n_frames)), item
for filename in ['README.md','docs/VILLAGE-ART.md','docs/PROJECTS.md','docs/VILLAGE-STATS.md']:
    p = root/filename
    for ref in re.finditer(r'(?:src|srcset)="([^"]+)"|\]\(([^)]+)\)',p.read_text()):
        link = ref.group(1) or ref.group(2)
        if not link.startswith(('https:', 'mailto:', '#')):
            assert (p.parent/link).exists(), (filename,link)
print(f'{len(animated)} animations decoded and changed pixels; all still pairs and local links passed.')
