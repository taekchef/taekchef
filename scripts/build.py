"""Build GitHub-compatible animated SVGs and README. Python standard library only."""
import json, html, re, subprocess, sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parents[1]
PROJECTS = [
('WroughtMind/weibei','weibei','阅读、对话、笔记，在同一个窗口。','read'),
('omdsh-dev/dsh-genui','DSH / GenUI','让 AI 回复长出可以操作的界面。','genui'),
('omdsh-dev/dsh-annotation','DSH / Annotation','选中文字，带着批注继续对话。','annotation'),
('taekchef/claude-code-zh-cn','Claude Code · 中文','Claude Code 简体中文本地化。','terminal'),
('taekchef/cleaver','Cleaver','从产品里拆出可执行的提示词。','cleave'),
('taekchef/agent-nocturne','Agent Nocturne','用 MacBook 键盘背光感知助手的工作状态。','keys')]
QUERY = 'query { user(login:"taekchef") { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { contributionCount date color } } } } } '+ ' '.join(f'p{i}: repository(owner:"{path.split("/")[0]}",name:"{path.split("/")[1]}") {{ nameWithOwner description url pushedAt isPrivate }}' for i,(path,*_) in enumerate(PROJECTS))+' }'
ACTIVITY_QUERY = 'query { '+ ' '.join(f'a{i}: search(query:"repo:{path} author:taekchef is:pr is:merged sort:updated-desc",type:ISSUE,first:30) {{ nodes {{ ... on PullRequest {{ title url mergedAt author {{ login }} repository {{ nameWithOwner isPrivate }} }} }} }}' for i,(path,*_) in enumerate(PROJECTS))+' }'
if '--refresh' in sys.argv:
    parsed=json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+QUERY],text=True))
    activity=json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+ACTIVITY_QUERY],text=True))
    if parsed.get('errors') or activity.get('errors'): raise ValueError('GitHub refresh failed')
    if any(parsed['data'][f'p{i}']['isPrivate'] for i in range(len(PROJECTS))): raise ValueError('Only public repositories may appear')
    # ponytail: 30 recently updated merged PRs per curated repo; paginate if older resurfaced PRs crowd out recent merges.
    latest=[]
    for result in activity['data'].values():
        prs=[n for n in result['nodes'] if n.get('mergedAt') and n.get('author',{}).get('login')=='taekchef' and not n['repository']['isPrivate']]
        if prs: latest.append(max(prs,key=lambda n:n['mergedAt']))
    parsed['activity']=sorted(latest,key=lambda n:n['mergedAt'],reverse=True)[:4]
    (ROOT/'scripts/github.json').write_text(json.dumps(parsed,ensure_ascii=False))
