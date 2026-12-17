"""Check local assets, link destinations and the source of the profile data."""
from base64 import b64decode
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from build import PROJECTS, render_records
from activity_view import MARKS, render_updates, image, PALETTES
from logos import SIZE
from activity import grouped
from brief import CHINESE, daily_caption

root = Path(__file__).resolve().parents[1]
md = (root / 'README.md').read_text(encoding='utf-8')
flower_page = (root / 'flower-harness.md').read_text(encoding='utf-8')
snapshot = json.loads((root / 'scripts/github.json').read_text(encoding='utf-8'))
data = snapshot['data']
namespace = {'svg': 'http://www.w3.org/2000/svg'}

refs = re.findall(r'(?:src|srcset)="([^"]+)"', md + flower_page)
paths = {ref.split('#')[0] for ref in refs}
for ref in refs:
    if '#still' in ref:
        svg = ET.parse(root / ref.split('#')[0]).getroot()
        assert svg.get('id') == 'still' and ':target' in svg.findtext('svg:style', namespaces=namespace)
assert paths == {f'assets/{f.name}' for f in (root / 'assets').iterdir() if f.is_file() and not f.name.startswith('.')}
for tag in re.findall(r'<img\b[^>]*>', md + flower_page):
    assert re.search(r'alt="[^"]+"', tag), tag
for src in paths:
    path = root / src
    if path.suffix == '.svg':
        svg = ET.parse(path).getroot()
        assert svg.findtext('svg:title', namespaces=namespace), src
        for node in svg.iter():
            assert node.tag.split('}')[-1] not in ('script', 'foreignObject')
            for key, value in node.attrib.items():
                if key.endswith('href'):
                    assert value.startswith(('#', 'data:image/webp;base64,', 'data:image/png;base64,')), src
    elif path.suffix == '.png':
        assert path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
    elif path.suffix == '.webp':
        signature = path.read_bytes()[:12]
        assert signature[:4] == b'RIFF' and signature[8:] == b'WEBP'
    else:
        raise AssertionError(src)

public = {item['url'] for key, item in data.items() if key.startswith('p') and not item['isPrivate']}
assert public == {f'https://github.com/{repo}' for repo in PROJECTS}
groups = snapshot['activity']
entries = [item for group in groups for item in group]
assert entries and groups == grouped(entries)
repos = {entry['repository']['nameWithOwner'] for entry in entries}
for repo, variants in snapshot.get('logos', {}).items():
    assert repo in repos and repo not in MARKS
    assert variants and set(variants) <= {'dark', 'light', 'default'}
    for icon in variants.values():
        data_png = b64decode(icon['png'], validate=True)
        assert icon['path'] and data_png.startswith(b'\x89PNG\r\n\x1a\n')
        assert all(0 < int.from_bytes(data_png[i:i+4], 'big') <= SIZE for i in (16, 20))
records = (root / 'activity.md').read_text(encoding='utf-8')
assert records == render_records(groups)
for change in entries:
    assert CHINESE.search(change['summary']) and '\n' not in change['summary']
    assert records.count(f'href="{change["url"]}"') == 1
changes, graphics = render_updates(snapshot, PROJECTS)
assert md.split('<!-- activity:start -->')[1].split('<!-- activity:end -->')[0].strip() == changes
for name, args in graphics.items():
    for theme in PALETTES:
        assert (root / f'assets/{name}-{theme}.svg').read_text(encoding='utf-8') == image(theme, *args)
sites = {
    'https://github.com/WroughtMind/creditia': 'https://wroughtmind.github.io/creditia/',
    'https://github.com/WroughtMind/wroughtmind.github.io': 'https://wroughtmind.github.io/',
}
destinations = {sites.get(url, url) for url in public}
allowed = destinations | {daily_caption(group)[0]['url'] for group in groups} | {'https://github.com/taekchef'}
links = set(re.findall(r'href="(https?://[^"]+)"|\]\((https?://[^)]+)\)', md + flower_page))
links = {a or b for a, b in links}
assert links == allowed, links ^ allowed
featured, recent = md.split('<!-- activity:start -->', 1)
assert featured.count('href="./flower-harness.md"') == 1
assert featured.count('<a href=') == featured.count('<img ') - 1 == len(destinations) + 1
for url in destinations:
    assert featured.count(f'href="{url}"') == 1, url
assert 'contributions-dark.svg' in recent and 'contributions-light.svg' in recent
assert recent.count('src="assets/update-') == len(groups)
assert recent.count('href="./activity.md"') == 1
assert all(recent.count(f'href="{daily_caption(group)[0]["url"]}"') == 1 for group in groups)
assert all(tag not in md for tag in ('<details', '<summary', '项目介绍与截图'))
assert all(url not in featured for url in ('/dsh-annotation', '/cleaver', '/agent-nocturne'))

spec = json.loads((root / 'scripts/flower-specimen.json').read_text(encoding='utf-8'))
assert spec['seed'] == 'public-profile-specimen'
garden = root / 'assets/flower.svg'
assert 'prefers-reduced-motion' in garden.read_text(encoding='utf-8')
groups = ET.parse(garden).findall('.//svg:g[@class="stem"]', namespace)
flowers = {s['species']: s['cells'] for s in spec['specimens']}
assert len(groups) == len(flowers)
for group, species in zip(groups, ['daisy', 'cosmos', 'iris']):
    assert [node.text for node in group] == [c['ch'] for c in flowers[species]]
    plate = ET.parse(root / f'assets/flower-{species}.svg')
    assert [node.text for node in plate.findall('.//svg:g[@class="stem"]/svg:text', namespace)] == [c['ch'] for c in flowers[species]]
days = [d for w in data['user']['contributionsCollection']['contributionCalendar']['weeks']
        for d in w['contributionDays']]
for theme in ('light', 'dark'):
    calendar = ET.parse(root / f'assets/contributions-{theme}.svg')
    cells = calendar.findall('svg:rect/svg:title', namespace)
    assert [cell.text for cell in cells] == [f'{d["date"]}: {d["contributionCount"]}' for d in days]
print(f'OK · {len(public)} public projects · {len(paths)} assets · {len(days)} contribution days · {len(groups)} flower specimens')
