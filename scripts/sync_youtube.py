"""Sync public YouTube metadata. Full import requires YOUTUBE_API_KEY."""
import json, os, re, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
try:
    from .classify import apply
    from .belt_groups import apply_belt_labels
except ImportError:
    from classify import apply
    from belt_groups import apply_belt_labels

ROOT=Path(__file__).resolve().parents[1]
CATALOG=ROOT/'data/catalog.json'
NS={'atom':'http://www.w3.org/2005/Atom','yt':'http://www.youtube.com/xml/schemas/2015'}

def load_dotenv(path):
    """Load simple KEY=value entries without overriding process environment."""
    try:lines=path.read_text(encoding='utf-8-sig').splitlines()
    except FileNotFoundError:return
    for line in lines:
        raw=line.strip()
        if not raw or raw.startswith('#'):continue
        if raw.startswith('export '):raw=raw[7:].lstrip()
        key,separator,value=raw.partition('=')
        key=key.strip()
        if not separator or not key or not key.replace('_','').isalnum():continue
        value=value.strip()
        if len(value)>=2 and value[0]==value[-1] and value[0] in ('"',"'"):
            value=value[1:-1]
        elif ' #' in value:
            value=value.split(' #',1)[0].rstrip()
        os.environ.setdefault(key,value)

def request_json(url, params):
    full=url+'?'+urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(full,headers={'User-Agent':'JabirBangashLibrary/1.0'}),timeout=30) as r:return json.loads(r.read())
    except Exception:
        raise RuntimeError('YouTube API request failed; check the API key, quota, and network.') from None

def api(key, resource, **params):
    data=request_json('https://www.googleapis.com/youtube/v3/'+resource,{**params,'key':key})
    return data

def pages(key, resource, item_key, **params):
    token=None
    while True:
        call=dict(params)
        if token: call['pageToken']=token
        data=api(key,resource,**call)
        yield from data.get(item_key,[])
        token=data.get('nextPageToken')
        if not token:break

def iso_duration(value):
    m=re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',value or '')
    return int(m[1] or 0)*3600+int(m[2] or 0)*60+int(m[3] or 0) if m else None

def load_json(path,default):
    try:return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError,json.JSONDecodeError):return default

def video_from_api(item, existing, playlist_names):
    snippet=item.get('snippet',{}); details=item.get('contentDetails',{}); status=item.get('status',{})
    pids=existing.get('playlistIds',[])
    return {'id':item['id'],'title':snippet.get('title',''),'description':snippet.get('description',''),'publishedAt':snippet.get('publishedAt',''),'thumbnail':snippet.get('thumbnails',{}).get('high',snippet.get('thumbnails',{}).get('medium',{})).get('url',''),'durationSeconds':iso_duration(details.get('duration')),'isShort':bool(iso_duration(details.get('duration')) is not None and iso_duration(details.get('duration'))<=60),'playlistIds':pids,'playlistNames':[playlist_names.get(pid,name) for pid,name in zip(pids,existing.get('playlistNames',[]))] if existing else [],'embeddable':status.get('embeddable',True)}

def api_sync(key, old):
    channel=api(key,'channels',part='snippet,contentDetails',forHandle='jabirbangash').get('items',[])
    if not channel:raise RuntimeError('The YouTube API did not resolve @jabirbangash. No catalog changes were written.')
    c=channel[0]; cid=c['id']; uploads=c['contentDetails']['relatedPlaylists']['uploads']
    playlists=list(pages(key,'playlists','items',part='snippet,contentDetails',channelId=cid,maxResults=50))
    memberships={}; playlist_names={}
    for p in playlists:
        pid=p['id'];playlist_names[pid]=p['snippet']['title']
        for item in pages(key,'playlistItems','items',part='snippet,contentDetails',playlistId=pid,maxResults=50):
            vid=item.get('contentDetails',{}).get('videoId') or item.get('snippet',{}).get('resourceId',{}).get('videoId')
            if vid:memberships.setdefault(vid,[]).append(pid)
    ids=[]
    for item in pages(key,'playlistItems','items',part='snippet,contentDetails',playlistId=uploads,maxResults=50):
        vid=item.get('contentDetails',{}).get('videoId')
        if vid and vid not in ids:ids.append(vid)
    records=[]
    for start in range(0,len(ids),50):
        for item in api(key,'videos',part='snippet,contentDetails,status',id=','.join(ids[start:start+50]),maxResults=50).get('items',[]):
            if item.get('status',{}).get('privacyStatus')!='public':continue
            sn=item['snippet']; cd=item.get('contentDetails',{}); pids=memberships.get(item['id'],[]); duration_s=iso_duration(cd.get('duration'))
            records.append({'id':item['id'],'title':sn.get('title',''),'description':sn.get('description',''),'publishedAt':sn.get('publishedAt',''),'thumbnail':sn.get('thumbnails',{}).get('high',sn.get('thumbnails',{}).get('medium',{})).get('url',''),'durationSeconds':duration_s,'isShort':bool(duration_s is not None and duration_s<=60),'playlistIds':pids,'playlistNames':[playlist_names[x] for x in pids if x in playlist_names],'embeddable':item.get('status',{}).get('embeddable',True)})
    return {'schemaVersion':1,'channel':{'handle':'@jabirbangash','channelId':cid,'title':c['snippet'].get('title','Jabir Bangash'),'url':'https://www.youtube.com/channel/'+cid,'verified':True},'sync':{'mode':'api-complete','catalogComplete':True,'lastSuccessfulSync':datetime.now(timezone.utc).isoformat(),'message':'Complete public uploads playlist imported through YouTube Data API v3.'},'videos':records,'playlists':[{'id':p['id'],'title':p['snippet'].get('title',''),'description':p['snippet'].get('description',''),'publishedAt':p['snippet'].get('publishedAt','')} for p in playlists]}

