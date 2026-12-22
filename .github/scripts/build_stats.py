#!/usr/bin/env python3
"""Build data.json for brandao.org/stats from the GoatCounter API.

Runs in GitHub Actions every 10 minutes. Needs GOATCOUNTER_TOKEN (an API key
with only the "Read statistics" permission). Writes one JSON file with
everything the dashboard draws, already aggregated in São Paulo time.
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# GC_API and FAKE_TODAY exist only for local tests against a fake API.
SITE = os.environ.get('GC_API', 'https://brandao.goatcounter.com/api/v0')
TZ = ZoneInfo('America/Sao_Paulo')
START_DAY = date(2026, 12, 21)          # first day with data
TOKEN = os.environ['GOATCOUNTER_TOKEN']


def api(path, **params):
    """GET one endpoint; retries on rate limit or transient errors."""
    q = urllib.parse.urlencode(params, doseq=True)
    url = f'{SITE}{path}' + (f'?{q}' if q else '')
    for attempt in range(5):
        req = urllib.request.Request(url, headers={
            'Authorization': f'Bearer {TOKEN}',
            'Content-Type': 'application/json',
            'User-Agent': 'brandao.org-stats'})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(0.3)  # API limit: 4 requests per second
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 4:
                time.sleep(2 * (attempt + 1))
                continue
            raise SystemExit(f'{url} -> HTTP {e.code}: {e.read()[:300]!r}')
        except urllib.error.URLError:
            if attempt < 4:
                time.sleep(2 * (attempt + 1))
                continue
            raise


def utc(dt):
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def day_range(first, last):
    """Local days [first, last] as API start/end (UTC strings)."""
    start = datetime.combine(first, datetime.min.time(), TZ)
    end = datetime.combine(last, datetime.max.time().replace(microsecond=0), TZ)
    return utc(start), utc(end)


def all_hits(start, end):
    """Every path (pages and events) with per-day, per-hour visitors."""
    hits, exclude = [], []
    while True:
        params = {'start': start, 'end': end, 'limit': 100, 'group': 'day'}
        if exclude:
            params['exclude_paths'] = ','.join(exclude)
        r = api('/stats/hits', **params)
        hits += r.get('hits') or []
        if not r.get('more'):
            return hits
        exclude = [str(h['path_id']) for h in hits]


def main(out):
    now = datetime.now(TZ)
    today = date.fromisoformat(os.environ['FAKE_TODAY']) if os.environ.get('FAKE_TODAY') else now.date()
    start, end = day_range(START_DAY, today)
    hits = all_hits(start, end)

    days = [START_DAY + timedelta(d) for d in range((today - START_DAY).days + 1)]
    daily = {d.isoformat(): {'visits': 0, 'clicks': 0, 'hourly': [0] * 24} for d in days}
    events, pages = [], []

    def windows(stats):
        per_day = {s['day']: s.get('daily', 0) for s in stats or []}
        def tot(n):
            first = today - timedelta(n - 1)
            return sum(v for k, v in per_day.items() if k >= first.isoformat())
        return {'all': sum(per_day.values()), 'd30': tot(30), 'd7': tot(7), 'today': tot(1)}

    for h in hits:
        is_event = bool(h.get('event'))
        for s in h.get('stats') or []:
            if s['day'] not in daily:
                continue
            daily[s['day']]['clicks' if is_event else 'visits'] += s.get('daily', 0)
            if not is_event:
                for hr, v in enumerate((s.get('hourly') or [])[:24]):
                    daily[s['day']]['hourly'][hr] += v
        item = {'title': h.get('title') or '', **windows(h.get('stats'))}
        if is_event:
            events.append({'name': h.get('path'), **item})
        else:
            pages.append({'path': h.get('path'), **item})

    series = [{'day': k, **v} for k, v in daily.items()]

    def span(n, offset=0):
        first = today - timedelta(n - 1 + offset)
        last = today - timedelta(offset)
        sel = [x for x in series if first.isoformat() <= x['day'] <= last.isoformat()]
        return {'visits': sum(x['visits'] for x in sel), 'clicks': sum(x['clicks'] for x in sel),
                'complete': first >= START_DAY}

    summary = {
        'today': span(1), 'yesterday': span(1, 1),
        'd7': span(7), 'd7_prev': span(7, 7),
        'd30': span(30), 'd30_prev': span(30, 30),
        'all': {'visits': sum(x['visits'] for x in series),
                'clicks': sum(x['clicks'] for x in series)},
    }

    dims = {}
    for key, n in (('d7', 7), ('d30', 30), ('all', None)):
        first = START_DAY if n is None else max(START_DAY, today - timedelta(n - 1))
        s, e = day_range(first, today)
        d = {}
        for page in ('toprefs', 'locations', 'browsers', 'systems', 'sizes', 'campaigns'):
            r = api(f'/stats/{page}', start=s, end=e, limit=50)
            d[page] = [{k: x.get(k) for k in ('id', 'name', 'count', 'ref_scheme') if x.get(k) is not None}
                       for x in r.get('stats') or []]
        if any(x.get('id') == 'BR' for x in d['locations']):
            r = api('/stats/locations/BR', start=s, end=e, limit=50)
            d['br_regions'] = [{'name': x.get('name'), 'count': x.get('count')} for x in r.get('stats') or []]
        else:
            d['br_regions'] = []
        dims[key] = d

    data = {
        'generated_at': utc(datetime.now(timezone.utc)),
        'tz': 'America/Sao_Paulo',
        'start_day': START_DAY.isoformat(),
        'today': today.isoformat(),
        'summary': summary,
        'daily': series,
        'pages': sorted(pages, key=lambda x: -x['all']),
        'events': sorted(events, key=lambda x: -x['all']),
        'dims': dims,
    }
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
    print(f"ok: {summary['all']['visits']} visits, {summary['all']['clicks']} clicks, "
          f"{len(events)} events, {len(series)} days")


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'data.json')
