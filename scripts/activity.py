"""Find the newest public changes authored by taekchef across GitHub."""
import json
import re
import subprocess
from datetime import datetime, timezone
from itertools import count
from zoneinfo import ZoneInfo

AUTHOR = 'taekchef'
ROWS = 4
BEIJING = ZoneInfo('Asia/Shanghai')
VERSION_NUMBER = r'v?\d+(?:\.\d+)+(?:[-+][a-z0-9.-]+)*'
VERSION_ONLY = re.compile(
    r'(?:(?:chore|build|ci)(?:\([^)]*\))?\s*[:：]\s*)?'
    r'(?:(?:bump|update|increment) version|version bump|(?:更新|升级|调整|同步)版本号?|'
    r'(?:'
    r'(?:准备发布|发布|更新|升级|同步|提升|调整版本号)\s*[\w./@+-]*?\s*(?:版本号?)?\s*(?:到|为|至)?\s*'
    r'|(?:bump|upgrade|update|release|prepare(?: release)?|publish|version)\s+'
    r'(?:[\w./@+-]+\s+)?(?:version\s+)?(?:from\s+' + VERSION_NUMBER + r'\s+)?(?:to\s+)?'
    r'|release(?:\([^)]*\))?\s*[:：]\s*(?:[\w./@+-]+\s+)?'
    r')?' + VERSION_NUMBER + r'(?:\s*版本)?)', re.I)


def version_only(title):
    # Match the whole title. Keep versioned releases with actual change notes.
    text = re.sub(r'\s*\(#\d+\)$', '', ' '.join(title.split())).strip(' `。.')
    if re.search(r'修复|修正|支持|适配|新增|兼容|优化', text):
        return False
    return VERSION_ONLY.fullmatch(text) is not None


def api(*args, timeout=None):
    return json.loads(subprocess.check_output(['gh', 'api', *args], text=True, timeout=timeout))


def graphql(query):
    result = api('graphql', '-f', 'query=' + query)
    if result.get('errors'):
        raise ValueError(result['errors'])
    return result['data']


def moment(item):
    value = item.get('mergedAt') or item['committedDate']
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def verified(item):
    repo = item['repository']
    path = repo['nameWithOwner']
    suffix = r'pull/[1-9]\d*' if item.get('mergedAt') else r'commit/[a-f0-9]{40}'
    return (repo['visibility'] == 'PUBLIC' and (item.get('author') or {}).get('login') == AUTHOR
            and re.fullmatch(r'[\w.-]+/[\w.-]+', path) is not None
            and re.fullmatch(r'https://github\.com/' + re.escape(path) + '/' + suffix, item['url']) is not None)


def day(item):
    return moment(item).astimezone(BEIJING).date()


def grouped(items):
    """Newest day/repository pairs first, with all members in time order."""
    unique = {}
    for item in items:
        if verified(item) and not version_only(item['title']):
            # The same commit can be present in several public forks.
            key = item['url'] if item.get('mergedAt') else item['url'].rsplit('/', 1)[1]
            unique.setdefault(key, item)
    groups = {}
    for item in sorted(unique.values(), key=lambda i: (moment(i), i['url']), reverse=True):
        key = (day(item), item['repository']['nameWithOwner'].casefold())
        groups.setdefault(key, []).append(item)
    return list(groups.values())[:ROWS]


def cutoff_time(items):
    # Include the entire last Beijing day, even if some commits on that day
    # predate the latest PR in the last row.
    groups = grouped(items)
    if len(groups) < ROWS:
        return None
    midnight = datetime.combine(day(groups[-1][0]), datetime.min.time(), BEIJING)
    return midnight.astimezone(timezone.utc)


def merged_pulls():
    # Updated order is not merge order. Older pages can only be skipped once
    # their update times precede the last merge we intend to show.
    cursor = None
    result = []
    while True:
        page = graphql(f'''query {{
          search(type: ISSUE, first: 100, after: {json.dumps(cursor)},
                 query: "is:public is:pr author:{AUTHOR} is:merged sort:updated-desc") {{
            nodes {{ ... on PullRequest {{
              title url mergedAt updatedAt author {{ login }} repository {{ nameWithOwner visibility }}
            }} }}
            pageInfo {{ hasNextPage endCursor }}
          }}
        }}''')['search']
        for pr in page['nodes']:
            if pr and pr.get('mergedAt'):
                result.append(pr)
        cutoff = cutoff_time(result)
        if not page['pageInfo']['hasNextPage'] or (cutoff and
                page['nodes'][-1]['updatedAt'] < cutoff.strftime('%Y-%m-%dT%H:%M:%SZ')):
            # A direct commit may promote another repository on the last day.
            # Retain that repository's PRs until both sources have been merged.
            return result
        cursor = page['pageInfo']['endCursor']


def recent_changes():
    result = merged_pulls()
    # GitHub commit search covers default branches. Check PR associations on
    # GitHub itself, including squash/rebase commits with no merge parents.
    query = f'author:{AUTHOR} is:public merge:false'
    cutoff = cutoff_time(result)
    if cutoff:
        query += ' committer-date:>=' + cutoff.strftime('%Y-%m-%dT%H:%M:%SZ')
    for number in count(1):
        page = api('-X', 'GET', 'search/commits', '-f', 'q=' + query,
                   '-f', 'sort=committer-date', '-f', 'order=desc', '-F', 'per_page=100', '-F', f'page={number}')
        if page['incomplete_results']:
            raise ValueError('Incomplete public commit search')
        if not page['items']:
            break
        ids = []
        for commit in page['items']:
            stamp = datetime.fromisoformat(commit['commit']['committer']['date'].replace('Z', '+00:00'))
            if cutoff and stamp < cutoff:
                break
            if (commit['repository']['private'] is False and (commit['author'] or {}).get('login') == AUTHOR
                    and len(commit['parents']) < 2):
                ids.append(commit['node_id'])
        if ids:
            nodes = graphql('query { nodes(ids:' + json.dumps(ids) + ''') {
                ... on Commit { url committedDate message author { user { login } }
                    repository { nameWithOwner visibility } associatedPullRequests(first: 1) { totalCount }
                }
            }}''')['nodes']
            for node in nodes:
                if node and not node['associatedPullRequests']['totalCount']:
                    result.append({'url': node['url'], 'title': node['message'].split('\n', 1)[0],
                                   'committedDate': node['committedDate'], 'author': node['author']['user'],
                                   'repository': node['repository']})
            cutoff = cutoff_time(result)
        if number * 100 >= page['total_count'] or (cutoff and stamp < cutoff):
            break
    groups = grouped(result)
    if not groups:
        raise ValueError('No verified public activity')
    return groups
