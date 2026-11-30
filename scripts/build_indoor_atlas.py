"""Assemble reference PDFs with English metadata and bookmarks.
Requires pypdf. Source sheets remain unmodified. Original source-extraction
logic is preserved in initial Git history; this utility uses selected assets.
"""
import json
from pathlib import Path
from pypdf import PdfReader, PdfWriter
ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT/'editor/maps.json').read_text(encoding='utf-8'))
writer = PdfWriter()
for item in manifest['maps']:
    writer.append(PdfReader(ROOT/item['pdf']), outline_item=item['label'])
writer.add_metadata({'/Title':'UB Seven-Building Public Reference Atlas','/Subject':'Historical and partial references; current conditions unverified'})
with (ROOT/'Indoor Reference Atlas.pdf').open('wb') as output:
    writer.write(output)
print('Assembled English reference atlas metadata. Source sheets remain unchanged.')
