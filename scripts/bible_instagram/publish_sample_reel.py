"""Publish the new proof reel to the established YouTube and Instagram accounts."""
import json, os, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from youtube_uploader import upload_video
from scripts.bible_pilot.upload import graph

STATE=ROOT/'data/bible-instagram/v2-sample-upload.json'
state=json.loads(STATE.read_text()) if STATE.exists() else {}
def save():STATE.write_text(json.dumps(state,indent=2)+'\n')

def main():
    caption='Even in deep water, Christ is near. A reflection on Matthew 14:22–33.\n\nStudy Scripture with us in the 52-Week Bible Study app. iOS: https://apps.apple.com/app/id6770936148 Android: https://play.google.com/store/apps/details?id=com.cssmatter.biblestudylibrary\n\n#Jesus #Bible #Trending #Instagram #BibleStudy'
    if not state.get('youtube'):
        video=upload_video(str(ROOT/'sample-reel.mp4'),'Even in deep water, Christ is near | Bible Study #Shorts',caption,category_id='27',keywords='Jesus,Bible,Christian faith,shorts',token_file='token_godisgreatest.pickle',privacy_status='public')
        if not video:raise RuntimeError('YouTube did not return an ID')
        state['youtube']='https://youtu.be/'+video;save()
    if not state.get('instagram'):
        account=os.environ['IG_BUSINESS_ID']
        if not state.get('container_id'):
            state['container_id']=graph('POST',f'{account}/media',media_type='REELS',video_url='https://github.com/cssmatter/Epic-Stories/releases/download/bible-instagram-v2-sample/sample-reel.mp4',caption=caption,share_to_feed='true')['id'];save()
        for _ in range(60):
            status=graph('GET',state['container_id'],fields='status_code')['status_code']
            if status=='FINISHED':break
            if status in ('ERROR','EXPIRED','PUBLISHED'):raise RuntimeError(f'Instagram status {status}; reconcile before retry')
            time.sleep(10)
        else:raise RuntimeError('Instagram processing timed out')
        state['instagram_id']=graph('POST',f'{account}/media_publish',creation_id=state['container_id'])['id'];save()
        state['instagram']=graph('GET',state['instagram_id'],fields='permalink')['permalink'];save()
    print(state)
if __name__=='__main__':main()
