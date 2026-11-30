"""Extract actual source maps, index seven buildings, and assemble a PDF atlas.

No corridors or building geometry are reconstructed or invented here.
Source scans, schematic maps and shared-building maps keep their classifications.
"""
from io import BytesIO
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/ub_north_capen'
DERIVED = ROOT / 'data/derived/ub_north_capen'
OUT = DERIVED / 'indoor_pages'
OUT.mkdir(parents=True, exist_ok=True)
sources = json.loads((RAW / 'sources.json').read_text(encoding='utf-8'))
source_index = {s['path']: s for s in sources}
maps = []


def add_map(id, label, buildings, floor, vintage, source_path, page=1,
            kind='楼层导览平面图', crop=None, rotate=0):
    source = RAW / source_path
    if source.suffix == '.pdf':
        selected = PdfReader(source).pages[page - 1]
        if rotate:
            selected.rotate(rotate)
        if crop:
            # Normalize the small event PDF before cropping its published Knox
            # panel. Crop coordinates are fractions of the visible page.
            selected.transfer_rotation_to_content()
            width, height = float(selected.mediabox.width), float(selected.mediabox.height)
            left, top, right, bottom = crop
            selected.cropbox.lower_left = (left * width, (1 - bottom) * height)
            selected.cropbox.upper_right = (right * width, (1 - top) * height)
        writer = PdfWriter()
        writer.add_page(selected)
    else:
        im = Image.open(source)
        width, height = im.size
        stream = BytesIO()
        # Keep the image aspect ratio. No rescaling of distances is implied.
        cv = canvas.Canvas(stream, pagesize=(width * .75, height * .75))
        cv.drawImage(ImageReader(im), 0, 0, width=width * .75, height=height * .75)
        cv.save()
        writer = PdfWriter()
        writer.add_page(PdfReader(BytesIO(stream.getvalue())).pages[0])
    writer.add_metadata({'/Title': label, '/Subject': f'{kind}; source page {page}; {vintage}'})
    pdf = OUT / (id + '.pdf')
    with pdf.open('wb') as f:
        writer.write(f)
    subprocess.run(['pdftoppm', '-cropbox', '-singlefile', '-scale-to', '1800', '-png', str(pdf), str(pdf.with_suffix(''))], check=True, capture_output=True)
    maps.append({'id': id, 'label': label, 'building_ids': buildings, 'floor': floor,
                 'vintage': vintage, 'kind': kind,
                 'source_path': source_path, 'source_url': source_index[source_path]['url'],
                 'source_pdf_page': page if source.suffix == '.pdf' else None,
                 'crop_fractions': crop, 'additional_rotation_degrees': rotate,
                 'pdf': pdf.relative_to(ROOT).as_posix(),
                 'preview': pdf.with_suffix('.png').relative_to(ROOT).as_posix(),
                 'field_verified': False})


shared = 'historical/capen_talbert_norton_construction_wayfinding.pdf'
for i, floor in enumerate(['G', '1', '2', '3', '4'], 1):
    buildings = ['capen', 'talbert', 'norton'] if i <= 3 else ['capen']
    add_map('complex-' + floor + '-2020', f'Capen / Talbert / Norton · {floor} 层' if i <= 3 else f'Capen · {floor} 层',
            buildings, floor, '2020 年施工期', shared, i, kind='历史共用楼层导览；含旧施工区域')
for source, floor, page in [('historical/capen_undergraduate_library_1991.pdf', '1', 13),
                            ('historical/capen_undergraduate_library_1991.pdf', 'G', 14)]:
    add_map('capen-ugl-' + floor + '-1991', f'Capen 旧 Undergraduate Library · {floor} 层', ['capen'], floor,
            '图注 CBP 6.1991；载于 1993 年手册', source, page,
            kind='历史图书馆平面扫描图；局部区域', rotate=90)
for building, prefix, floors, date in [
    ('capen', 'silverman', ['2', '3'], '2025-01-02'),
    ('lockwood', 'lockwood', ['B', '1', '2', '3', '4', '5'], '2025-01-02'),
    ('obrian', 'law', ['2', '3', '4', '5', '6', '7'], None)
]:
    for floor in floors:
        filename = f'{prefix}-{floor}flr.pdf' if floor != 'B' else 'lockwood-B.pdf'
        source = f'buildings/{building}/{filename}'
        vintage = date or {'2': '2025-08-26', '3': '2025-08-26', '4': '2022-08-15',
                           '5': '2026-09-03', '6': '2026-09-03', '7': '2026-08-26'}[floor]
        label = {'capen': 'Capen / Silverman', 'lockwood': 'Lockwood', 'obrian': "O'Brian / Law Library"}[building]
        kind = '关闭提示图，仅外轮廓及楼梯电梯，无详细室内布局' if building == 'obrian' and floor == '4' else '图书馆区域楼层导览平面图'
        add_map(f'{building}-{floor}', f'{label} · {floor} 层', [building], floor, vintage, source, kind=kind)
add_map('capen-special-4', 'Capen / Special Collections · 4 层', ['capen'], '4', '2025-01-02',
        'buildings/capen/specialcollections-4flr.pdf', kind='4 层 Special Collections 局部平面图')
add_map('knox-G-1-2012', 'Knox · G / 1 层简化图', ['knox'], 'G / 1', 'PDF 制作于 2012 年；修订日期不明',
        'events/science_exploration_knox_nsc_maps.pdf', kind='活动简化示意图，不是详细建筑平面图', crop=[.525, .60, .94, .94])
