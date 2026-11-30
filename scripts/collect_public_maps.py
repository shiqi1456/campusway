"""Archive explicitly listed public UB map sources and discovered map assets.

Only uses public HTTP resources. Does not sign in or access the restricted
UB floor-plan service. Raw responses are kept with hashes and source metadata.
Run from any directory with Python 3 (standard library only).
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'raw' / 'ub_north_capen'
MANIFEST = DATA / 'sources.json'
PAGES = [
    ('campus_maps', 'https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/campus-maps.html'),
    ('floor_plan_access_policy', 'https://www.buffalo.edu/administrative-services/managing-facilities/planning-designing-and-construction/psi/ub-building-floor-plans.html'),
    ('north_accessible_routes', 'https://www.buffalo.edu/access/physical/routes/north.html'),
    ('silverman_floor_plan_index', 'https://library.buffalo.edu/use/floor-plans/silverman.html'),
    ('lockwood_floor_plan_index', 'https://library.buffalo.edu/use/floor-plans/lockwood.html'),
    ('special_collections_floor_plan_index', 'https://library.buffalo.edu/use/floor-plans/special.html'),
    ('law_floor_plan_index', 'https://library.buffalo.edu/use/floor-plans/law.html'),
    ('student_union_event_floor_maps', 'https://www.buffalo.edu/vpsl/professional-development-day.html'),
    ('capen_directions', 'https://www.buffalo.edu/career/about/directions.html'),
    ('historical_2020_construction_routes', 'https://www.buffalo.edu/ubnow/stories/2020/01/owc-construction-update.html'),
    ('renovation_context_2023', 'https://www.buffalo.edu/ubnow/stories/2023/03/hotc-update.html'),
    ('architecture_resources', 'https://research.lib.buffalo.edu/architecture'),
    ('cse_classroom_seating_charts', 'https://engineering.buffalo.edu/computer-science-engineering/information-for-faculty-and-staff/facilities/cse-classrooms/classroom-seating-charts.html'),
]


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.heading = ''
        self.in_heading = False
        self.anchor = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('h1', 'h2', 'h3', 'h4'):
            self.in_heading = True
            self.heading = ''
        if tag == 'img':
            self.items.append({'tag': tag, 'url': a.get('src', ''), 'alt': a.get('alt', ''), 'heading': self.heading})
        if tag == 'a':
            self.anchor = {'tag': tag, 'url': a.get('href', ''), 'text': '', 'heading': self.heading}
    def handle_data(self, data):
        if self.in_heading:
            self.heading += data
        if self.anchor is not None:
            self.anchor['text'] += data
    def handle_endtag(self, tag):
        if tag in ('h1', 'h2', 'h3', 'h4'):
            self.in_heading = False
        if tag == 'a' and self.anchor is not None:
            self.items.append(self.anchor)
            self.anchor = None


def download(spec):
    url, relative, meta = spec
    record = {'url': url, 'path': relative, **meta}
    dest = DATA / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        request_url = urllib.parse.quote(url, safe=':/%?=&+#')
        req = urllib.request.Request(request_url, headers={'User-Agent': 'Mozilla/5.0 (public campus map research)'})
        with urllib.request.urlopen(req, timeout=45) as r:
            limit = meta.get('max_download_mib', 75) * 1024 * 1024
            body = r.read(limit + 1)
            if len(body) > limit:
                raise ValueError(f'File exceeds the {limit // (1024 * 1024)} MiB collection limit')
            content_type = r.headers.get('Content-Type', '')
            if relative.lower().endswith('.pdf') and not body.startswith(b'%PDF-'):
                raise ValueError('Response is not a PDF')
            if relative.lower().endswith('.html') and 'html' not in content_type:
                raise ValueError('Response is not HTML')
            record.update(final_url=r.url, content_type=content_type,
                          last_modified=r.headers.get('Last-Modified'),
                          retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
                          retrieved_on_local=datetime.now(timezone.utc).astimezone(ZoneInfo('America/New_York')).date().isoformat(), bytes=len(body),
                          sha256=sha256(body).hexdigest(), status='downloaded')
        if dest.exists() and dest.read_bytes() != body:
            # Never overwrite a different previously collected source.
            dest = dest.with_name(dest.stem + '-' + record['sha256'][:10] + dest.suffix)
            record['path'] = dest.relative_to(DATA).as_posix()
        dest.write_bytes(body)
    except Exception as exc:
        record.update(status='failed', error=str(exc))
    return record


def collect(specs):
    DATA.mkdir(parents=True, exist_ok=True)
    existing = json.loads(MANIFEST.read_text(encoding='utf-8')) if MANIFEST.exists() else []
    known = {(r['url'], r['path']) for r in existing if r['status'] == 'downloaded'}
    pending = [s for s in specs if (s[0], s[1]) not in known]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(download, pending))
    for record in results:
        print(json.dumps(record, ensure_ascii=False))
    replacement = {(r['url'], r['path']) for r in results}
    existing = [r for r in existing if (r['url'], r['path']) not in replacement]
    MANIFEST.write_text(json.dumps(existing + results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return existing + results


def discover():
    candidates = []
    for name, url in PAGES:
        file = DATA / 'webpages' / (name + '.html')
        if not file.exists():
            continue
        parser = Assets()
        parser.feed(file.read_text(encoding='utf-8', errors='replace'))
        for item in parser.items:
            if not item['url']:
                continue
            full = urllib.parse.urljoin(url, item['url'])
            item.update(url=full, source_page=url, page_name=name)
            context = ' '.join(str(v) for v in item.values()).lower()
            keep = (
                (name == 'campus_maps' and '.pdf' in full.lower() and 'north' in full.lower()) or
                (name in ('silverman_floor_plan_index', 'lockwood_floor_plan_index', 'special_collections_floor_plan_index', 'law_floor_plan_index') and '.pdf' in full.lower()) or
                (name == 'student_union_event_floor_maps' and item['tag'] == 'img' and 'map of' in item.get('alt', '').lower()) or
                (name == 'north_accessible_routes' and item['tag'] in ('a', 'img') and
                 any(s in context for s in ('capen', 'talbert', 'norton', 'knox', 'natural sciences', 'student union', 'lockwood', 'obrian')) and
                 any(s in context for s in ('map showing', 'map of', '.pdf')))
            )
            if keep:
                candidates.append(item)
    (DATA / 'asset_candidates.json').write_text(json.dumps(candidates, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for item in candidates:
        print(json.dumps(item, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'assets':
        specs = json.loads((DATA / 'download_queue.json').read_text(encoding='utf-8'))
        extra = DATA / 'supplementary_download_queue.json'
        if extra.exists():
            specs += json.loads(extra.read_text(encoding='utf-8'))
        collect([(s['url'], s['path'], s['metadata']) for s in specs])
    else:
        collect([(u, 'webpages/' + n + '.html', {'kind': 'source_page', 'source_id': n}) for n, u in PAGES])
        discover()
