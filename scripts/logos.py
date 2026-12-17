"""Look up project marks only for public repositories in the current activity feed."""
from base64 import b64decode, b64encode
from io import BytesIO
from pathlib import PurePosixPath
import re
import subprocess

from activity import api, verified

# The largest mark on the page is 22 CSS pixels. Store a 4x thumbnail.
SIZE = 88
SKIP_DIRS = {'vendor', 'node_modules', 'third_party', 'third-party', 'dependencies',
             'examples', 'demo', 'fixtures', 'tests', 'test', 'templates', 'screenshots',
             'badges', 'sponsors', 'partners', 'providers', 'integrations'}
PRIORITY = {'logomark': 0, 'brandmark': 0, 'logo': 1, 'appicon': 2, 'icon': 3,
            'appletouchicon': 4, 'androidchrome': 4, 'favicon': 5}
FORMATS = {'.svg', '.png', '.webp', '.jpg', '.jpeg', '.ico', '.icns'}


def candidates(tree, repo):
    """Rank likely marks, grouping light and dark versions of the same asset."""
    project = repo.split('/')[1].lower()
    for entry in tree:
        # Skip symlinks and large originals before spending bandwidth on a thumbnail.
        if entry['type'] != 'blob' or entry['mode'] == '120000' or not 0 < entry['size'] <= 4 * 1024**2:
            continue
        path = PurePosixPath(entry['path'].lower())
        if path.suffix not in FORMATS or SKIP_DIRS.intersection(path.parts[:-1]):
            continue
        stem = re.sub(r'[._ -]+', '-', path.stem)
        tone = 'default'
        for variant in ('dark', 'light'):
            if variant in stem.split('-'):
                tone = variant
                stem = '-'.join(s for s in stem.split('-') if s != variant)
                break
        scale = re.search(r'@(\d)x$', stem)
        if scale:
            stem = stem[:scale.start()]
        size = re.search(r'(?:^|-)(\d{2,4})(?:x\d{2,4})?$', stem)
        pixels = 0
        if size:
            pixels = int(size[1]) * (int(scale[1]) if scale else 1)
            stem = stem[:size.start()]
        for prefix in (project, project.rsplit('-', 1)[-1]):
            stem = stem.removeprefix(prefix + '-').removesuffix('-' + prefix)
        kind = stem.replace('-', '')
        if path.parent.name == 'appicon.appiconset' or path.suffix == '.icns':
            kind = 'appicon'
        elif stem == project and path.parent.name in ('assets', 'brand', 'images', 'logos', 'public', ''):
            kind = 'logo'
        if kind not in PRIORITY:
            continue
        # Prefer a vector or a size just above our target over a tiny favicon.
        score = (PRIORITY[kind], len(path.parts), path.suffix != '.svg',
                 0 < pixels < SIZE, abs((pixels or SIZE) - SIZE), entry['path'])
        yield score, (path.parent, kind), tone, entry


def thumbnail(data, is_svg):
    """Only locally encoded pixels may enter a generated README image."""
    from PIL import Image
    if is_svg:
        import resvg_py
        svg = data.decode('utf-8-sig')
        if re.search(r"""<!(?:DOCTYPE|ENTITY)|<(?:[\w.-]+:)?(?:script|image|foreignObject)\b|\bhref\s*=\s*['"](?!#)""", svg, re.I):
            raise ValueError('Non-standalone SVG')
        data = resvg_py.svg_to_bytes(svg_string=svg, width=SIZE, height=SIZE, skip_system_fonts=True)
    with Image.open(BytesIO(data), formats=('PNG', 'WEBP', 'JPEG', 'ICO', 'ICNS')) as src:
        if src.width * src.height > 4096**2 or max(src.size) > min(src.size) * 1.5:
            raise ValueError('Oversized image or wide wordmark')
        icon = src.convert('RGBA')
        icon.info.clear()
        icon.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
        if not icon.getbbox():
            raise ValueError('Empty image')
        out = BytesIO()
        icon.save(out, format='PNG')
        return b64encode(out.getvalue()).decode('ascii')


def repository_logos(repo):
    base = f'repos/{repo}/git'
    tree = api(f'{base}/trees/HEAD?recursive=1', timeout=15)
    result = {}
    chosen = None
    tried = set()
    for _, family, tone, entry in sorted(candidates(tree['tree'], repo)):
        if tone in result or (chosen and chosen != family):
            continue
        sha = entry['sha']
        if sha in tried or not re.fullmatch('[0-9a-f]{40}', sha):
            continue
        tried.add(sha)
        try:
            blob = api(f'{base}/blobs/{sha}', timeout=15)
        except (subprocess.SubprocessError, OSError, ValueError) as error:
            print(f'Cannot read {repo} icon ({type(error).__name__})')
            break
        try:
            png = thumbnail(b64decode(blob['content']), entry['path'].lower().endswith('.svg'))
        except Exception as error:
            # Decoder errors are format-specific. Try the next suitable asset.
            print(f'Skipping {repo} icon {sha[:7]} ({type(error).__name__})')
            continue
        chosen = family
        result[tone] = {'path': entry['path'], 'png': png}
        if 'dark' in result and 'light' in result:
            result.pop('default', None)
            break
    return result


def discover_logos(groups, curated):
    repos = {g[0]['repository']['nameWithOwner'] for g in groups if verified(g[0])}
    found = {}
    for repo in sorted(repos.difference(curated)):
        try:
            versions = repository_logos(repo)
        except (subprocess.SubprocessError, OSError, ValueError, KeyError) as error:
            print(f'Using the default icon for {repo} ({type(error).__name__})')
            continue
        if versions:
            found[repo] = versions
    return found