def api_incremental(key, old):
    channel=api(key,'channels',part='snippet,contentDetails',forHandle='jabirbangash').get('items',[])
    if not channel:raise RuntimeError('The YouTube API did not resolve @jabirbangash. No catalog changes were written.')
    c=channel[0]; uploads=c['contentDetails']['relatedPlaylists']['uploads']
    recent=list(api(key,'playlistItems',part='contentDetails',playlistId=uploads,maxResults=50).get('items',[]))
    ids=list(dict.fromkeys(item.get('contentDetails',{}).get('videoId') for item in recent if item.get('contentDetails',{}).get('videoId')))
    existing={v['id']:v for v in old.get('videos',[])}; names={p['id']:p.get('title','') for p in old.get('playlists',[])}
    public={item['id']:item for item in api(key,'videos',part='snippet,contentDetails,status',id=','.join(ids),maxResults=50).get('items',[])} if ids else {}
    for video_id,item in public.items():
        if item.get('status',{}).get('privacyStatus')=='public':existing[video_id]=video_from_api(item,existing.get(video_id,{}),names)
        else:existing.pop(video_id,None)
    for video_id in set(ids)-set(public):existing.pop(video_id,None)
    return {**old,'channel':{**old.get('channel',{}),'channelId':c['id'],'title':c['snippet'].get('title','Jabir Bangash'),'url':'https://www.youtube.com/channel/'+c['id'],'verified':True},'sync':{'mode':'api-incremental','catalogComplete':bool(old.get('sync',{}).get('catalogComplete')),'lastSuccessfulSync':datetime.now(timezone.utc).isoformat(),'message':'Latest 50 uploads and their public metadata refreshed through YouTube Data API v3.'},'videos':list(existing.values())}

def rss_sync(old):
    cid=old.get('channel',{}).get('channelId')
    if not cid or not old.get('channel',{}).get('verified'):raise RuntimeError('No verified channel ID is cached. Set YOUTUBE_API_KEY and run the full sync first.')
    url='https://www.youtube.com/feeds/videos.xml?'+urllib.parse.urlencode({'channel_id':cid})
    with urllib.request.urlopen(url,timeout=20) as r:root=ET.fromstring(r.read())
    existing={v['id']:v for v in old.get('videos',[])}
    for entry in root.findall('atom:entry',NS):
        vid=entry.findtext('yt:videoId',namespaces=NS)
        if not vid:continue
        existing.setdefault(vid,{'id':vid,'title':entry.findtext('atom:title',default='',namespaces=NS),'description':'','publishedAt':entry.findtext('atom:published',default='',namespaces=NS),'thumbnail':f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg','durationSeconds':None,'isShort':False,'playlistIds':[],'playlistNames':[],'embeddable':None})
    complete=bool(old.get('sync',{}).get('catalogComplete'))
    return {**old,'sync':{'mode':'rss-update-only' if complete else 'rss-recent-only','catalogComplete':complete,'lastSuccessfulSync':datetime.now(timezone.utc).isoformat(),'message':'RSS detects recent uploads only; it does not establish a complete channel import.'},'videos':list(existing.values())}

def main():
    load_dotenv(ROOT/'.env')
    old=load_json(CATALOG,{'schemaVersion':1,'channel':{'handle':'@jabirbangash','channelId':'','title':'Jabir Bangash','url':'https://www.youtube.com/@jabirbangash','verified':False},'sync':{'mode':'not-yet-synced','catalogComplete':False,'lastSuccessfulSync':None},'videos':[],'playlists':[]})
    key=os.getenv('YOUTUBE_API_KEY')
    if not key and not old.get('channel',{}).get('verified'):
        print('No verified catalog exists yet. Add YOUTUBE_API_KEY and run full sync; no records changed.')
        return
    full=os.getenv('FULL_SYNC')=='1' or not old.get('videos')
    updated=(api_sync(key,old) if full else api_incremental(key,old)) if key else rss_sync(old)
    config=load_json(ROOT/'data/categories.json',{'rules':[]}); overrides=load_json(ROOT/'data/overrides.json',{})
    updated['videos']=apply(updated['videos'],updated.get('playlists',[]),config,overrides)
    belt_overrides=load_json(ROOT/'data/belt_overrides.json',{})
    updated['videos']=apply_belt_labels(updated['videos'],belt_overrides)
    ids=[v.get('id') for v in updated['videos']]
    if any(not i for i in ids) or len(ids)!=len(set(ids)):raise RuntimeError('Catalog validation failed: missing or duplicate video IDs.')
    CATALOG.write_text(json.dumps(updated,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f"Sync successful: {len(updated['videos'])} records; mode={updated['sync']['mode']}")

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print(f'Sync failed; existing catalog preserved: {exc}',file=sys.stderr);sys.exit(1)
