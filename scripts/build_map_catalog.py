"""Build an offline map document catalog and a reproducible study-area crop."""
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
from urllib.parse import unquote, urlparse
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw' / 'ub_north_capen'
DERIVED = ROOT / 'data' / 'derived' / 'ub_north_capen'
coverage = json.loads((RAW / 'coverage.json').read_text(encoding='utf-8'))
sources = json.loads((RAW / 'sources.json').read_text(encoding='utf-8'))
indoor = json.loads((DERIVED / 'indoor_index.json').read_text(encoding='utf-8'))
primary_ids = indoor['primary_building_ids']
primary_buildings = [next(b for b in coverage['buildings'] if b['id'] == id) for id in primary_ids]

# The original page is rotated 90 degrees. These PDF coordinates correspond
# to the visible study area, not to a new spatial reference system.
page = PdfReader(RAW / 'campus' / 'north_campus_basemap.pdf').pages[0]
assert page.rotation == 90, 'Recheck crop coordinates after a source-map revision'
page.cropbox.lower_left = (299, 205)
page.cropbox.upper_right = (360, 347)
writer = PdfWriter()
writer.add_page(page)
writer.add_metadata({'/Title': 'Capen-centered study area - crop of UB official North Campus basemap',
                     '/Subject': 'Derived exterior basemap crop; not an indoor floor plan. Original retained unchanged.'})
out = DERIVED / 'capen_centered_study_area_basemap.pdf'
with out.open('wb') as stream:
    writer.write(stream)
subprocess.run(['pdftoppm', '-cropbox', '-singlefile', '-scale-to', '2200', '-png', str(out), str(out.with_suffix(''))], check=True)
crop_meta = {
    'source': '../../raw/ub_north_capen/campus/north_campus_basemap.pdf',
    'source_rotation': 90, 'cropbox_pdf_points': [299, 205, 360, 347],
    'render_scale_to': 2200, 'render_uses_cropbox': True,
    'note': 'Exterior basemap crop only. No invented geometry or indoor corridors added. Source-edge scale/legend omitted.'
}
(DERIVED / 'study_area_crop.json').write_text(json.dumps(crop_meta, indent=2) + '\n', encoding='utf-8')


def relative(path):
    return path.relative_to(ROOT).as_posix()


def esc(text):
    return html.escape(str(text), quote=True)


def link(path, label):
    return f'<a href="{esc(relative(path))}">{esc(label)}</a>'


summaries = {
    'capen': 'G–4 层有室内参考：2020 年共用导览、2025 年图书馆局部图，以及新增的 1991 年 G / 1 层旧平面图。5 层仍缺。',
    'talbert': 'G、1、2 层：2020 年 Capen–Talbert–Norton 共用楼层导览，含走廊、教室和楼层连接；没有独立的完整建筑图。',
    'norton': 'G、1、2 层：2020 年共用楼层导览，标出主要走廊与连接口；其中施工区域属于旧状态。',
    'knox': '旧活动 PDF 有 Ground Level 与 First Floor 简化图。另取得 UB CSE 公开的 Knox 104 布局图、Knox 20 两个座位图版本；仅覆盖单间教室，未补齐整层走廊图。',
    'nsc': '旧活动 PDF 有 200 系列教室区域示意；楼层未明确标注，未覆盖全楼。',
    'student_union': '1–3 层活动导览；1、2 层仍显示 Summer 2025 Construction Area，不能直接当作当前封路状态。',
    'lockwood': '已取得官方公开索引列出的全部 6 张导览图：B、1–5 层，图示更新于 2025-01-02。未验证完整现状。',
    'obrian': '新增 2–7 层 Law Library 图：2、3、5、6、7 层有详细平面；4 层只有 CLOSED 外轮廓提示图。B / 1 层仍缺。'
}


def asset_list(items):
    rows = []
    for rec in items:
        p = RAW / rec['path']
        name = p.name
        preview = p if p.suffix == '.png' else DERIVED / 'previews' / (p.stem + '-p01.png')
        thumb = ''
        if preview.exists():
            thumb = f'<a href="{esc(relative(p))}"><img loading="lazy" src="{esc(relative(preview))}" alt="{esc(name)} 预览"></a>'
        rows.append(f'<article>{thumb}<div>{link(p, name)}</div><div class="meta"><a href="{esc(rec["url"])}">原始来源</a> · {rec["bytes"] / 1024:.0f} KiB</div></article>')
    return '<div class="assets">' + ''.join(rows) + '</div>'


sections = []
for b in primary_buildings:
    items = [r for r in sources if r['status'] == 'downloaded' and r['path'].startswith('buildings/' + b['id'] + '/')]
    maps = [m for m in indoor['maps'] if b['id'] in m['building_ids']]
    room_plans = [r for r in items if r.get('kind') == 'room_seating_plan']
    supplement = ('<h3>补充：单间教室布局 / 座位图</h3><p>以下 3 份为 Knox 20、104 两间教室的资料；不计入 26 张楼层来源图页，不代表整层覆盖，也不能证明教室外走廊的连接。</p>' + asset_list(room_plans)) if room_plans else ''
    cards = []
    for m in maps:
        cards.append(f'<article><a href="{esc(m["pdf"])}"><img loading="lazy" src="{esc(m["preview"])}" alt="{esc(m["label"])}"></a><div>{link(ROOT / m["pdf"], m["label"])}</div><div class="meta">{esc(m["vintage"])}<br>{esc(m["kind"])}<br><a href="{esc(m["source_url"])}">原始来源</a></div></article>')
    sections.append(f'<section id="{b["id"]}"><h2>{esc(b["name"])}</h2><p>{esc(summaries[b["id"]])}</p><div class="assets">{"".join(cards)}</div>{supplement}<details><summary>原始下载文件与室外入口资料</summary>{asset_list(items)}</details></section>')

