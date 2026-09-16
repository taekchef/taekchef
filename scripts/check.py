"""Run: python3 scripts/check.py"""
import json,re,xml.etree.ElementTree as ET
from pathlib import Path
p=Path(__file__).resolve().parents[1]
md=(p/'README.md').read_text()
paths=re.findall(r'(?:src|srcset)="([^"]+)"',md)
assert len(paths)==16
for src in paths:
    root=ET.parse(p/src).getroot()
    raw=(p/src).read_text()
    assert '<script' not in raw and 'foreignObject' not in raw
    assert 'prefers-reduced-motion' in raw
    assert root.attrib['viewBox']
repos=json.loads((p/'scripts/github.json').read_text())['data']['user']['repositories']['nodes']
known={r['name'] for r in repos}
links=re.findall(r'https://github.com/taekchef/([^\s"\)]+)',md)
assert all(x in known for x in links),links
cal=json.loads((p/'scripts/github.json').read_text())['data']['user']['contributionsCollection']['contributionCalendar']
root=ET.parse(p/'assets/contributions-light.svg').getroot()
ns={'s':'http://www.w3.org/2000/svg'}
cells=[r for r in root.findall('s:rect',ns) if r.find('s:title',ns) is not None]
days=[d for w in cal['weeks'] for d in w['contributionDays']]
assert len(cells)==len(days)
for cell,d in zip(cells,days):
    assert cell.find('s:title',ns).text==f'{d["date"]}: {d["contributionCount"]}'
    assert cell.attrib['fill']==(d['color'] if d['contributionCount'] else 'var(--paper)')
    assert float(cell.attrib['x'])+10<=800
print(f'PASS: {len(paths)} SVGs; {len(links)} real repository links; {len(days)} daily contribution cells match GitHub.')
