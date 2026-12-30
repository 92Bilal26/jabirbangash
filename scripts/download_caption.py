"""Download one owner's authorized caption track to ignored local storage."""
import argparse
import io
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from sync_youtube import load_dotenv

SCOPES=['https://www.googleapis.com/auth/youtube.force-ssl']

def main():
    parser=argparse.ArgumentParser(description='Download a caption track you are authorized to edit as a local VTT file.')
    parser.add_argument('--video-id',required=True,help='Verified YouTube video ID from the catalog.')
    parser.add_argument('--language',default='en',help='Prefer this caption language (default: en).')
    args=parser.parse_args()
    if not (len(args.video_id)==11 and all(c.isalnum() or c in '_-' for c in args.video_id)):
        parser.error('video ID must be an 11-character YouTube ID')
    load_dotenv(ROOT/'.env')
    client_file=os.getenv('YOUTUBE_OAUTH_CLIENT_FILE',str(ROOT/'.oauth-client.json'))
    client_path=Path(client_file)
    if not client_path.is_absolute():client_path=ROOT/client_path
    if not client_path.is_file():raise RuntimeError('OAuth client file not found. See README transcript authorization steps.')
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaIoBaseDownload
    except ImportError:
        raise RuntimeError('Install the optional packages from requirements-oauth.txt first.') from None
    token_path=ROOT/'.oauth-token.json'
    credentials=Credentials.from_authorized_user_file(str(token_path),SCOPES) if token_path.exists() else None
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:credentials.refresh(Request())
        else:credentials=InstalledAppFlow.from_client_secrets_file(str(client_path),SCOPES).run_local_server(port=0)
        token_path.write_text(credentials.to_json(),encoding='utf-8')
    service=build('youtube','v3',credentials=credentials,cache_discovery=False)
    tracks=service.captions().list(part='id,snippet',videoId=args.video_id).execute().get('items',[])
    eligible=[track for track in tracks if track.get('snippet',{}).get('status')=='serving']
    track=next((x for x in eligible if x.get('snippet',{}).get('language')==args.language),None)
    track=track or next((x for x in eligible if x.get('snippet',{}).get('trackKind')!='ASR'),None) or (eligible[0] if eligible else None)
    if not track:raise RuntimeError('No serving caption track is visible to this OAuth account.')
    request=service.captions().download(id=track['id'],tfmt='vtt')
    buffer=io.BytesIO();downloader=MediaIoBaseDownload(buffer,request)
    done=False
    while not done:_,done=downloader.next_chunk()
    output=ROOT/'.local-transcripts'/f"{args.video_id}.{args.language}.vtt"
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(buffer.getvalue())
    print(f'Authorized caption saved locally: {output.relative_to(ROOT)}')

if __name__=='__main__':
    try:main()
    except Exception as exc:
        status=getattr(exc,'status_code',None) or getattr(getattr(exc,'resp',None),'status',None)
        if status:print(f'Caption retrieval denied or failed (HTTP {status}); check OAuth caption-edit permission.',file=sys.stderr)
        else:print(f'Caption retrieval failed ({type(exc).__name__}); error details were suppressed.',file=sys.stderr)
        raise SystemExit(1)
