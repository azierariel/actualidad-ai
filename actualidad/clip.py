import json
import math
import re
import shutil
import subprocess
import sys
import wave
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
from urllib.parse import urlsplit

from PIL import Image, ImageDraw

from . import core, editorial


MAX_CLIP_SECONDS = 90
VERTICAL_FRAME = (
    'scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,'
    'pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0x101e31,setsar=1'
)
IMPACT_WORDS = re.compile(
    r'\b(riesgos?|impacto|consecuencias?|afecta\w*|peligros?|por qué|lo que está en juego|'
    r'risks?|impacts?|consequences?|why it matters|what happens)\b',
    re.IGNORECASE,
)
SUBTITLE_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,DejaVu Sans,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,5,0,2,100,140,270,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


class Passage(NamedTuple):
    start: float
    end: float
    text: str

    @property
    def length(self):
        return self.end - self.start


def download_video(url, folder):
    result = subprocess.check_output(
        [
            sys.executable, '-m', 'yt_dlp', '--ignore-config', '--js-runtimes', 'node',
            '--no-playlist', '--playlist-items', '1', '--match-filters', '!is_live',
            '-f', 'bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b/bv',
            '--no-simulate', '--print', 'after_move:%(.{filepath,title,heatmap})j',
            '-o', 'source.%(ext)s', '--', url,
        ],
        cwd=folder, text=True,
    )
    if not result.strip():
        raise ValueError('El enlace no contiene un video descargable.')
    metadata = json.loads(result)
    return folder / metadata['filepath'], metadata


def subtitle_time(seconds):
    minutes, centiseconds = divmod(round(seconds * 100), 6000)
    hours, minutes = divmod(minutes, 60)
    seconds, centiseconds = divmod(centiseconds, 100)
    return f'{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}'


def subtitle_lines(transcript, cut_start, cut_end, *, offset=0):
    # Prevent spoken text from being interpreted as ASS formatting.
    literal_text = str.maketrans({'{': '｛', '}': '｝', '\\': '＼'})
    for segment in transcript:
        words = [word for word in segment.words or [] if word.end > cut_start and word.start < cut_end]
        for word_offset in range(0, len(words), 6):
            phrase = words[word_offset:word_offset + 6]
            start = subtitle_time(max(cut_start, phrase[0].start) - cut_start + offset)
            end = subtitle_time(min(cut_end, phrase[-1].end) - cut_start + offset)
            text = ' '.join(''.join(word.word for word in phrase).split())
            text = text.translate(literal_text)
            if text and start < end:
                yield f'Dialogue: 0,{start},{end},Caption,,0,0,0,,{text}\n'


def sentences_from_transcript(transcript, total):
    words = [word for segment in transcript for word in segment.words or [] if word.start < total]
    first = 0
    for index, word in enumerate(words):
        end_of_sentence = word.word.rstrip(' "\'”»)]').endswith(('.', '?', '!', '…', '。', '！', '？'))
        end_of_speech = index + 1 == len(words) or words[index + 1].start - word.end >= 1
        if end_of_sentence or end_of_speech:
            text = ''.join(item.word for item in words[first:index + 1]).strip()
            yield Passage(max(0, words[first].start), min(total, word.end), text)
            first = index + 1


def passage_windows(sentences, minimum, maximum):
    for index, first in enumerate(sentences):
        text = []
        end = first.start
        for position in range(index, len(sentences)):
            last = sentences[position]
            if last.end - first.start > maximum:
                break
            text.append(last.text)
            end = last.end
        if end - first.start >= minimum:
            yield Passage(first.start, end, ' '.join(text))


