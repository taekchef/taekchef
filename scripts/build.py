"""Build GitHub-compatible animated SVGs and README. Python standard library only."""
import json, html, re, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query { user(login:"taekchef") { login name avatarUrl contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { contributionCount date color } } } } repositories(first:50,privacy:PUBLIC,ownerAffiliations:OWNER,orderBy:{field:PUSHED_AT,direction:DESC}) { nodes { name description url pushedAt isFork stargazerCount } } } }'''
if '--refresh' in sys.argv:
    fresh = subprocess.check_output(['gh','api','graphql','-f','query='+QUERY], text=True)
    parsed = json.loads(fresh)
    if parsed.get('errors') or not parsed.get('data',{}).get('user'): raise ValueError('GitHub response invalid')
    (ROOT/'scripts/github.json').write_text(fresh)
u = json.loads((ROOT/'scripts/github.json').read_text())['data']['user']
def text(x,y,s,size=16,fill='var(--ink)',extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{html.escape(str(s))}</text>'
def rect(x,y,w,h,fill,rx=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def svg(name,w,h,body):
    for theme,ink,muted,paper,accent in [('light','#24292f','#57606a','#f6f8fa','#63844c'),('dark','#e6edf3','#9198a1','#161b22','#a0bf83')]:
        (ROOT/'assets'/f'{name}-{theme}.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{html.escape(name)}</title><style>
        :root{{--ink:{ink};--muted:{muted};--paper:{paper};--accent:{accent}}}text{{font-family:ui-monospace,SFMono-Regular,Consolas,'PingFang SC',monospace}}.pulse{{animation:pulse 5s ease-in-out infinite}}.move{{animation:move 5s ease-in-out infinite}}@keyframes pulse{{50%{{opacity:.28}}}}@keyframes move{{50%{{transform:translateX(6px)}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>''')
def picture(name,alt,width):
    return f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg"><img src="assets/{name}-light.svg" width="{width}" alt="{html.escape(alt,quote=True)}"></picture>'
projects=[
('claude-code-zh-cn','Claude Code 汉化','让日常使用少一道语言门槛。','terminal'),
('codex-code-zh-cn','Codex 汉化','命令行翻译与桌面中文覆盖。','codex'),
('cleaver','产品拆解工具','从产品里拆出可执行的提示词。','cleave'),
('AionUI-CSS-Theme-Generator','AionUI 主题生成','把风格描述变成界面主题。','theme'),
('agent-nocturne','键盘夜曲','用 MacBook 键盘背光感知助手的工作状态。','keys'),
('weibei-english-font','英文字体实验','探索魏碑风骨与英文字形。','type')]
# Compact moving signature; surrounding identity and descriptions remain native text.
b='<circle cx="8" cy="15" r="4" fill="var(--accent)" class="pulse"/>'+text(23,20,'gaming, token wasting',14,'var(--muted)')
svg('hello',400,32,b)
for repo,title,desc,kind in projects:
    b=''
    if kind in ('terminal','codex'):
        b+=rect(5,7,150,54,'var(--paper)',5)+text(17,29,'> '+('claude' if kind=='terminal' else 'codex'),12,'var(--muted)')+text(17,49,'你好，世界。',13)+rect(117,37,6,13,'var(--accent)',extra='class="pulse"')
    elif kind=='cleave':
        for j in range(3):
            b+=f'<g class="move" style="animation-delay:-{j*.7}s">'+rect(18+j*36,12+j*9,52,24,'var(--paper)',2, 'stroke="var(--muted)" stroke-width=".7"')+text(25+j*36,28+j*9,['想法','拆解','提示'][j],10)+'</g>'
    elif kind=='theme':
        for j in range(3):
            b+=rect(13+j*48,12,38,46,'var(--paper)',3,'stroke="var(--muted)" stroke-width=".7"')+rect(18+j*48,18,28,5,'var(--accent)',1,f'class="pulse" style="animation-delay:-{j}s"')+rect(18+j*48,29,8,23,'var(--muted)',1)+rect(31+j*48,29,15,10,'var(--accent)',1)
    elif kind=='keys':
        for row in range(3):
            for col in range(9):
                b+=rect(9+col*16,12+row*16,12,11,'var(--accent)',2,f'class="pulse" style="animation-delay:-{col*.25}s"')
    else:
        b+=text(16,45,'A / a',32)+text(106,44,'字',23,'var(--accent)')+'<path d="M15 53H146" stroke="var(--muted)" stroke-dasharray="2 4"/>'
    svg(repo,164,70,b)
cal=u['contributionsCollection']['contributionCalendar']; weeks=cal['weeks']; days=[d for w in weeks for d in w['contributionDays']]
b=text(8,20,f"{days[0]['date']} — {days[-1]['date']}  /  {cal['totalContributions']:,} 次贡献",13,'var(--muted)')
for x,w in enumerate(weeks):
    for y,d in enumerate(w['contributionDays']):
        color=d['color'] if d['contributionCount'] else 'var(--paper)'
        b+=f'<rect x="{8+x*14}" y="{36+y*14}" width="10" height="10" rx="2" fill="{color}"><title>{d["date"]}: {d["contributionCount"]}</title></rect>'
svg('contributions',800,142,b)
repos=[r for r in u['repositories']['nodes'] if not r['isFork'] and r['name']!='taekchef'][:3]
md='# 你好，我是 changfenhuang。\n\n产品经理，也亲手做产品。\n\n'+picture('hello','gaming, token wasting',400)+'\n\n'
md+='## 做过的一些东西\n\n<table>\n'
for repo,title,desc,kind in projects:
    md+=f'<tr><td width="72%"><a href="https://github.com/taekchef/{repo}"><b>{title}</b></a><br>{desc}</td><td align="center">'+f'<a href="https://github.com/taekchef/{repo}">'+picture(repo,title+' · 动态示意',164)+'</a></td></tr>\n'
md+='</table>\n\n## 最近在折腾\n\n'
for r in repos:
    md+=f'- `{r["pushedAt"][:10]}` · [{r["name"]}]({r["url"]}) · 公开代码更新\n'
md+='\n<details>\n<summary>这一年的贡献记录</summary>\n\n'+picture('contributions','过去一年真实贡献记录，每日更新',800)+'\n\n数据来自 GitHub，每日更新。下方原生贡献图可查看具体日期。\n\n</details>\n\n<details>\n<summary>还有两个不太一样的实验</summary>\n\n[神兽人格小测](https://github.com/taekchef/shenshou-ti) · [鸣潮风格汉化](https://github.com/taekchef/claude-code-wuwa)\n\n</details>\n'
(ROOT/'README.md').write_text(md)
print('Built native GitHub README and 16 light/dark animated SVGs.')
