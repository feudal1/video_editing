"""Local, reproducible video inspection. Media stays outside Git."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import imageio_ffmpeg
from PIL import Image, ImageDraw

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def run(args):
    subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', *args], check=True)

def sheets(source, output, duration, step):
    output.mkdir(parents=True, exist_ok=True)
    times = list(range(0, int(duration), step))
    for page in range(0, len(times), 24):
        canvas = Image.new('RGB', (1280, 6 * 205), '#151820')
        draw = ImageDraw.Draw(canvas)
        for i, t in enumerate(times[page:page+24]):
            frame = output / f'frame_{t:05}.jpg'
            run(['-ss', str(t), '-i', str(source), '-frames:v', '1', '-vf', 'scale=640:180', str(frame)])
            with Image.open(frame) as im:
                im.thumbnail((320, 180))
                x, y = (i % 4) * 320, (i // 4) * 205
                canvas.paste(im, (x, y))
                draw.text((x+5, y+182), f'{t//3600:02}:{t//60%60:02}:{t%60:02}  ({t}s)', fill='white')
        canvas.save(output / f'sheet_{page//24:02}.jpg', quality=90)
        print(f'sheet {page//24} done', flush=True)

def transcribe(source, output, model, device='cpu'):
    from faster_whisper import WhisperModel
    output.mkdir(parents=True, exist_ok=True)
    wav = output / 'audio.wav'
    if not wav.exists():
        run(['-i', str(source), '-vn', '-ac', '1', '-ar', '16000', str(wav)])
    engine = WhisperModel(model, device=device, compute_type='int8_float16' if device == 'cuda' else 'int8', cpu_threads=8)
    segments, info = engine.transcribe(str(wav), language='zh', vad_filter=True, beam_size=3)
    result = []
    with (output / 'transcript.txt').open('w', encoding='utf-8') as f:
        for s in segments:
            row = dict(start=s.start, end=s.end, text=s.text)
            result.append(row)
            line = f'[{s.start:.1f} - {s.end:.1f}] {s.text}'
            f.write(line+'\n')
            f.flush()
            print(line, flush=True)
    (output / 'transcript.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['sheets', 'transcribe'])
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--duration', type=float, default=6930.37)
    p.add_argument('--step', type=int, default=90)
    p.add_argument('--model', default='small')
    p.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    a = p.parse_args()
    if a.action == 'sheets':
        sheets(a.source, a.output, a.duration, a.step)
    else:
        transcribe(a.source, a.output, a.model, a.device)
