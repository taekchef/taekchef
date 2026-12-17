"""Linked project updates in the GitHub README. Each image is its own link."""
from html import escape
import json
from pathlib import Path
import unicodedata

from activity import ROWS, day, grouped
from brief import daily_caption

MARKS = json.loads(Path(__file__).with_name('project-marks.json').read_text(encoding='utf-8'))
PALETTES = {
    'dark': ('#f5f4ef', '#d5dbe3', '#9ba6b4', '#353d46', '#262e37'),
    'light': ('#191f26', '#303841', '#596571', '#d3d9df', '#e6e9ed'),
}
FALLBACK = {'box': '0 0 24 24', 'art': '''<g stroke="currentColor" fill="none" stroke-width="1.65"
 stroke-linecap="round" stroke-linejoin="round"><path d="M5 18V5a2 2 0 0 1 2-2h12v18H7a2.5 2.5 0 0 1 0-5h12M9 3v13"/></g>'''}


def linked_image(name, height, url, label, title):
    return (f'<a href="{url}" title="{escape(title)}"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" width="100%" height="{height}" alt="{escape(label)}">'
            '</picture></a>')


def image(theme, height, title, content):
    ink, text, muted, border, fine = PALETTES[theme]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="{height}" role="img" color="{ink}">
<title>{escape(title)}</title>
<style>
text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;fill:{text};font-size:15px}}
.heading,.project{{fill:{ink};font-weight:600;letter-spacing:-.25px}}
.heading{{font-size:18px}}.project{{font-size:16px}}
.date,.archive{{fill:{muted};font-size:13px;text-anchor:end}}
.date{{font-family:ui-monospace,"SFMono-Regular",Menlo,Consolas,monospace;font-size:12.5px}}
.arrow{{fill:none;stroke:{muted};stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}}
.rule{{stroke:{border}}}.fine{{stroke:{fine}}}
.compact{{display:none}}
@media(max-width:539px){{
 .wide{{display:none}}.compact{{display:inline}}
 .project{{font-size:15px}}.summary{{font-size:14px}}.date{{font-size:12px}}
}}
@media(max-width:297px){{
 .compact .summary{{font-size:12.5px}}.compact .arrow{{display:none}}
 .compact .date{{transform:translateX(22px);font-size:11px}}
}}
</style>
{content[theme]}
</svg>
'''


def arrow(y, more=False):
    line = 'M2 8h12M9 3l5 5-5 5' if more else 'M3.5 12.5l9-9M4 3.5h8.5V12'
    return (f'<g transform="translate(-18 {y-8})"><svg x="100%" width="16" height="16">'
            f'<path class="arrow" d="{line}"/></svg></g>')


def width(text):
    return sum(1 if c in 'WMwm@' or unicodedata.east_asian_width(c) in 'WFA'
               else .30 if c in ' il.,:;!' else .70 if c.isupper() else .56 for c in text)


def project_label(name, compact):
    # Keep the full repository name in the link tooltip and accessible text.
    available = 12.5 if compact else 8.6
    if width(name) <= available:
        return escape(name)
    while name and width(name + '…') > available:
        name = name[:-1]
    return escape(name.rstrip()) + '…'


def lines(text, available):
    # Wrap at punctuation or spaces when possible. Never drop part of a caption.
    output = []
    while width(text) > available:
        end = 1
        while end < len(text) and width(text[:end+1]) <= available:
            end += 1
        stop = max((i+1 for i,c in enumerate(text[:end]) if c in ' ，、。；'), default=0)
        if stop > end/2:
            end = stop
        output.append(text[:end].rstrip())
        text = text[end:].lstrip()
    return output+[text]


def project_mark(path, logos, theme):
    if path in MARKS:
        return MARKS[path]
    versions = logos.get(path)
    if not versions:
        return FALLBACK
    logo = versions.get(theme) or versions.get('default') or next(iter(versions.values()))
    art = f'<image width="24" height="24" href="data:image/png;base64,{escape(logo["png"])}"/>'
    return {'box': '0 0 24 24', 'art': art}


def row_body(path, name, summary, date, first, compact, height, mark):
    start = 1 if compact else 174
    text_lines = lines(summary, (15 if compact else 19) - (3 if len(date) > 5 else 0))
    center = (height + (28 if first and compact else 0))//2
    if first:
        line = '<line class="rule" x1="0" y1=".5" x2="100%" y2=".5"/>'
        icon_y = 23 if compact else center
        size = 20 if compact else 22
        if path == 'omdsh-dev/dsh-genui':
            size += 3
        art = mark['art'].replace('genui-gradient', 'genui-small') if compact else mark['art']
        project = (f'<svg x="1" y="{icon_y-size/2}" width="{size}" height="{size}" viewBox="{mark["box"]}">{art}</svg>'
                   f'<text x="{34 if compact else 36}" y="{icon_y+5}" class="project">{project_label(name, compact)}</text>')
    else:
        line = f'<line class="fine" x1="{start}" y1=".5" x2="100%" y2=".5"/>'
        project = ''
    baseline = center + 5 - 10*(len(text_lines)-1)
    label = ''.join(f'<text class="summary" x="{start}" y="{baseline+i*20}">{escape(s)}</text>'
                    for i,s in enumerate(text_lines))
    when = f'<text class="date" x="100%" dx="-30" y="{center+4}">{date}</text>'
    return f'<g class="{"compact" if compact else "wide"}">{line}{project}{label}{when}{arrow(center)}</g>'


def render_updates(snapshot, names):
    calendar = snapshot['data']['user']['contributionsCollection']['contributionCalendar']
    year = calendar['weeks'][-1]['contributionDays'][-1]['date'][:4]
    groups = snapshot['activity']
    entries = [i for group in groups for i in group]
    if not entries or groups != grouped(entries):
        raise ValueError('Invalid activity groups or public sources')
    count = len(entries)
    title = f'近期改动 · 查看全部 {count} 条记录'
    head = ('<text class="heading" x="0" y="22">近期改动</text>'
            f'<text class="archive" x="100%" dx="-27" y="21">全部 {count} 条</text>' + arrow(16, True))
    graphics = {'updates': (29, title, dict.fromkeys(PALETTES, head))}
    heading = linked_image('updates', 29, './activity.md', title, title)
    links = []
    previous = None
    for index, group in enumerate(groups, 1):
        item, summary = daily_caption(group)
        path = item['repository']['nameWithOwner']
        name = names.get(path, path.split('/')[-1])
        first = path != previous
        previous = path
        date = day(item)
        stamp = date.strftime('%m.%d' if str(date.year) == year else '%Y.%m.%d')
        label = f'{stamp} · {name} · {summary}'
        # Reserve the tallest layout so the link hit area stays stable on resize.
        height = (69 if first else 44) + (len(lines(summary, 15 if len(stamp)==5 else 12))-1)*20
        key = f'update-{index}'
        body = {}
        for theme in PALETTES:
            mark = project_mark(path, snapshot.get('logos', {}), theme)
            body[theme] = ''.join(row_body(path, name, summary, stamp, first, compact, height, mark)
                                  for compact in (False, True))
        graphics[key] = (height, label, body)
        links.append(linked_image(key, height, item['url'], label, f'{date} · {name} · {item["title"]}'))
    body = '<p>' + '<br>\n'.join(links) + '</p>'
    md = f"### {heading}\n\n{body}\n\n### 过去一年 · {calendar['totalContributions']:,} 次贡献"
    return md, graphics


def write_updates(assets, graphics):
    for theme in PALETTES:
        for key, args in graphics.items():
            (assets / f'{key}-{theme}.svg').write_text(image(theme, *args), encoding='utf-8')
        for i in range(1, ROWS+1):
            if f'update-{i}' not in graphics:
                (assets / f'update-{i}-{theme}.svg').unlink(missing_ok=True)
