"""Render a reviewed edit decision list with clean game crop and chapter titles."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from tools import FFMPEG, run

def validate(project):
    source = Path(project['source'])
    output = Path(project['output'])
    if not source.is_file():
        raise ValueError(f'Source missing: {source}')
    segments = project['segments']
    if not segments:
        raise ValueError('No segments')
    for s in segments:
        seg_source = Path(s.get('source', source))
        if not seg_source.is_file():
            raise ValueError(f'Segment source missing: {seg_source}')
        if seg_source.resolve() == output.resolve():
            raise ValueError('Output must not overwrite source')
        duration = s.get('source_duration', project['source_duration'])
        if not 0 <= s['start'] < s['end'] <= duration:
            raise ValueError(f'Invalid segment: {s}')
    duration = sum(s['end']-s['start'] for s in segments)
    if duration >= 900:
        raise ValueError(f'Edit must be shorter than 15 minutes: {duration}s')
    return duration

def ass_time(t):
    c = round(t*100)
    return f'{c//360000}:{c//6000%60:02}:{c//100%60:02}.{c%100:02}'

def safe_text(t):
    return t.replace('\\', '').replace('{', '').replace('}', '').replace('\n', '\\N')

def make_ass(project, chapter, duration, first=False):
    title = project['title']
    header = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,Microsoft YaHei,25,&H00FFFFFF,&H00FFFFFF,&H80000000,&H80000000,0,0,0,0,100,100,0,0,3,8,0,7,42,42,24,1
Style: Chapter,Microsoft YaHei,42,&H00FFFFFF,&H00FFFFFF,&H80000000,&H80000000,-1,0,0,0,100,100,0,0,3,12,0,7,42,42,80,1
Style: Intro,Microsoft YaHei,66,&H00FFFFFF,&H00FFFFFF,&H70000000,&H70000000,-1,0,0,0,100,100,0,0,3,18,0,8,100,100,240,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    events = f'Dialogue: 0,0:00:00.00,{ass_time(duration)},Brand,,0,0,0,,{safe_text(title)}\n'
    events += f'Dialogue: 1,0:00:00.00,{ass_time(min(5,duration))},Chapter,,0,0,0,,{{\\fad(180,350)}}{safe_text(chapter)}\n'
    if first and project.get('intro_title'):
        sub = f"{{\\fs36}}{project['intro_sub']}" if project.get('intro_sub') else ''
        events += f'Dialogue: 2,0:00:00.20,0:00:04.50,Intro,,0,0,0,,{{\\fad(250,500)}}{safe_text(project["intro_title"])}\\N{sub}\n'
    return header+events

def render(project, encoder):
    duration = validate(project)
    output = Path(project['output'])
    output.parent.mkdir(parents=True, exist_ok=True)
    # Unique temporary directory prevents stale fragments from an earlier edit.
    with tempfile.TemporaryDirectory(prefix='render_', dir=output.parent) as directory:
        work = Path(directory)
        clips, chapters, cursor = [], [], 0
        for i, s in enumerate(project['segments']):
            length = s['end'] - s['start']
            clip = work / f'clip_{i:03}.mp4'
            ass = work / f'title_{i:03}.ass'
            ass.write_text(make_ass(project, s['chapter'], length, i == 0), encoding='utf-8-sig')
            seg_source = Path(s.get('source', project['source']))
            # FFmpeg is run in work so filter paths don't require drive escaping.
            fit = 'crop=1920:1080:0:0' if project.get('frame', 'crop_left') == 'crop_left' else 'scale=1920:1080:flags=lanczos'
            filters = f"{fit},setsar=1,ass={ass.name}"
            settings = ['-c:v', 'h264_nvenc', '-preset', 'p5', '-rc', 'vbr', '-cq', '21', '-b:v', '0'] if encoder == 'nvenc' else ['-c:v', 'libx264', '-preset', 'fast', '-crf', '20']
            cmd = [FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(s['start']), '-i', str(seg_source), '-t', str(length),
                   '-map', '0:v:0', '-map', '0:a:0', '-vf', filters, '-af', f'afade=t=in:d=0.06,afade=t=out:st={max(0,length-0.08)}:d=0.08',
                   *settings, '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', str(clip)]
            print(f'Rendering {i+1}/{len(project["segments"])}: {s["chapter"]} ({length:.1f}s)', flush=True)
            subprocess.run(cmd, cwd=work, check=True)
            clips.append(clip)
            chapters.append((cursor, cursor+length, s['chapter']))
            cursor += length
        (work / 'concat.txt').write_text(''.join(f"file '{p.name}'\n" for p in clips), encoding='utf-8')
        metadata = ';FFMETADATA1\ntitle='+project['title']+'\n'
        for start, end, title in chapters:
            metadata += f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(start*1000)}\nEND={round(end*1000)}\ntitle={title}\n'
        (work / 'chapters.txt').write_text(metadata, encoding='utf-8')
        subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'concat.txt', '-f', 'ffmetadata', '-i', 'chapters.txt',
                        '-map', '0', '-map_metadata', '1', '-map_chapters', '1', '-c', 'copy', '-movflags', '+faststart', str(output)], cwd=work, check=True)
    print(f'Finished: {output} ({duration:.2f}s)', flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('project', type=Path)
    p.add_argument('--encoder', choices=['nvenc','cpu'], default='nvenc')
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    project = json.loads(a.project.read_text(encoding='utf-8'))
    if a.check:
        print(f'Valid edit: {validate(project):.2f}s')
    else:
        render(project, a.encoder)
