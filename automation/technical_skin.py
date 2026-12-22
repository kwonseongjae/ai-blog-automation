"""Odyssey의 글·카테고리·검색·댓글을 보존하는 학습 블로그 화면."""
import re
from pathlib import Path
from urllib.parse import quote

from automation.learning_blog import CATEGORIES, REPOSITORY, validate_url

BLOG_TITLE = 'Jack의 AI 개발노트'
# 대문 질문과 답: 처음 쓰는 사람이 실제로 막히는 질문 → 짧은 답 → 확인한 글.
START_HERE = (
    ('AI 에이전트는 챗봇이랑 뭐가 달라요?', '차이를 먼저 보고, 처음 맡기기 좋은 일 3가지부터 해 보세요.', 'https://jacks-aiblog.tistory.com/3'),
    ('설치했는데 명령을 못 찾는대요', 'WSL의 PATH와 로그인 상태를 차례로 확인하면 됩니다.', 'https://jacks-aiblog.tistory.com/4'),
    ('지침 파일을 써 놨는데 안 따라요', '이름·위치·크기를 하나씩 바꾸며 표식 한 줄로 확인해 봅니다.', 'https://jacks-aiblog.tistory.com/17'),
    ('어떤 모델을 골라야 하죠?', '같은 버그를 여러 모델에 맡겨 본 결과를 비교했습니다.', 'https://jacks-aiblog.tistory.com/12'))
# 대문 주제 목록: CATEGORIES 순서와 같은 한 줄 설명
TOPIC_NOTES = ('설치, 로그인, 지침 파일, 권한 같은 첫 설정', '같은 과제를 맡겨 보고 차이를 기록합니다',
               '직접 만든 프로젝트에 쓴 방법과 고른 이유', '막힌 증상에서 원인을 찾고 다시 확인한 과정', '반복 작업을 줄이는 작은 스크립트')
PRINCIPLES = ('실행한 명령과 결과', '확인한 날짜와 환경', '공식 문서 링크')
# 사이드바 안내 상자: (제목, 설명, 주소). 주소는 내 블로그 글이나 내 저장소만 허용한다.
ABOUT_URL = 'https://jacks-aiblog.tistory.com/pages/about'
SIDE_LINKS = (('블로그 소개', '지키는 기준과 글을 만드는 방법', ABOUT_URL),
              ('24일 멈춘 발행기 고치기', '이 블로그를 올리는 프로젝트의 실패 기록', 'https://jacks-aiblog.tistory.com/18'),
              ('실습 코드', '글에 쓴 코드와 실행 기록', REPOSITORY))
# 검색엔진 소유 확인 태그(공개 값). 서치콘솔·서치어드바이저 확인이 끝난 뒤에도 지우지 않는다.
VERIFY = ('<meta name="google-site-verification" content="kiT270Ci3IlqxFGJc5FkJyqgmk1WbyalXPzMM0uSE6E" />\n'
          '<meta name="naver-site-verification" content="8e426f4aff52279727befdfbbe719b39b53f3cd4" />')
CSS = '<style id="learning-style">\n' + Path(__file__).with_suffix('.css').read_text().strip() + '\n</style>'
EXTRAS = '<script id="learning-extras">\n' + Path(__file__).with_name('technical_skin_extras.js').read_text().strip() + '\n</script>'
SCRIPT = '<script id="learning-widgets">\n' + Path(__file__).with_suffix('.js').read_text().strip() + '\n</script>'


def navigation():
    topics = ''.join(f'<li><a href="/category/{quote(name)}">{name}</a></li>' for name in CATEGORIES)
    return f"""<!-- learning-navigation:start -->
<nav class="learning-navigation" aria-label="블로그 메뉴"><a href="/">전체 글</a><details class="learning-menu"><summary>주제별 보기</summary><ul>{topics}</ul></details><a href="/tag">태그</a><a href="{REPOSITORY}" target="_blank" rel="noopener">GitHub 코드</a><a href="/rss">RSS</a></nav>
<!-- learning-navigation:end -->"""


def side_promo():
    items = []
    for title, note, url in SIDE_LINKS:
        if not url.startswith(REPOSITORY) and url != ABOUT_URL:
            validate_url(url)
        items.append(f'<li><a href="{url}"><strong>{title}</strong><span>{note}</span></a></li>')
    return '<section class="learning-promo" aria-label="먼저 볼 것"><h3>먼저 볼 것</h3><ul>' + ''.join(items) + '</ul></section>'


def start_here():
    items = ''.join(f'<li class="learning-ask"><a href="{validate_url(url)}"><q>{ask}</q><span>{answer}</span></a></li>'
                    for ask, answer, url in START_HERE)
    return f'<div class="learning-talk"><h3>처음에 많이 막히는 질문</h3><ul>{items}</ul></div>'


