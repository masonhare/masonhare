import io
import json
import os
import subprocess
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from authorship import additions, authors, candidates, count, language
from insights import breakdown, languages
from refresh_languages import accessible_repositories, attributed, main, project_list, publish, scan

NOW = datetime(2026, 12, 30, 1, tzinfo=timezone.utc)
SHA = b'a' * 40
SHA2 = b'b' * 40
SHA3 = b'c' * 40
AUTHORS = {SHA: b'a@example.test', SHA2: b'b@example.test', SHA3: b'a@example.test'}


def project(name, private=True, empty=False):
    return dict(nameWithOwner=name, isPrivate=private, isEmpty=empty)


class SourceTests(unittest.TestCase):
    def test_source_and_generated_rules(self):
        for name, expected in {'backend/main.go': 'Go', 'web/app.tsx': 'TypeScript',
                               'unit.test.ts': 'TypeScript', 'tool.MJS': 'JavaScript',
                               'lib/feature-controller.js': 'JavaScript', 'a.cjs': 'JavaScript',
                               'image.cpp': 'C++', 'view.ejs': 'EJS', 'sql/a.sql': 'SQL',
                               'screen.php': 'PHP', 'Dockerfile': 'Dockerfile',
                               'docs/index.html': 'HTML', 'scripts/日本語.py': 'Python'}.items():
            with self.subTest(name=name):
                self.assertEqual(language(name), expected)
        for name in ('vendor/tool.go', 'src/node_modules/a/index.js', 'main.min.js', 'go.mod',
                     'env/site-packages/foo.py', 'build/foo.ts', 'out/a.js', 'dist/app.js',
                     'data.csv', 'docs/notes.md', 'package-lock.json', 'artwork.svg',
                     'trace.tsv', 'stub.pb.go', 'client.generated.ts', 'public/assets/app-971abd26.js'):
            with self.subTest(name=name):
                self.assertIsNone(language(name))

    def test_generated_docs_and_handwritten_docs(self):
        paths = [b'docs/scripts/linenumber.js', b'docs/app.js.html', b'docs/global.html',
                 b'guide/index.html', b'node_modules/x.js']
        raw = b''.join(b':000000 100644 ' + b'0'*40 + b' ' + SHA + b' A\0' + p + b'\0'
                       for p in paths)
        self.assertEqual(candidates(raw), ({'guide/index.html'}, {SHA}))

    def test_numstat_rename_binary_and_deletion(self):
        raw = (b'5\t3\t\0old.js\0new.ts\0-\t-\tfile.ts\0'
               b'0\t32\tlost.go\0' b'2\t1\ta\tb\nc.go\0' b'100000\t0\tvendor/app.ts\0')
        self.assertEqual(additions(raw), {'TypeScript': 5, 'Go': 2})

    def test_real_history_branch_rename_merge_and_team_authorship(self):
        with tempfile.TemporaryDirectory() as path:
            def run(*args):
                return subprocess.check_output(['git', '-c', 'commit.gpgSign=false', '-c',
                    'core.hooksPath=' + os.devnull, '-c', 'core.autocrlf=false', *args],
                    cwd=path, stderr=subprocess.PIPE)

            def write(name, content):
                file = Path(path, name)
                file.parent.mkdir(exist_ok=True)
                file.write_bytes(content)

            run('init', '-b', 'main')
            run('config', 'user.email', 'a@example.test')
            run('config', 'user.name', 'Same Name')
            def save_notebook(lines, output):
                write('train.ipynb', json.dumps({
                    'metadata': {'language_info': {'name': 'python'}},
                    'cells': [{'cell_type': 'markdown', 'source': ['Notes']},
                              {'cell_type': 'code', 'source': lines, 'outputs': [output]}]
                }, indent=2).encode())

            save_notebook(['x = 1\n', 'print(x)\n'], '1')
            write('main.go', b'package main\nfunc main() {}\n')
            write('vendor/lib.go', b'not our work\n' * 150)
            write('binary.py', b'\0\x01\x03')
            run('add', '.')
            run('commit', '-m', 'first')
            run('checkout', '-b', 'experiment')
            write('panel.tsx', b'const code = 1\n')
            save_notebook(['x = 1\n', 'print(x)\n'], 'output only\n' * 100)
            run('add', '.')
            run('commit', '-m', 'only on this branch')
            run('checkout', 'main')
            run('mv', 'main.go', 'renamed.go')
            run('commit', '-m', 'rename')
            write('their.go', b'teammate\n'*50)
            run('add', '.')
            run('commit', '--author=Same Name <b@example.test>', '-m', 'theirs')
            run('checkout', '-b', 'review')
            write('a.py', b'print(1)\n')
            save_notebook(['x = 2\n', 'print(x)\n'], '2')
            run('add', '.')
            run('commit', '-m', 'review')
            run('checkout', 'main')
            run('merge', '--no-ff', 'review', '-m', 'merge')
            entries = authors(path)
            self.assertEqual(len(entries), 5)
            mine = {sha for sha, email in entries.items() if email == b'a@example.test'}
            self.assertEqual(len(mine), 4)
            # Python includes the script, two original code lines and one edit.
            self.assertEqual(count(path, mine), {'Go': 2, 'Python': 4, 'TypeScript': 1})


