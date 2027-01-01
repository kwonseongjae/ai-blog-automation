// 버튼을 누른 탭에서만 실행한다. 원고는 확장 폴더의 draft.json에서 읽는다.
async function fillTab(tabId) {
  const draft = await (await fetch(chrome.runtime.getURL("draft.json"))).json();
  const [{ result }] = await chrome.scripting.executeScript({ target: { tabId }, func: fill, args: [draft] });
  return result;
}

function fill(draft) {
  const title = document.querySelector("#title");
  const body = document.querySelector("#editor");
  if (!title || !body) return "편집 칸을 찾지 못했습니다";
  if (body.textContent.trim()) return "이미 내용이 있어 넣지 않았습니다";
  title.value = draft.title;
  title.dispatchEvent(new Event("input", { bubbles: true }));
  for (const line of draft.lines) {
    const p = document.createElement("p");
    p.textContent = line;
    body.append(p);
  }
  body.dispatchEvent(new Event("input", { bubbles: true }));
  return `문단 ${draft.lines.length}개를 넣었습니다`;
}

chrome.action.onClicked.addListener((tab) => fillTab(tab.id).then(console.log));
