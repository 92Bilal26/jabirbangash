"""Deterministic, editable classification for verified public YouTube metadata."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def classify(video, playlists, config, overrides):
    override = overrides.get(video['id'])
    if override:
        return {**override, 'categories': override.get('categories', ['other'])}
    text = ' '.join([video.get('title', ''), video.get('description', ''), *video.get('playlistNames', [])]).casefold()
    found = []
    if video.get('isShort'):
        found.append('shorts')
    topic_found = False
    for rule in config.get('rules', []):
        if any(term.casefold() in text for term in rule.get('keywords', [])) and rule['category'] not in found:
            found.append(rule['category'])
            topic_found = True
    if not topic_found:
        found = ['other']
    return {'categories': found}

def apply(videos, playlists, config, overrides):
    for video in videos:
        video.update(classify(video, playlists, config, overrides))
    return videos
