import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from automation import telegram_reports as t


class TelegramReportsTest(unittest.TestCase):
    def test_settings_prefer_environment_then_env_file(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / '.env').write_text('TELEGRAM_BOT_TOKEN="file-token"\nTELEGRAM_CHAT_ID=42\nOTHER=x\n', encoding='utf-8')
            with mock.patch.dict(os.environ, {'BLOG_AUTOMATION_ROOT': d, 'TELEGRAM_BOT_TOKEN': 'env-token'}, clear=True):
                self.assertEqual(t.telegram_settings(), ('env-token', '42'))
            with mock.patch.dict(os.environ, {'BLOG_AUTOMATION_ROOT': d}, clear=True):
                self.assertEqual(t.telegram_settings(), ('file-token', '42'))

    def test_missing_settings_raise_without_values(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {'BLOG_AUTOMATION_ROOT': d}, clear=True):
            with self.assertRaisesRegex(ValueError, 'not set'):
                t.telegram_settings()

    def test_daily_text_counts_today_and_remaining(self):
        posted = [{'date': '2026-11-15', 'title': '앞 글', 'url': 'u1'}, {'date': '2026-11-16', 'title': '오늘 글', 'url': 'u2'}]
        text = t.daily_text(posted, 19, '2026-11-16', '내일 07:30', 'success')
        self.assertIn('오늘 발행: 1건', text)
        self.assertIn('남은 원고 17편', text)
        self.assertIn('마지막 글: 오늘 글', text)
        self.assertIn('수집하지 않음', text)

    def test_daily_text_without_posts(self):
        self.assertIn('오늘 발행: 0건', t.daily_text([], 3, '2026-11-16', '-', '-'))

    def test_daily_text_warns_when_stock_is_three_or_less(self):
        self.assertIn('원고 보충 필요', t.daily_text([], 3, '2026-11-16', '-', '-'))
        self.assertNotIn('원고 보충 필요', t.daily_text([], 4, '2026-11-16', '-', '-'))

    def test_failure_text_names_cause_and_next_step(self):
        expired = {'status': 'error', 'message': "Redirect location: 'https://www.tistory.com/auth/login?x'"}
        self.assertIn('다시 로그인', t.failure_text(expired))
        waiting = t.failure_text({'status': 'needs_confirmation', 'pending': {'title': '멈춘 글'}})
        self.assertIn('멈춘 글', waiting)
        self.assertIn('확인 대기', waiting)
        self.assertIn('원고', t.failure_text({'status': 'empty'}))
        self.assertIn('기록', t.failure_text({'status': 'published', 'record_error': 'push 실패'}))
        self.assertIn('원고 검사', t.failure_text({'status': 'error', 'message': '원고 검사 오류'}))

    def test_success_and_same_day_rerun_are_silent(self):
        for status in ('published', 'already_published', 'busy', 'ready'):
            self.assertIsNone(t.failure_text({'status': status}))

    def test_verify_text_marks_unindexed_and_unknown_separately(self):
        ads = {'adsense': False, 'adfit': False}
        text = t.verify_text([{'url': 'a', 'status': 200, 'ads': ads, 'google': False},
                              {'url': 'b', 'status': 200, 'ads': ads, 'google': None},
                              {'url': 'c', 'status': 404, 'ads': ads, 'google': True}], '2026-11-16')
        self.assertIn('❌미색인', text)
        self.assertIn('조회 불가', text)
        self.assertEqual(text.count('⚠️'), 2)

    def test_check_ads_detects_codes(self):
        self.assertEqual(t.check_ads('<ins class="adsbygoogle">'), {'adsense': True, 'adfit': False})
        self.assertEqual(t.check_ads('//t1.daumcdn.net/kas/x'), {'adsense': False, 'adfit': True})

    def test_send_failure_does_not_leak_token(self):
        import httpx
        with mock.patch.object(t, 'telegram_settings', return_value=('SECRET', '1')), \
             mock.patch.object(t.httpx, 'post', side_effect=httpx.ConnectError('https://api.telegram.org/botSECRET/x')):
            with self.assertRaises(RuntimeError) as ctx:
                t.send('x')
        self.assertNotIn('SECRET', str(ctx.exception))

    def test_weekly_text_waits_then_flags_first_impressions(self):
        none = t.weekly_text([{}], [], [], '2026-10-21', '2026-11-17', '2026-11-20')
        self.assertIn('아직 노출이 없습니다', none)
        row = {'keys': ['claude code 설치 방법'], 'impressions': 12, 'clicks': 1, 'ctr': 0.083, 'position': 8.4}
        total = {'impressions': 12, 'clicks': 1, 'ctr': 0.083, 'position': 8.4}
        seen = t.weekly_text([total], [row], [row | {'keys': ['https://x/5']}], '2026-10-21', '2026-11-17', '2026-11-20')
        self.assertIn('노출이 잡혔습니다', seen)
        self.assertIn('claude code 설치 방법 | 노출 12 · 클릭 1 · CTR 8.3% · 평균 8.4위', seen)

    def test_weekly_text_reports_unavailable_search_console(self):
        self.assertIn('조회 불가', t.weekly_text(None, None, None, 'a', 'b', 'c'))


if __name__ == '__main__':
    unittest.main()
