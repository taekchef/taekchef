"""Build GitHub-compatible animated SVGs and README. Python standard library only."""
import json, html, re, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
PROJECTS = [
('WroughtMind/weibei','weibei','阅读、对话、笔记，在同一个窗口。','read'),
('omdsh-dev/dsh-genui','DSH / GenUI','让 AI 回复长出可以操作的界面。','genui'),
('omdsh-dev/dsh-annotation','DSH / Annotation','选中文字，带着批注继续对话。','annotation'),
('omdsh-dev/DSH-better-sidebar','DSH / Better Sidebar','文件、终端、Git 与子代理的侧边工作区。','sidebar'),
('taekchef/claude-code-zh-cn','Claude Code · 中文','Claude Code 简体中文本地化。','terminal'),
('taekchef/cleaver','Cleaver','从产品里拆出可执行的提示词。','cleave'),
('taekchef/agent-nocturne','Agent Nocturne','用 MacBook 键盘背光感知助手的工作状态。','keys')]
QUERY = 'query { user(login:"taekchef") { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { contributionCount date color } } } } } '+ ' '.join(f'p{i}: repository(owner:"{path.split("/")[0]}",name:"{path.split("/")[1]}") {{ nameWithOwner description url pushedAt isPrivate }}' for i,(path,*_) in enumerate(PROJECTS))+' }'
if '--refresh' in sys.argv:
    parsed=json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+QUERY],text=True))
    if parsed.get('errors'): raise ValueError(parsed['errors'])
    if any(parsed['data'][f'p{i}']['isPrivate'] for i in range(len(PROJECTS))): raise ValueError('Only public repositories may appear')
    (ROOT/'scripts/github.json').write_text(json.dumps(parsed,ensure_ascii=False))
