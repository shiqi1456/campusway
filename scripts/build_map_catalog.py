"""Render an English catalog from versioned reference assets.
Original raw-source crop preparation remains in initial Git history.
"""
import html
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT/'editor/maps.json').read_text(encoding='utf-8'))
cards = []
for item in manifest['maps']:
    esc = html.escape
    cards.append(f'<article><h2>{esc(item["label"])}</h2><p>{esc(item["vintage"])}: {esc(item["kind"])}</p><a href="{esc(item["pdf"])}">PDF</a> · <a href="{esc(item["source_url"])}">Source</a><p><img style="max-width:100%" src="{esc(item["preview"])}" alt="{esc(item["label"])}"></p></article>')
page = '<!doctype html><html lang="en"><meta charset="utf-8"><title>UB Map References</title><body style="font:16px system-ui;max-width:1000px;margin:auto"><h1>UB Map References</h1><p>Historical and partial references; current conditions unverified.</p>'+''.join(cards)+'</body></html>'
(ROOT/'Map Reference Catalog.html').write_text(page,encoding='utf-8')
print('Rendered English reference catalog; no geometry changed.')