for floor in ['1', '2', '3']:
    add_map('student-union-' + floor, f'Student Union · {floor} 层活动图', ['student_union'], floor,
            '2025 年活动图；1、2 层含夏季施工标注', f'buildings/student_union/floor_{floor}_event_map.png',
            kind='活动楼层导览；部分区域未标注')

primary = ['capen', 'talbert', 'norton', 'knox', 'student_union', 'obrian', 'lockwood']
assert all(any(b in m['building_ids'] for m in maps) for b in primary)
index = {'primary_building_ids': primary, 'unique_map_sheets': len(maps),
         'all_floor_architectural_sets_complete': False, 'maps': maps}
(DERIVED / 'indoor_index.json').write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

# Chinese headings are embedded with the locally installed TrueType face.
font = Path('C:/Windows/Fonts/msyh.ttc')
pdfmetrics.registerFont(TTFont('YaHei', str(font), subfontIndex=0))
atlas = PdfWriter()


def divider(title, lines):
    stream = BytesIO()
    cv = canvas.Canvas(stream, pagesize=(842, 595))
    cv.setFont('YaHei', 24)
    cv.drawString(48, 510, title)
    cv.setFont('YaHei', 13)
    y = 465
    for text in lines:
        cv.drawString(48, y, text)
        y -= 28
    cv.save()
    atlas.add_page(PdfReader(BytesIO(stream.getvalue())).pages[0])


divider('Capen 周边 7 栋楼 · 室内参考图汇编', [
    'Capen / Talbert / Norton / Knox / Student Union / O’Brian / Lockwood',
    '更新：2026-11-29；包含真实公开图纸、历史导览及活动示意。',
    '这不是 7 栋楼完整的全楼层建筑图集。缺层和局部覆盖仍存在。',
    '共用图会同时显示多栋建筑；Knox 仅为 G / 1 层简化活动图。',
    'O’Brian 4 层为 CLOSED 提示图，不计作详细室内布局。',
    '旧施工区域和关闭提示不代表当前通行状态；未补画任何走廊。',
    '逐页原始来源与裁剪记录：data/derived/ub_north_capen/indoor_index.json',
    '配套中文说明与可点击目录位于项目根目录。'
])
groups = [
    ('Capen / Talbert / Norton', lambda m: m['building_ids'][0] == 'capen',
     ['2020 年共用导览 G、1、2 层涉及三栋楼；3、4 层为 Capen 区域。',
      '另附 Capen 的公开图书馆图和 1991 年 G、1 层旧平面图。',
      'Capen 5 层以及三栋楼全部房间的完整建筑图仍未取得。']),
    ('Knox Lecture Hall', lambda m: m['building_ids'] == ['knox'],
     ['来源：Science Exploration Day 地图第 1 页的 Knox 区域。',
      'G / 1 层仅为教室与主要通道简化示意，没有比例尺或完整房间布局。']),
    ('Student Union', lambda m: m['building_ids'] == ['student_union'],
     ['1、2、3 层活动导览；1、2 层仍含 Summer 2025 Construction Area。',
      '图中空白或未标注区域不能据此认定为可以穿行的空间。']),
    ("O’Brian Hall / Law Library", lambda m: m['building_ids'] == ['obrian'],
     ['2–7 层公开图书馆资料；只覆盖图书馆区域。',
      '4 层是 CLOSED 提示图，不包含详细布局；B / 1 层图未取得。']),
    ('Lockwood Memorial Library', lambda m: m['building_ids'] == ['lockwood'],
     ['B、1–5 层公开图书馆导览图，覆盖官方公开索引列出的六层。',
      '标注更新于 2025-01-02；并非经现场核实的建筑竣工图。'])
]
page_provenance = []
for title, predicate, notes in groups:
    start = len(atlas.pages)
    divider(title, notes)
    atlas.add_outline_item(title, start)
    for m in filter(predicate, maps):
        page_provenance.append({'atlas_page': len(atlas.pages) + 1, 'map_id': m['id']})
        atlas.append(PdfReader(ROOT / m['pdf']), import_outline=False)
atlas_path = ROOT / '七栋楼室内参考图册.pdf'
atlas.add_metadata({'/Title': 'Capen 周边七栋楼室内参考图汇编（含历史图）',
                    '/Subject': 'Public indoor reference maps. Incomplete coverage; not a full as-built set.'})
with atlas_path.open('wb') as f:
    atlas.write(f)
(DERIVED / 'atlas_page_sources.json').write_text(json.dumps(page_provenance, indent=2) + '\n', encoding='utf-8')

# One clearly labeled real-map preview per building, with a matching caption.
representatives = ['capen-2', 'complex-1-2020', 'complex-2-2020', 'knox-G-1-2012',
                   'student-union-2', 'obrian-2', 'lockwood-2']
sheet = Image.new('RGB', (1800, 1290), 'white')
draw = ImageDraw.Draw(sheet)
for i, id in enumerate(representatives):
    m = next(m for m in maps if m['id'] == id)
    im = Image.open(ROOT / m['preview']).convert('RGB')
    im.thumbnail((580, 385))
    x, y = (i % 3) * 600, (i // 3) * 430
    label = primary[i] + ' | ' + id
    draw.text((x + 10, y + 8), label, fill='black')
    sheet.paste(im, (x + (600 - im.width) // 2, y + 35))
sheet.save(DERIVED / 'seven_building_indoor_contact.png')
print(f'Indexed {len(maps)} source map sheets for 7 buildings; atlas has {len(atlas.pages)} pages.')
