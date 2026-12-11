import hashlib
import math
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageDraw

from . import core


FIXTURES = 'https://api.football-data.org/v4/competitions/PL/matches'
ARCHIVE = 'https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/en.1.json'
LONDON = ZoneInfo('Europe/London')


def match_data(demo):
    if demo:
        response = requests.get(ARCHIVE, timeout=30)
        response.raise_for_status()
        games = []
        for m in sorted(response.json()['matches'], key=lambda m: m['date']):
            if m['date'] >= '2025-11-23':
                break
            score = m['score']
            goals = score['ft'] if isinstance(score, dict) else score
            games.append((m['team1'], m['team2'], *goals))
        return 'demo', '2025-11-23T16:30:00Z', 'Arsenal FC', 'Tottenham Hotspur FC', games

    token = os.getenv('FOOTBALL_DATA_TOKEN', '').strip()
    if not token:
        raise ValueError('Configura FOOTBALL_DATA_TOKEN en .env o usa sports --demo.')
    response = requests.get(FIXTURES, headers={'X-Auth-Token': token}, timeout=30)
    response.raise_for_status()
    now = datetime.now(timezone.utc)
    tomorrow = now.astimezone(LONDON).date() + timedelta(days=1)
    games = []
    for m in sorted(response.json()['matches'], key=lambda m: m['utcDate']):
        kickoff = datetime.fromisoformat(m['utcDate'].replace('Z', '+00:00'))
        home, away = m['homeTeam']['name'], m['awayTeam']['name']
        if m['status'] == 'FINISHED' and kickoff < now:
            score = m['score']['fullTime']
            if score['home'] is not None and score['away'] is not None:
                games.append((home, away, score['home'], score['away']))
        elif m['status'] == 'TIMED' and kickoff > now and kickoff.astimezone(LONDON).date() <= tomorrow:
            return str(m['id']), m['utcDate'], home, away, games
    raise ValueError('No hay partidos de Premier League con horario confirmado para hoy o mañana.')


def forecast(home, away, games):
    local = [(h, a) for team, _, h, a in games if team == home]
    visitor = [(h, a) for _, team, h, a in games if team == away]
    if min(len(local), len(visitor)) < 5:
        raise ValueError('Se necesitan cinco partidos en casa del local y cinco salidas del visitante.')

    means = []
    distributions = []
    for side in (0, 1):
        league = sum(g[side + 2] for g in games) / len(games)
        if not league:
            raise ValueError('Promedio de liga insuficiente para estimar goles.')
        # Five league-average matches temper extreme rates from small samples.
        rates = [(sum(g[side] for g in group) + 5 * league) / (len(group) + 5)
                 for group in (local, visitor)]
        mean = rates[0] * rates[1] / league
        means.append(mean)
        pmf = [math.exp(-mean)]
        while sum(pmf) < 1 - 1e-12:
            pmf.append(pmf[-1] * mean / len(pmf))
        distributions.append(pmf)

    probabilities = [0., 0., 0.]
    for h, ph in enumerate(distributions[0]):
        for a, pa in enumerate(distributions[1]):
            probabilities[0 if h > a else 1 if h == a else 2] += ph * pa
    # Allocate rounding remainders so the three displayed shares total 100%.
    shares = [int(p * 100) for p in probabilities]
    order = sorted(range(3), key=lambda i: probabilities[i] * 100 - shares[i], reverse=True)
    for i in order[:100 - sum(shares)]:
        shares[i] += 1
    return {'home': local, 'away': [(a, h) for h, a in visitor], 'means': means,
            'probabilities': probabilities, 'percentages': shares}


def scenes(home, away, stats):
    yield '¿Quién tiene ventaja?', '¿Qué chances tiene cada equipo de ganar?', 'fixture', []
    form = []
    for name, venue, results in [(home, 'en casa', stats['home']), (away, 'de visita', stats['away'])]:
        scored, conceded = map(sum, zip(*results))
        form.append((name, ['G' if a > b else 'E' if a == b else 'P' for a, b in results[-5:]]))
        text = (f'{name} marcó {scored} y recibió {conceded} '
                f'en {len(results)} partidos {venue}.')
        yield name, text, 'goals', [('Goles a favor', scored), ('Goles en contra', conceded)]
    local, visitor = (results.count('G') for _, results in form)
    if local == visitor:
        text = f'Los dos ganaron {local} de sus últimos cinco: {home} en casa y {away} de visita.'
    else:
        text = f'En sus últimos cinco, {home} ganó {local} en casa y {away} ganó {visitor} de visita.'
    yield 'Últimos cinco', text, 'form', form
    yield 'Goles estimados', ('El modelo de Poisson cruza el ataque de cada equipo con la defensa '
                              'del rival y el promedio de la liga.'), 'means', list(zip((home, away), stats['means']))
    h, d, a = stats['percentages']
    yield 'Probabilidades', f'El empate tiene un {d} %.', 'percent', [('Empate', d)]
    yield 'Probabilidades', (f'La victoria de {home}, un {h} %, y la de {away}, un {a} %.'), \
        'percent', [(home, h), ('Empate', d), (away, a)]