snapshot=json.loads((ROOT/'scripts/github.json').read_text())
data=snapshot['data']
u=data['user']
def text(x,y,s,size=16,fill='var(--ink)',extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{html.escape(str(s))}</text>'
def rect(x,y,w,h,fill,rx=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def svg(name,w,h,body):
    for theme,ink,muted,paper,accent in [('light','#24292f','#57606a','#f6f8fa','#c25b3b'),('dark','#e6edf3','#9198a1','#161b22','#ee9873')]:
        (ROOT/'assets'/f'{name}-{theme}.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{html.escape(name)}</title><style>
        :root{{--ink:{ink};--muted:{muted};--paper:{paper};--accent:{accent}}}text{{font-family:ui-monospace,SFMono-Regular,Consolas,'PingFang SC',monospace}}.pulse{{animation:pulse 5s ease-in-out infinite}}.sway{{transform-box:fill-box;transform-origin:center bottom;animation:sway 8s ease-in-out infinite}}@keyframes sway{{0%,100%{{transform:rotate(-1deg)}}50%{{transform:rotate(1deg)}}}}.move{{animation:move 5s ease-in-out infinite}}.scan{{animation:scan 7s ease-in-out infinite}}.type{{animation:type 7s steps(14,end) infinite}}@keyframes scan{{50%{{transform:translateY(22px)}}}}@keyframes type{{0%,15%{{opacity:.25}}40%,85%{{opacity:1}}}}@keyframes pulse{{50%{{opacity:.28}}}}@keyframes move{{50%{{transform:translateX(6px)}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>''')
def picture(name,alt,width):
    return f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg"><img src="assets/{name}-light.svg" width="{width}" alt="{html.escape(alt,quote=True)}"></picture>'
# Flower's real renderer produced these display specimens; never read personal history.
specimens=json.loads((ROOT/'scripts/flower-specimen.json').read_text())['specimens']
def flower(spec,x,y,w,h,monochrome=False):
    cells=spec['cells'];left=min(c['x'] for c in cells);top=min(c['y'] for c in cells)
    sw=(max(c['x'] for c in cells)-left+2)*10;sh=(max(c['y'] for c in cells)-top+2)*18
    scale=min(w/sw,h/sh);out=f'<g transform="translate({x+(w-sw*scale)/2:.2f} {y:.2f}) scale({scale:.5f})"><g class="sway">'
    for c in cells:
        color='var(--accent)' if monochrome else 'rgb('+','.join(map(str,c['fg']))+')'
        out+=text((c['x']-left)*10,(c['y']-top)*18+17,c['ch'],17,color,'font-weight="700" font-family="Menlo,monospace"')
    return out+'</g></g>'
b=text(8,24,'taekchef',15,extra='letter-spacing="3"')+text(8,84,'gaming,',54,extra='font-weight="700" letter-spacing="-2"')+text(8,143,'token wasting.',54,extra='font-weight="700" letter-spacing="-2"')
b+=rect(482,106,11,39,'var(--accent)',extra='class="pulse"')
b+=flower(specimens[1],580,0,190,164,True)
b+='<path d="M8 177H790" stroke="var(--muted)" stroke-opacity=".2"/>'
svg('hello',800,190,b)
b=rect(0,0,800,292,'#121410',6)
for i,spec in enumerate(specimens):
    b+=flower(spec,25+i*260,12,230,242)
    b+=text(110+i*260,278,spec['species'],11,'#9b9e91','letter-spacing="2"')
svg('flower-garden',800,292,b)
cal=u['contributionsCollection']['contributionCalendar']; weeks=cal['weeks']; days=[d for w in weeks for d in w['contributionDays']]
b=text(8,20,f"{days[0]['date']} — {days[-1]['date']}  /  {cal['totalContributions']:,} 次贡献",13,'var(--muted)')
for x,w in enumerate(weeks):
    for y,d in enumerate(w['contributionDays']):
        color=d['color'] if d['contributionCount'] else 'var(--paper)'
        b+=f'<rect x="{8+x*14}" y="{36+y*14}" width="10" height="10" rx="2" fill="{color}"><title>{d["date"]}: {d["contributionCount"]}</title></rect>'
svg('contributions',800,142,b)
md=picture('hello','taekchef · gaming, token wasting · Flower 字符花',800)+'\n\n'
md+='''### [weibei](https://github.com/WroughtMind/weibei)
读、问、记，在同一个窗口。原生 macOS 阅读与笔记工作台。

<a href="https://github.com/WroughtMind/weibei"><img src="assets/weibei-workspace.webp" width="800" alt="weibei 真实界面：阅读、对话和笔记并排显示"></a>

### Flower Harness
一朵按真实日期生长的 ASCII 花。安静常驻，保留自己的生长经历。

'''
md+=picture('flower-garden','Flower Harness 实际渲染器生成的雏菊、波斯菊和鸢尾样株',800)+'\n\n<sub>本地项目 · 渲染样株，不是个人生长记录。</sub>\n\n'
md+='''### DSH 插件

<p><a href="https://github.com/omdsh-dev/dsh-genui"><img src="assets/dsh-showcase.png" width="49%" alt="GenUI 实际界面：回复中的布局与可操作组件"></a> <a href="https://github.com/omdsh-dev/dsh-annotation"><img src="assets/dsh-annotation-editor.png" width="49%" alt="Annotation 实际界面：选中文字后添加批注"></a></p>

**[GenUI](https://github.com/omdsh-dev/dsh-genui)** — 让 AI 回复长出可操作的界面。  
**[Annotation](https://github.com/omdsh-dev/dsh-annotation)** — 选中文字，带着批注继续对话。

---

[Claude Code · 中文](https://github.com/taekchef/claude-code-zh-cn) — 简体中文本地化。  
[Cleaver](https://github.com/taekchef/cleaver) — 把产品拆成可执行的提示词。  
[Agent Nocturne](https://github.com/taekchef/agent-nocturne) — 用键盘背光感知助手的工作状态。

### 最近在折腾

'''
for item in snapshot['activity']:
    title=item['title'].replace('\n',' ').replace('[','\\[').replace(']','\\]')
    date=datetime.fromisoformat(item['mergedAt'].replace('Z','+00:00')).astimezone(ZoneInfo('Asia/Shanghai')).date()
    md+=f'- `{date}` · [{title}]({item["url"]}) — {item["repository"]["nameWithOwner"].split("/")[-1]}\n'
md+='\n<details>\n<summary>这一年的贡献记录</summary>\n\n'+picture('contributions','过去一年真实贡献记录，每日更新',800)+'\n\n</details>\n'
(ROOT/'README.md').write_text(md)
print('Built native readable project hierarchy, real visuals and author-verified merged activity.')