def select_montage(transcript, title, total, seconds):
    sentences = list(sentences_from_transcript(transcript, total))
    openings = {sentence.start: sentence.text for sentence in sentences}

    def terms(text):
        return set(re.findall(r'\b[^\W\d_]{4,}\b', text.casefold()))

    topic = terms(title)

    def hook_score(part):
        opening = openings[part.start]
        direct_hook = bool(IMPACT_WORDS.search(opening) or '?' in opening)
        return direct_hook, len(topic & terms(opening)), -part.start

    def separated(a, b):
        return a.end + 0.5 <= b.start or b.end + 0.5 <= a.start

    # Prefer an opening with stakes, earlier context and a relevant closing after the context.
    hooks = sorted(
        passage_windows(sentences, 5, min(16, seconds * 0.22)),
        key=hook_score, reverse=True,
    )
    contexts = list(passage_windows(sentences, 14, seconds * 0.42))
    for hook in hooks[:8]:
        hook_terms = terms(hook.text)
        ranked_contexts = sorted(
            (context for context in contexts if separated(context, hook)),
            key=lambda part: (len(topic & terms(part.text)), part.start < hook.start,
                              len(hook_terms & terms(part.text)), -part.start),
            reverse=True,
        )
        for context in ranked_contexts[:6]:
            used = hook.length + context.length
            shared_topic = topic | hook_terms | terms(context.text)
            endings = passage_windows(
                [sentence for sentence in sentences if sentence.start >= context.end + 0.5],
                max(12, core.TIKTOK_MIN_SECONDS - used + 0.1), seconds - used,
            )
            ending = max(
                (part for part in endings if separated(part, hook)),
                key=lambda part: (len(shared_topic & terms(part.text)), bool(IMPACT_WORDS.search(part.text)), part.length),
                default=None,
            )
            if ending is not None:
                return [(part.start, part.end) for part in (hook, context, ending)]
    return []


def render_editorial(source, folder, banner, title, seconds, model):
    total = core.duration(source)
    if total <= core.TIKTOK_MIN_SECONDS:
        raise ValueError('El original debe tener más de 60 segundos de video.')
    ffmpeg = ['ffmpeg', '-hide_banner', '-loglevel', 'error']
    original_audio = folder / 'original.wav'
    core.run(
        *ffmpeg, '-i', source, '-map', '0:a:0',
        '-af', 'aresample=48000:async=1:first_pts=0', '-ac', 2, original_audio,
    )
    transcript = list(core.transcribe(original_audio, 'small'))
    passages = list(sentences_from_transcript(transcript, total))
    if not passages:
        raise ValueError('No se detectó habla para armar la pista de audio editorial.')

    rate = editorial.TICKS_PER_SECOND
    with wave.open(str(original_audio), 'rb') as original:
        audio_total = original.getnframes() / original.getframerate()
        plan, audio_cuts, video_cuts = editorial.create_plan(
            source, total, audio_total, passages, title, seconds, model, folder,
        )
        samples_per_tick = original.getframerate() // rate
        cuts = []
        captions = []
        elapsed = 0
        with wave.open(str(folder / 'montage.wav'), 'wb') as audio:
            audio.setparams(original.getparams())
            for start, end in audio_cuts:
                original.setpos(start * samples_per_tick)
                audio.writeframes(original.readframes((end - start) * samples_per_tick))
                cuts.append((start / rate, end / rate))
                captions.extend(subtitle_lines(transcript, *cuts[-1], offset=elapsed / rate))
                elapsed += end - start
    if not captions:
        raise ValueError('El plan editorial no seleccionó audio con habla transcrita.')

    fps = editorial.FRAMES_PER_SECOND
    parts = []
    for index, (start, end) in enumerate(video_cuts):
        part = folder / f'image-{index}.mp4'
        core.run(
            *ffmpeg, '-ss', f'{start / rate:.1f}', '-i', source, '-an',
            '-vf', f'fps={fps},{VERTICAL_FRAME}',
            '-frames:v', (end - start) * fps // rate,
            '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', 18, '-threads', 2, '-pix_fmt', 'yuv420p', part,
        )
        parts.append(part)

    (folder / 'image.txt').write_text(''.join(f"file '{part.name}'\n" for part in parts), encoding='utf-8')
    banner.save(folder / 'banner.png')
    (folder / 'captions.ass').write_text(SUBTITLE_HEADER + ''.join(captions), encoding='utf-8')
    video = folder / 'clip.mp4'
    length = elapsed / rate
    subprocess.run(
        [
            *ffmpeg, '-f', 'concat', '-safe', '1', '-i', 'image.txt', '-i', 'montage.wav', '-i', 'banner.png',
            '-filter_complex_threads', '1', '-filter_complex', '[0:v][2:v]overlay=72:160,ass=captions.ass[video]',
            '-map', '[video]', '-map', '1:a:0', '-t', f'{length:.1f}',
            '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '2', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-movflags', '+faststart', video,
        ],
        cwd=folder, check=True,
    )
    actual_length = core.require_tiktok_duration(video)
    if actual_length > seconds or abs(actual_length - length) > 1 / fps:
        raise ValueError(f'El montaje no pudo renderizarse con la duración prevista de {length:g} segundos.')
    return video, cuts, actual_length, plan


