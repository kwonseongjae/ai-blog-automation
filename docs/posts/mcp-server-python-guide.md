# MCP 서버 만들기 Python: 라이브러리 없이 68줄로 만들고 print가 섞이는 것까지 확인했다

MCP 서버 만들기는 Python 표준 라이브러리만으로도 됩니다. Codex(코덱스)와 Claude Code(클로드 코드)에 붙일 서버를 68줄로 만들었습니다. 다만 시작 로그로 넣은 `print` 한 줄이 통신에 섞였습니다.

## 표준 라이브러리로 요청과 응답을 살펴봅니다

예제 서버는 파이썬 표준 라이브러리인 `json`, `os`, `sys`만 사용합니다. 표준 입력에서 한 줄에 JSON 하나를 읽고, 표준 출력으로 응답을 한 줄씩 내보내는 학습용 서버입니다.

도구는 두 개입니다. `add`는 두 정수를 더하고, `word_count`는 단어 수를 셉니다.

통신 흐름을 보려고 만든 학습용입니다. 실제 서비스에 쓸 서버라면 공식 SDK를 검토하는 편이 낫습니다.

## 초기화와 도구 조회 뒤에 실행 요청이 옵니다

서버가 처리하는 요청은 `initialize`, `tools/list`, `tools/call`, `ping`입니다. 초기화 요청에는 버전과 이름을 답하고, 도구 목록 요청에는 사용할 수 있는 도구를 알려줍니다.

![초기화, 도구 목록, 도구 호출 순서로 요청이 오가는 과정](asset:flow)

| 요청 | 서버의 처리 |
| --- | --- |
| `initialize` | 버전과 이름 응답 |
| `tools/list` | 도구 목록 응답 |
| `tools/call` | 지정한 도구 실행 |
| `ping` | 빈 결과로 응답 |

`notifications/...`로 시작하는 알림에는 답하지 않습니다. 모르는 메서드가 들어오면 오류 코드 `-32601`을 돌려줍니다.

## 입력 한 줄을 읽고 응답 한 줄을 보냅니다

핵심 반복문은 아래와 같습니다. 빈 줄은 건너뛰고, JSON을 읽어 `handle`에 전달합니다. 반환값이 있을 때만 JSON으로 바꿔 표준 출력에 씁니다.

```python
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    reply = handle(json.loads(line))
    if reply is not None:
        sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
        sys.stdout.flush()
```

응답마다 줄바꿈을 붙이고 `flush()`를 호출합니다. 버퍼에 남은 응답을 바로 내보내기 위해서입니다.

알림에는 `handle`이 `None`을 돌려주므로 아무것도 출력하지 않습니다.

## 도구 실행 오류 뒤에도 다음 요청에 답했습니다

실험에서는 요청 5건과 알림 1건을 표준 입력으로 직접 전달했습니다. 조건별 실행 횟수는 1회입니다. 정상 조건에서는 JSON 응답이 5줄 나왔습니다.

`add(17, 25)`의 결과는 `42`였고 `isError`는 `false`였습니다. 반면 `add("열", 1)`은 정수 변환 오류를 반환했으며 `isError`는 `true`였습니다.

오류 내용은 `invalid literal for int() with base 10: '열'`이었습니다.

없는 도구를 호출했을 때는 `알 수 없는 도구: none`이 반환됐고, `isError`는 `true`였습니다. 이는 모르는 메서드에 반환하는 `-32601`과 구분해서 봐야 합니다.

도구 오류가 난 뒤에도 서버는 다음 요청에 답했고, 종료 코드는 `0`이었습니다.

## 시작 로그 한 줄이 응답 통로에 섞였습니다

서버 시작 부분에 `print("서버 시작")`을 넣자 표준 출력에 JSON이 아닌 줄이 1개 생겼습니다. 계산 기능을 바꾸지 않아도 출력 형식은 달라졌습니다.

같은 출력을 `file=sys.stderr`로 바꾸자 표준 출력에 섞인 줄은 0개였고, 표준 오류에는 1줄이 기록됐습니다. 로그를 어느 통로로 보내는지가 차이를 만들었습니다.

표준 출력은 이 서버의 통신 통로입니다. 확인용 로그는 `stderr`나 파일로 보내야 합니다.

앞선 글에서 같은 서버를 두 도구에 연결했을 때는, 연결된 뒤에도 도구 사용 허용이 따로 필요했습니다.

## 코드와 참고 문서

2026-12-22에 WSL2 Linux, Python 3.12에서 서버만 직접 시험했습니다. JSON이 아닌 줄을 두 도구가 무시하는지, 오류로 처리하는지는 확인하지 않았습니다.

- [예제 서버 전체 코드](https://github.com/kwonseongjae/ai-blog-automation/blob/main/samples/mcp_demo_server.py)
- [Claude Code MCP 문서](https://code.claude.com/docs/en/mcp)
- [Codex MCP 문서](https://developers.openai.com/codex/mcp)
