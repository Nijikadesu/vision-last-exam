"""Recheck protocol rows, media integrity and scoring. No network required."""
import argparse
import hashlib
import itertools
import json
import re
import subprocess as sp
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / 'environment' / 'assets'
sys.path.insert(0, str(ROOT / 'tests'))
from evaluate import grade

# Event, PDF page (one-based), segment place, starting order, element, skaters.
ROWS = [
    ('gpjpn2026', 2, 4, 6, 3, 'Juulia TURKKILA / Matthias VERSLUIS'),
    ('gpfin2026', 1, 2, 9, 3, 'Juulia TURKKILA / Matthias VERSLUIS'),
    ('gpfin2026', 3, 6, 4, 5, 'Yuka ORIHARA / Juho PIRINEN'),
    ('gpcan2026', 4, 8, 4, 3, 'Iryna PIDGAINA / Artem KOVAL'),
]
G = json.loads((ROOT / 'tests' / 'gt.json').read_text())
MANIFEST = json.loads((HERE / 'manifest.json').read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protocol(directory, k, row):
    event, page, rank, start, elem, name = row
    path = directory / (event + '.pdf')
    assert sha(path) == MANIFEST[k]['pdf'], f'PDF changed: {path}'
    raw = sp.check_output(['pdftotext', '-f', str(page), '-l', str(page), '-layout', path, '-'])
    active, found = False, []
    for line in raw.decode().splitlines():
        text = ' '.join(line.split())
        h = re.match(r'^(\d+) (.+? / .+?) [A-Z]{3} (\d+) \d+\.\d+', text)
        if h:
            active = (int(h[1]), h[2], int(h[3])) == (rank, name, start)
        if active and re.match(r'^\d+ SyTwW', text):
            found.append(text.split()[:2])
    assert found == [[str(elem), G[k]]], (k, found)


def media(k):
    path = ASSETS / (k + '.mp4')
    assert sha(path) == MANIFEST[k]['video']
    result = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_type,width,height,r_frame_rate,time_base,nb_frames:frame=pts',
        '-of', 'json', path]))
    [stream] = result['streams']
    assert (stream['codec_type'], stream['width'], stream['height']) == ('video', 1920, 1080)
    fps = Fraction(stream['r_frame_rate'])
    assert fps == 25
    n = MANIFEST[k]['frames']
    assert int(stream['nb_frames']) == n == 550
    tick = Fraction(stream['time_base'])
    assert [f['pts'] * tick for f in result['frames']] == [i / fps for i in range(n)]
    return path.stat().st_size


def main(directory):
    import tempfile
    assert sorted(G) == ['V1', 'V2', 'V3', 'V4']
    if directory:
        for k, row in zip(sorted(G), ROWS):
            protocol(directory, k, row)
    assert {f.name for f in ASSETS.iterdir()} == {k + '.mp4' for k in G}
    sizes = {k: media(k) for k in G}
    size = sum(sizes.values())
    assert size <= 30 * 1024**2
    calls = re.findall(r'^- `(SyTw[^ `]+)`$', (ROOT / 'instruction.md').read_text(), re.M)
    assert len(calls) == len(set(calls)) == 4 and set(calls) == set(G.values())
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'answer.json'

        def submit(keys, values):
            path.write_text(json.dumps(dict(zip(keys, values))))
            return grade(path, G)

        scores = [submit(sorted(G), values)['reward'] for values in itertools.permutations(calls)]
        assert len(scores) == 24 and sum(scores) == 1
        for label, keys in [('text', sorted(G)), ('ascending bytes', sorted(G, key=sizes.get)),
                            ('descending bytes', sorted(G, key=sizes.get, reverse=True))]:
            result = submit(keys, calls)
            print(label, result)
            assert result['reward'] == 0
        sample = json.dumps(G)
        for bad in [sample[:-1] + ', " V1 ": "x"}', sample[:-1] + ', "V1": "x"}',
                    json.dumps(dict(G, V2=G['V1'])), sample.lower(), ' '*8193 + sample]:
            path.write_text(bad)
            assert grade(path, G)['reward'] == 0
    print('Media bytes:', size, 'Unique matching: 1/24. PDFs checked:', bool(directory))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf-dir', type=Path)
    main(parser.parse_args().pdf_dir)
