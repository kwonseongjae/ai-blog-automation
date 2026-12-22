import json
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from automation.tistory_publisher import default_tags
from automation.learning_blog import project_box, reading_minutes, related_box, BLOG, kst_day, publish_daily, render_markdown, resolve_pending, mobile_issues, validate_article, validate_catalogue, validate_url


class LearningBlogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.now = datetime(2026, 11, 13, 12, 0, tzinfo=timezone.utc)
        self.article = {
            'id': 'timezone', 'title': '한국 날짜 기준으로 하루 한 번 실행하기',
            'category': 'Python·자동화', 'markdown': 'docs/posts/timezone.md',
            'lab': 'timezone', 'sources': ['https://docs.python.org/3/library/zoneinfo.html'],
        }
        self.source = self.root / 'docs/posts/timezone.md'
        self.source.parent.mkdir(parents=True)
        self.source.write_text('# 한국 날짜 기준으로 하루 한 번 실행하기\n\n'
                               '## 해결할 문제\n날짜 경계를 명시해야 합니다.\n\n'
                               '## 실행 코드\n```python\nprint("<hello>")\n```\n\n'
                               '## 확인 결과\n시간대를 지정합니다.\n\n'
                               '## 주의할 점\n실행 환경을 확인합니다.\n', encoding='utf-8')

    def test_mobile_issues_flags_long_paragraph_and_wide_table(self):
        self.assertEqual(mobile_issues('## 제목\n짧은 문단입니다.\n\n| a | b | c |\n| - | - | - |\n| 1 | 2 | 3 |\n'), [])
        self.assertEqual(len(mobile_issues('가' * 151)), 1)
        self.assertEqual(len(mobile_issues('| a | b | c | d | e |\n| - | - | - | - | - |\n')), 1)
        self.assertEqual(mobile_issues('```\n' + '가' * 300 + '\n```\n'), [])

    def test_new_guides_must_pass_mobile_check(self):
        guide = self.article | {'kind': 'guide', 'checked_on': '2026-11-17', 'verification': '확인',
                                'sources': ['https://code.claude.com/docs/en/a', 'https://code.claude.com/docs/en/b'],
                                'tags': ['a', 'b', 'c']}
        self.source.write_text('가' * 200, encoding='utf-8')
        (self.root / 'cover.png').write_bytes(b'\x89PNG\r\n\x1a\n')
        guide['assets'] = {'cover': 'cover.png'}
        with self.assertRaisesRegex(ValueError, '모바일'):
            validate_article(guide, self.root)
        validate_article(guide | {'checked_on': '2026-11-16'}, self.root)

    def test_new_guides_need_target_query_from_rule_date(self):
        guide = self.article | {'kind': 'guide', 'checked_on': '2026-11-16', 'verification': '확인',
                                'sources': ['https://code.claude.com/docs/en/a', 'https://code.claude.com/docs/en/b'],
                                'tags': ['a', 'b', 'c'], 'assets': {'cover': 'cover.png'}}
        (self.root / 'cover.png').write_bytes(b'\x89PNG\r\n\x1a\n')
        run = lambda now: publish_daily(self.root, [guide], root=self.root, publish=lambda _: f'https://{BLOG}/9',
                                        verify=lambda *_: True, now=now)
        with self.assertRaisesRegex(ValueError, 'target_query'):
            run(datetime(2026, 11, 21, 1, tzinfo=timezone.utc))
        with self.assertRaises(ValueError) as caught:  # 이전 날짜는 요구하지 않으므로 다른 이유로만 실패할 수 있다
            publish_daily(self.root, [guide | {'target_query': '없는 검색어', 'demand': {}}], root=self.root,
                          publish=lambda _: 'x', verify=lambda *_: True, now=datetime(2026, 11, 21, 1, tzinfo=timezone.utc))
        self.assertIn('검색어', str(caught.exception))

    def publish(self, **kwargs):
        return publish_daily(self.root, [self.article], root=self.root,
                             publish=kwargs.pop('publish', lambda _: f'https://{BLOG}/2'),
                             verify=kwargs.pop('verify', lambda *_: True),
                             now=kwargs.pop('now', self.now), **kwargs)

    def test_old_category_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_article(self.article | {'category': '자동화 실습'}, self.root)

    def test_publication_blocks_authoring_traces_but_allows_technical_subjects(self):
        text = 'Claude Code·ChatGPT, https://www.anthropic.com, ~/.claude/skills 예제'
        self.source.write_text(text, encoding='utf-8')
        validate_article(self.article | {'title': 'Claude Code 설정 문서'}, self.root)
        for trace in ('Co-Authored-By', 'Generated with [', '/tmp/claude', 'scratchpad', 'AI가 작성', '검토자: Claude Code'):
            with self.subTest(trace=trace):
                self.source.write_text(f'{text}\n\n{trace}', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, '작성 도구 흔적'):
                    validate_article(self.article, self.root)
        self.source.write_text(text, encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '작성 도구 흔적'):
            validate_article(self.article | {'title': 'AI가 작성한 제목'}, self.root)

    def test_default_tags(self):
        self.assertEqual(default_tags('Python·자동화'), ['Python', '자동화'])
        for name in ('AI 시작하기', '도구·모델 비교', '프로젝트 적용기', '실패와 해결', '미등록'):
            self.assertEqual(default_tags(name), ['AI 활용'])

    def project(self, **kw):
        return {'name': '발행기', 'url': 'https://github.com/kwonseongjae/ai-blog-automation',
                'role': '상태 기록 구현', 'result': '테스트로 확인'} | kw

    def test_project_box_escapes(self):
        html = project_box(self.project(name='<b>발행기</b>'))
        self.assertIn('이 글의 프로젝트', html)
        self.assertIn('&lt;b&gt;', html)
        self.assertNotIn('<b>', html)

    def test_project_url_must_be_own_repo(self):
        for url in ('https://github.com/other/repo', 'https://evil.test/kwonseongjae/x',
                    'http://github.com/kwonseongjae/x'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_article(self.article | {'project': self.project(url=url)}, self.root)
        with self.assertRaises(ValueError):
            validate_article(self.article | {'project': {'name': '이름만'}}, self.root)
        validate_article(self.article | {'project': self.project()}, self.root)

    def test_no_project_no_box(self):
        captured = {}
        self.publish(publish=lambda payload: captured.update(payload) or f'https://{BLOG}/2')
        self.assertNotIn('이 글의 프로젝트', captured['html'])

    def test_project_box_in_published_body(self):
        captured = {}
        self.article = self.article | {'project': self.project()}
        self.publish(publish=lambda payload: captured.update(payload) or f'https://{BLOG}/2')
        self.assertIn('이 글의 프로젝트', captured['html'])

    def test_reading_minutes(self):
        self.assertEqual(reading_minutes(''), 1)
        self.assertEqual(reading_minutes('가' * 500), 1)
        self.assertEqual(reading_minutes('가' * 501), 2)

    def test_related_links_only_posted(self):
        posted = [{'id': 'a', 'title': '첫 글 <b>', 'url': f'https://{BLOG}/1'}]
        html = related_box(['a'], posted)
        self.assertIn('관련 글', html)
        self.assertIn(f'https://{BLOG}/1', html)
        self.assertIn('&lt;b&gt;', html)
        self.assertEqual(related_box([], posted), '')

    def test_related_unknown_id_rejected(self):
        with self.assertRaises(ValueError):
            related_box(['missing'], [{'id': 'a', 'title': 'A', 'url': f'https://{BLOG}/1'}])
        with self.assertRaises(ValueError):
            validate_article(self.article | {'related': ['a', 'b', 'c', 'd']}, self.root)
        with self.assertRaises(ValueError):
            publish_daily(self.root, [self.article | {'related': ['missing']}], root=self.root,
                          publish=lambda _: self.fail('must not publish'), verify=lambda *_: True, now=self.now)

    def test_reading_time_and_correction_in_body(self):
        captured = {}
        self.article = self.article | {'correction': '<i>표현</i>을 바로잡았습니다.'}
        self.publish(publish=lambda payload: captured.update(payload) or f'https://{BLOG}/2')
        self.assertIn('읽는 시간 약 1분', captured['html'])
        self.assertIn('정정 안내: &lt;i&gt;표현&lt;/i&gt;', captured['html'])
        self.assertNotIn('<i>', captured['html'])

    def test_reading_time_follows_intro_paragraphs(self):
        captured = {}
        self.source.write_text('도입 문단입니다.\n\n' + self.source.read_text(encoding='utf-8'), encoding='utf-8')
        self.publish(publish=lambda payload: captured.update(payload) or f'https://{BLOG}/2')
        text = re.sub(r'<[^>]+>', '', captured['html'])
        self.assertFalse(text.strip().startswith('읽는 시간'))
        self.assertEqual(text.index('읽는 시간'), text.rindex('읽는 시간'))
        self.assertLess(text.index('도입 문단입니다.'), text.index('읽는 시간'))
        self.assertLess(text.index('읽는 시간'), text.index('해결할 문제'))
        self.assertIn('읽는 시간 약 1분', text)

    def test_kst_midnight_uses_local_date(self):
        self.assertEqual(kst_day(datetime(2026, 11, 12, 15, 1, tzinfo=timezone.utc)), '2026-11-13')
        with self.assertRaises(ValueError):
            kst_day(datetime(2026, 11, 13))

    def test_exact_target_only(self):
        self.assertEqual(validate_url(f'https://{BLOG}/12'), f'https://{BLOG}/12')
        for url in ['https://jack-0314.tistory.com/2', f'https://{BLOG}.evil.test/2',
                    f'http://{BLOG}/2', f'https://user@{BLOG}/2', f'https://{BLOG}/manage',
                    f'https://{BLOG}:444/2', f'https://{BLOG}/2?preview=1']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)

    def test_markdown_escapes_code_and_rejects_active_html(self):
        html = render_markdown(self.source.read_text())
        self.assertIn('&lt;hello&gt;', html)
        self.assertIn('<pre><code', html)
        for source in ['<script>alert(1)</script>', '[x](javascript:alert(1))', '```python\nunterminated']:
            with self.subTest(source=source), self.assertRaises(ValueError):
                render_markdown(source)

    def test_untrusted_manifest_paths_and_categories_are_rejected(self):
        for change in [{'markdown': '../outside.md'}, {'category': '주식'},
                       {'id': '../other'}, {'sources': ['http://evil.test']}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_article(self.article | change, self.root)

    def test_one_publication_per_kst_day(self):
        self.assertEqual(self.publish()['status'], 'published')
        self.assertEqual(self.publish()['status'], 'already_published')

    def test_extra_run_publishes_again_today_but_still_respects_pending(self):
        self.assertEqual(self.publish()['status'], 'published')
        self.assertEqual(self.publish(allow_extra=True)['status'], 'empty')  # 날짜 제한은 넘고 재고만 없음
        path = self.root / 'state.json'
        state = json.loads(path.read_text())
        path.write_text(json.dumps(state | {'pending': {'id': 'x', 'title': 'x'}}))
        self.assertEqual(self.publish(allow_extra=True)['status'], 'needs_confirmation')

    def test_pending_is_saved_before_call_and_blocks_next_day(self):
        def fail(_):
            state = json.loads((self.root / 'state.json').read_text())
            self.assertEqual(state['pending']['id'], 'timezone')
            raise RuntimeError('connection lost after submit')
        with self.assertRaises(RuntimeError):
            self.publish(publish=fail)
        result = self.publish(now=datetime(2026, 11, 14, 12, tzinfo=timezone.utc))
        self.assertEqual(result['status'], 'needs_confirmation')

    def test_expired_login_stops_before_pending_and_recovers(self):
        def expired():
            raise RuntimeError('로그인 만료')
        with self.assertRaises(RuntimeError):
            self.publish(check_login=expired, publish=lambda _: self.fail('업로드하면 안 됨'))
        path = self.root / 'state.json'
        self.assertNotIn('pending', json.loads(path.read_text()) if path.exists() else {})
        self.assertEqual(self.publish(check_login=lambda: None)['status'], 'published')

    def test_wrong_returned_url_and_failed_verification_never_mark_success(self):
        for kwargs in [{'publish': lambda _: 'https://jack-0314.tistory.com/2'},
                       {'verify': lambda *_: False}]:
            with self.subTest(kwargs=kwargs):
                (self.root / 'state.json').unlink(missing_ok=True)
                with self.assertRaises((ValueError, RuntimeError)):
                    self.publish(**kwargs)
                state = json.loads((self.root / 'state.json').read_text())
                self.assertIsNotNone(state.get('pending'))
                self.assertEqual(state.get('posted', []), [])

    def test_corrupt_state_and_changed_source_fail_closed(self):
        (self.root / 'state.json').write_text('{broken')
        with self.assertRaises(ValueError):
            self.publish()

    def test_exhausted_inventory_does_not_republish(self):
        self.publish()
        result = self.publish(now=datetime(2026, 11, 14, 12, tzinfo=timezone.utc))
        self.assertEqual(result['status'], 'empty')

    def test_duplicate_id_path_and_body_are_rejected(self):
        for other in [self.article.copy(), self.article | {'id': 'alias'}]:
            with self.assertRaises(ValueError):
                validate_catalogue([self.article, other], self.root)
        self.publish()
        alias = self.article | {'id': 'alias'}
        with self.assertRaises(ValueError):
            publish_daily(self.root, [alias], root=self.root, publish=lambda _: self.fail('duplicate'),
                          verify=lambda *_: True, now=datetime(2026, 11, 14, 12, tzinfo=timezone.utc))

    def test_resolve_verifies_before_releasing_pending(self):
        with self.assertRaises(RuntimeError):
            self.publish(verify=lambda *_: False)
        with self.assertRaises(RuntimeError):
            resolve_pending(self.root, f'https://{BLOG}/2', verify=lambda *_: False, now=self.now)
        resolve_pending(self.root, f'https://{BLOG}/2', verify=lambda *_: True, now=self.now)
        self.assertEqual(self.publish()['status'], 'already_published')

    def test_clear_pending_never_discards_a_known_url(self):
        with self.assertRaises(RuntimeError):
            self.publish(verify=lambda *_: False)
        with self.assertRaises(ValueError):
            resolve_pending(self.root, clear=True, now=self.now)

    def test_explicit_clear_for_confirmed_nonpublication(self):
        with self.assertRaises(RuntimeError):
            self.publish(publish=lambda _: (_ for _ in ()).throw(RuntimeError('before submit')))
        resolve_pending(self.root, clear=True, now=self.now)
        self.assertEqual(self.publish()['status'], 'published')

    def test_dry_run_does_not_reserve_or_publish(self):
        result = self.publish(dry_run=True, publish=lambda _: self.fail('must not publish'))
        self.assertEqual(result['status'], 'ready')
        self.assertFalse((self.root / 'state.json').exists())


if __name__ == '__main__':
    unittest.main()