common = []
for kind, label, note in [
    ('campus_map', '校园总图', '校园总平面与导览，不包含全楼室内布局。'),
    ('historical_floor_wayfinding', '2020 年施工期导览', '5 页：G、1、2、3、4 层。仅作历史参考，原图施工状态不代表当前状态。'),
    ('event_floor_diagrams', 'Knox / NSC 活动地图', 'PDF 制作于 2012 年；第 1 页有地图，第 2 页为空白。上传年份不是图纸修订年份。'),
    ('teaching_reference', '候选楼宇连接参考', '2024 年课程材料，第 13、26 页为示意；连接与长度需要另行核实。')
]:
    items = [r for r in sources if r['status'] == 'downloaded' and r.get('kind') == kind]
    common.append(f'<section><h2>{esc(label)}</h2><p>{esc(note)}</p>{asset_list(items)}</section>')

nav = ' · '.join(f'<a href="#{b["id"]}">{esc(b["name"].replace(" Hall", ""))}</a>' for b in primary_buildings)
policy = esc(coverage['official_access_policy'])
document = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UB 北校区地图资料目录</title>
<style>
*{{box-sizing:border-box}} body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;background:#f7f8fa;color:#172133;margin:0}}
main{{max-width:1100px;margin:auto;padding:32px 22px}}h1{{font-size:28px;line-height:1.3}}h2{{font-size:22px}}h1,h2{{margin:0 0 12px}}
p{{margin:0 0 16px}}a{{color:#0755a8;overflow-wrap:anywhere}}nav{{margin:20px 0;line-height:2}}
section{{margin-top:32px;padding-top:22px;border-top:1px solid #cbd2dc}}
.notice{{background:#fff2d5;border-left:4px solid #ae6b00;padding:14px 18px;margin:20px 0}}
.meta{{font-size:14px;color:#49596c}}.assets{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:22px}}
article{{min-width:0}}article img{{display:block;width:100%;height:220px;object-fit:contain;background:white;margin-bottom:10px}}
.overview{{display:block;width:100%;height:auto;background:white}}.files{{display:flex;flex-wrap:wrap;gap:8px 20px;margin:14px 0}}
@media(max-width:480px){{main{{padding:20px 14px}}h1{{font-size:24px}}.assets{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>UB 北校区地图资料目录</h1>
<p class="meta">Capen 周边 7 栋楼的室内参考图 · 更新于 2026-11-29 · 原始资料及逐页来源</p>
<div class="notice"><strong>7 栋均已关联室内参考图，共 26 张来源图页。</strong><br>包括历史共用楼层导览、图书馆平面图和活动图。Knox 只有简化示意；O’Brian 4 层只有关闭提示。尚未补齐每栋楼的全部楼层与房间。</div>
<div class="files">{link(ROOT / '七栋楼室内参考图册.pdf', '打开 32 页室内参考图册')}{link(ROOT / '地图资料说明.md', '完整说明与缺口清单')}{link(RAW / 'sources.json', '原始来源清单')}{link(DERIVED / 'indoor_index.json', '室内图逐页来源')}{link(RAW / 'coverage.json', '逐栋覆盖数据')}{link(DERIVED / 'quality_report.json', '完整性检查')}</div>
<nav aria-label="按楼跳转">{nav}</nav>
<h2>研究区域底图</h2>
<p>官方北校区底图的局部裁剪，保留真实几何与周边建筑；不是室内楼层图。原始 PDF 保存在下方校园总图中。</p>
<a href="{relative(out)}"><img class="overview" src="{relative(out.with_suffix('.png'))}" alt="官方地图中 Capen、Talbert、Norton、Knox、NSC、Student Union 和 Lockwood 周边区域"></a>
<p class="meta">裁剪移除了原图边缘比例尺与完整图例，测量时请回到原图并标定比例。</p>
{''.join(sections)}
<section><h2>补充范围：NSC</h2><p>原有 NSC 资料继续保留，但不计入本轮 7 栋主要建筑；只有旧活动教室通道示意，未找到完整楼层平面图。</p>{asset_list([r for r in sources if r.get('status') == 'downloaded' and r.get('path', '').startswith('buildings/nsc/')])}</section>
{''.join(common)}
<section><h2>补齐完整图纸</h2><p><a href="{policy}">UB 官方楼层图访问要求</a>说明完整图纸需授权；学生项目应由教授代表学生提出学校要求的正式请求。本次未提交请求。</p><p>当前数据可用于界面背景与人工标注准备，尚不能作为已经核实的完整导航路网。</p></section>
</main></body></html>'''
catalog = ROOT / '地图资料目录.html'
catalog.write_text(document, encoding='utf-8')


class LocalLinks(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in ('href', 'src') or not value or value.startswith('#') or urlparse(value).scheme:
                continue
            target = (ROOT / unquote(value)).resolve()
            assert target.is_relative_to(ROOT), f'Link escapes project: {value}'
            assert target.exists(), f'Missing local target: {value}'


LocalLinks().feed(document)
assert len(primary_buildings) == 7
print('Created offline catalog, study-area PDF/PNG and crop provenance; all local links resolve.')
