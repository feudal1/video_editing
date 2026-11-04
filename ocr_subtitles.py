"""Index yellow, burned-in companion subtitles, without uploading footage."""
import argparse
import json
import subprocess
from pathlib import Path
import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR
from tools import FFMPEG

def main(source, output, step, start=0, duration=None):
    output.mkdir(parents=True, exist_ok=True)
    engine = RapidOCR(intra_op_num_threads=4, inter_op_num_threads=2)
    # Source is dual-monitor OBS; AI dialogue is yellow in the left monitor.
    command = [FFMPEG, '-v', 'error', '-skip_frame', 'nokey', '-ss', str(start), '-i', str(source)]
    if duration is not None:
        command += ['-t', str(duration)]
    command += ['-vf',
               f'fps=1/{step},crop=1760:230:80:790,scale=1408:184',
               '-f', 'rawvideo', '-pix_fmt', 'bgr24', 'pipe:1']
    proc = subprocess.Popen(command, stdout=subprocess.PIPE)
    index, previous, rows, previous_mask = 0, '', [], None
    try:
        with (output / 'subtitles.txt').open('w', encoding='utf-8') as f:
            while True:
                data = proc.stdout.read(1408*184*3)
                if not data:
                    break
                if len(data) != 1408*184*3:
                    raise RuntimeError('Incomplete raw frame')
                frame = np.frombuffer(data, dtype=np.uint8).reshape(184,1408,3)
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                mask = cv2.inRange(hsv, np.array([17,110,135]), np.array([40,255,255]))
                if cv2.countNonZero(mask) > 150:
                    if previous_mask is not None and cv2.countNonZero(cv2.absdiff(mask, previous_mask)) < 900:
                        index += 1
                        continue
                    previous_mask = mask.copy()
                    # White on black image isolates companion from game subtitles.
                    result, _ = engine(cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR), use_cls=False)
                    text = ' '.join(r[1] for r in result or [])
                    if len(text) > 3 and text != previous:
                        row = {'time':start+index*step+step/2, 'text':text}
                        rows.append(row)
                        line = f"[{row['time']:.1f}] {text}"
                        f.write(line+'\n'); f.flush()
                        print(line, flush=True)
                        previous = text
                index += 1
        if proc.wait() != 0:
            raise RuntimeError('FFmpeg subtitle extraction failed')
    finally:
        if proc.poll() is None:
            proc.terminate()
    (output / 'subtitles.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--step', type=int, default=5)
    p.add_argument('--start', type=float, default=0)
    p.add_argument('--duration', type=float)
    a = p.parse_args()
    main(a.source, a.output, a.step, a.start, a.duration)
