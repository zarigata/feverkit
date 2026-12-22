#!/usr/bin/env python3
"""Original FeverFilm storyboard validator and explicit, local FFmpeg renderer."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

FPS = 30
SIZES = {'landscape': (1920, 1080), 'portrait': (1080, 1920)}
KINDS = {'title', 'metric', 'comparison', 'process'}
COLORS = {'background': '#101827', 'foreground': '#F8FAFC', 'accent': '#4ED8C4'}
HEX = re.compile(r'#[0-9a-fA-F]{6}\Z')


def text_value(value, label, limit, required=True):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f'{label}: expected {"nonempty " if required else ""}text of at most {limit} characters')
    if any(ord(c) < 32 for c in value):
        raise ValueError(f'{label}: control characters are not allowed')
    return value.strip()


def validate(data):
    if not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] != 1:
        raise ValueError('Storyboard must have version: 1')
    aspect = data.get('aspect', 'landscape')
    if not isinstance(aspect, str) or aspect not in SIZES:
        raise ValueError('aspect must be landscape or portrait')
    palette = data.get('palette', {})
    if not isinstance(palette, dict) or set(palette) - COLORS.keys():
        raise ValueError('Unknown palette fields')
    colors = {**COLORS, **palette}
    if any(not isinstance(c, str) or not HEX.fullmatch(c) for c in colors.values()):
        raise ValueError('Palette colors must be #RRGGBB')
    scenes = data.get('scenes')
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 40:
        raise ValueError('Expected 1–40 scenes')
    out = []
    for i, s in enumerate(scenes, 1):
        if not isinstance(s, dict) or not isinstance(s.get('kind'), str) or s['kind'] not in KINDS:
            raise ValueError(f'Scene {i}: unknown scene kind')
        secs = s.get('seconds')
        if type(secs) is not int or not 1 <= secs <= 30:
            raise ValueError(f'Scene {i}: seconds must be an integer from 1 to 30')
        row = {'kind': s['kind'], 'seconds': secs,
               'title': text_value(s.get('title'), f'Scene {i} title', 65),
               'detail': text_value(s.get('detail', ''), f'Scene {i} detail', 110, False),
               'caption': text_value(s.get('caption', ''), f'Scene {i} caption', 160, False)}
        if row['kind'] == 'metric':
            row['value'] = text_value(s.get('value'), f'Scene {i} metric', 18)
        elif row['kind'] == 'comparison':
            items = s.get('items')
            if not isinstance(items, list) or len(items) != 2:
                raise ValueError(f'Scene {i}: comparison needs exactly two items')
            row['items'] = []
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError(f'Scene {i}: invalid comparison item')
                n = item.get('value')
                if type(n) not in (int, float) or not 0 <= n <= 1e12 or not math.isfinite(n):
                    raise ValueError(f'Scene {i}: comparison values must be finite and nonnegative (max 1e12)')
                row['items'].append({'label': text_value(item.get('label'), 'item label', 30),
                                     'value': n})
            row['unit'] = text_value(s.get('unit', ''), 'comparison unit', 12, False)
        elif row['kind'] == 'process':
            steps = s.get('steps')
            if not isinstance(steps, list) or not 2 <= len(steps) <= 4:
                raise ValueError(f'Scene {i}: process needs 2–4 steps')
            row['steps'] = [text_value(t, 'step', 36) for t in steps]
        out.append(row)
    duration = sum(s['seconds'] for s in out)
    if duration > 300:
        raise ValueError('Maximum video duration is 300 seconds')
    return {'aspect': aspect, 'palette': colors, 'scenes': out, 'duration': duration}


def stamp(seconds):
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f'{h:02d}:{m:02d}:{s:02d},000'


def captions(plan):
    blocks, start = [], 0
    for s in plan['scenes']:
        end = start + s['seconds']
        if s['caption']:
            blocks.append(f"{len(blocks)+1}\n{stamp(start)} --> {stamp(end)}\n{textwrap.fill(s['caption'], width=42)}")
        start = end
    return '\n\n'.join(blocks) + ('\n' if blocks else '')


def scene_filter(scene, plan, work):
    """Build only trusted FFmpeg filter syntax; all user text is separate textfile data."""
    w, h = SIZES[plan['aspect']]
    c = {k: '0x' + v[1:] for k, v in plan['palette'].items()}
    margin = round(w * .09)
    fg, accent = c['foreground'], c['accent']
    filters = []
    counter = 0

    def box(x, y, width, height, color):
        filters.append(f'drawbox=x={x}:y={y}:w={width}:h={height}:color={color}:t=fill')

    def label(value, x, y, fontsize, color=fg, wrap=None, appear=False):
        nonlocal counter
        if not value:
            return
        counter += 1
        name = f'text-{counter}.txt'
        (work / name).write_text(textwrap.fill(value, wrap) if wrap else value, encoding='utf-8')
        fade = ":alpha='min(1,t/0.35)'" if appear else ''
        filters.append(f'drawtext=fontfile=font.ttf:textfile={name}:expansion=none:'
                       f'fontsize={fontsize}:fontcolor={color}:x={x}:y={y}:line_spacing=12{fade}')

    title_size = round(w * .040)
    detail_size = round(w * .025)
    body_size = round(w * .030)
    box(margin, round(h*.095), round(w*.085), max(5, round(h*.008)), accent)
    label(scene['title'], margin, round(h*.145), title_size, wrap=29, appear=True)
    kind = scene['kind']
    if kind == 'title':
        label(scene['detail'], margin, round(h*.43), round(w*.036), wrap=34, appear=True)
    elif kind == 'metric':
        label(scene['value'], margin, round(h*.40), round(w*.07), accent, appear=True)
        label(scene['detail'], margin, round(h*.68), detail_size, wrap=46)
    elif kind == 'comparison':
        maximum = max(i['value'] for i in scene['items']) or 1
        for idx, item in enumerate(scene['items']):
            y = round(h*(.36 + idx*.21))
            number = str(item['value']) + (' ' + scene['unit'] if scene['unit'] else '')
            label(item['label'], margin, y, round(w*.021), wrap=17)
            label(number, 'w-tw-' + str(margin), y, round(w*.020))
            bar_y = y + round(h*.10)
            width = round((w-2*margin) * item['value']/maximum)
            box(margin, bar_y, w-2*margin, round(h*.019), '0x64748B')
            if width:
                box(margin, bar_y, width, round(h*.019), accent)
        label(scene['detail'], margin, round(h*.82), detail_size, wrap=46)
    else:
        for idx, step in enumerate(scene['steps']):
            y = round(h*(.37 + idx*.12))
            label(f'{idx+1:02}', margin, y, body_size, accent)
            label(step, margin + round(w*.11), y, body_size, wrap=29)
        label(scene['detail'], margin, round(h*.86), detail_size, wrap=46)
    return ','.join(filters)


def run_ffmpeg(args, work):
    subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', *args],
                   cwd=work, check=True)


def render(plan, output, font, audio=None):
    if not shutil.which('ffmpeg'):
        raise ValueError('FFmpeg is not installed; no software was downloaded')
    output = output.absolute()
    if output.suffix.lower() != '.mp4' or not output.parent.is_dir():
        raise ValueError('Output must be an MP4 in an existing directory')
    srt = output.with_suffix('.srt')
    if any(p.exists() or p.is_symlink() for p in (output, srt)):
        raise ValueError('Refusing to overwrite an existing MP4 or SRT')
    font = font.resolve()
    if not font.is_file() or font.suffix.lower() not in {'.ttf', '.otf'}:
        raise ValueError('Specify an accessible, authorized local TTF/OTF font')
    if audio:
        audio = audio.resolve()
        if not audio.is_file() or audio.suffix.lower() not in {'.wav', '.mp3', '.m4a', '.flac', '.ogg', '.aac'}:
            raise ValueError('Audio must be a local WAV, MP3, M4A, FLAC, OGG or AAC file')
    w, h = SIZES[plan['aspect']]
    bg = plan['palette']['background'].replace('#', '0x')
    with tempfile.TemporaryDirectory(prefix='.feverfilm-', dir=output.parent) as tmp:
        work = Path(tmp)
        shutil.copyfile(font, work / 'font.ttf')
        for i, s in enumerate(plan['scenes']):
            graph = scene_filter(s, plan, work)
            run_ffmpeg(['-f', 'lavfi', '-i', f'color=c={bg}:s={w}x{h}:r={FPS}',
                        '-vf', graph, '-filter_threads', '1', '-frames:v', str(s['seconds']*FPS),
                        '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-crf', '20',
                        '-pix_fmt', 'yuv420p', '-an', f'scene-{i}.mp4'], work)
        (work / 'concat.txt').write_text(''.join(f"file 'scene-{i}.mp4'\n" for i in range(len(plan['scenes']))))
        args = ['-f', 'concat', '-safe', '1', '-i', 'concat.txt']
        if audio:
            shutil.copyfile(audio, work / ('audio'+audio.suffix.lower()))
            args += ['-protocol_whitelist', 'file,pipe', '-i', 'audio'+audio.suffix.lower(),
                     '-map', '0:v:0', '-map', '1:a:0', '-c:a', 'aac', '-af', 'apad',
                     '-t', str(plan['duration'])]
        else:
            args += ['-an']
        run_ffmpeg([*args, '-c:v', 'copy', '-movflags', '+faststart', 'video.mp4'], work)
        (work / 'captions.srt').write_text(captions(plan), encoding='utf-8')
        # Same-directory hard links provide no-clobber publication only after rendering succeeds.
        os.link(work / 'captions.srt', srt)
        try:
            os.link(work / 'video.mp4', output)
        except OSError:
            srt.unlink()
            raise
    return output, srt


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    for command in ('validate', 'render'):
        cmd = sub.add_parser(command)
        cmd.add_argument('storyboard', type=Path)
        if command == 'render':
            cmd.add_argument('--output', type=Path, required=True)
            cmd.add_argument('--font', type=Path, required=True)
            cmd.add_argument('--audio', type=Path)
    a = p.parse_args(argv)
    try:
        plan = validate(json.loads(a.storyboard.read_text(encoding='utf-8')))
        w, h = SIZES[plan['aspect']]
        if a.command == 'validate':
            print(f"OK: {len(plan['scenes'])} scenes, {plan['duration']}s, {w}x{h}, {FPS}fps")
        else:
            output, srt = render(plan, a.output, a.font, a.audio)
            print(f'Rendered {output} and {srt}; ' + ('supplied audio included' if a.audio else 'silent video'))
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as e:
        print(f'FeverFilm: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
