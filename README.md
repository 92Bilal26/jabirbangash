# Jabir Bangash Video Library

A bilingual, installable video library for public videos from [Jabir Bangash](https://www.youtube.com/@jabirbangash). This independent project is not endorsed by YouTube or the channel owner. Videos play through YouTube's official embed player; this app does not download or cache video streams.

## Run locally

Serve this directory over HTTP (service workers and module fetches need it), for example `python -m http.server 8000`, then open `http://localhost:8000`. `npm test` runs the lightweight data and classifier tests. No frontend build step is required.

## Catalog synchronization

The channel ID `UCElkpUhoQ1TtKQpbk_4i3XQ` is matched to the `@jabirbangash` handle and its official YouTube channel URL. The checked-in video catalog starts empty by design. For a complete first import, create a Google Cloud project, enable **YouTube Data API v3**, create an API key restricted to YouTube Data API v3, then add it in GitHub repository **Settings → Secrets and variables → Actions** as `YOUTUBE_API_KEY`. Run **Video library sync** from the Actions tab with `full_sync` checked. The workflow uses the official API to resolve the handle again, page through uploads and playlist memberships, and write only public API records. API keys are read only by the workflow and never emitted into the catalog.

To create the key, open [Google Cloud API Library](https://console.cloud.google.com/apis/library/youtube.googleapis.com), enable YouTube Data API v3, then open [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials) and create an API key. Restrict that key to YouTube Data API v3. Add it only as the `YOUTUBE_API_KEY` Actions secret described above.

For local sync, the Python script loads `YOUTUBE_API_KEY` from the root `.env` file if it is not already set in the process environment. Existing environment variables take priority. `.env` and related credential files are ignored by Git and must never be committed.

Scheduled runs use a low-quota incremental API refresh of the latest 50 uploads. Full sync is run manually or automatically when there is no catalog yet. Without a key, manual or scheduled sync uses the channel RSS feed if the channel ID has already been verified. RSS detects recent uploads only; it is not represented as a complete import. A failed sync leaves the existing catalog intact.

The schedule runs about every 30 minutes, subject to GitHub Actions scheduling. Successful workflow runs deploy the site directly with `actions/deploy-pages`, so deployment does not depend on a follow-up push-triggered workflow. Enable **Settings → Pages → Build and deployment → GitHub Actions** once in the repository.

## Structure

- `index.html`, `src/`: responsive bilingual PWA and client-side library
- `data/catalog.json`: generated video and playlist catalog
- `data/categories.json`, `data/overrides.json`: editable taxonomy and manual overrides
- `scripts/`: API sync and deterministic classification
- `.github/workflows/sync-deploy.yml`: scheduled/manual sync and Pages deploy
- `tests/`: classifier and catalog integrity checks

## Limits

The channel ID is recorded after it was crosschecked against the official channel URL. Video metadata and total catalog completeness remain unverified until the first successful official API sync. YouTube can restrict embed availability or API metadata. Watch position and preferences are local to each browser and are not shared across devices. YouTube streams are not available offline.

## Category and class overrides

Edit `data/categories.json` to add categories or keyword rules. Edit `data/overrides.json` by verified YouTube video ID to assign categories or a confirmed class sequence, for example:

```json
{
  "VERIFIED_VIDEO_ID": {
    "categories": ["training", "martial-arts"],
    "series": {"id": "verified-series-id", "title": "Verified series name", "number": 1}
  }
}
```

Only add a `series.number` when the channel playlist or another reliable source confirms the order.
