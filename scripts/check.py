import json,re,xml.etree.ElementTree as ET
from pathlib import Path
p=Path(__file__).resolve().parents[1]
md=(p/'README.md').read_text()
paths=re.findall(r'(?:src|srcset)="([^"]+)"',md)
assert len(paths)==18
for src in paths:
 root=ET.parse(p/src).getroot(); raw=(p/src).read_text()
 assert '<script' not in raw and 'foreignObject' not in raw
 assert 'prefers-reduced-motion' in raw
 assert root.attrib['viewBox']
data=json.loads((p/'scripts/github.json').read_text())['data']
known={v['url'] for k,v in data.items() if k.startswith('p')}
links=re.findall(r'https://github.com/[^\s"\)]+',md)
assert all(link in known for link in links)
for rejected in ['你好，我是','产品经理','做过的一些东西','codex-code-zh-cn','AionUI-CSS','weibei-english-font','神兽','鸣潮','<table>','DSH-better-sidebar','Better Sidebar']:
 assert rejected not in md,rejected
for required in ['Flower Harness','WroughtMind/weibei','omdsh-dev/dsh-genui','omdsh-dev/dsh-annotation']:
 assert required in md,required
assert 'WroughtMind/weibei' in md.split('### 最近在折腾')[1]
days=[d for w in data['user']['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]
ns={'s':'http://www.w3.org/2000/svg'}
for theme in ('light','dark'):
 root=ET.parse(p/f'assets/contributions-{theme}.svg').getroot()
 cells=[r for r in root.findall('s:rect',ns) if r.find('s:title',ns) is not None]
 assert len(cells)==len(days)
 for cell,d in zip(cells,days): assert cell.find('s:title',ns).text==f'{d["date"]}: {d["contributionCount"]}'
print('PASS: theme assets, public links, rejected content removed, organization projects and activity included, real contributions.')
