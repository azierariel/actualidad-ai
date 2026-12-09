import sys
from datetime import datetime, timezone

import pytest

from actualidad import cli, core, tiktok, transformations


@pytest.mark.parametrize('bad_stage, start, error', [
    ('after', 10, 'antes, proceso y después'),
    ('process', 9, 'cronológico'),
    ('process', 10.1, '61 a 90'),
])
def test_visual_plan_requires_three_chronological_stages(bad_stage, start, error):
    shots = [{'shot': 1, 'start': 0, 'end': 61}]
    plan = {'hook': 'What is under that grime?', 'video': [
        {'shot': 1, 'start': 0, 'end': 10, 'stage': 'before'},
        {'shot': 1, 'start': start, 'end': 56, 'stage': bad_stage},
        {'shot': 1, 'start': 56, 'end': 61, 'stage': 'after'},
    ]}
    with pytest.raises(ValueError, match=error):
        transformations.validate_plan(plan, shots, 90)
    plan['video'][1].update(start=10, stage='process')
    assert transformations.validate_plan(plan, shots, 61)[-1] == (560, 610)


def test_dry_run_counts_existing_drafts_toward_daily_quota(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('TRANSFORMATIONS_STORAGE_DIR', str(tmp_path))
    monkeypatch.setenv('TRANSFORMATIONS_PER_DAY', '2')
    monkeypatch.setenv('TRANSFORMATIONS_EDITOR_MODEL', '')
    today = datetime.now(timezone.utc).date().isoformat()
    for video_id in ('a' * 11, 'b' * 11):
        core.write_json(tmp_path / 'drafts' / video_id / 'review.json', {'generated_on': today})

    monkeypatch.setattr(sys, 'argv', ['actualidad', 'transformations', 'generate', '--dry-run'])
    cli.main()

    assert '0 borradores nuevos' in capsys.readouterr().out
    assert not (tmp_path / 'publishing-history').exists()


def test_publication_requires_approval_and_rejects_duplicate_attempts(tmp_path, monkeypatch):
    monkeypatch.setenv('TRANSFORMATIONS_STORAGE_DIR', str(tmp_path))
    video_id = 'a' * 11
    draft = tmp_path / 'drafts' / video_id
    caption = 'A fresh carpet.\n\n#CarpetCleaning #Cleaning #BeforeAndAfter'
    review = {
        'workflow': transformations.WORKFLOW, 'source': {'id': video_id},
        'video_sha256': 'original-hash', 'approved': False,
        'editorial_review': {'approved': True, 'issues': [], 'caption': caption},
    }
    core.write_json(draft / 'review.json', review)
    (draft / 'caption.txt').write_text(caption, encoding='utf-8')
    (draft / 'video.mp4').write_bytes(b'changed')

    with pytest.raises(ValueError, match='aprobación humana'):
        transformations.publish(video_id)
    with pytest.raises(ValueError, match='MP4 cambió'):
        transformations.approve(video_id, ai_generated=False)

    core.write_json(draft / 'review.json', {**review, 'approved': True})
    receipt = tmp_path / 'publishing-history' / f'{video_id}.tiktok.json'
    core.write_json(receipt, {'status': 'submitting', 'video_sha256': review['video_sha256']})
    with pytest.raises(ValueError, match='intento de publicación'):
        transformations.publish(video_id)


def test_transformations_channel_does_not_fall_back_to_news(tmp_path, monkeypatch):
    monkeypatch.setenv('BUFFER_API_KEY', 'key')
    monkeypatch.setenv('BUFFER_TIKTOK_CHANNEL_ID', 'legacy-channel')
    monkeypatch.delenv(transformations.CHANNEL_ENV, raising=False)
    with pytest.raises(ValueError, match=transformations.CHANNEL_ENV):
        tiktok.queue_video(tmp_path / 'video.mp4', 'caption', channel_env=transformations.CHANNEL_ENV)

    monkeypatch.setenv(transformations.CHANNEL_ENV, 'legacy-channel')
    with pytest.raises(ValueError, match='canal distinto'):
        tiktok.queue_video(tmp_path / 'video.mp4', 'caption', channel_env=transformations.CHANNEL_ENV)
