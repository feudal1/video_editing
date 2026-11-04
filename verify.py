"""Verify exported media against a project; decode every video/audio packet."""
import argparse
import json
import re
import subprocess
from pathlib import Path
import cv2
from tools import FFMPEG
from render import validate

def verify(project, decode=True):
    expected = validate(project)
    path = Path(project['output'])
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError('Export is not readable')
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    actual = frames / fps if fps else 0
    if (width, height) != (1920, 1080) or not 0 < actual < 900 or abs(actual-expected) > 0.2:
        raise RuntimeError(f'Unexpected export: {width}x{height}, {actual}s vs expected {expected}s')
    info = subprocess.run([FFMPEG, '-hide_banner', '-i', str(path)], capture_output=True, encoding='utf-8', errors='replace').stderr
    if not re.search(r'Audio: aac.*48000 Hz, stereo', info):
        raise RuntimeError('Expected stereo AAC audio missing')
    chapters = len(re.findall(r'Chapter #0:', info))
    if chapters != len(project['segments']):
        raise RuntimeError(f'Expected {len(project["segments"])} chapters; found {chapters}')
    if decode:
        subprocess.run([FFMPEG, '-v', 'error', '-xerror', '-i', str(path), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
    report = {'path':str(path), 'duration_seconds':round(actual,3), 'expected_seconds':expected,
              'width':width, 'height':height, 'fps':fps, 'chapters':chapters,
              'audio':'AAC stereo 48000 Hz', 'bytes':path.stat().st_size, 'full_decode_passed':decode}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('project', type=Path)
    p.add_argument('--metadata-only', action='store_true')
    p.add_argument('--report', type=Path)
    a = p.parse_args()
    project = json.loads(a.project.read_text(encoding='utf-8'))
    report = verify(project, not a.metadata_only)
    if a.report:
        a.report.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