def make_clip(url, start, title, out=None, seconds=MAX_CLIP_SECONDS, *, overwrite=True, editor_model=None):
    link = urlsplit(url)
    host = link.hostname or ''
    domains = ('youtube.com', 'youtu.be', 'x.com', 'twitter.com')
    if link.scheme not in ('http', 'https') or not (
        host in domains or host.endswith(tuple('.' + domain for domain in domains))
    ):
        raise ValueError('Introduce una URL de YouTube o X.')
    if start is not None and (not math.isfinite(start) or start < 0):
        raise ValueError('--start debe ser un número de segundos mayor o igual a cero.')
    if editor_model is not None:
        if start is not None:
            raise ValueError('--editor-model no se puede combinar con --start.')
        if not shutil.which('opencode'):
            raise ValueError('Instala OpenCode V2 para usar --editor-model.')
    if not core.TIKTOK_MIN_SECONDS < seconds <= MAX_CLIP_SECONDS:
        raise ValueError('--duration debe ser mayor a 60 y como máximo 90 segundos.')
    if out is None:
        out = Path('work') / f'corto-{core.source_id(url)}.mp4'
    out = Path(out).absolute()
    if out.suffix.lower() != '.mp4':
        raise ValueError('--out debe ser un archivo .mp4.')
    if not overwrite and out.exists():
        raise ValueError(f'Ya existe {out}. Para enviarlo, usa publish-tiktok; para otro corto, elige otra ruta.')
    if not find_spec('yt_dlp') or not find_spec('faster_whisper'):
        raise ValueError("Instala las dependencias de clips con pip install -e '.[clip]'.")

    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        folder = Path(temp)
        try:
            source, metadata = download_video(url, folder)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError('No se pudo descargar el video. Revisa el enlace y el mensaje de yt-dlp.') from exc

        automatic_title = title is None
        if automatic_title:
            title = (metadata.get('title') or '').strip() or 'Fragmento del video'
        title = ' '.join(title.split())
        banner = Image.new('RGB', (888, 146), '#101e31')
        draw = ImageDraw.Draw(banner)
        font = core.font(48, bold=True)
        lines = core.wrap_pixels(draw, title, font, 816)
        if automatic_title:
            for size in (42, 36):
                if len(lines) <= 2 and all(draw.textlength(line, font=font) <= 816 for line in lines):
                    break
                font = core.font(size, bold=True)
                lines = core.wrap_pixels(draw, title, font, 816)
            if len(lines) > 2:
                lines = [lines[0], lines[1] + '…']
            for index, line in enumerate(lines):
                if draw.textlength(line, font=font) > 816:
                    line = line.removesuffix('…')
                    while draw.textlength(line + '…', font=font) > 816:
                        line = line[:-1]
                    lines[index] = line.rstrip() + '…'
        elif not lines or len(lines) > 2 or any(draw.textlength(line, font=font) > 816 for line in lines):
            raise ValueError('El título debe caber en una o dos líneas; usa un texto más corto.')
        draw.rectangle((0, 0, 12, 146), fill='#36d4ba')
        draw.multiline_text((450, 73), '\n'.join(lines), font=font, fill='white',
                            anchor='mm', align='center', spacing=5)

        if editor_model is not None:
            try:
                video, cuts, length, plan = render_editorial(source, folder, banner, title, seconds, editor_model)
            except subprocess.CalledProcessError as exc:
                raise RuntimeError('FFmpeg no pudo preparar o montar el corto editorial.') from exc
            draft = folder / 'montaje.json'
            core.write_json(draft, {**plan, 'source_url': url, 'duration_seconds': length})
            if overwrite:
                video.replace(out)
            else:
                out.hardlink_to(video)
            draft.replace(out.with_suffix('.montaje.json'))
            return out, title, cuts, length

        try:
            total = core.duration(source)
            automatic = start is None
            if automatic:
                heatmap = metadata.get('heatmap')
                start = 0
                if heatmap:
                    peak = max(heatmap, key=lambda span: span['value'])
                    start = max(0, min(peak['start_time'] - 8, total - seconds))
            length = min(seconds, total - start)
            if length <= 0:
                raise ValueError('--start debe estar antes del final del video.')
            if length <= core.TIKTOK_MIN_SECONDS:
                raise ValueError('Desde el punto de inicio deben quedar más de 60 segundos de video.')
            audio_stream = subprocess.check_output(
                ['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                 'stream=index', '-of', 'csv=p=0', source], text=True,
            ).strip()
            ffmpeg = ['ffmpeg', '-hide_banner', '-loglevel', 'error']
            cuts = [(start, start + length)]
            transcript = []
            if audio_stream:
                audio = folder / 'audio.wav'
                audio_args = ['-i', source] if automatic else [
                    '-ss', f'{start:.6f}', '-i', source, '-t', f'{length:.6f}',
                ]
                core.run(*ffmpeg, *audio_args, '-map', '0:a:0',
                         '-af', 'aresample=16000:async=1:first_pts=0', '-ac', 1, audio)
                transcript = list(core.transcribe(audio, 'small'))
                if automatic:
                    cuts = select_montage(transcript, title, total, seconds) or cuts

            banner.save(folder / 'banner.png')
            layout = f'[0:v]{VERTICAL_FRAME}[vertical];[vertical][1:v]overlay=72:160'
            files = []
            has_captions = False
            for index, (cut_start, cut_end) in enumerate(cuts):
                cut_length = cut_end - cut_start
                caption_range = (cut_start, cut_end) if automatic else (0, cut_length)
                captions = list(subtitle_lines(transcript, *caption_range))
                filters = layout
                if captions:
                    has_captions = True
                    (folder / 'captions.ass').write_text(SUBTITLE_HEADER + ''.join(captions), encoding='utf-8')
                    filters += ',ass=captions.ass'
                part = folder / f'part-{index}.mp4'
                subprocess.run(
                    [*ffmpeg, '-ss', f'{cut_start:.6f}', '-i', source, '-i', 'banner.png',
                     '-filter_complex', filters + '[video]', '-map', '[video]', '-map', '0:a:0?',
                     '-t', f'{cut_length:.6f}', '-r', '30',
                     '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                     '-c:a', 'aac', '-movflags', '+faststart', part],
                    cwd=folder, check=True,
                )
                files.append(part)
            if not has_captions:
                print('No se detectó habla en el corto; se exportará sin subtítulos.', file=sys.stderr)

            length = sum(end - start for start, end in cuts)
            video = files[0]
            if len(files) > 1:
                listing = folder / 'concat.txt'
                listing.write_text(''.join(f"file '{part.name}'\n" for part in files), encoding='utf-8')
                video = folder / 'clip.mp4'
                core.run(*ffmpeg, '-f', 'concat', '-safe', '1', '-i', listing,
                         '-t', f'{length:.6f}', '-c', 'copy', '-movflags', '+faststart', video)
            actual_length = core.require_tiktok_duration(video)
            if abs(core.duration(video) - length) > 0.05 * len(cuts):
                raise ValueError(f'El video no pudo recortarse a {length:g} segundos.')
        except subprocess.CalledProcessError as exc:
            raise RuntimeError('FFmpeg no pudo procesar el clip; revisa el mensaje anterior.') from exc

        if overwrite:
            video.replace(out)
        else:
            out.hardlink_to(video)
    return out, title, cuts, actual_length