data=json.loads((ROOT/'scripts/github.json').read_text())['data']
u=data['user']
def text(x,y,s,size=16,fill='var(--ink)',extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{html.escape(str(s))}</text>'
def rect(x,y,w,h,fill,rx=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def svg(name,w,h,body):
    for theme,ink,muted,paper,accent in [('light','#24292f','#57606a','#f6f8fa','#c25b3b'),('dark','#e6edf3','#9198a1','#161b22','#ee9873')]:
        (ROOT/'assets'/f'{name}-{theme}.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{html.escape(name)}</title><style>
        :root{{--ink:{ink};--muted:{muted};--paper:{paper};--accent:{accent}}}text{{font-family:ui-monospace,SFMono-Regular,Consolas,'PingFang SC',monospace}}.pulse{{animation:pulse 5s ease-in-out infinite}}.move{{animation:move 5s ease-in-out infinite}}.scan{{animation:scan 7s ease-in-out infinite}}.type{{animation:type 7s steps(14,end) infinite}}@keyframes scan{{50%{{transform:translateY(22px)}}}}@keyframes type{{0%,15%{{opacity:.25}}40%,85%{{opacity:1}}}}@keyframes pulse{{50%{{opacity:.28}}}}@keyframes move{{50%{{transform:translateX(6px)}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>''')
def picture(name,alt,width):
    return f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg"><img src="assets/{name}-light.svg" width="{width}" alt="{html.escape(alt,quote=True)}"></picture>'
# A personal signature, not a biography or sales headline.
b=text(8,24,'taekchef',15,extra='letter-spacing="3"')
b+=text(8,84,'gaming,',54,extra='font-weight="700" letter-spacing="-2"')
b+=text(8,143,'token wasting.',54,extra='font-weight="700" letter-spacing="-2"')
b+=rect(482,106,11,39,'var(--accent)',extra='class="pulse"')
# Token stream: deliberate visual motif, not fabricated activity data.
for row in range(5):
    for col in range(8):
        opacity=.12+((row*7+col*3)%8)/11
        b+=rect(586+col*24,39+row*22,14,12,'var(--accent)',2,f'opacity="{opacity}" class="pulse" style="animation-delay:-{(row+col)*.31}s"')
b+='<path d="M8 177H790" stroke="var(--muted)" stroke-opacity=".25"/>'
svg('hello',800,190,b)
for i,(path,title,desc,kind) in enumerate(PROJECTS):
    b=text(8,34,f'{i+1 if i==0 else i+2:02}',12,'var(--muted)')+text(47,40,title,25,extra='font-weight="600"')+text(47,70,desc,15,'var(--muted)')
    b+=text(770,49,'↗',23,'var(--accent)')
    art=''
    if kind=='read':
        for j in range(3):
            art+=rect(j*47,5,40,53,'var(--paper)',2,'stroke="var(--muted)" stroke-width=".6"')
            for k in range(4): art+=rect(j*47+7,15+k*9,26-(k%2)*8,2,'var(--muted)',1)
        art+=rect(6,22,27,8,'var(--accent)',extra='opacity=".25" class="scan"')
    elif kind=='genui':
        art+=rect(0,5,138,55,'var(--paper)',3)
        for j,h in enumerate([16,29,22,38,31]): art+=rect(10+j*18,54-h,11,h,'var(--accent)',2,f'class="pulse" style="animation-delay:-{j*.3}s"')
        art+=rect(107,17,22,32,'var(--muted)',3)
    elif kind=='annotation':
        art+=text(0,25,'read. select. ask.',12,'var(--muted)')+rect(36,10,43,20,'var(--accent)',2,'opacity=".2" class="pulse"')
        art+='<path d="M56 30V46H120" fill="none" stroke="var(--accent)"/>'+text(66,62,'+ note',12)
    elif kind=='sidebar':
        art+=rect(0,7,138,50,'var(--paper)',3,'stroke="var(--muted)" stroke-width=".6"')+rect(6,13,29,38,'var(--accent)',2,'opacity=".3"')
        art+=text(45,30,'files / git',11,'var(--muted)')+text(45,46,'> _',12,'var(--accent)', 'class="type"')
    elif kind=='terminal':
        art+=rect(0,7,138,50,'var(--paper)',3)+text(10,27,'> claude',12,'var(--muted)')+text(10,47,'你好，世界。',13)+rect(110,35,5,13,'var(--accent)',extra='class="pulse"')
    elif kind=='cleave':
        for j in range(3): art+=f'<g class="move" style="animation-delay:-{j*.7}s">'+rect(4+j*37,6+j*12,55,25,'var(--paper)',2,'stroke="var(--muted)" stroke-width=".6"')+text(11+j*37,23+j*12,['想法','拆解','提示'][j],10)+'</g>'
    else:
        for row in range(3):
            for col in range(9): art+=rect(col*16,10+row*16,11,10,'var(--accent)',2,f'class="pulse" style="animation-delay:-{col*.25}s"')
    b+='<g transform="translate(597 12)">'+art+'</g><path d="M47 99H790" stroke="var(--muted)" stroke-opacity=".15"/>'
    svg(path.split('/')[-1],800,104,b)
# Flower is a user-authorized local project showcase, not a public repository link.
b=text(8,34,'02',12,'var(--muted)')+text(47,40,'Flower Harness',25,extra='font-weight="600"')+text(47,70,'一朵按真实日期生长的 ASCII 花。',15,'var(--muted)')
b+=text(47,94,'本地项目',11,'var(--muted)')
for j,line in enumerate(['  .-.-.',' (  @  )','  `-|-´','  \u005c | /','   \u005c|/','    |']):
    b+=text(634,18+j*14,line,15,'var(--accent)','xml:space="preserve" class="pulse"')
b+='<path d="M47 112H790" stroke="var(--muted)" stroke-opacity=".15"/>'
svg('flower-harness',800,118,b)
cal=u['contributionsCollection']['contributionCalendar']; weeks=cal['weeks']; days=[d for w in weeks for d in w['contributionDays']]
b=text(8,20,f"{days[0]['date']} — {days[-1]['date']}  /  {cal['totalContributions']:,} 次贡献",13,'var(--muted)')
for x,w in enumerate(weeks):
    for y,d in enumerate(w['contributionDays']):
        color=d['color'] if d['contributionCount'] else 'var(--paper)'
        b+=f'<rect x="{8+x*14}" y="{36+y*14}" width="10" height="10" rx="2" fill="{color}"><title>{d["date"]}: {d["contributionCount"]}</title></rect>'
svg('contributions',800,142,b)
repos=sorted([data[f'p{i}'] for i in range(len(PROJECTS))],key=lambda r:r['pushedAt'],reverse=True)[:4]
md=picture('hello','taekchef · gaming, token wasting',800)+'\n\n'
for path,title,desc,kind in PROJECTS:
    md+=f'<a href="https://github.com/{path}">'+picture(path.split('/')[-1],title+'：'+desc,800)+'</a><br>\n'
    if path=='WroughtMind/weibei': md+=picture('flower-harness','Flower Harness：一朵按真实日期生长的 ASCII 花。本地项目。',800)+'<br>\n'
md+='\n### 最近在折腾\n\n'
for r in repos: md+=f'- `{r["pushedAt"][:10]}` · [{r["nameWithOwner"]}]({r["url"]})\n'
md+='\n<details>\n<summary>这一年的贡献记录</summary>\n\n'+picture('contributions','过去一年真实贡献记录，每日更新',800)+'\n\n</details>\n'
(ROOT/'README.md').write_text(md)
print('Built curated profile with organization projects and theme-aware animation.')
