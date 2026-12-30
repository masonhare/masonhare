"""Refresh the profile's language card. Keep private history off disk after each scan."""
import json
import os
import re
import sys
import tempfile
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from authorship import LANGUAGES, OID, authors, count, git
from insights import breakdown

ACCOUNT = 'masonhare'
REPOSITORY = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')
FIELDS = 'nameWithOwner isPrivate isEmpty'
CONNECTIONS = {
    'repositories': 'ownerAffiliations:[OWNER,COLLABORATOR,ORGANIZATION_MEMBER]',
    'repositoriesContributedTo': 'contributionTypes:[COMMIT],includeUserRepositories:false'
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError('Unexpected API redirect')


def graphql(token, query, **variables):
    request = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps({'query': query, 'variables': variables}).encode(),
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
                 'User-Agent': 'masonhare-language-card'})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=45) as response:
        result = json.load(response)
    if result.get('errors') or not result.get('data'):
        raise ValueError('Incomplete GitHub response')
    return result['data']


def repositories(token, now, *, public_check=False):
    """Discover new forks, owned projects, shared projects and earlier contributions."""
    subject = f'viewer:user(login:"{ACCOUNT}")' if public_check else 'viewer'
    for field, options in CONNECTIONS.items():
        cursor = None
        while True:
            query = f"""
            query($cursor: String) {{
              {subject} {{
                login createdAt
                {field}(first:100, after:$cursor, {options}) {{
                  nodes {{ {FIELDS} }}
                  pageInfo {{ hasNextPage endCursor }}
                }}
              }}
            }}"""
            viewer = graphql(token, query, cursor=cursor)['viewer']
            if viewer['login'].lower() != ACCOUNT:
                raise ValueError('Unexpected account')
            page = viewer[field]
            yield from page['nodes']
            if not page['pageInfo']['hasNextPage']:
                break
            cursor = page['pageInfo']['endCursor']
            if not cursor:
                raise ValueError('Missing page cursor')

    # repositoriesContributedTo covers recent work. Look further back for
    # projects where the author is no longer a direct collaborator.
    query = f"""
    query($start: DateTime!, $end: DateTime!) {{
      {subject} {{
        contributionsCollection(from:$start, to:$end) {{
          commitContributionsByRepository(maxRepositories:100) {{
            repository {{ {FIELDS} }}
          }}
        }}
      }}
    }}"""
    for year in range(int(viewer['createdAt'][:4]), now.year + 1):
        start = f'{year}-01-01T00:00:00Z'
        end = now.strftime('%Y-%m-%dT%H:%M:%SZ') if year == now.year else f'{year}-12-31T23:59:59Z'
        data = graphql(token, query, start=start, end=end)
        for item in data['viewer']['contributionsCollection']['commitContributionsByRepository']:
            yield item['repository']


def project_list(tokens, now):
    projects = {}
    for token in tokens:
        private = False
        for item in repositories(token, now):
            name = item['nameWithOwner']
            if not REPOSITORY.fullmatch(name) or name.split('/')[1] in ('.', '..'):
                raise ValueError('Unexpected repository identifier')
            if item['isEmpty']:
                continue
            private |= item['isPrivate']
            projects.setdefault(name.lower(), (token, item['isPrivate']))
        if not private:
            raise ValueError('No private repositories available')
    if not any(name.startswith(ACCOUNT + '/') and info[1] for name, info in projects.items()):
        raise ValueError('Personal private access unavailable')
    return projects


def attributed(token, name, entries, verified):
    """Resolve addresses through GitHub, including aliases and private noreply IDs.

    Look up one representative Git object for each distinct raw author address.
    Only object IDs (never addresses) go back to GitHub. Never infer an author
    from their display name, who pushed the branch or who owns the repository.
    """
    first = {}
    for sha, email in entries.items():
        if email not in verified:
            first.setdefault(email, sha)
    unknown = list(first.items())
    owner, repo = name.split('/')
    for i in range(0, len(unknown), 50):
        batch = unknown[i:i + 50]
        fields = []
        for j, (_, sha) in enumerate(batch):
            if not OID.fullmatch(sha):
                raise ValueError('Invalid Git object ID')
            fields.append(f'c{j}:object(oid:"{sha.decode()}"){{... on Commit{{author{{user{{login}}}}}}}}')
        query = ('query($owner:String!, $repo:String!) { repository(owner:$owner, name:$repo) {'
                 + '\n'.join(fields) + '} }')
        data = graphql(token, query, owner=owner, repo=repo)['repository']
        for j, (email, _) in enumerate(batch):
            author = data[f'c{j}']['author']
            user = author['user'] if author else None
            verified[email] = bool(user and user['login'].lower() == ACCOUNT)
    return {sha for sha, email in entries.items() if verified[email]}


def read_project(token, name, verified, seen):
    with tempfile.TemporaryDirectory(prefix='language-history-') as directory:
        git(directory, 'clone', '--bare', '--quiet', '--no-tags', '--filter=blob:none',
            '--no-recurse-submodules', 'https://github.com/' + name + '.git', '.', token=token)
        selected = attributed(token, name, authors(directory, token), verified)
        totals = count(directory, selected - seen, token=token, partial=True)
        seen.update(selected)
        return totals, bool(selected)


def check_public(token, now):
    """Exercise the live API and Git paths on a push. Never publish a partial card."""
    name = f'{ACCOUNT}/{ACCOUNT}'
    public = {item['nameWithOwner'].lower() for item in repositories(token, now, public_check=True)
              if not item['isPrivate']}
    if name not in public:
        raise ValueError('Profile repository unavailable')
    totals, _ = read_project(token, name, {}, set())
    if not totals['Python']:
        raise ValueError('Profile source missing')
    print('Verified public discovery, GitHub author matching and source additions.')


def scan(tokens, now):
    seen, verified, total = set(), {}, Counter()
    coverage = set()
    for name, (token, private) in project_list(tokens, now).items():
        counts, attributed_work = read_project(token, name, verified, seen)
        if attributed_work:
            coverage.add(private)
        total.update(counts)
    if coverage != {True, False} or not total:
        raise ValueError('Incomplete language coverage')
    return total


def publish(counts, today, target):
    if not counts or set(counts) - LANGUAGES.keys():
        raise ValueError('Invalid language aggregate')
    content = ET.tostring(breakdown(counts, today), encoding='utf-8') + b'\n'
    ET.fromstring(content)
    pending = target.with_suffix('.svg.tmp')
    pending.write_bytes(content)
    pending.replace(target)


def main():
    tokens = os.environ.pop('LANGUAGE_READ_TOKEN', '').split()
    if not tokens:
        print('::warning::Language access is not configured. Keeping the last dated snapshot.')
        return 0
    try:
        totals = scan(tokens, datetime.now(timezone.utc))
        publish(totals, date.today(), Path('code.svg'))
    except Exception:
        # Exceptions from Git, HTTP and the file system can contain private
        # names, filenames or URLs. Never include them in a public Actions log.
        print('::error::Language refresh incomplete. Check read access. Last snapshot retained.')
        return 1
    print('Updated aggregate language shares.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
