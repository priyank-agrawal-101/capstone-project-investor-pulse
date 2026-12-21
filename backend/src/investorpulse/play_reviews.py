"""Isolated scraper adapter with verified, bounded transport and safe output only."""
from datetime import datetime, timezone
import importlib
import json
import os
import ssl
import sys
import time
import urllib.request
from urllib.parse import urlparse

from .privacy import sensitive


def collect(fetch, start, end, *, limit=5000, page=200, max_pages=60):
    rows, token, complete, reason, excluded = [], None, False, 'page_limit', 0
    for pages in range(1, max_pages + 1):
        batch, token = fetch(token, page)
        oldest = None
        for item in batch:
            # The child fixes its process timezone to UTC before importing the scraper.
            at = item['at'].replace(tzinfo=timezone.utc) if item['at'].tzinfo is None else item['at'].astimezone(timezone.utc)
            oldest = at if oldest is None else min(oldest, at)
            if start <= at < end:
                text, identifier = item.get('content') or '', str(item.get('reviewId') or '')
                if not text or sensitive(text) or sensitive(identifier):
                    excluded += 1
                    continue
                rows.append({'date': at.isoformat(), 'rating': item['score'], 'text': text, 'review_id': identifier})
        exhausted = token is None or getattr(token, 'token', token) is None
        if len(rows) > limit:
            reason = 'row_limit'
            break
        if not batch or exhausted or (oldest is not None and oldest < start):
            complete, reason = True, 'week_boundary' if oldest is not None and oldest < start else 'source_end'
            break
        if len(rows) == limit:
            reason = 'row_limit'
            break
    return {'rows': rows[:limit], 'coverage': {'complete': complete, 'stop_reason': reason, 'pages': pages,
                                             'source_rows': len(rows), 'privacy_excluded': excluded}}


def main():
    request = json.load(sys.stdin)
    os.environ['TZ'] = 'UTC'
    time.tzset()
    context = ssl.create_default_context()
    try:
        from google_play_scraper import Sort, reviews
        transport = importlib.import_module('google_play_scraper.utils.request')
        # Never export the library's global TLS change to the application process.
        ssl._create_default_https_context = ssl.create_default_context
        failed = False
        def bounded_open(value):
            nonlocal failed
            parsed = urlparse(value.full_url if hasattr(value, 'full_url') else value)
            if parsed.scheme != 'https' or parsed.hostname != 'play.google.com' or parsed.username or parsed.password or parsed.port not in (None, 443):
                failed = True
                raise ValueError('source host')
            try:
                with urllib.request.urlopen(value, timeout=15, context=context) as response:
                    if urlparse(response.geturl()).hostname != 'play.google.com':
                        raise ValueError('redirect')
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        raise ValueError('body limit')
                    return body.decode('utf-8')
            except Exception:
                failed = True
                raise
        transport._urlopen = bounded_open
        def fetch(token, page):
            result = reviews(request['app_id'], lang='en', country='in', sort=Sort.NEWEST, count=page, continuation_token=token)
            if failed:
                raise ValueError('source read')
            return result
        result = collect(fetch, datetime.fromisoformat(request['start']), datetime.fromisoformat(request['end']),
                         limit=request['limit'], page=request['page'], max_pages=request['max_pages'])
    except Exception:
        result = {'error': 'SOURCE_UNAVAILABLE'}
    print(json.dumps(result))


if __name__ == '__main__':
    main()
