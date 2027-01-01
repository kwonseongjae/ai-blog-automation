# 크롬 확장프로그램 만들기: 버튼 한 번으로 원고를 편집 화면에 넣는 최소 예제

크롬 확장프로그램 만들기를 시작할 때, 반복하던 원고 붙여넣기를 버튼 하나로 줄여 볼 수 있습니다. 이번 예제는 manifest.json, background.js, draft.json으로 제목과 본문을 채우고, 확인·저장·발행은 사람이 맡습니다.

## 반복하던 원고 옮기기만 버튼에 맡겼습니다

블로그 원고를 편집 화면에 옮길 때 복사해 붙이는 일이 반복됐습니다. 확장프로그램으로 만든 이유는 이 입력 작업을 브라우저의 버튼에 연결하려는 것이었습니다.

실제로 쓰는 확장은 비공개입니다. 여기서는 같은 구조를 보여 주려고 새로 만든 연습용 코드를 살펴봅니다.

파일마다 맡은 일을 나누면 어디를 고칠지 찾기 쉽습니다. 입력할 원고와 버튼의 동작을 따로 두고, 연습용 편집 화면도 준비했습니다.

| 파일 | 맡은 일 |
| --- | --- |
| manifest.json | 이름·권한·버튼 설정 |
| background.js | 버튼을 눌렀을 때 실행할 동작 |
| draft.json | 편집 화면에 넣을 원고 |
| page.html | 연습용 편집 화면 |

## manifest.json에 버튼과 권한을 선언했습니다

매니페스트는 확장의 기본 설정 파일입니다. 아래 내용은 확장 이름과 버튼, 실행 파일, 사용할 권한을 선언합니다.

```json
{
  "manifest_version": 3,
  "name": "원고 채우기 예제",
  "version": "1.0",
  "action": { "default_title": "원고 채우기" },
  "background": { "service_worker": "background.js" },
  "permissions": ["activeTab", "scripting"]
}
```

activeTab은 사용자가 버튼을 누른 탭에 잠깐 접근할 권한을 줍니다. scripting은 그 페이지 안에서 코드를 실행할 때 사용하는 권한입니다.

service_worker는 버튼 클릭 같은 이벤트를 받아 처리하는 실행 부분입니다. 여기서는 background.js가 그 일을 맡습니다.

## background.js는 원고를 읽어 페이지로 보냅니다

버튼을 누르면 draft.json을 읽고, 현재 탭 안에서 fill 함수를 실행하는 구조입니다. chrome.scripting.executeScript는 지정한 탭으로 함수를 보내 실행하는 API입니다.

```javascript
async function fillTab(tabId) {
  const draft = await (await fetch(chrome.runtime.getURL("draft.json"))).json();
  const [{ result }] = await chrome.scripting.executeScript({ target: { tabId }, func: fill, args: [draft] });
  return result;
}
chrome.action.onClicked.addListener((tab) => fillTab(tab.id).then(console.log));
```

이 코드는 동작의 중심 부분입니다. 페이지 안에서 실행할 fill 함수까지 포함한 전체 코드는 마지막의 저장소에서 볼 수 있습니다.

![버튼을 눌렀을 때 일어나는 일](asset:flow)

fill은 제목 칸 #title과 본문 칸 #editor를 찾습니다. 편집 칸에 이미 내용이 있으면 덮어쓰지 않고 “이미 내용이 있어 넣지 않았습니다”를 돌려줍니다.

문단은 HTML로 해석하는 innerHTML 대신 글자로 넣는 textContent를 사용합니다. 입력 뒤에는 값이 바뀌었음을 알리는 input 이벤트를 보내 페이지에도 변경을 전달합니다.

## 확장 관리 화면에서 폴더를 올립니다

공식 시작 문서는 확장 관리 화면에서 폴더를 불러오는 절차를 안내합니다. 주소창에 아래 주소를 입력해 이동합니다.

```text
chrome://extensions
```

개발자 모드를 켜고 ‘압축해제된 확장 프로그램을 로드합니다’를 선택합니다. 이어서 manifest.json이 들어 있는 폴더를 고릅니다.

코드를 고친 뒤에는 같은 화면에서 확장을 새로고침합니다. 파일 수정과 확장 다시 읽기를 한 쌍으로 기억해 두면 됩니다.

## 시험 실행에서 문단과 변경 알림을 확인했습니다

프로그램으로 실행했을 때 반환된 결과는 “문단 2개를 넣었습니다”였습니다. 제목 칸에는 “연습 원고”가 들어갔고, 본문은 아래와 같았습니다.

```text
첫 문단입니다.
<b>태그는 글자로 들어갑니다</b>
```

두 번째 문단은 굵은 글씨로 바뀌지 않고 태그까지 글자로 들어갔습니다. 페이지의 상태 글도 “제목 5자”로 바뀌어 input 이벤트가 전달된 것을 확인했습니다.

이 실행에서는 시험용 사본에 연습 주소 접근 권한을 더했습니다. 추가한 host_permissions는 다음과 같으며, 앞의 기본 설정에는 들어 있지 않습니다.

```json
"host_permissions": ["http://127.0.0.1/*"]
```

따라서 이 결과는 연습 주소 권한을 추가한 프로그램 실행의 결과입니다. 버튼을 마우스로 직접 누르는 방식은 실행하지 않았습니다.

## 권한과 명령줄 로드에서 각각 막혔습니다

첫 번째는 activeTab만 둔 채 버튼을 누르지 않고 프로그램으로 실행했을 때입니다. 다음 권한 오류가 발생했습니다.

```text
Cannot access contents of the page. Extension manifest must request permission to access the respective host.
```

activeTab은 설치만으로 페이지 접근을 허용하지 않습니다. 사용자가 버튼을 누른 탭에 잠깐 권한을 주므로 모든 사이트 권한을 요청하지 않아도 됩니다.

두 번째는 명령줄의 확장 로드 옵션이었습니다. 테스트용 크롬인 Chrome for Testing 158에서는 로드됐지만, 일반 크롬 158에서는 로드되지 않았습니다.

```text
--load-extension
```

일반 크롬에서는 앞서 설명한 확장 관리 화면으로 올립니다. 같은 버전 번호라도 이 실행 방식의 결과는 달랐습니다.

자동 저장과 발행은 일부러 넣지 않았습니다. 사람이 입력된 내용을 살펴보고 다음 동작을 결정하는 범위로 잡았습니다.

실제 편집기는 칸 이름이 다르고 예고 없이 바뀔 수 있습니다. 칸을 찾지 못하면 아무것도 넣지 않고 멈추게 합니다. 실제 서비스에 쓰기 전에는 약관이 자동 입력을 허용하는지도 봅니다.

## 코드와 참고 문서

2027-01-01에 WSL2 Linux, 테스트용 크롬 158.0.8127.36, Playwright로 프로그램 실행을 확인했으며, 버튼 직접 클릭과 실제 편집기 동작은 확인하지 않았습니다.

[전체 코드](https://github.com/kwonseongjae/ai-blog-automation/tree/main/samples/draft_filler_extension)

- [크롬 확장 시작하기](https://developer.chrome.com/docs/extensions/get-started/tutorial/hello-world)
- [activeTab 권한](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab)
- [chrome.scripting](https://developer.chrome.com/docs/extensions/reference/api/scripting)
