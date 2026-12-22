"""Jack의 AI 개발노트의 일일 리포트와 광고·색인 검증 리포트를 텔레그램으로 보낸다."""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import httpx

from automation.learning_blog import BLOG, ROOT, kst_day

SITE = f'https://{BLOG}'
TITLE = 'Jack의 AI 개발노트'
LOW_STOCK = 3
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36',
      'Accept-Language': 'ko-KR,ko;q=0.9'}


def _legacy_root():
    return Path(os.environ.get('BLOG_AUTOMATION_ROOT') or Path.home() / 'blog-automation')


def telegram_settings():
    """환경 변수를 먼저 보고 없으면 기존 운영 폴더의 .env에서 두 값만 읽는다. 값은 출력하지 않는다."""
    keys = ('TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID')
    found = {k: os.environ.get(k) for k in keys}
    env_file = _legacy_root() / '.env'
    if not all(found.values()) and env_file.is_file():
        for line in env_file.read_text(encoding='utf-8').splitlines():
            key, _, value = line.partition('=')
            if key.strip() in keys and not found[key.strip()]:
                found[key.strip()] = value.strip().strip('"\'')
    if not all(found.values()):
        raise ValueError('TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID not set')
    return found['TELEGRAM_BOT_TOKEN'], found['TELEGRAM_CHAT_ID']


def send(text):
    token, chat = telegram_settings()
    try:
        r = httpx.post(f'https://api.telegram.org/bot{token}/sendMessage', json={'chat_id': chat, 'text': text}, timeout=15)
    except httpx.HTTPError as error:  # 요청 주소에 토큰이 있으므로 예외 본문은 남기지 않는다.
        raise RuntimeError(f'텔레그램 전송 실패: {type(error).__name__}') from None
    if r.status_code != 200:
        raise RuntimeError(f'텔레그램 전송 실패: HTTP {r.status_code}')


def failure_text(result):
    """발행이 끝나지 않은 날의 원인과 할 일. 알릴 것이 없으면 None."""
    status, message = result.get('status'), str(result.get('message', ''))
    if status == 'needs_confirmation':
        reason = f'확인 대기 중인 글이 있어 멈췄습니다: {result["pending"]["title"]}'
        action = '관리 목록에 글이 있는지 확인한 뒤 대기를 정리해 주세요.'
    elif status == 'empty':
        reason, action = '발행할 원고가 없습니다.', '승인한 원고를 추가해 주세요.'
    elif status == 'error' and 'auth/login' in message:
        reason, action = '티스토리 로그인이 풀렸습니다.', '블로그용 크롬에서 다시 로그인해 주세요. 다음 실행부터 이어집니다.'
    elif status == 'error':
        reason, action = message[:200] or result.get('error', '원인 미상'), '서비스 기록을 확인해 주세요.'
    elif result.get('record_error'):
        reason, action = '글은 발행됐지만 저장소 기록에 실패했습니다.', '남은 커밋을 올려야 다음 글이 발행됩니다.'
    else:
        return None
    return f'🚨 [{TITLE}] 오늘 발행 확인 필요\n원인: {reason}\n할 일: {action}'


def daily_text(posted, catalogue_count, today, timer_next, last_result):
    """발행 상태만 담는다. 방문자·수익은 이 블로그에서 아직 수집하지 않는다."""
    today_posts = [p for p in posted if p.get('date') == today]
    last = posted[-1] if posted else None
    lines = [f'📊 [{TITLE}] 일일 리포트 {today}', '',
             f'✅ 오늘 발행: {len(today_posts)}건' + ''.join(f'\n   └ {p["title"]}' for p in today_posts),
             f'📚 누적 발행 {len(posted)}편 / 준비된 원고 {catalogue_count}편 (남은 원고 {catalogue_count - len(posted)}편)']
    if catalogue_count - len(posted) <= LOW_STOCK:
        lines.append('⚠️ 원고 보충 필요: 이번 주 원고를 준비해 주세요')
    if last:
        lines.append(f'📝 마지막 글: {last["title"]}\n   {last["url"]}')
    lines += [f'⏰ 다음 발행 예정: {timer_next}', f'⚙️ 마지막 발행 서비스 결과: {last_result}',
              '👁️ 방문자·수익: 이 블로그는 아직 수집하지 않음']
    return '\n'.join(lines)


def check_ads(html):
    return {'adsense': 'adsbygoogle' in html or 'googlesyndication' in html,
            'adfit': 'ba.min.js' in html or 't1.daumcdn.net/kas' in html}


def verify_text(results, today):
    lines = [f'📊 [{TITLE}] 광고·색인 검증 {today}', '']
    for r in results:
        g = {True: '✅', False: '❌미색인', None: '❔조회 불가(Search Console 권한 확인)'}[r['google']]
        lines += [f'{"✅" if r["status"] == 200 and r["google"] is not False else "⚠️"} {r["url"]}',
                  f'   접속 {r["status"]} | 광고 코드: AdSense {"있음" if r["ads"]["adsense"] else "없음"}'
                  f' · AdFit {"있음" if r["ads"]["adfit"] else "없음"} | Google {g}', '']
    if not results:
        lines.append('검증할 글을 RSS에서 찾지 못했습니다.')
    lines.append('광고 코드가 없다는 것은 이 블로그에 광고를 아직 붙이지 않았다는 뜻일 수 있어 오류로 세지 않습니다.')
    return '\n'.join(lines)


