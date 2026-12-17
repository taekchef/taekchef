"""Short Chinese captions. No title or repository data leaves the runner."""
from functools import lru_cache
import hashlib
import io
import re
import urllib.request
from zipfile import ZipFile

MODEL = 'https://argos-net.com/v1/translate-en_zh-1_9.argosmodel'
SHA256 = '433e7c4f034d87fbe2353161e05f18646d7999452f801a4e1f0378522b9850ab'
CHINESE = re.compile(r'[一-鿿]')
PREFIX = re.compile(r'^(feat|fix|perf|docs?|refactor|test|build|chore|ci|release|style|polish|revert|hotfix)'
                    r'(?:\([^)]*\))?!?\s*[:：]\s*', re.I)
VERSION = re.compile(r'^(?:(?:准备)?发布\s*)?(?:[\w.-]+\s+)?(v?\d+\.\d+(?:\.\d+)*(?:-[\w.-]+)?)'
                     r'(?:\s*[,，:：—–-]\s*|\s+|$)', re.I)


@lru_cache(maxsize=1)
def translator():
    # Load only the tokenizer and translation data from the pinned OPUS-MT archive.
    import ctranslate2
    import sentencepiece
    with urllib.request.urlopen(MODEL, timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Unexpected English-to-Chinese model checksum')
    with ZipFile(io.BytesIO(data)) as archive:
        root = 'translate-en_zh-1_9/'
        tokenizer = sentencepiece.SentencePieceProcessor(model_proto=archive.read(root + 'sentencepiece.model'))
        files = {name: archive.read(root + 'model/' + name)
                 for name in ('config.json', 'model.bin', 'shared_vocabulary.json')}
    return tokenizer, ctranslate2.Translator('model', files=files, device='cpu')


def translate(phrase):
    # Distinguish UI terminology from ordinary senses such as a paper scroll,
    # a musical note, or the header of a document.
    words = phrase.lower().split()
    if words and ('inscription' in words or 'lettering' in words):
        if words[0] == 'link':
            return '为题字添加链接'
        if words[0] == 'restore':
            return '恢复原有题字'
        if 'smaller' in words:
            return '缩小题字'
        if 'cursive' in words:
            return '调整题字书体'
    if 'header' in words:
        if 'logo' in words and words[0] in ('bring', 'move', 'add'):
            return '将标志放入页头'
        if 'on scroll' in phrase.lower() and words[0] in ('show', 'reveal'):
            return '滚动时显示' + ('悬浮' if 'floating' in words else '') + '页头'
    hover = re.match(r'^(.+?) (?:by .+? )?appear on hover\b', phrase, re.I)
    if hover:
        phrase = hover[1]
    tokenizer, engine = translator()
    tokens = tokenizer.encode(phrase, out_type=str)
    result = engine.translate_batch([tokens], beam_size=4)[0]
    text = ''.join(result.hypotheses[0]).replace('▁', ' ').strip()
    if 'Mermaid' in phrase:
        text = text.replace('美人鱼', 'Mermaid')
    if 'Swift' in phrase:
        text = text.replace('斯威夫特', 'Swift')
    if 'notes' in phrase.lower():
        text = text.replace('音符', '笔记')
    text = text.replace('暗模式', '深色模式').replace('赞助旗', '赞助横幅').replace('最小窗口', '最小化的窗口')
    text = text.replace('应用程序', '应用')
    text = re.sub(r'(?<=\d)\. +(?=\d)', '.', text)
    return '悬停时显示' + text if hover else text


def summarize(title):
    text = ' '.join(title.split()).strip(' `')
    text = re.sub(r'^(?:\[[^\]]+\]\s*)+', '', text)
    text = re.sub(r'\s*\(#\d+\)$', '', text)
    prefix = PREFIX.match(text)
    if prefix:
        text = text[prefix.end():]
    version = VERSION.match(text)
    if version and ((prefix and prefix[1].lower() == 'release') or '发布' in version[0] or version[1].startswith('v')):
        action = '准备发布' if text.startswith('准备') else '发布'
        text = text[version.end():] or action + ' ' + version[1]
        text = re.sub(r'^与\s+(.+?)\s*跨版本验收$', r'验证 \1 跨版本兼容性', text)
    # Prefer a complete first change over truncating a sentence at a character count.
    text = re.split(r'[，。；;]|,\s+|\s+(?:and|then)\s+(?=fix|improve|add|update|restore|remove|simplify|reduce|lighten)', text, 1, flags=re.I)[0]
    text = re.sub(r'^[A-Za-z0-9._-]+\s*[:：]\s*(?=[一-鿿])', '', text)
    text = re.split(r'[:：](?=\s*(?:one |跳过|包括|新增|优化|修复))', text, 1, flags=re.I)[0]
    if re.match(r'^[A-Za-z].+:\s*[一-鿿]', text):
        text = text.split(':', 1)[1].strip()
    if not CHINESE.search(text):
        text = translate(text)
        if not CHINESE.search(text) and re.fullmatch(r'[\w./+#_-]+', text):
            text = '更新 ' + text
    text = re.split(r'[，,。；;]', text, 1)[0].strip('。 .!！')
    text = re.sub(r'^添加对(.+)的支持$', r'支持\1', text)
    text = re.sub(r'^修(?:正|复)(?:[^的]+检查的)?(.+判断)$', r'修正\1', text)
    text = re.sub(r'^修复(.+)的问题$', r'修复\1', text)
    text = re.sub(r'^(?:在)?(.+时)修[复正]崩溃$', r'修复\1崩溃', text)
    if len(text) > 18:
        text = re.split(r'并(?:将|且|清理|修复|支持|优化)|(?<=刷新)和|(?<=不可见)和|、(?=[^、]*(?:提速|加速))', text, 1)[0]
        text = re.sub(r'^修复(.+时).+和(?:反复|重复)(.+)$', r'避免\1重复\2', text)
        text = re.sub(r'^(?:让|在)(.+)中(?=展示)', r'\1中', text)
    text = re.sub(r' +', ' ', text).strip()
    text = re.sub(r'(?<=[一-鿿])(?=[A-Za-z0-9])|(?<=[A-Za-z0-9])(?=[一-鿿])', ' ', text)
    if not CHINESE.search(text):
        raise ValueError('Could not generate a Chinese summary for a public change')
    return text


def daily_caption(group):
    """Return a representative source and a short caption for one project day."""
    if len(group) == 1:
        return group[0], group[0]['summary']

    # Prefer a release that already summarizes several changes. Avoid listing
    # successive version bumps or repeating the same subject twice.
    for item in group:
        summary = item['summary']
        if re.match(r'^(?:发布|release:)', item['title'], re.I) and re.search(r'和|与|、', summary):
            summary = re.sub(r'和[^、和]+、', '和', summary)
            return item, summary

    candidates = {}
    for item in group:
        text = item['summary']
        key = re.sub(r'\s*v?\d+(?:\.\d+)+$', '', text)
        candidates.setdefault(key, item)
    changes = list(candidates.values())
    if len(changes) == 1:
        return changes[0], changes[0]['summary']

    # Prefer a product change over workflow notes from the same project day.
    lead = min(changes, key=lambda i: (
        bool(re.search(r'\b(?:PR|CI|README)\b', i['summary'])),
        not i['summary'].startswith(('新增', '支持', '加入')),
    ))
    first = lead['summary']
    first = re.sub(r'^让(.+)整体重排$', r'重排\1', first)
    # A list of locations for the same UI control can be collapsed to the control.
    first = re.sub(r'^(调整|整理|精简|重排)[^，]+、[^，]+(菜单|按钮|工具栏|标签页)$', r'\1\2', first)
    extras = [p.removeprefix('并') for p in re.split(r'[，；]', lead['title'])[1:]]
    actions = [re.sub(r'设置里[的]?|设置中[的]?|(?<=区分)[一二三四五六七八九十\d]+组', '', part) for part in extras
               if part.startswith(('优化', '改进', '调整', '简化', '支持', '新增', '恢复', '区分'))]
    actions.extend(i['summary'] for i in changes if i is not lead)
    for other in actions:
        if other == first or other.startswith(('发布 ', '准备发布 ')):
            continue
        combined = first + '，' + other
        # Roughly one line after the date and project in a 308px phone README.
        if sum(1 if c.isascii() else 2 for c in combined) <= 29:
            return lead, combined
    return lead, first
