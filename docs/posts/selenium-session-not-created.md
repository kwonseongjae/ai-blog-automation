# session not created: Selenium에서 크롬 158에 드라이버 157은 되고 156은 막혔다

Selenium으로 크롬 158을 열 때 드라이버 157은 됐고, 156은 session not created 오류로 막혔습니다. 정작 매일 도는 작업을 멈춘 것은 너무 새로운 159였습니다. 설치된 크롬과 메이저 버전을 맞추자 다시 실행됐습니다.

## 오류 메시지에 두 버전이 함께 있었습니다

매일 도는 로그인 유지 작업이 브라우저 세션을 만들지 못하고 실패했습니다. 오류 메시지에는 다음 두 내용이 함께 나왔습니다.

`This version of ChromeDriver only supports Chrome version 159`

`Current browser version is 158.0.8127.36`

설치된 크롬은 158인데 드라이버는 159용이었습니다. 로그인 코드를 의심하기 전에 이 두 숫자부터 비교하면 됩니다. 비교할 것은 맨 앞의 메이저 버전입니다.

## 자동 다운로드가 설치된 크롬과 어긋났습니다

해당 작업은 드라이버를 자동으로 내려받는 별도 라이브러리를 쓰고 있었습니다. 드라이버 버전을 지정하지 않았고, 그 결과 설치된 크롬보다 새로운 159용 드라이버를 받았습니다.

드라이버를 누가 고르는지부터 확인해야 합니다. Selenium이 고르는지, 별도 라이브러리가 내려받는지에 따라 고칠 코드가 다릅니다.

## 드라이버만 바꿔 실행한 결과는 달랐습니다

같은 PC에서 크롬을 유지하고 드라이버만 바꿨습니다. 각 조건은 한 번씩 실행했으며, Selenium의 자동 선택도 별도로 확인했습니다.

| 선택 방식 | 드라이버 버전 | 결과 |
|---|---|---|
| 직접 지정 | 156.0.8078.80 | 실패 |
| 직접 지정 | 157.0.8103.78 | 성공 |
| 직접 지정 | 158.0.8127.36 | 성공 |
| 직접 지정 | 158.0.8127.88 | 성공 |
| Selenium 자동 선택 | 158.0.8127.107 | 성공 |

156용에서는 `SessionNotCreatedException`이 났고 `only supports Chrome version 156`이 표시됐습니다. 158용은 뒷자리가 크롬과 달라도 모두 실행됐습니다.

159용은 이 표가 아니라 앞서 말한 실제 작업에서 실패한 버전입니다.

## 157의 성공을 호환 규칙으로 삼지는 않았습니다

한 버전 낮은 157은 됐지만 한 버전 높은 159는 막혔습니다. 157이 왜 됐는지는 확인하지 못했고, 다른 환경에서도 된다는 보장은 없습니다. 그래서 기준은 메이저 버전을 똑같이 맞추는 것으로 잡았습니다.

## 설치된 버전을 읽어 선택에 반영했습니다

설치된 크롬에서 메이저 버전을 읽어 다운로드 라이브러리에 넘겼습니다. 고친 뒤 같은 작업이 정상 실행됐습니다.

![설치된 크롬 버전을 읽고 같은 버전의 드라이버를 골라 실행하는 순서](asset:flow)

```python
import subprocess

def chrome_major_version(chrome_bin):
    out = subprocess.run([chrome_bin, "--version"], capture_output=True, text=True, timeout=10).stdout
    return int(out.strip().split()[-1].split(".")[0])
```

같은 오류를 만나면 이 순서로 확인하세요.

1. 오류 메시지에서 드라이버의 지원 버전과 현재 브라우저 버전을 읽습니다.
2. `google-chrome --version`으로 설치된 크롬 버전을 확인합니다.
3. 드라이버를 누가 내려받는지 코드에서 확인합니다.
4. 해당 선택 지점에서 메이저 버전을 맞춥니다.

Selenium만 쓴다면 드라이버 경로를 고정하지 않는 편이 간단합니다. 위 실험에서도 자동 선택이 158용을 골라 실행됐습니다.

## 코드와 참고 문서

2026-12-22에 WSL2 Linux, Python 3.12, Selenium 4.31.1, 크롬 158.0.8127.36에서 화면 없이(headless) 조건별 1회 실행했습니다. Windows와 macOS는 확인하지 않았습니다.

- [Selenium Manager](https://www.selenium.dev/documentation/selenium_manager/)
- [ChromeDriver 버전 선택](https://developer.chrome.com/docs/chromedriver/downloads/version-selection)
- [Python subprocess](https://docs.python.org/3/library/subprocess.html)
