import base64
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import requests

from . import core


BUFFER_API = 'https://api.buffer.com'
BUFFER_UPLOADS = 'https://uploads.buffer.com/uploads'
MAX_UPLOAD_BYTES = 100 * 1024 * 1024

CHANNEL_QUERY = """
query TikTokChannel($id: ChannelId!) {
  channel(input: {id: $id}) {
    name service organizationId isDisconnected isLocked isQueuePaused
  }
}
"""

CREATE_POST = """
mutation QueueTikTokVideo($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id status dueAt } }
    ... on MutationError { message }
  }
}
"""


def buffer_graphql(headers, query, variables):
    response = requests.post(
        BUFFER_API, headers=headers, json={'query': query, 'variables': variables}, timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get('errors'):
        raise RuntimeError(f"Buffer: {payload['errors'][0]['message']}")
    return payload['data']


def queue_video(video, caption, ai_generated=False, *, expected_sha256=None,
                channel_env='BUFFER_TIKTOK_CHANNEL_ID', receipt=None, use_ai_label_override=True):
    key = os.getenv('BUFFER_API_KEY', '').strip()
    channel_id = os.getenv(channel_env, '').strip()
    label_enabled = (not use_ai_label_override
                     or os.getenv('BUFFER_TIKTOK_AI_LABEL', 'true').strip().lower() == 'true')
    if not key or not channel_id:
        raise ValueError(f'Configura BUFFER_API_KEY y {channel_env} en .env.')
    if channel_env != 'BUFFER_TIKTOK_CHANNEL_ID' and channel_id == os.getenv('BUFFER_TIKTOK_CHANNEL_ID', '').strip():
        raise ValueError(f'{channel_env} debe identificar un canal distinto al de noticias.')
    if video.suffix.lower() != '.mp4' or not video.is_file():
        raise ValueError('Selecciona un archivo MP4 local.')

    headers = {'Authorization': f'Bearer {key}'}
    with video.open('rb') as media:
        size = os.fstat(media.fileno()).st_size
        if not 0 < size <= MAX_UPLOAD_BYTES:
            raise ValueError('El MP4 debe pesar más de 0 y hasta 100 MiB.')
        core.require_tiktok_duration(video)
        digest = hashlib.sha256()
        for block in iter(lambda: media.read(1024 * 1024), b''):
            digest.update(block)
        video_hash = digest.hexdigest()
        if expected_sha256 is not None and video_hash != expected_sha256:
            raise ValueError('El MP4 no coincide con el montaje aprobado.')
        media.seek(0)

        review_file = video.with_name('review.json')
        if video.name == 'video.mp4' and review_file.is_file():
            review = core.read_json(review_file)
            if review.get('workflow') == 'satisfying-transformations' and receipt is None:
                raise ValueError('Usa transformations publish para encolar este borrador en su canal.')
            if review.get('demo') or not review.get('approved') or review.get('video_sha256') != video_hash:
                raise ValueError('El render editorial debe estar aprobado y coincidir con su revisión.')
            ai_generated = ai_generated or review.get('ai_generated', False)

        receipt = receipt or video.with_suffix(f'.{video_hash[:16]}.tiktok.json')
        if receipt.exists():
            raise ValueError(f'El MP4 ya tiene un intento de publicación. Consulta {receipt} y la cola de Buffer.')

        channel = buffer_graphql(headers, CHANNEL_QUERY, {'id': channel_id})['channel']
        if not channel or channel['service'] != 'tiktok':
            raise ValueError(f'{channel_env} no corresponde a un canal de TikTok.')
        if channel['isDisconnected'] or channel['isLocked'] or channel['isQueuePaused']:
            raise ValueError(f"El canal de TikTok {channel['name']} está desconectado, bloqueado o en pausa.")

        metadata = ','.join(
            name + ' ' + base64.b64encode(value.encode('utf-8')).decode('ascii')
            for name, value in (('filename', video.name), ('organizationId', channel['organizationId']))
        )
        response = requests.post(
            BUFFER_UPLOADS, data=media, timeout=(15, 180),
            headers={
                **headers,
                'Tus-Resumable': '1.0.0',
                'Content-Type': 'application/offset+octet-stream',
                'Upload-Length': str(size),
                'Upload-Metadata': metadata,
            },
        )
        response.raise_for_status()
        asset = response.json()
        if asset.get('status') != 'ready' or asset.get('type') != 'video' or not asset.get('id'):
            raise RuntimeError('Buffer no devolvió un video listo para publicar.')

    # Reserve the receipt before the mutation so retries cannot queue the same file twice.
    state = {
        'status': 'submitting', 'video_sha256': video_hash,
        'channel_id': channel_id, 'asset_id': asset['id'],
    }
    with receipt.open('x', encoding='utf-8') as file:
        json.dump(state, file, indent=2)
        file.write('\n')
    try:
        result = buffer_graphql(headers, CREATE_POST, {'input': {
            'channelId': channel_id,
            'text': caption,
            'schedulingType': 'automatic',
            'mode': 'addToQueue',
            'assets': [{'video': {'id': asset['id']}}],
            'metadata': {'tiktok': {'isAiGenerated': label_enabled and ai_generated}},
        }})['createPost']
    except (requests.RequestException, ValueError, KeyError, RuntimeError) as exc:
        raise RuntimeError(
            f'No se pudo confirmar la programación. Revisa Buffer y {receipt} antes de reintentar: {exc}'
        ) from exc

    if result and result.get('message'):
        receipt.unlink()
        raise RuntimeError(f"Buffer rechazó la publicación: {result['message']}")

    post = (result or {}).get('post')
    if not post or not post.get('id'):
        raise RuntimeError(f'Buffer no confirmó la programación. Revisa su cola y {receipt} antes de reintentar.')
    with TemporaryDirectory(dir=receipt.parent) as temp:
        saved = Path(temp) / receipt.name
        core.write_json(saved, {**state, 'status': 'accepted', 'post': post})
        saved.replace(receipt)
    if post['status'] not in ('scheduled', 'sending', 'sent'):
        raise RuntimeError(f"Buffer creó {post['id']} con estado {post['status']}. Revisa la cola: {receipt}")
    return post, receipt