def home():
    topics = ''.join(f'<li><a href="/category/{quote(name)}"><strong>{name}</strong><span>{note}</span><em data-count-for="{quote(name)}"></em></a></li>'
                     for name, note in zip(CATEGORIES, TOPIC_NOTES, strict=True))
    rules = ''.join(f'<li>{text}</li>' for text in PRINCIPLES)
    return f"""<!-- learning-home:start -->
<section id="learning-home" class="learning-home" aria-labelledby="learning-title">
  <div class="learning-lead-block">
    <p class="learning-hello">AI로 도구를 만드는 개발자 Jack입니다</p>
    <h2 id="learning-title">막히는 곳마다,<br>먼저 해 보고 알려드릴게요</h2>
    <p class="learning-lead">AI 코딩 도구를 처음 쓰는 분을 위한 노트입니다. 직접 실행한 명령과 결과, 실패했던 이유까지 순서대로 적습니다.</p>
    <p class="learning-keep">글마다 남기는 것</p>
    <ul class="learning-principles">{rules}<li><a class="learning-repo" href="{REPOSITORY}" target="_blank" rel="noopener">GitHub에 올린 코드</a></li></ul>
  </div>
  {start_here()}
</section>
<nav class="learning-topics" aria-label="주제">
  <h3>주제별로 읽기</h3>
  <ul>{topics}</ul>
</nav>
<!-- learning-home:end -->"""


PROFILE = """<section class="learning-profile" aria-label="블로그 소개"><h3 class="title-sidebar">Jack</h3><p>AI로 작은 도구를 만들고,<br>처음 쓰는 분도 따라올 수 있게<br>과정을 풀어 적습니다.</p><p>안 된 방법과 그 이유도<br>빼지 않고 남깁니다.</p></section>"""

COVER = '<span class="learning-cover" aria-hidden="true"><span class="learning-cover-category">[##_list_rep_category_##]</span><strong>[##_list_rep_title_text_##]</strong></span>'


def _sidebar(match):
    body = match[1]
    if 'class="box-profile' in body or 'class="learning-profile"' in body:
        body = '<!-- 프로필 -->\n' + PROFILE + side_promo()
    if 'class="box-category' in body and 'learning-category-title' not in body:
        body = re.sub(r'(<div class="box-category[^\"]*">)', r'\1<h3 class="title-sidebar learning-category-title">주제별 기록</h3>', body, count=1)
    body = body.replace('>학습 주제</h3>', '>주제별 기록</h3>')
    body = body.replace('<h3 class="title-sidebar blind">최근글과 인기글</h3>', '<h3 class="title-sidebar">최근 학습 글</h3>')
    return '<s_sidebar_element>' + body + '</s_sidebar_element>'


def transform(source):
    source = re.sub(r'<style id="learning-style">.*?</style>\n?', '', source, flags=re.S)
    source = re.sub(r'\n?<!-- learning-home:start -->.*?<!-- learning-home:end -->', '', source, flags=re.S)
    source = re.sub(r'\n?<!-- learning-navigation:start -->.*?<!-- learning-navigation:end -->', '', source, flags=re.S)
    source = re.sub(r'<script id="learning-widgets">.*?</script>\n?', '', source, flags=re.S)
    source = re.sub(r'<script id="learning-extras">.*?</script>\n?', '', source, flags=re.S)
    source = re.sub(r'<meta name="(?:google|naver)-site-verification"[^>]*>\s*', '', source)
    if '</head>' not in source or '<div class="area-main">' not in source:
        raise ValueError('확인된 Odyssey 스킨 구조가 아닙니다')
    source = re.sub(r'<s_sidebar_element>(.*?)</s_sidebar_element>', _sidebar, source, flags=re.S)
    if 'class="learning-cover"' not in source:
        image = '<img src="[##_list_rep_thumbnail_raw_url_##]" class="img-thumbnail" role="presentation">'
        source = source.replace(image, image + COVER, 1)
        source = re.sub(r'(<a\b[^>]*?href="\[##_list_rep_link_##\]"[^>]*)(>\s*<p class="thumbnail")',
                        r'\1 aria-label="[##_list_rep_title_text_##]"\2', source, count=1)
    footer = BLOG_TITLE + ' · 학습과 실습 기록'
    source = source.replace('[##_var_footerCopyright_##]', footer)
    source = source.replace('권성재의 기술노트 · 코드와 함께 쌓는 학습 기록', footer)
    source = source.replace('</head>', VERIFY + '\n' + CSS + '\n</head>', 1)
    if '</h1>' in source and '</header>' in source:
        source = source.replace('</h1>', '</h1>\n' + navigation(), 1)
    elif '</header>' in source:
        source = source.replace('</header>', '</header>\n' + navigation(), 1)
    source = source.replace('<div class="area-main">', '<div class="area-main">\n' + home(), 1)
    return source.replace('</body>', SCRIPT + '\n' + EXTRAS + '\n</body>', 1)
