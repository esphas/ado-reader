"""Exercise the actual git sequencer in disposable repositories, without an AI bill."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rebase_upstream as sync
from rebase_upstream import git, rev


def write(name, data):
    path = Path(name)
    path.parent.mkdir(exist_ok=True, parents=True)
    if isinstance(data, dict):
        data = json.dumps(data, indent=2) + '\n'
    path.write_text(data, encoding='utf-8')


def commit(message):
    git('add', '-A')
    git('commit', '-qm', message)
    return rev('HEAD')


class RebaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        git('init', '-q', '-b', 'upstream')
        git('config', 'user.name', 'Ado test')
        git('config', 'user.email', 'ado@example.invalid')
        git('config', 'commit.gpgsign', 'false')
        git('config', 'core.autocrlf', 'false')
        write('package.json', {'name': 'koodo-reader', 'version': '2.5.1'})
        write('src/pages/login/index.tsx', 'original\n')
        write('src/start.ts', 'login();\n')
        write('src/assets/locales/en.json', {'Title': 'Title'})
        write('README.md', 'Koodo\n')
        self.base = commit('Upstream baseline')
        git('switch', '-qc', 'dev')
        write('package.json', {
            'name': 'ado-reader', 'version': '2.5.1-ado.1', 'build': {
                'appId': 'io.github.esphas.ado-reader', 'productName': 'Ado Reader',
                'publish': {'owner': 'esphas', 'repo': 'ado-reader'},
                'protocols': {'schemes': ['koodo-reader']},
            },
        })
        git('rm', 'src/pages/login/index.tsx')
        write('src/assets/locales/en.json', {'Title': 'Title', 'Ado': 'Ado'})
        write('src/start.ts', 'openLibrary();\n')
        write('README.md', 'Ado\n')
        commit('Ado fork\n\n' + sync.ROOT)
        write('notes.txt', 'Independent follow-up\n')
        self.old = commit('Later Ado patch')
        git('switch', '-q', 'upstream')

    def test_no_op(self):
        git('switch', '-q', 'dev')
        sync.replay(self.base)
        self.assertEqual(rev('HEAD'), self.old)

    def test_rules_and_model_only_replace_the_conflict(self):
        write('package.json', {'name': 'koodo-reader', 'version': '2.5.2', 'new': True})
        write('src/pages/login/index.tsx', 'subscription\n')
        write('src/assets/locales/en.json', {'Title': 'Title', 'New': 'New'})
        write('src/start.ts', 'subscribe();\n')
        write('README.md', 'Upstream\n')
        target = commit('New version')
        git('switch', '-q', 'dev')
        with patch.object(sync, 'copilot', return_value=['ado']) as model:
            sync.replay(target, True)
        model.assert_called_once()
        self.assertEqual(sync.stack_base('HEAD'), target)
        self.assertEqual(rev('HEAD~2'), target)
        self.assertEqual(rev('dev'), self.old)
        self.assertFalse(Path('src/pages/login/index.tsx').exists())
        self.assertEqual(Path('src/start.ts').read_text(), 'openLibrary();\n')
        self.assertEqual(Path('README.md').read_text(), 'Ado\n')
        package = json.loads(Path('package.json').read_text())
        self.assertEqual(package['version'], '2.5.2-ado.1')
        self.assertTrue(package['new'])
        self.assertEqual(set(json.loads(Path('src/assets/locales/en.json').read_text())),
                         {'Title', 'Ado', 'New'})
        self.assertEqual(Path('notes.txt').read_text(), 'Independent follow-up\n')
        git('bundle', 'create', 'candidate.bundle', 'HEAD', '^' + self.old)
        git('fetch', '--no-tags', 'candidate.bundle', 'HEAD')
        self.assertEqual(rev('FETCH_HEAD'), rev('HEAD'))

    def test_rewrite_stops_before_rebase(self):
        git('switch', '-q', 'dev')
        other = git('commit-tree', 'HEAD^{tree}', '-m', 'unrelated').stdout.strip()
        with self.assertRaisesRegex(ValueError, 'history changed'):
            sync.replay(other)
        self.assertEqual(rev('HEAD'), self.old)

    def test_clean_merge_cannot_restore_official_services(self):
        write('src/new.ts', 'fetchUserInfo();\n')
        target = commit('Non-conflicting new account entry')
        git('switch', '-q', 'dev')
        with self.assertRaisesRegex(ValueError, 'fetchUserInfo'):
            sync.replay(target)

    def test_protected_checks_cannot_be_replaced(self):
        write('.github/workflows/upload.yml', 'name: upload\n')
        target = commit('New upstream workflow')
        git('switch', '-q', 'dev')
        with self.assertRaises(sync.subprocess.CalledProcessError):
            sync.replay(target)

    def test_malformed_or_uncertain_answers_are_rejected(self):
        hunk = '<<<<<<< HEAD\nup\n||||||| base\nold\n=======\nado\n>>>>>>> patch\n'
        for answer in (None, [], [None], [{'code': '<<<<<<< bad'}]):
            with patch.object(sync, 'copilot', return_value=answer), self.assertRaises(ValueError):
                sync.resolve_code('main.js', hunk)
        with patch.object(sync, 'copilot', return_value=['ado', {'code': 'both'}]):
            result = sync.resolve_code('main.js', 'header\n' + hunk + 'middle\n' + hunk + 'tail\n')
            self.assertEqual(result, 'header\nado\nmiddle\nboth\ntail\n')


if __name__ == '__main__':
    unittest.main()
