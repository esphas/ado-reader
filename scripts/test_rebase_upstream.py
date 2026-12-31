"""Exercise the actual git sequencer in disposable repositories, without an AI bill."""

import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import rebase_upstream as sync
from rebase_upstream import git, rev


HUNK = '<<<<<<< HEAD\nup\n||||||| base\nold\n=======\nado\n>>>>>>> patch\n'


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


def batch(count, text=HUNK):
    pending = {f'src/file{i}.ts': {1, 2, 3} for i in range(count)}
    for name in pending:
        write(name, text)
    return pending


def metered(prompt, path):
    write(path, {'aiCreditsStatus': 'complete', 'totalNanoAiu': 1_250_000_000,
                 'modelMetrics': {'model': {'usage': {'inputTokens': 110, 'outputTokens': 5,
                                                      'cacheReadTokens': 100}}},
                 'agentMetrics': {'main': {'totalNanoAiu': 1_250_000_000}}})
    return ['ado']


class RebaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        folder = Path(tmp.name).resolve()
        self.state = folder / 'state.json'
        self.summary = folder / 'summary.md'
        self.enterContext(patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(self.summary),
                                     COPILOT_GITHUB_TOKEN='', GITHUB_TOKEN=''))
        (folder / 'repo').mkdir()
        os.chdir(folder / 'repo')
        git('init', '-q', '-b', 'upstream')
        git('config', 'user.name', 'Ado test')
        git('config', 'user.email', 'ado@example.invalid')
        git('config', 'commit.gpgsign', 'false')
        git('config', 'core.autocrlf', 'false')
        write('package.json', {'name': 'koodo-reader', 'version': '2.5.1'})
        write('src/pages/login/index.tsx', 'original\n')
        write('src/start.ts', 'login();\n')
        write('src/next.ts', 'original\n')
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
        write('src/next.ts', 'second patch\n')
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

    def test_clean_regressions_block_paid_calls_and_report_each_path(self):
        write('src/start.ts', 'subscribe();\n')
        write('src/new.ts', 'library();\nfetchUserInfo();\n')
        write('main.js', 'downloadRequest.destroy();\n')
        target = commit('Conflict plus two clean regressions')
        git('switch', '-q', 'dev')
        with patch.object(sync, 'copilot') as model, self.assertRaises(ValueError) as failure:
            sync.replay(target, True)
        model.assert_not_called()
        self.assertIn('main.js:1:', str(failure.exception))
        self.assertIn('src/new.ts:2:', str(failure.exception))
        self.assertEqual(rev('dev'), self.old)

    def test_protected_checks_cannot_be_replaced(self):
        write('.github/workflows/upload.yml', 'name: upload\n')
        target = commit('New upstream workflow')
        git('switch', '-q', 'dev')
        with self.assertRaisesRegex(ValueError, 'Protected files changed: .github/workflows/upload.yml'):
            sync.replay(target)

    def test_malformed_or_uncertain_answers_are_rejected(self):
        for answer in (None, [], [None], [{'code': '<<<<<<< bad'}], [{'code': 'nul\0'}],
                       [{'code': 'x', 'extra': True}], [{'code': 'fetchUserInfo()'}], ['ado', 'ado']):
            run = sync.Run()
            with patch.object(sync, 'copilot', return_value=answer), self.assertRaises(ValueError):
                sync.resolve_batch(batch(1), run, True)
            self.assertFalse(run.cache)
        _, hunks = sync.prepare_code('main.js', 'header\n' + HUNK + 'middle\n' + HUNK + 'tail\n')
        result = sync.apply_code('main.js', hunks, ['ado', {'code': 'both'}])
        self.assertEqual(result, 'header\nado\nmiddle\nboth\ntail\n')

    def test_preflight_rejects_a_whole_batch_before_any_calls(self):
        with patch.object(sync, 'copilot') as model:
            with self.assertRaisesRegex(ValueError, '13 uncached'):
                sync.resolve_batch(batch(13), sync.Run(), True)
            for name, text in [('src/end.test.ts', HUNK), ('src/end.ts', 'binary\0'),
                               ('src/end.ts', HUNK.replace('up\n', 'x' * 80000 + '\n'))]:
                pending = batch(2)
                write(name, text)
                pending[name] = {1, 2, 3}
                with self.assertRaisesRegex(ValueError, name):
                    sync.resolve_batch(pending, sync.Run(), True)
            model.assert_not_called()

    def test_twelve_metered_files_and_cross_batch_limits(self):
        run = sync.Run()
        with patch.object(sync, 'copilot', side_effect=metered) as model:
            sync.resolve_batch(batch(9), run, True)
            with self.assertRaisesRegex(ValueError, '4 uncached requests after 9'):
                sync.resolve_batch(batch(4, 'changed\n' + HUNK), run, True)
            self.assertEqual(model.call_count, 9)
            sync.resolve_batch(batch(3, 'changed\n' + HUNK), run, True)
            sync.resolve_batch(batch(9), run, False)
            self.assertEqual((model.call_count, run.hits, run.unknown), (12, 9, 0))
            self.assertEqual(run.budget_used, 15 * sync.NANO)
            self.assertEqual((run.input_tokens, run.output_tokens), (1320, 60))

    def test_budget_stops_before_next_call_and_after_soft_overshoot(self):
        run = sync.Run(nano=210 * sync.NANO)
        with patch.object(sync, 'copilot', side_effect=metered) as model:
            with self.assertRaisesRegex(ValueError, 'budget exhausted'):
                sync.resolve_batch(batch(2), run, True)
            model.assert_called_once()
        self.assertEqual((run.calls, len(run.cache)), (1, 1))

        def overshoot(prompt, path):
            write(path, {'totalNanoAiu': 31 * sync.NANO, 'aiCreditsStatus': 'complete'})
            return ['ado']

        run = sync.Run(nano=210 * sync.NANO)
        with patch.object(sync, 'copilot', side_effect=overshoot), self.assertRaisesRegex(ValueError, 'budget'):
            sync.resolve_batch(batch(1), run, True)
        self.assertEqual(run.budget_used, 241 * sync.NANO)

    def test_unknown_usage_is_reserved_not_reported_as_free(self):
        run = sync.Run()
        with patch.object(sync, 'copilot', return_value=['ado']) as model:
            with self.assertRaisesRegex(ValueError, 'budget exhausted'):
                sync.resolve_batch(batch(9), run, True)
            self.assertEqual((model.call_count, run.unknown, len(run.cache)), (8, 8, 8))
        run.report(self.state)
        self.assertIn('credits: unknown', self.summary.read_text())
        self.assertEqual(run.budget_used, 240 * sync.NANO)
        retry = sync.Run()
        retry.restore(self.state)
        with patch.object(sync, 'copilot', side_effect=metered) as model:
            sync.resolve_batch(batch(9), retry, True)
            model.assert_called_once()
        self.assertEqual((retry.hits, retry.misses), (8, 1))

    def test_partial_invalid_and_zero_reports(self):
        run = sync.Run()
        for metrics in ('not json', {'totalNanoAiu': True}, {'totalNanoAiu': -1},
                        {'totalNanoAiu': 0, 'aiCreditsStatus': 'unavailable'},
                        {'totalNanoAiu': 5 * sync.NANO, 'aiCreditsStatus': 'partial'},
                        {'totalNanoAiu': 0, 'aiCreditsStatus': 'complete'}):
            write(self.state, metrics)
            run.record(self.state)
        self.assertEqual((run.unknown, run.nano, run.budget_used), (5, 5 * sync.NANO, 155 * sync.NANO))

    def test_failed_later_commit_preserves_only_valid_answers_for_retry(self):
        write('src/start.ts', 'new subscription\n')
        # A later patch removes this; the first batch must neither reject it nor send it to AI.
        write('src/next.ts', 'fetchUserInfo();\n')
        target = commit('Two conflicts on different patches')
        git('switch', '-q', 'dev')
        args = [target, '--copilot', '--state', str(self.state)]
        with patch.object(sync, 'copilot', side_effect=[['ado'], None]), self.assertRaisesRegex(ValueError, 'next.ts'):
            sync.main(args)
        self.assertEqual(rev('dev'), self.old)
        self.assertIn('calls: 2/12', self.summary.read_text())
        self.assertEqual(len(json.loads(self.state.read_text())['resolutions']), 1)
        git('rebase', '--abort')
        with patch.object(sync, 'copilot', side_effect=metered) as model:
            sync.main(args)
            model.assert_called_once()
            self.assertIn('src/next.ts', model.call_args.args[0])
        self.assertEqual(rev('HEAD~2'), target)
        self.assertEqual(rev('dev'), self.old)
        self.assertEqual(Path('src/next.ts').read_text(), 'second patch\n')
        self.assertIn('cache hits: 1', self.summary.read_text())

    def test_cache_requires_identical_prompt_version_and_valid_unexpired_answer(self):
        run = sync.Run()
        with patch.object(sync, 'copilot', side_effect=metered) as model:
            sync.resolve_batch(batch(1), run, True)
            sync.resolve_batch(batch(1, 'new context\n' + HUNK), run, True)
            with patch.dict(os.environ, COPILOT_VERSION='another-version'):
                sync.resolve_batch(batch(1), run, True)
            self.assertEqual(model.call_count, 3)
        key = next(iter(run.cache))
        now = int(time.time())
        for entry in ([now, ['ado', 'ado']], [now, [{'code': '<<<<<<< invalid'}]],
                      [now, [{'code': 'fetchUserInfo();'}]], [now - 31 * 86400, ['upstream']]):
            write(self.state, {'resolutions': {key: entry}})
            fresh = sync.Run()
            fresh.restore(self.state)
            with patch.object(sync, 'copilot', side_effect=metered) as model:
                sync.resolve_batch(batch(1), fresh, True)
                model.assert_called_once()
            self.assertEqual(Path('src/file0.ts').read_text(), 'ado\n')
        write(self.state, '{broken')
        fresh = sync.Run()
        fresh.restore(self.state)
        self.assertFalse(fresh.cache)

    def test_probe_never_uses_or_populates_the_cache(self):
        git('switch', '-q', 'dev')
        with patch.object(sync, 'copilot', side_effect=metered) as model:
            for _ in range(2):
                sync.main([self.base, '--probe', '--state', str(self.state)])
            self.assertEqual(model.call_count, 2)
        data = json.loads(self.state.read_text())
        self.assertEqual((data['usage']['probes'], data['usage']['calls']), (1, 1))
        self.assertFalse(data['resolutions'])

    def test_cli_uses_isolated_stats_and_does_not_log_prompt_on_timeout(self):
        def timeout(args, **kwargs):
            self.assertIn('--max-ai-credits=30', args)
            self.assertIn('--silent', args)
            self.assertNotEqual(kwargs['cwd'], Path.cwd())
            self.assertNotIn('GITHUB_STEP_SUMMARY', kwargs['env'])
            metered('', Path(args[args.index('--usage-output-file') + 1]))
            raise sync.subprocess.TimeoutExpired(args, 240)
        run = sync.Run()
        with patch.dict(os.environ, GITHUB_TOKEN='test-secret'), patch.object(sync.subprocess, 'run', side_effect=timeout):
            with self.assertRaisesRegex(RuntimeError, 'timed out') as failure:
                run.ask('do not log this')
        run.report(self.state)
        self.assertEqual(run.nano, 1_250_000_000)
        for output in (str(failure.exception), self.state.read_text(), self.summary.read_text()):
            self.assertNotIn('do not log this', output)
            self.assertNotIn('test-secret', output)


if __name__ == '__main__':
    unittest.main()
