"""Verify the emitted image loops and README's relative files."""
import re
from pathlib import Path
from PIL import Image,ImageChops,ImageSequence
path=Path(__file__).resolve().parents[1]
readme=(path/'README.md').read_text()
out=path/'assets/village-screens'
expected=set(re.findall(r'src="assets/village-screens/([^"]+)\.webp"',readme))
assert len(expected)==23, expected
for name in sorted(expected):
 anim=Image.open(out/(name+'.webp'))
 assert anim.info.get('loop')==0 and anim.n_frames>=10,name
 still=Image.open(out/(name+'-still.webp'))
 assert still.size==anim.size,name
 frames=[frame.convert('RGB') for frame in ImageSequence.Iterator(anim)]
 assert all(ImageChops.difference(a,b).getbbox() for a,b in zip(frames,frames[1:])),name
 assert f'srcset="assets/village-screens/{name}-still.webp"' in readme,name
 if name=='training-1':
  # At frame 0 the columns in the middle are empty for the rated Barbarian row;
  # around the crest they are filled gold, proving the fill itself animates.
  assert frames[0].getpixel((460,162))[0]<75
  assert frames[12].getpixel((460,162))[0]>140
for ref in re.findall(r'(?:src|srcset)="([^"]+)"|\]\(([^)]+)\)',readme):
 ref=next(x for x in ref if x)
 if not ref.startswith(('https:','mailto:','#')):
  assert (path/ref).is_file(),ref
assert 'https://github.com/soumyachk101/Credow' in readme
print(f'{len(expected)} animated WebP loops, reduced-motion alternatives, changing bar fill and local links verified.')
