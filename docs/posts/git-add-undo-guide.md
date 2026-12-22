# git add 취소: 첫 커밋 전에는 git restore가 실패했다, 상황별 명령 4가지

git add 취소에 흔히 쓰는 `git restore --staged`가 첫 커밋 전에는 실패했습니다. 이때는 `git reset`이나 `git rm --cached`가 됐습니다. 이미 커밋한 파일은 이 명령들만으로 기록에서 사라지지 않습니다.

## 스테이지에서 빼는 것과 기록에서 지우는 것은 다릅니다

저는 개인 프로젝트에서 `git add -A`를 썼다가 폴더에 있던 증권사 API 키 파일을 커밋 두 개에 넣었습니다. 커밋 기록에서 파일을 지웠고, 그 뒤로는 파일 경로를 하나씩 지정해 추가합니다.

아직 스테이지에만 있는지, 이미 커밋했는지에 따라 할 일이 다릅니다. 스테이지에서 빼는 명령은 과거 커밋을 지우지 않습니다.

![첫 커밋 여부와 이미 커밋했는지에 따라 취소 명령을 고르는 순서](asset:flow)

## 첫 커밋 전에는 HEAD를 찾지 못했습니다

새 저장소에서 가짜 키 파일 `secret.txt`와 `a.py`로 실험했습니다. 첫 커밋을 만들기 전에 다음 명령을 실행했습니다.

```bash
git restore --staged secret.txt
```

결과는 `fatal: could not resolve HEAD`, 종료 코드는 `128`이었습니다. 파일은 스테이지에 그대로 남았습니다. 첫 커밋이 없어 비교할 HEAD도 없기 때문입니다.

같은 조건에서 다음 두 명령은 각각 성공했고, 종료 코드는 모두 `0`이었습니다.

```bash
git reset secret.txt
```

이 명령 뒤에는 `secret.txt`가 추적 안 함 상태인 `??`로 돌아갔습니다.

```bash
git rm --cached secret.txt
```

파일은 폴더에 그대로 남았습니다.

## 커밋이 있으면 restore로 스테이지만 취소했습니다

커밋이 있는 저장소에서는 다음 명령이 성공했습니다. 파일 내용도 그대로였습니다.

```bash
git restore --staged secret.txt
```

| 상황 | 명령 | 확인한 결과 |
|---|---|---|
| 첫 커밋 전 | `git restore --staged secret.txt` | 실패, 스테이지 유지 |
| 첫 커밋 전 | `git reset secret.txt` | 성공, `??`로 돌아감 |
| 첫 커밋 전 | `git rm --cached secret.txt` | 성공, 파일은 남음 |
| 커밋이 있음 | `git restore --staged secret.txt` | 성공, 내용 유지 |

`--staged`를 빼면 전혀 다른 명령이 됩니다. 아래 명령은 작업 중인 수정 내용을 되돌립니다.

```bash
git restore secret.txt
```

## 이미 커밋한 파일은 이전 기록에 남았습니다

이미 커밋한 `secret.txt`에 `git rm --cached secret.txt`를 실행하고 새 커밋을 만들었습니다. 파일은 현재 목록에서 사라졌지만, 이전 커밋에서는 내용이 그대로 읽혔습니다.

```bash
git show HEAD~1:secret.txt
```

결과에는 `KEY=dummy`가 그대로 나왔습니다. 현재 목록에서 빼는 일과 기록에서 지우는 일은 다릅니다.

실제 비밀 키를 커밋했다면 기록을 정리하는 것과 별개로 키부터 새로 발급하는 것이 안전합니다.

## gitignore에 적어도 추적 중인 파일은 남았습니다

이미 추적 중인 `a.py`를 `.gitignore`에 추가한 뒤 파일을 수정했습니다. 그래도 `git status`에는 수정 상태인 `M`으로 표시됐습니다.

`.gitignore`는 아직 추적하지 않는 파일에만 효과가 있습니다. 이미 추적 중이라면 `git rm --cached`로 먼저 빼야 합니다.

## 코드와 참고 문서

2026-12-22에 git 2.43.0에서 새 저장소와 가짜 키 파일로 확인했습니다. 다른 버전에서는 오류 문구가 다를 수 있습니다.

- [git restore](https://git-scm.com/docs/git-restore)
- [git reset](https://git-scm.com/docs/git-reset)
- [git rm](https://git-scm.com/docs/git-rm)
- [gitignore](https://git-scm.com/docs/gitignore)