class DiscoveryTests(unittest.TestCase):
    @patch('refresh_languages.urllib.request.build_opener')
    def test_repository_inventory_pagination_and_zero_size_new_project(self, opener):
        def response(data, links=''):
            result = io.BytesIO(json.dumps(data).encode())
            result.headers = {'Link': links}
            return result
        client = opener.return_value.open
        client.side_effect = [
            response([{'full_name': 'masonhare/first', 'private': False}],
                     '<https://untrusted.example/path>; rel="next"'),
            response([{'full_name': 'masonhare/just-pushed', 'private': True, 'size': 0}])]
        self.assertEqual(list(accessible_repositories('fake')),
                         [project('masonhare/first', False), project('masonhare/just-pushed')])
        for page, call in enumerate(client.call_args_list, 1):
            request = call.args[0]
            self.assertEqual(request.full_url, 'https://api.github.com/user/repos?'
                             f'visibility=all&sort=full_name&direction=asc&per_page=100&page={page}')
            self.assertEqual(request.get_header('Authorization'), 'Bearer fake')

    @patch('refresh_languages.accessible_repositories')
    @patch('refresh_languages.graphql')
    def test_account_paging_new_private_project_and_historical_contribution(self, api, inventory):
        def page(key, rows, cursor=None):
            return {'viewer': {'login': 'masonhare', 'createdAt': '2026-01-01T00:00:00Z',
                    key: {'nodes': rows, 'pageInfo': {'hasNextPage': bool(cursor), 'endCursor': cursor}}}}
        inventory.return_value = [project('masonhare/first', False), project('masonhare/just-pushed'),
                                  project('masonhare/empty', empty=True), project('org/older')]
        api.side_effect = [
            page('repositoriesContributedTo', [None, project('community/fork', False)], 'next'),
            page('repositoriesContributedTo', [project('other/hidden')]),
            {'viewer': {'contributionsCollection': {'commitContributionsByRepository': [
                {'repository': project('community/Fork', False)}, {'repository': project('org/older')},
                None, {'repository': None}, {'repository': project('community/old', False)}]}}},
        ]
        projects = project_list(['fake'], NOW)
        self.assertEqual(set(projects), {'masonhare/first', 'masonhare/just-pushed',
                                         'community/fork', 'org/older', 'community/old'})
        self.assertEqual(api.call_args_list[1].kwargs['cursor'], 'next')
        self.assertEqual(api.call_args_list[-1].kwargs['end'], '2026-12-30T01:00:00Z')

    @patch('refresh_languages.repositories')
    def test_no_public_fallback_or_outside_redirects(self, find):
        for projects in ([project('masonhare/first', False)], [project('others/project')],
                         [project('masonhare/../extra')], [project('masonhare/..')],
                         [project('masonhare/first@other')], [project('masonhare/first?x')]):
            find.return_value = projects
            with self.assertRaises(ValueError):
                project_list(['fake'], NOW)

    @patch('refresh_languages.graphql')
    def test_verified_author_aliases_only(self, api):
        api.return_value = {'repository': {'c0': {'author': {'user': {'login': 'MasonHare'}}},
                                           'c1': {'author': {'user': None}}}}
        verified = {}
        for _ in range(2):
            self.assertEqual(attributed('fake', 'owner/project', AUTHORS, verified), {SHA, SHA3})
        self.assertEqual(api.call_count, 1)
        self.assertNotIn('example.test', str(api.call_args))
        self.assertIn('author{user{login}}', api.call_args.args[1])

    def test_duplicate_commit_across_private_mirror_and_fork(self):
        projects = {'masonhare/personal': ('fake', True), 'upstream/project': ('fake', False)}
        with patch('refresh_languages.project_list', return_value=projects), \
             patch('refresh_languages.git'), patch('refresh_languages.authors', return_value=AUTHORS), \
             patch('refresh_languages.attributed', side_effect=[{SHA}, {SHA, SHA3}]), \
             patch('refresh_languages.count', return_value=Counter(Go=2)) as collect:
            self.assertEqual(scan(['fake'], NOW), {'Go': 4})
            self.assertEqual([c.args[1] for c in collect.call_args_list], [{SHA}, {SHA3}])

    def test_failure_retains_snapshot_and_redacts_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            card = Path(tmp, 'code.svg')
            card.write_bytes(b'previous')
            for token, status in [('', 0), ('example-token', 1)]:
                buf = io.StringIO()
                with patch('refresh_languages.os.environ', {'LANGUAGE_READ_TOKEN': token}), \
                     patch('refresh_languages.scan', side_effect=ValueError('private-owner/example-secret')), \
                     patch('refresh_languages.publish') as write, redirect_stdout(buf):
                    self.assertEqual(main(), status)
                    write.assert_not_called()
                    self.assertNotIn('example-', buf.getvalue())
            with self.assertRaises(ValueError):
                publish({'private-owner/example-secret': 1}, NOW.date(), card)
            self.assertEqual(card.read_bytes(), b'previous')

    def test_public_log_identifies_the_step_without_its_private_inputs(self):
        secret = 'private-owner/example-secret'
        with patch('refresh_languages.os.environ', {'LANGUAGE_READ_TOKEN': 'private-test-token'}), \
             patch('refresh_languages.accessible_repositories', side_effect=PermissionError(secret)), \
             patch('refresh_languages.publish') as write, redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(), 1)
            write.assert_not_called()
            self.assertEqual(output.getvalue(), '::error::Language refresh incomplete at '
                             'repository list (access denied). Last snapshot retained.\n')
        failure = subprocess.CalledProcessError(128, ['git', 'clone', secret], stderr=secret)
        with patch('refresh_languages.os.environ', {'LANGUAGE_READ_TOKEN': 'private-test-token'}), \
             patch('refresh_languages.repositories', return_value=[project('masonhare/example-secret')]), \
             patch('refresh_languages.git', side_effect=failure), redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(), 1)
            self.assertEqual(output.getvalue(), '::error::Language refresh incomplete at '
                             'history download (Git command failed). Last snapshot retained.\n')


