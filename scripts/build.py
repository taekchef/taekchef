"""Render the profile locally. Use --refresh to update public GitHub activity."""
import html
import json
import sys
from datetime import datetime
from pathlib import Path

from activity import BEIJING, day, graphql, moment, recent_changes
from brief import summarize
from activity_view import MARKS, render_updates, write_updates
from logos import discover_logos

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
SNAPSHOT = ROOT / 'scripts/github.json'
PROJECTS = {
    'WroughtMind/weibei': '魏碑',
    'omdsh-dev/dsh-genui': 'GenUI',
    'taekchef/claude-code-zh-cn': 'Claude Code 中文',
    'WroughtMind/creditia': 'Creditia',
    'WroughtMind/wroughtmind.github.io': 'WroughtMind',
}


def refresh():
    repos = []
    for i, path in enumerate(PROJECTS):
        owner, name = path.split('/')
        repos.append(f'p{i}: repository(owner:"{owner}",name:"{name}") {{ nameWithOwner url isPrivate }}')
    data = graphql("""query {
        user(login:"taekchef") { contributionsCollection { contributionCalendar {
            totalContributions weeks { contributionDays { contributionCount date color } }
        } } }
    """ + '\n'.join(repos) + '}')
    for i, path in enumerate(PROJECTS):
        repo = data[f'p{i}']
        if repo['isPrivate'] or repo['nameWithOwner'] != path:
            raise ValueError(f'Check public source: {path}')

    changes = recent_changes()
    for group in changes:
        for item in group:
            item.pop('updatedAt', None)
            item['summary'] = summarize(item['title'])
    snapshot = {'data': data, 'activity': changes}
    logos = discover_logos(changes, MARKS)
    if logos:
        snapshot['logos'] = logos
    return snapshot


def write_svg(name, theme, width, height, title, content):
    (ASSETS / f'{name}-{theme}.svg').write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">\n<title>{html.escape(title)}</title>\n'
        + content + '\n</svg>\n', encoding='utf-8')


def make_flower(spec, x, baseline, height, tone, delay):
    """Place the renderer's original character grid on the specimen sheet."""
    cells = spec['cells']
    left = min(c['x'] for c in cells)
    top = min(c['y'] for c in cells)
    scale = height / ((max(c['y'] for c in cells) - top + 1) * 18)
    lines = [f'<g transform="translate({x} {baseline-height}) scale({scale:.5f})">'
             f'<g class="stem" style="animation-delay:{delay}s">']
    for cell in cells:
        r, g, _ = cell['fg']
        if g > r:
            color = '#88a283' if g < 120 else '#b4c4a2'
        elif cell['ch'] in '*o':
            color = '#f0b861'
        else:
            color = tone
        cx = (cell['x'] - left) * 10
        cy = (cell['y'] - top) * 18 + 15
        lines.append(f'<text x="{cx}" y="{cy}" fill="{color}">{html.escape(cell["ch"])}</text>')
    lines.append('</g></g>')
    return '\n'.join(lines)


def draw_garden(specimens):
    head="""<svg xmlns="http://www.w3.org/2000/svg" id="still" viewBox="0 0 324 244" width="324" height="244" role="img">
<title>Flower Harness · 随日历生长的字符花</title>
<style>
.stem text{font:bold 17px Menlo,Consolas,monospace}
:target .stem{animation:none!important}
@media(prefers-reduced-motion:no-preference){
.stem{transform-box:fill-box;transform-origin:center bottom;animation:sway 7.5s ease-in-out infinite alternate}
@keyframes sway{from{transform:rotate(-1.35deg)}to{transform:rotate(1.75deg)}}}
</style>
<defs><clipPath id="frame"><rect width="324" height="244" rx="10"/></clipPath></defs>
<g clip-path="url(#frame)">
<rect width="324" height="244" fill="#152c23"/>
"""
    blooms = make_flower(specimens['daisy'], -11, 209, 166, '#fff8dc', -5)
    blooms += make_flower(specimens['cosmos'], 81, 220, 195, '#ff886b', -2)
    blooms += make_flower(specimens['iris'], 245, 226, 167, '#ffcb62', -8)
    labels="""<defs><linearGradient id="shadow" x2="0" y2="1">
<stop stop-color="#152c23" stop-opacity="0"/><stop offset=".55" stop-color="#152c23" stop-opacity=".89"/><stop offset="1" stop-color="#152c23"/></linearGradient></defs>
<path fill="url(#shadow)" d="M0 139H324V244H0Z"/>
<text font-family="Georgia,serif" font-size="33" letter-spacing="-1.65" fill="#fff7d9" x="162" y="217" text-anchor="middle"><tspan font-style="italic">Flower</tspan> Harness</text>
</g></svg>"""
    (ASSETS / 'flower.svg').write_text(head + blooms + labels + '\n', encoding='utf-8')

    # The public specimen page uses the same three plants as the cover.
    plates = [
        ('daisy', '雏菊', 'Daisy', '#fff2ce', '#1c3027'),
        ('cosmos', '波斯菊', 'Cosmos', '#ff967b', '#302427'),
        ('iris', '鸢尾', 'Iris', '#f3c76d', '#1c2738'),
    ]
    for species, name, english, tone, ground in plates:
        plant = specimens[species]
        cols, rows = ([c[key] for c in plant['cells']] for key in ('x', 'y'))
        width = (max(cols) - min(cols) + 1) * 10
        height = (max(rows) - min(rows) + 1) * 18
        size = min(398, 338 * height / width)
        x = (400 - width * size / height) / 2
        body = make_flower(plant, round(x, 2), 443, size, tone, 0)
        art = f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="480" viewBox="0 0 400 480" role="img">
