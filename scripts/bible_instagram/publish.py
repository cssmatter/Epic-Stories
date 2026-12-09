"""Publish one finished still image to Instagram with durable idempotency."""
import argparse, datetime as dt, json, os, subprocess, time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
STATE=ROOT/'data/bible-instagram/upload-state.json'
MANIFEST=ROOT/'data/bible-instagram/manifest.json'
HOURS=[8,11,14,17,20]
START=dt.date(2026,12,10)

def select(now):
    local=now.astimezone(ZoneInfo('America/New_York'))
    if local.hour not in HOURS:return None
    days=(local.date()-START).days
    index=2+days*5+HOURS.index(local.hour)
    return index if 2<=index<=100 else None

def graph(method,path,**params):
    import requests
    res=requests.request(method,f'https://graph.facebook.com/v24.0/{path}',headers={'Authorization':'Bearer '+os.environ['IG_ACCESS_TOKEN']},params=params if method=='GET' else None,data=params if method!='GET' else None,timeout=90)
    payload=res.json()
    if not res.ok or 'error' in payload:raise RuntimeError(f"Instagram API error: {payload.get('error',{}).get('message',res.status_code)}")
    return payload

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--index',type=int);ap.add_argument('--select-only',action='store_true');args=ap.parse_args()
    index=args.index or select(dt.datetime.now(dt.timezone.utc))
    if args.select_only:
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f'index={index or ""}\n')
        print(index or 'Outside posting hours');return
    if not index or not 1<=index<=100:raise SystemExit('No valid post selected')
    posts=json.loads(MANIFEST.read_text(encoding='utf-8'));post=posts[index-1]
    state=json.loads(STATE.read_text(encoding='utf-8')) if STATE.exists() else {}
    entry=state.setdefault(str(index),{})
    def save():
        STATE.write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8')
        if os.environ.get('GITHUB_ACTIONS'):
            subprocess.run(['git','add',str(STATE)],check=True)
            if subprocess.run(['git','diff','--cached','--quiet']).returncode:
                subprocess.run(['git','commit','-m',f'Record Instagram image {index:03} [skip ci]'],check=True)
                subprocess.run(['git','pull','--rebase','origin','main'],check=True)
                subprocess.run(['git','push','origin','HEAD:main'],check=True)
    account=os.environ['IG_BUSINESS_ID']
    if not entry.get('id'):
        if not entry.get('container_id'):
            url=f"https://github.com/cssmatter/Epic-Stories/releases/download/bible-instagram-100/{post['file']}"
            entry['container_id']=graph('POST',f'{account}/media',image_url=url,caption=post['caption'])['id'];save()
        for _ in range(30):
            status=graph('GET',entry['container_id'],fields='status_code')['status_code']
            if status=='FINISHED':break
            if status in ('ERROR','EXPIRED','PUBLISHED'):raise RuntimeError(f'Container {status}; inspect before retry to avoid duplicate')
            time.sleep(5)
        else:raise RuntimeError('Instagram processing timed out')
        entry['id']=graph('POST',f'{account}/media_publish',creation_id=entry['container_id'])['id'];save()
    entry['url']=graph('GET',entry['id'],fields='permalink')['permalink'];save()
    print(entry['url'])

if __name__=='__main__':main()