def recent_urls(count=5):
    rss = httpx.get(f'{SITE}/rss', headers=UA, timeout=15, follow_redirects=True).text
    return list(dict.fromkeys(re.findall(r'<link>(' + re.escape(SITE) + r'/\d+)</link>', rss)))[:count]


def google_indexed(url):
    """기존 운영 폴더의 서비스 계정 토큰으로 Search Console 저장 색인 상태를 읽는다. 권한이 없으면 None."""
    try:
        sys.path.insert(0, str(_legacy_root()))
        import config  # noqa: F401  기존 운영 폴더의 .env를 읽어 서비스 계정 설정을 불러온다.
        from services.search_ping import _get_access_token
        token = _get_access_token()
        if not token:
            return None
        r = httpx.post('https://searchconsole.googleapis.com/v1/urlInspection/index:inspect',
                       headers={'Authorization': f'Bearer {token}'}, timeout=20,
                       json={'inspectionUrl': url, 'siteUrl': SITE + '/', 'languageCode': 'ko-KR'})
        verdict = r.json().get('inspectionResult', {}).get('indexStatusResult', {}).get('verdict') if r.status_code == 200 else None
        return {'PASS': True, 'FAIL': False, 'NEUTRAL': False}.get(verdict)
    except Exception:
        return None


def verify_recent(count=5):
    results = []
    for url in recent_urls(count):
        page = httpx.get(url, headers=UA, timeout=15, follow_redirects=True)
        results.append({'url': url, 'status': page.status_code, 'ads': check_ads(page.text), 'google': google_indexed(url)})
    return results


def search_rows(start, end, dimension=None, limit=10):
    """서치콘솔 검색 실적을 읽는다. 권한이 없거나 응답이 이상하면 None."""
    try:
        sys.path.insert(0, str(_legacy_root()))
        import config  # noqa: F401
        from services.search_ping import _get_access_token
        token = _get_access_token()
        if not token:
            return None
        body = {'startDate': start, 'endDate': end, 'rowLimit': limit}
        if dimension:
            body['dimensions'] = [dimension]
        site = quote(SITE + '/', safe='')
        r = httpx.post(f'https://searchconsole.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query',
                       headers={'Authorization': f'Bearer {token}'}, json=body, timeout=30)
        rows = r.json().get('rows', []) if r.status_code == 200 else None
        return rows if rows is None or all(isinstance(x, dict) for x in rows) else None
    except Exception:
        return None


def _stats(row):
    return (f'노출 {row.get("impressions", 0):.0f} · 클릭 {row.get("clicks", 0):.0f}'
            f' · CTR {row.get("ctr", 0) * 100:.1f}% · 평균 {row.get("position", 0):.1f}위')


def _row_line(row):
    return f'   · {row["keys"][0]} | {_stats(row)}'


def weekly_text(total, queries, pages, start, end, today):
    """검색 노출이 처음 잡히는 순간을 알린다. 서치콘솔은 최근 2~3일치가 늦게 반영된다."""
    lines = [f'📈 [{TITLE}] 주간 검색 리포트 {today}', f'기간 {start} ~ {end} (최근 2~3일은 반영 전)', '']
    if total is None or queries is None or pages is None:
        return '\n'.join(lines + ['⚠️ 서치콘솔 조회 불가(서비스 계정 권한 확인)'])
    summary = total[0] if total else {}
    lines.append(f'총합: {_stats(summary)}')
    if not summary.get('impressions'):
        lines += ['', '🔎 아직 노출이 없습니다. 첫 신호를 기다리는 중입니다(색인 대기 상태일 수 있음).']
        return '\n'.join(lines)
    lines += ['', '🚨 노출이 잡혔습니다. 신호가 온 검색어 주변 글을 우선 편성하고, 수요 등급 A 근거로 기록하세요.',
              '', '검색어 상위'] + [_row_line(r) for r in queries[:5]]
    lines += ['', '글 상위'] + [_row_line(r) for r in pages[:5]]
    return '\n'.join(lines)


def weekly_report(today):
    end = (datetime.fromisoformat(today) - timedelta(days=3)).date()
    start = end - timedelta(days=27)
    args = (start.isoformat(), end.isoformat())
    return weekly_text(search_rows(*args, limit=1), search_rows(*args, dimension='query'),
                       search_rows(*args, dimension='page'), *args, today)


def systemd_value(unit, prop):
    out = subprocess.run(['systemctl', '--user', 'show', unit, '-p', prop, '--value'], capture_output=True, text=True)
    return out.stdout.strip() or '확인 불가'


def timer_next():
    return systemd_value('technical-blog.timer', 'NextElapseUSecRealtime')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('kind', choices=('daily', 'verify', 'weekly'))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    today = kst_day(datetime.now(ZoneInfo('Asia/Seoul')))
    if args.kind == 'daily':
        state_dir = Path(os.environ.get('TECH_BLOG_STATE_DIR') or _legacy_root() / 'data/technical_blog')
        posted = json.loads((state_dir / 'state.json').read_text(encoding='utf-8'))['posted']
        catalogue = json.loads((ROOT / 'docs/posts/catalogue.json').read_text(encoding='utf-8'))
        text = daily_text(posted, len(catalogue), today, timer_next(), systemd_value('technical-blog.service', 'Result'))
    elif args.kind == 'weekly':
        text = weekly_report(today)
    else:
        text = verify_text(verify_recent(), today)
    print(text) if args.dry_run else send(text)


if __name__ == '__main__':
    main()
