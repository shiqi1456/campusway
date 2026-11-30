"""Validate raw map bytes, extract PDF text, and make review previews.

Requires pypdf, Pillow, and Poppler's pdftotext/pdftoppm on PATH.
Raw downloaded files are never modified.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw' / 'ub_north_capen'
DERIVED = ROOT / 'data' / 'derived' / 'ub_north_capen'
DERIVED.mkdir(parents=True, exist_ok=True)
records = json.loads((RAW / 'sources.json').read_text(encoding='utf-8'))
report = []
render_jobs = []
pdftotext = shutil.which('pdftotext')
pdftoppm = shutil.which('pdftoppm')
if not pdftotext or not pdftoppm:
    raise RuntimeError('Poppler pdftotext and pdftoppm must be available on PATH')

for rec in records:
    p = RAW / rec['path']
    item = {'path': rec['path'], 'status': rec['status']}
    if rec['status'] != 'downloaded':
        report.append(item)
        continue
    item['sha256_matches'] = sha256(p.read_bytes()).hexdigest() == rec['sha256']
    item['bytes_match'] = p.stat().st_size == rec['bytes']
    if p.suffix.lower() == '.pdf':
        pdf = PdfReader(p)
        item['page_count'] = len(pdf.pages)
        item['pdf_creation_date'] = str(pdf.metadata.creation_date) if pdf.metadata else None
        item['pdf_modification_date'] = str(pdf.metadata.modification_date) if pdf.metadata else None
        textpath = DERIVED / 'text' / (p.stem + '.txt')
        textpath.parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run([pdftotext, '-layout', str(p), str(textpath)], capture_output=True, timeout=45)
        item['text_extraction_ok'] = result.returncode == 0
        if result.returncode:
            item['text_extraction_error'] = result.stderr.decode('utf-8', 'replace')[:400]
        if rec['kind'] == 'teaching_reference':
            pages = [13, 26]
        elif rec['kind'] == 'campus_map':
            pages = [1] if p.stem == 'north_campus_basemap' else []
        elif rec['kind'] == 'historical_library_guide':
            pages = [13, 14]
        elif rec['kind'] in ('planning_reference', 'historical_research_reference', 'conference_guide', 'economic_development_plan'):
            pages = []
        else:
            pages = range(1, len(pdf.pages) + 1)
        for page in pages:
            prefix = DERIVED / 'previews' / f'{p.stem}-p{page:02}'
            prefix.parent.mkdir(parents=True, exist_ok=True)
            render_jobs.append((p, page, prefix))
    elif p.suffix.lower() in ('.png', '.jpg', '.jpeg'):
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            item['image_size'] = list(im.size)
            item['image_decode_ok'] = True
    report.append(item)


def render(job):
    source, page, prefix = job
    if prefix.with_suffix('.png').exists():
        return {'source': str(source.relative_to(RAW)), 'page': page,
                'preview': str(prefix.with_suffix('.png').relative_to(DERIVED)),
                'ok': True, 'reused_existing_render': True, 'error': None}
    proc = subprocess.run([pdftoppm, '-f', str(page), '-l', str(page), '-singlefile',
                           '-scale-to', '1800', '-png', str(source), str(prefix)],
                          capture_output=True, timeout=90)
    return {'source': str(source.relative_to(RAW)), 'page': page,
            'preview': str(prefix.with_suffix('.png').relative_to(DERIVED)),
            'ok': proc.returncode == 0,
            'error': proc.stderr.decode('utf-8', 'replace')[:300] if proc.returncode else None}


with ThreadPoolExecutor(max_workers=3) as pool:
    rendered = list(pool.map(render, render_jobs))


def sheet(files, name, columns=3, tile_size=(600, 440)):
    rows = (len(files) + columns - 1) // columns
    canvas = Image.new('RGB', (tile_size[0] * columns, tile_size[1] * rows), 'white')
    draw = ImageDraw.Draw(canvas)
    for i, file in enumerate(files):
        im = Image.open(file).convert('RGB')
        im.thumbnail((tile_size[0] - 20, tile_size[1] - 45))
        x, y = (i % columns) * tile_size[0], (i // columns) * tile_size[1]
        draw.text((x + 10, y + 8), file.stem[:75], fill='black')
        canvas.paste(im, (x + (tile_size[0] - im.width) // 2, y + 35))
    dest = DERIVED / 'previews' / name
    canvas.save(dest)


previews = DERIVED / 'previews'
sheet(sorted(previews.glob('silverman*.png')) + sorted(previews.glob('specialcollections*.png')) + sorted(previews.glob('lockwood*.png')), 'library-floor-plans-contact-sheet.png')
sheet(sorted(previews.glob('capen_talbert*.png')), 'historical-wayfinding-contact-sheet.png', tile_size=(600, 480))
sheet(sorted((RAW / 'buildings').glob('*/accessible_entrance_map.png')), 'entrance-maps-contact-sheet.png')
sheet(sorted((RAW / 'buildings' / 'student_union').glob('floor_*_event_map.png')), 'student-union-contact-sheet.png', tile_size=(600, 620))

result = {'sources': report, 'rendered_pages': rendered,
          'source_count': len(records),
          'downloaded_source_count': sum(r['status'] == 'downloaded' for r in records),
          'total_download_bytes': sum(r.get('bytes', 0) for r in records),
          'all_integrity_checks_pass': all(r.get('sha256_matches') and r.get('bytes_match') for r in report),
          'all_previews_rendered': all(r['ok'] for r in rendered)}
(DERIVED / 'quality_report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({k: v for k, v in result.items() if k not in ('sources', 'rendered_pages')}, indent=2))
print('Rendered pages:', len(rendered))
for r in rendered:
    if not r['ok']:
        print('RENDER FAILURE', r)
