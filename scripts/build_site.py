"""Stage only browser assets for GitHub Pages."""
import json
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'site'

def main():
    catalog=json.loads((ROOT/'data/catalog.json').read_text(encoding='utf-8-sig'))
    ids=[video.get('id') for video in catalog.get('videos',[])]
    if any(not video_id for video_id in ids) or len(ids)!=len(set(ids)):
        raise SystemExit('Catalog has empty or duplicate video IDs.')
    if OUT.resolve().parent!=ROOT.resolve():raise SystemExit('Refusing to replace an output folder outside the project root.')
    if OUT.exists():shutil.rmtree(OUT)
    OUT.mkdir()
    for name in ['index.html','manifest.webmanifest','sw.js']:
        shutil.copy2(ROOT/name,OUT/name)
    for name in ['assets','src','data']:
        shutil.copytree(ROOT/name,OUT/name)
    print(f'Staged {len(ids)} verified catalog records into site/.')

if __name__=='__main__':main()
