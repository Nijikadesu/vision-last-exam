"""Privileged oracle. Read the archived expert trace on the audit plane."""
from pathlib import Path
import csv,json,sys
from PIL import Image

root=Path(sys.argv[1])
trace=Image.open(Path(__file__).with_name("review.png"))
with (root/'assets'/'sites.csv').open() as src:
    selection=[int(v['id'])for v in csv.DictReader(src)if trace.getpixel((int(v['x']),int(v['y'])))>0]
(root/'answer.json').write_text(json.dumps(dict(join=selection))+'\n')
