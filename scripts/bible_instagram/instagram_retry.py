"""Resume Instagram Reel publication without knowingly creating duplicates."""
import json
import time

def publish_reel(account, video_url, caption, entry, save, *, attempts=5,
                 audio_configuration=None):
    from scripts.bible_pilot.upload import graph
    if entry.get('instagram'):
        return

    def reconcile():
        media_id = entry.get('instagram_id')
        if media_id:
            try:
                permalink = graph('GET', media_id, fields='permalink')['permalink']
            except (RuntimeError, KeyError):
                pass
            else:
                entry['instagram'] = permalink
                save()
                return True
        # A publish response can be lost after Instagram has accepted it.
        try:
            recent = graph('GET', f'{account}/media', fields='id,caption,permalink', limit=100)
        except RuntimeError:
            return False
        for media in recent.get('data', []):
            if media.get('caption', '').strip() == caption.strip() and media.get('permalink'):
                entry['instagram_id'] = media['id']
                entry['instagram'] = media['permalink']
                entry.pop('publish_pending', None)
                save()
                return True
        return False

    for attempt in range(attempts):
        if reconcile():
            return
        if entry.get('publish_pending'):
            try:
                status = graph('GET', entry['container_id'], fields='status_code')['status_code']
            except (RuntimeError, KeyError):
                status = None
            if status in ('FINISHED', 'ERROR', 'EXPIRED'):
                entry.pop('publish_pending', None)
                if status != 'FINISHED':
                    entry.pop('container_id', None)
                save()
                continue
            # Wait for Graph to expose the already-submitted media. Never send
            # a second media_publish request while the first is uncertain.
            if attempt + 1 == attempts:
                raise RuntimeError('Instagram publish submitted; permalink not visible yet. Retry reconciliation later.')
            time.sleep(min(20 * 2 ** attempt, 120))
            continue
        try:
            if not entry.get('container_id'):
                params = dict(media_type='REELS', video_url=video_url,
                              caption=caption, share_to_feed='true')
                if audio_configuration:
                    params['audio_configuration'] = json.dumps(
                        audio_configuration, separators=(',', ':'))
                entry['container_id'] = graph(
                    'POST', f'{account}/media', **params)['id']
                save()
            for _ in range(60):
                status = graph('GET', entry['container_id'], fields='status_code')['status_code']
                if status == 'FINISHED':
                    break
                if status in ('ERROR', 'EXPIRED'):
                    entry.pop('container_id', None)
                    save()
                    raise RuntimeError(f'Instagram container {status}; creating a new one on retry')
                if status == 'PUBLISHED':
                    entry['publish_pending'] = True
                    save()
                    raise RuntimeError('Instagram container published; waiting for permalink')
                time.sleep(10)
            else:
                raise RuntimeError('Instagram processing timed out')
            entry['publish_pending'] = True
            save()
            try:
                entry['instagram_id'] = graph('POST', f'{account}/media_publish',
                                               creation_id=entry['container_id'])['id']
                save()
            except Exception:
                if reconcile():
                    return
                raise
            if reconcile():
                entry.pop('publish_pending', None)
                save()
                return
            raise RuntimeError('Instagram published but permalink not visible yet')
        except RuntimeError:
            if attempt + 1 == attempts:
                raise
            time.sleep(min(20 * 2 ** attempt, 120))
