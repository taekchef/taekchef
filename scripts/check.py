import json,re,xml.etree.ElementTree as ET
from pathlib import Path
p=Path(__file__).resolve().parents[1];md=(p/'README.md').read_text()
paths=re.findall(r'(?:src|srcset)="([^"]+)"',md)
assert len(paths)==9
for src in paths:
 f=p/src;assert f.is_file(),src
 if f.suffix=='.svg':
  root=ET.parse(f).getroot();raw=f.read_text()
  assert '<script' not in raw and 'foreignObject' not in raw
  assert 'prefers-reduced-motion' in raw and root.attrib['viewBox']
 elif f.suffix=='.png':assert f.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
 elif f.suffix=='.webp':assert f.read_bytes()[:4]==b'RIFF'
snapshot=json.loads((p/'scripts/github.json').read_text());data=snapshot['data']
known={v['url'] for k,v in data.items() if k.startswith('p')}
activity=snapshot['activity'];assert activity
for item in activity:
 assert item['author']['login']=='taekchef' and item['mergedAt']
 assert not item['repository']['isPrivate']
 assert 'https://github.com/'+item['repository']['nameWithOwner'] in known
 assert item['url'] in md
known.update(item['url'] for item in activity)
assert all(link in known for link in re.findall(r'https://github.com/[^\s"\)]+',md))
for rejected in ['你好，我是','产品经理','做过的一些东西','codex-code-zh-cn','AionUI-CSS','weibei-english-font','神兽','鸣潮','<table>','DSH-better-sidebar','Better Sidebar']:
 assert rejected not in md,rejected
for required in ['### Flower Harness','### [weibei]','### DSH 插件','**[GenUI]','**[Annotation]']:
 assert required in md,required
assert md.index('### [weibei]')<md.index('### Flower Harness')<md.index('### DSH 插件')
spec=json.loads((p/'scripts/flower-specimen.json').read_text())
assert spec['seed']=='public-profile-specimen'
assert len(spec['specimens'])==3 and all(len(s['cells'])>50 for s in spec['specimens'])
days=[d for w in data['user']['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]
ns={'s':'http://www.w3.org/2000/svg'}
for theme in ('light','dark'):
 root=ET.parse(p/f'assets/contributions-{theme}.svg').getroot()
 cells=[r for r in root.findall('s:rect',ns) if r.find('s:title',ns) is not None]
 assert len(cells)==len(days)
 for cell,d in zip(cells,days):assert cell.find('s:title',ns).text==f'{d["date"]}: {d["contributionCount"]}'
print('PASS: real media, native text hierarchy, author-verified merged activity, synthetic flower specimens and accurate contribution data.')