class ShareTests(unittest.TestCase):
    def test_line_weighting_and_rounding(self):
        self.assertEqual(languages({'Go': 999, 'Python': 1}), [('Go', 9990), ('Python', 10)])
        self.assertEqual(languages({'Go': 1, 'C': 1, 'Rust': 1}), [('C', 3334), ('Go', 3333), ('Rust', 3333)])
        many = languages({str(i): i for i in range(1, 20)})
        self.assertEqual(len(many), 16)
        self.assertEqual(many[-1][0], 'Other')
        self.assertEqual(sum(v for _, v in many), 10000)
        for invalid in ({}, {'Go': -1}, {'Go': 0}, {'Go': 1.5}):
            with self.assertRaises(ValueError):
                languages(invalid)

    def test_anonymous_card_date_and_reduced_motion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'code.svg')
            publish({'Go': 300, 'TypeScript': 100}, date(2026, 12, 30), path)
            data = path.read_bytes()
            self.assertIn(b'Go 75.00%', data)
            self.assertIn(b'TypeScript 25.00%', data)
            self.assertIn(b'PUBLIC + PRIVATE', data)
            self.assertIn(b'Dec 30, 2026', data)
            self.assertIn(b'prefers-reduced-motion', data)
            self.assertNotIn(b'github.com', data)
            self.assertIsNone(ET.fromstring(data).find('.//{*}script'))
            self.assertFalse(path.with_suffix('.svg.tmp').exists())