def card(path, kind, title, narration, rows, home, away, date, demo):
    image = Image.new('RGB', (1080, 1920), '#0c1625')
    draw = ImageDraw.Draw(image)
    green, blue, grey = '#a4f86e', '#79c6ff', '#adc0d6'

    def label(y, text, size, color='white', x=78, anchor='lt', width=840):
        font = core.font(size, True)
        if draw.textlength(text, font=font) > width:
            font = core.font(int(size * width / draw.textlength(text, font=font)), True)
        draw.text((x, y), text, font=font, fill=color, anchor=anchor)

    label(175, 'PREMIER LEAGUE    /    ' + date, 37, green)
    label(255, 'DEMO HISTÓRICA' if demo else 'PREVIA   /   DATOS DE LA TEMPORADA', 32, grey)
    label(370, title, 78)
    draw.rounded_rectangle((63, 540, 940, 1170), radius=38, fill='#162940')
    if kind == 'fixture':
        label(630, home, 92, green, 105, width=790)
        label(830, 'VS', 53, grey, 105)
        label(970, away, 92, blue, 105, width=790)
    elif kind == 'form':
        for i, (name, results) in enumerate(rows):
            y = 620 + i * 245
            label(y, name, 48, x=105, width=790)
            for j, result in enumerate(results):
                x = 105 + j * 162
                color = {'G': green, 'E': grey, 'P': '#ff907d'}[result]
                draw.rounded_rectangle((x, y + 80, x + 140, y + 185), 16, color)
                label(y + 134, result, 50, '#0c1625', x + 70, 'mm')
    elif len(rows) == 1:
        label(670, 'EMPATE', 52, grey, 105)
        label(815, f'{rows[0][1]}%', 215, x=105)
    else:
        scale = 100 if kind == 'percent' else max(1, max(v for _, v in rows))
        colors = (green, grey, blue) if len(rows) == 3 else (green, blue)
        for i, (name, value) in enumerate(rows):
            y = 604 + i * 184 if len(rows) == 3 else 670 + i * 245
            label(y, name, 48, x=105, width=570)
            number = f'{value:.2f}'.replace('.', ',') if kind == 'means' else str(value)
            label(y, number + ('%' if kind == 'percent' else ''), 58, colors[i], 895, 'rt')
            draw.rounded_rectangle((105, y + 88, 895, y + 115), 13, '#304864')
            if value:
                draw.rounded_rectangle((105, y + 88, 105 + round(790 * value / scale), y + 115), 13, colors[i])
    for i, line in enumerate(core.wrap_pixels(draw, narration, core.font(48, True), 840)):
        label(1250 + i * 64, line, 48)
    source = 'OpenFootball' if demo else 'Football data provided by the Football-Data.org API'
    label(1590, source, 27, grey)
    image.save(path)


def generate(root, demo=False):
    match_id, kickoff, home, away, games = match_data(demo)
    stats = forecast(home, away, games)
    home, away = home.removesuffix(' FC'), away.removesuffix(' FC')
    date = datetime.fromisoformat(kickoff.replace('Z', '+00:00')).astimezone(LONDON).strftime('%d/%m/%Y')
    folder = root / match_id
    video = folder / 'video.mp4'
    if not demo and (video.exists() or any(folder.glob('*.tiktok.json'))):
        raise ValueError(f'Ya hay una previa para este partido en {folder}.')
    assets = folder / 'assets'
    assets.mkdir(parents=True, exist_ok=True)
    pictures, audio, timeline = [], [], []
    elapsed = 0
    for i, (title, text, kind, rows) in enumerate(scenes(home, away, stats)):
        wav = assets / f'{i}.wav'
        core.tts(text, wav, offline=demo)
        seconds = core.duration(wav)
        card(assets / f'{i}.png', kind, title, text, rows, home, away, date, demo)
        pictures.append(f"file '{i}.png'\nduration {seconds}\n")
        audio.append(f"file '{i}.wav'\n")
        timeline.append({'start': elapsed, 'end': elapsed + seconds, 'text': text})
        elapsed += seconds
    # The concat demuxer needs one last frame to honor the last slide's duration.
    (assets / 'images.txt').write_text(''.join(pictures) + f"file '{i}.png'\n")
    (assets / 'audio.txt').write_text(''.join(audio))
    core.run('ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-i', assets / 'images.txt',
             '-f', 'concat', '-i', assets / 'audio.txt', '-t', elapsed, '-vf', 'fps=30', '-c:v', 'libx264',
             '-preset', 'veryfast', '-threads', 2, '-pix_fmt', 'yuv420p', '-c:a', 'aac',
             '-movflags', '+faststart', assets / 'render.mp4')
    duration = core.duration(assets / 'render.mp4', video_only=True)
    if abs(duration - elapsed) > 0.2:
        raise ValueError('El video y la narración no tienen la misma duración.')
    caption = (f'{home} vs {away}: how home and away form shape our Poisson forecast. '
               '#PremierLeague #FootballStats #MatchPreview #FootballAnalytics')
    (folder / 'caption.txt').write_text(caption + '\n', encoding='utf-8')
    core.write_json(folder / 'review.json', {
        'workflow': 'sports', 'kickoff': kickoff, 'teams': [home, away], 'stats': stats,
        'source': ARCHIVE if demo else FIXTURES, 'timeline': timeline, 'duration': duration,
        'approved': False, 'demo': demo, 'ai_generated': True,
        'video_sha256': hashlib.sha256((assets / 'render.mp4').read_bytes()).hexdigest(),
        'checks': {'facts': False, 'rights': False, 'originality': False, 'ai_label': False, 'visual_quality': False},
    })
    (assets / 'render.mp4').replace(video)
    return video
