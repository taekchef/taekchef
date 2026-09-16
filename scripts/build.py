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
def text(x,y,s,size=16,fill='#272821',extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{html.escape(str(s))}</text>'
def rect(x,y,w,h,fill,rx=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'
def svg(name,w,h,body,bg='#f5f2e9'):
    out=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title"><title id="title">{html.escape(name)}</title><style>
    text{{font-family:ui-monospace,SFMono-Regular,Consolas,'PingFang SC','Microsoft YaHei',monospace}}.turn{{transform-box:fill-box;transform-origin:center;animation:spin 24s linear infinite}}.blink{{animation:blink 2s steps(2,end) infinite}}.breathe{{animation:breathe 4s ease-in-out infinite}}.drift{{animation:drift 5s ease-in-out infinite}}@keyframes spin{{to{{transform:rotate(360deg)}}}}@keyframes blink{{50%{{opacity:.15}}}}@keyframes breathe{{50%{{opacity:.3}}}}@keyframes drift{{50%{{transform:translateY(-7px)}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
    </style>{rect(0,0,w,h,bg)}{body}</svg>'''
    (ROOT/'assets'/f'{name}.svg').write_text(out)
# Intro: modest name, real intro, a playful terminal stamp; no giant hero.
body=text(30,34,'TAEKCHEF / PERSONAL LOG',12, '#737568', 'letter-spacing="2"')
body+=text(30,98,'你好，我是 changfenhuang。',30,extra='font-weight="600"')
body+=text(30,135,'产品经理，也亲手做产品。',18)
body+=text(30,174,'gaming, token wasting',15,'#65685b')+rect(241,161,9,16,'#e26942',extra='class="blink"')
body+='<g transform="translate(661 105)"><g class="turn" stroke="#e26942" stroke-width="9">'+''.join(f'<path d="M0 -42V42" transform="rotate({a})"/>' for a in [0,45,90,135])+'</g></g>'
body+=text(618,180,'still making.',12,'#737568')
body+='<path d="M29 201 Q220 198 397 202 T753 201" stroke="#d4d2c5" fill="none"/>'
svg('hello',800,224,body)
projects=[
('claude-code-zh-cn','中文，也很顺手。','Claude Code 简体中文本地化','terminal','#ede9de'),
('cleaver','拆开，才看得清。','把产品拆成可执行的提示词','cleave','#e7eddf'),
('agent-nocturne','工作状态，有了光。','AI 编程助手 × 键盘背光','keys','#232821'),
('codex-code-zh-cn','少一道语言门槛。','Codex 中文本地化','codex','#e5eaf0'),
('AionUI-CSS-Theme-Generator','给界面换个心情。','AionUI 主题生成技能','theme','#f0e5db'),
('weibei-english-font','字形，也可以实验。','魏碑风骨的英文字体','type','#e9e5d9')]
for i,(repo,title,desc,kind,bg) in enumerate(projects):
    dark=kind=='keys'; ink='#f0efdc' if dark else '#272821'; muted='#a9b0a2' if dark else '#737568'
    b=text(22,29,f'0{i+1} / {repo}',10,muted)+text(22,67,title,23,ink, 'font-weight="600"')
    if kind in ('terminal','codex'):
        b+=rect(24,93,342,114,'#292e29',4)+text(40,116,'~/ '+('claude' if kind=='terminal' else 'codex'),12,'#a8b6a0')
        b+=text(40,147,'> 让工具说人话。',19,'#eeeede')+text(40,180,'中文体验，持续打磨中',12,'#bdc9a6')+rect(219,168,7,14,'#dcb882',extra='class="blink"')
    elif kind=='cleave':
        for j,(s,y) in enumerate([('PRODUCT',112),('拆解 · 理解',151),('PROMPTS',190)]):
            b+=rect(80+j*18,y-20,224,29,['#d6dfca','#c2d0ad','#a8bc8b'][j],2, 'class="drift"' if j==1 else '')+text(95+j*18,y,s,14)
        b+='<path d="M47 97V192M40 105L47 97L54 105M40 184L47 192L54 184" stroke="#778d60" fill="none"/>'
    elif kind=='keys':
        for row in range(3):
            for col in range(10):
                b+=rect(29+col*33,row*30+101,27,23,'#3e493a',3)
                b+=rect(32+col*33,row*30+103,21,2,'#c2e897',1,f'class="breathe" style="animation-delay:-{(row+col)*.2}s"')
        b+=text(31,206,'a nocturne for your coding agent',10,muted)
    elif kind=='theme':
        for j,c in enumerate(['#ded8bc','#9daea1','#d29d8a']):
            b+=f'<g transform="translate({28+j*108} {100+j*7})"><g class="drift" style="animation-delay:-{j}s">'+rect(0,0,96,87,c,3)+rect(8,8,80,9,'#faf8ee',2)+rect(8,25,22,53,'#faf8ee',2)+rect(37,25,51,24,'#faf8ee',2)+rect(37,57,51,21,'#faf8ee',2)+'</g></g>'
    else:
        b+=text(28,167,'Aa Bb Cc',65,'#3b3a31','font-family="Georgia,serif"')
        b+='<path d="M25 183H366M25 115H366" stroke="#a9a392" stroke-dasharray="3 5"/>'+rect(282,104,2,79,'#d3613e',extra='class="blink"')
        b+=text(28,206,'LETTERFORM STUDIES',10,muted,'letter-spacing="3"')
    b+=text(22,247,desc,12,muted)+text(358,247,'↗',18,ink)
    svg(repo,390,269,b,bg)
# Accurate public activity, no inference about user's intentions.
repos=[r for r in u['repositories']['nodes'] if not r['isFork'] and r['name']!='taekchef'][:3]
cal=u['contributionsCollection']['contributionCalendar']; weeks=cal['weeks']
days=[d for w in weeks for d in w['contributionDays']]
b=text(28,34,'一年，慢慢积累。',19,extra='font-weight="600"')+text(28,58,f"{days[0]['date']} — {days[-1]['date']}  ·  {cal['totalContributions']:,} 次贡献",11,'#737568')
for x,w in enumerate(weeks):
    for y,d in enumerate(w['contributionDays']):
        b+=f'<rect x="{28+x*14}" y="{80+y*14}" width="10" height="10" rx="2" fill="{d["color"]}"><title>{d["date"]}: {d["contributionCount"]}</title></rect>'
b+=text(28,204,'数据来自 GitHub · 每日更新',11,'#737568')+text(569,204,'one day, one little square.',10,'#737568')
svg('contributions',800,228,b)
# Plain README links remain functional on GitHub.
md='''<img src="assets/hello.svg" width="100%" alt="你好，我是 changfenhuang。产品经理，也亲手做产品。gaming, token wasting" />

### 做过的一些东西

'''
for i in range(0,len(projects),2):
    md+='<p>\n'
    for repo,title,desc,*_ in projects[i:i+2]:
        md+=f'<a href="https://github.com/taekchef/{repo}"><img src="assets/{repo}.svg" width="49%" alt="{repo}：{desc}" /></a>\n'
    md+='</p>\n\n'
md+='### 最近在折腾\n\n'
for r in repos: md+=f'- `{r["pushedAt"][:10]}` · [{r["name"]}]({r["url"]}) · 更新了代码\n'
md+='\n<img src="assets/contributions.svg" width="100%" alt="过去一年的真实 GitHub 贡献热力图" />\n\n<details>\n<summary>还有一些不太一样的东西</summary>\n\n[神兽人格小测](https://github.com/taekchef/shenshou-ti) · [鸣潮风格汉化](https://github.com/taekchef/claude-code-wuwa)\n\n</details>\n'
(ROOT/'README.md').write_text(md)
# Preview shows the same image embedding as README, no added animation JavaScript.
preview=md.replace('### 做过的一些东西','<h3>做过的一些东西</h3>').replace('### 最近在折腾','<h3>最近在折腾</h3>')
preview=re.sub(r'^- `([^`]+)` · \[([^]]+)\]\(([^)]+)\) · 更新了代码$',r'<div class="update"><time>\1</time><a href="\3">\2 ↗</a><span>更新了代码</span></div>',preview,flags=re.M)
preview=re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',preview)
(ROOT/'preview.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><link rel="icon" href="data:,"><meta name="viewport" content="width=device-width,initial-scale=1"><title>taekchef · GitHub 主页预览</title><style>body{margin:0;background:#fff;color:#292c25;font:15px -apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif}main{max-width:850px;margin:32px auto;padding:24px;border:1px solid #d1d9e0;border-radius:6px}.label{font:12px monospace;color:#737b82;margin:0 0 24px}img{vertical-align:top;max-width:100%}h3{font-size:18px;font-weight:500;margin:30px 0 16px}p{display:flex;gap:12px;margin:12px 0}p a{width:50%}p img{width:100%}a{color:#326245;text-decoration:none}a:hover{text-decoration:underline}a:focus-visible{outline:2px solid #326245;outline-offset:3px}.update{display:flex;gap:25px;padding:10px 0;font-size:13px}.update time,.update span{color:#777}details{padding:20px 0}summary{cursor:pointer}details a{display:inline-block;margin-top:20px}@media(max-width:600px){main{margin:0;padding:12px;border:0}.update{gap:10px;font-size:11px}.update span{display:none}p{gap:6px}h3{margin-top:22px}}</style><main><div class="label">taekchef / README.md · 本地预览</div>'''+preview+'</main></html>')
print('Built 8 SVGs, README and preview from verified GitHub data.')
