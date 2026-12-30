"""Regenerate the four research clips from local video-only section masters."""
import argparse
import subprocess as sp
import tempfile
from pathlib import Path

# Source names refer to the already trimmed masters described in PROVENANCE.md.
SHOTS = [('V1', 'jp', 90, 550), ('V2', 'fi', 220, 550),
         ('V3', 'fih', 175, 550), ('V4', 'cah', 200, 550)]
SCORE_MASK = [(0, 0, 563, 109), (73, 106, 328, 149), (1686, 939, 180, 60)]
PANEL_MASK = [(0, 0, 568, 262), (1680, 930, 200, 75)]


def render(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for key, name, start, length in SHOTS:
            path = src / (name + '.mp4')
            video = dst / (key + '.mp4')
            vf = f'trim=start_frame={start}:end_frame={start+length},setpts=PTS-STARTPTS'
            boxes = SCORE_MASK if key in ('V1', 'V2') else PANEL_MASK
            for x, y, w, h in boxes:
                vf += f',drawbox={x}:{y}:{w}:{h}:black:t=fill'
            for n in (1, 2):
                cmd = ['ffmpeg', '-v', 'error', '-y', '-i', path, '-map', '0:v:0',
                       '-an', '-sn', '-dn', '-map_metadata', '-1', '-map_chapters', '-1',
                       '-vf', vf, '-fps_mode', 'passthrough', '-c:v', 'libx264',
                       '-preset', 'slow', '-threads', '6', '-pix_fmt', 'yuv420p',
                       '-b:v', '2760k', '-pass', str(n), '-passlogfile', tmp + '/' + key]
                if n == 1:
                    cmd += ['-f', 'null', '-']
                else:
                    cmd += ['-bsf:v', 'filter_units=remove_types=6', '-movflags', '+faststart', video]
                sp.run(cmd, check=True)
            print(video, video.stat().st_size, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('masters', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    render(args.masters, args.output)
