# Jack의 AI 개발노트

[jacks-aiblog.tistory.com](https://jacks-aiblog.tistory.com/)에 올리는 글의 원고, 실습 코드, 발행기를 모은 저장소입니다. AI 코딩 도구를 처음 쓰는 분이 따라 할 수 있도록 실행한 명령과 결과, 막혔던 이유를 함께 남깁니다.

글이 공개되면 발행기가 주소와 날짜를 [발행 기록](docs/posts/publication-log.json)에 적어 이 저장소에 올립니다. 블로그 글과 코드를 언제든 맞춰 볼 수 있습니다.

## 먼저 읽을 글

**블로그 발행기를 만들고 고친 기록**
- [티스토리 자동 발행이 24일 멈춘 이유](https://jacks-aiblog.tistory.com/18): 로그인 만료보다 기록 순서가 문제였다
- [터미널에서는 되는데 예약 실행에서는 파일을 못 찾는 이유](https://jacks-aiblog.tistory.com/2)

**AI 코딩 도구를 비교하고 고른 기록**
- [AI 코딩 모델 선택 기준](https://jacks-aiblog.tistory.com/12): 같은 버그 수정을 여러 모델로 돌려 본 결과
- [지침 파일이 적용 안 될 때 점검하는 순서](https://jacks-aiblog.tistory.com/17): 조건을 하나씩 바꿔 확인

**도구를 직접 연결한 기록**
- [Codex exec에서 MCP 승인 설정이 막힐 때](https://jacks-aiblog.tistory.com/15)

## 발행기가 하는 일

티스토리는 2024년 2월 Open API를 종료했습니다. 그래서 브라우저로 글을 올리고, 올린 뒤 공개 페이지를 다시 읽어 확인합니다.

```
원고 검토 → 원고·코드 검사 → 로그인 확인 → '확인 대기' 기록 → 업로드 → 공개 글 대조 → 발행 기록·push
```

- 매일 07:30(한국 시간)에 검토를 마친 원고를 한 편 올립니다. 원고가 없으면 쉽니다.
- 로그인을 먼저 확인합니다. 만료됐으면 아무 기록도 남기지 않고 끝나, 다음 실행이 그대로 이어집니다.
- 업로드 뒤 결과를 확신할 수 없으면 다시 올리지 않고 사람의 확인을 기다립니다. 같은 글이 두 번 올라가는 것을 막기 위해서입니다.
- 실패하면 원인과 할 일을 텔레그램으로 알립니다.
- 카카오 비밀번호 입력과 추가 인증은 자동화하지 않습니다.

첫 두 규칙은 실제로 24일 멈춘 뒤에 고친 것입니다. 자세한 이유는 위의 첫 글과 [안정화 설계](docs/architecture.md)에 있습니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| [`docs/posts/`](docs/posts/) | 원고, 그림, 실행 근거, 발행 기록 |
| [`labs/`](labs/learning_basics.py) | 글에 나온 예제 7개. 파일 하나로 실행된다 |
| [`samples/`](samples/) | 훅, MCP 서버, 스크립트 실행, 발행 대기열 예제 |
| [`automation/`](automation/) | 원고 검사, 발행, 블로그 화면, 알림 |
| [`deploy/`](deploy/) | systemd 예약 설정 |
| [`tests/`](tests/) | 발행기와 화면 검사 |

## 실행해 보기

```bash
python3 -m labs.learning_basics timezone     # 예제 하나 실행
python3 -m unittest discover -s tests -v     # 전체 검사
node tests/check_skin_widgets.js             # 화면 동작 검사
```

운영 방법은 [docs/learning-blog-operations.md](docs/learning-blog-operations.md)에 있습니다.

## 이전 시스템

이 발행기는 [주식투자 가이드](https://jack-0314.tistory.com)를 자동으로 운영하던 시스템에서 나왔습니다. 그때는 글 생성까지 자동이었지만 검색 유입이 줄었고, 지금은 두 블로그 모두 사람이 검토한 글만 올립니다. 당시 만든 발행 대기열은 [`samples/publish_queue.py`](samples/publish_queue.py)에 남겨 두었고, 전체 과정은 [전자책](https://kwonseongjae.github.io/ebook-landing/)에 정리했습니다.

브라우저 자동화는 플랫폼의 이용약관에 영향을 받습니다. 적용하기 전에 해당 서비스의 정책을 확인하세요.
