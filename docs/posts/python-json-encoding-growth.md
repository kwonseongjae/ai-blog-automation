# python json 한글 깨짐: 읽는 인코딩 하나로 설정 파일이 34KB에서 3.1GB가 됐다

python에서 json 파일의 한글 깨짐을 만나면 쓰는 쪽과 읽는 쪽을 함께 살펴보면 됩니다. 두 곳 모두 `encoding="utf-8"`로 맞추는 것이 답입니다. 저장할 때만 지정하면 읽는 과정에서 글자가 달라질 수 있습니다.

## 로그인 만료처럼 보였지만 설정 파일이 커져 있었습니다

직접 운영하는 블로그 자동화에서 크롬이 시작 직후 종료됐습니다. 자동 로그인 복구도 멈춰 처음에는 로그인이 만료된 줄 알았습니다.

크롬이 읽는 설정 파일은 JSON, 즉 데이터를 텍스트로 저장하는 형식이었습니다. 2026-12-22에는 34KB였는데, 12월 29일에는 3,145,768,140바이트, 약 3.1GB가 됐습니다.

쓰고 있던 브라우저 자동화 라이브러리가 UTF-8로 저장된 파일을 `encoding="latin1"`로 읽고 다시 저장하고 있었습니다. 파일 안에는 영어가 아닌 글자가 들어간 음성 이름이 있었습니다.

## 잘못 읽은 글자를 저장할 때마다 크기가 늘었습니다

인코딩은 글자와 바이트를 서로 바꾸는 규칙입니다. UTF-8로 쓴 바이트를 latin1 규칙으로 읽으면 원래와 다른 글자로 해석됩니다.

그 상태를 다시 UTF-8로 저장하면서 파일이 커졌습니다. 실제 설정에서는 크롬을 켤 때마다 음성 이름의 해당 글자가 2배로 늘었습니다.

![깨진 글자가 불어나는 순서](asset:flow)

latin1은 어떤 바이트든 글자로 바꿔 주기 때문에 읽는 도중 오류가 나지 않았습니다. 읽기에 성공했다는 사실만으로는 글자가 온전하다고 판단할 수 없었고, 문제도 늦게 알아챘습니다.

## 열 번 반복하자 43바이트가 11,296바이트가 됐습니다

작은 파일로도 같은 흐름을 재현했습니다. `{"voice": "한국어 Español", "count": 1}`을 저장한 뒤 latin1로 읽고 UTF-8로 다시 쓰는 과정을 10번 반복했습니다.

| 반복 횟수 | latin1로 읽기 | UTF-8로 읽기 |
| --- | ---: | ---: |
| 처음 | 43바이트 | 43바이트 |
| 1회 | 54바이트 | 43바이트 |
| 2회 | 76바이트 | 43바이트 |
| 3회 | 120바이트 | 43바이트 |
| 5회 | 384바이트 | 43바이트 |
| 10회 | 11,296바이트 | 43바이트 |

latin1로 읽은 쪽은 원래 글자와 달라졌습니다. UTF-8로 읽고 쓴 쪽은 10번 모두 43바이트였고, 글자도 같았습니다.

아래는 잘못된 읽기를 반복하는 코드입니다. 비교할 때는 읽는 부분의 `"latin1"`을 `"utf-8"`로 바꾸고, 처음 파일을 만드는 부분부터 다시 실행하면 됩니다.

```python
import json
from pathlib import Path

path = Path("encoding_sample.json")
data = {"voice": "한국어 Español", "count": 1}

path.write_text(
    json.dumps(data, ensure_ascii=False),
    encoding="utf-8",
)

for _ in range(10):
    data = json.loads(path.read_text(encoding="latin1"))
    path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )
    print(path.stat().st_size)
```

## `\uc774`처럼 보이는 글자는 깨진 것이 아닙니다

Python 공식 문서에서 확인한 `json.dumps`의 기본값은 `ensure_ascii=True`입니다. 영어 중심의 문자 집합인 ASCII로 표현하도록, 한글을 이스케이프라는 표기법으로 바꿉니다.

```python
json.dumps({"이름": "성재"})
# '{"\\uc774\\ub984": "\\uc131\\uc7ac"}'
```

JSON 내용에 `{"\uc774\ub984": "\uc131\uc7ac"}`처럼 보이는 것은 정상입니다. `json.loads`로 읽으면 원래 글자로 돌아옵니다.

반면 latin1로 잘못 읽은 `"한국어"`는 `"í"`, `"ê"` 같은 글자로 시작합니다. 이 경우는 표시 방식만 달라진 것이 아니라 원래 글자와 달라진 상태입니다.

## 읽기를 고치거나 파일을 ASCII로 바꿨습니다

읽고 쓰는 코드를 직접 바꿀 수 있다면 양쪽에 UTF-8을 명시하면 됩니다. 한글을 파일에서도 그대로 보고 싶을 때는 `ensure_ascii=False`를 함께 씁니다.

```python
path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
data = json.loads(path.read_text(encoding="utf-8"))
```

잘못 읽는 도구를 고칠 수 없다면, 먼저 `json.dumps(data)` 기본값으로 저장해 ASCII만 남기는 방법이 있습니다. 이 방식도 실험했으며 latin1로 읽어도 글자가 같고, 10번 뒤에도 43바이트였습니다.

실제 자동화에는 두 번째 방법을 넣었습니다. 크롬을 켜기 전에 설정 파일을 ASCII로 바꾸고, 5MB가 넘는 파일은 버리고 새로 만들게 했습니다.

수정 뒤 1월 1일까지 파일은 34~36KB를 유지했습니다. 이 크기 변화는 실제 자동화에서 관찰한 결과이며, 앞의 작은 파일 반복 실험과는 구분해서 봐야 합니다.

## 두 번 읽고 쓴 뒤 크기를 비교했습니다

확인은 파일 크기부터 보면 됩니다. 같은 내용을 두 번 연속 읽고 쓴 뒤 크기가 같은지 비교하고, 읽어 낸 글자도 원래 내용과 같은지 확인합니다.

파일을 읽을 때 오류가 없었다는 것만으로 검사를 끝내면 놓칠 수 있습니다. 이번처럼 읽기는 성공해도 저장할 때마다 크기가 커지는 경우가 있기 때문입니다.

## 코드와 참고 문서

2027-01-01에 WSL2 Linux, Python 3.12.3에서 확인했으며, 다른 운영체제와 Python 버전은 확인하지 않았습니다. 반복 실험 결과와 공식 문서에서 확인한 기본 동작을 함께 정리했습니다.

[전체 코드](https://github.com/kwonseongjae/ai-blog-automation/blob/main/samples/json_encoding_growth.py)

- [Python json](https://docs.python.org/3/library/json.html)
- [Python open](https://docs.python.org/3/library/functions.html#open)