<title>{name} · {english}</title>
<style>.stem text {{ font:bold 17px Menlo,Consolas,monospace }}</style>
<rect width="400" height="480" rx="12" fill="{ground}"/>
<text x="24" y="42" font-family="Songti SC,serif" font-size="23" fill="#fff7e4">{name}</text>
<text text-anchor="end" x="376" y="42" font-family="Georgia,serif" font-size="19" font-style="italic" fill="{tone}">{english}</text>
{body}
</svg>
"""
        (ASSETS / f'flower-{species}.svg').write_text(art, encoding='utf-8')


def draw_calendar(theme, calendar):
    """Use GitHub's day levels with matching light and dark palettes."""
    weeks = calendar['weeks']
    start = weeks[0]['contributionDays'][0]['date']
    end = weeks[-1]['contributionDays'][-1]['date']
    title = f"{start} – {end} · {calendar['totalContributions']:,} 次贡献"
    night = {'#ebedf0': '#20272e', '#9be9a8': '#0e4429', '#40c463': '#006d32',
             '#30a14e': '#26a641', '#216e39': '#39d353'}
    tiles = []
    for x, week in enumerate(weeks):
        for day in week['contributionDays']:
            row = datetime.fromisoformat(day['date']).isoweekday() % 7
            color = day['color'] if day['contributionCount'] else '#ebedf0'
            if theme == 'dark':
                color = night.get(color.lower(), color)
            tiles.append(f'<rect x="{x*14}" y="{row*14}" width="11" height="11" rx="2" '
                         f'fill="{color}"><title>{day["date"]}: {day["contributionCount"]}</title></rect>')
    write_svg('contributions', theme, len(weeks)*14 - 3, 95, title, '\n'.join(tiles))


def project_name(item):
    path = item['repository']['nameWithOwner']
    return html.escape(PROJECTS.get(path, path.split('/')[-1]))


def render_records(groups):
    sections = ['[← 返回主页](https://github.com/taekchef)', '## 近期改动']
    for group in groups:
        lead = group[0]
        sections.append(f'### {day(lead)}　{project_name(lead)}')
        for item in group:
            time = moment(item).astimezone(BEIJING).strftime('%H:%M')
            ref = item['url'].rsplit('/', 1)[1]
            label = '#' + ref if item.get('mergedAt') else ref[:7]
            title = html.escape(' '.join(item['title'].split()))
            sections.append(f'<p><samp>{time}</samp>　<a href="{item["url"]}">{label}</a>　{title}</p>')
    return '\n\n'.join(sections) + '\n'


def main():
    snapshot = refresh() if '--refresh' in sys.argv else json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    source = json.loads((ROOT / 'scripts/flower-specimen.json').read_text(encoding='utf-8'))
    specimens = {s['species']: s for s in source['specimens']}
    calendar = snapshot['data']['user']['contributionsCollection']['contributionCalendar']
    readme = ROOT / 'README.md'
    before, after = readme.read_text(encoding='utf-8').split('<!-- activity:start -->')
    _, after = after.split('<!-- activity:end -->')
    changes, graphics = render_updates(snapshot, PROJECTS)
    write_updates(ASSETS, graphics)
    (ROOT / 'activity.md').write_text(render_records(snapshot['activity']), encoding='utf-8')
    draw_garden(specimens)
    for theme in ('light', 'dark'):
        draw_calendar(theme, calendar)
    readme.write_text(before + '<!-- activity:start -->\n' + changes + '\n<!-- activity:end -->' + after, encoding='utf-8')
    if '--refresh' in sys.argv:
        SNAPSHOT.write_text(json.dumps(snapshot, ensure_ascii=False), encoding='utf-8')
    print('Built Flower Harness artwork, activity and contribution calendar.')


if __name__ == '__main__':
    main()
