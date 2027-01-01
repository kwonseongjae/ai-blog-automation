# git worktree 사용법: 발행 폴더를 건드리지 않고 원고를 쓰는 법과 막힌 경우 4가지

git worktree 사용법을 찾고 있다면, 발행 폴더를 그대로 둔 채 원고를 쓰고 싶을 때부터 써 보면 됩니다. worktree는 저장소 하나에 작업 폴더를 여러 개 붙이는 기능으로, 원고는 별도 폴더에서 쓰고 검토한 내용만 합칠 수 있습니다.

## 발행기가 쓰는 폴더와 원고 폴더를 나눴습니다

매일 07:30에 글을 올리는 발행기는 저장소 폴더를 그대로 씁니다. 이 폴더에 원격 main에 없는 커밋, 즉 변경 기록이 있으면 발행을 멈추도록 해 두었습니다.

원고를 쓰다가 남긴 커밋도 발행을 막을 수 있는 구조입니다. 그래서 같은 저장소에 원고 폴더를 따로 붙이고, 검토가 끝난 내용만 main에 합치는 방식으로 작업했습니다.

worktree끼리는 커밋 기록을 함께 쓰지만, 폴더마다 다른 브랜치를 엽니다. 브랜치는 작업 흐름을 나눈 갈래라고 생각하면 됩니다.

![원고 폴더를 따로 두는 순서](asset:flow)

## 새 폴더에서 drafts 브랜치를 열었습니다

원본 저장소 폴더에서 다음 명령을 실행했습니다. 원고 폴더를 만들면서 drafts라는 새 브랜치도 함께 만듭니다.

```bash
git worktree add ../blog-drafts -b drafts
```

```text
Preparing worktree (new branch 'drafts')
```

종료 코드는 성공을 뜻하는 0이었습니다. 목록을 조회하면 원본 폴더는 main, 새 폴더는 drafts를 열고 있음을 볼 수 있습니다.

```bash
git worktree list
```

```text
~/lab/blog         9f6c837 [main]
~/lab/blog-drafts  9f6c837 [drafts]
```

원고 폴더에서 draft.md를 커밋해도 원본 폴더에 그 파일이 나타나지는 않았습니다. 하지만 원본 폴더에서 아래 명령을 실행하자 해당 커밋이 바로 보였습니다.

```bash
git log drafts
```

이때 push나 pull로 원격 저장소와 주고받을 과정은 없었습니다. 파일이 보이는 작업 폴더는 나뉘어 있어도, 커밋 기록은 같은 저장소에 있기 때문입니다.

## 새 폴더에는 .env가 없었습니다

새 폴더에는 커밋된 파일만 있었습니다. 원본 폴더의 .env는 Git 추적에서 제외할 항목을 적는 .gitignore에 들어 있어 새 폴더에 없었습니다.

필요한 설정 파일은 새 폴더에도 직접 준비해야 합니다. 원본에서 실행되던 작업을 이어 간다면, 설정 파일까지 함께 생겼다고 생각하지 말고 먼저 확인합니다.

새 폴더의 .git도 일반 저장소와 모양이 달랐습니다. 폴더가 아니라 원본 위치를 적은 파일이었으므로, 이를 원본의 .git 폴더와 같은 것으로 보고 다루면 안 됩니다.

## 브랜치 사용과 정리 과정에서 네 번 막혔습니다

연습 저장소에서 직접 실행해 실패를 확인한 경우는 아래 네 가지입니다. 종료 코드와 함께 보면 어느 단계에서 막혔는지 구분할 수 있습니다.

| 시도 | 막힌 이유 | 종료 코드 | 다음 행동 |
|---|---|---|---|
| 원고 폴더에서 main으로 전환 | 원본 폴더가 main 사용 중 | 128 | 별도 브랜치 사용 |
| main으로 새 폴더 추가 | 원본 폴더가 main 사용 중 | 128 | 새 브랜치 생성 |
| 수정 파일이 있는 폴더 제거 | 수정·미추적 파일이 남음 | 128 | 커밋하거나 임시 보관 |
| 사용 중인 drafts 삭제 | worktree가 브랜치 사용 중 | 1 | worktree부터 제거 |

첫 번째와 두 번째는 같은 제한에 걸렸습니다. 아래 두 명령 모두 원본 폴더가 이미 main을 열고 있어 실패했습니다.

```bash
# 원고 폴더에서
git switch main
# 원본 폴더에서
git worktree add ../x main
```

```text
fatal: 'main' is already used by worktree at '~/lab/blog'
```

같은 브랜치를 두 폴더에서 열 수 없으므로, 새 작업 폴더에는 앞서 쓴 -b 옵션으로 새 브랜치 이름을 줍니다. 폴더 이름만 바꿔서는 이 제한을 피할 수 없습니다.

세 번째는 수정 중인 파일을 남겨 둔 채 원고 폴더를 제거했을 때입니다. 아래 명령은 변경이 남았다는 메시지와 함께 실패했습니다.

```bash
git worktree remove ../blog-drafts
```

```text
fatal: '../blog-drafts' contains modified or untracked files, use --force to delete it
```

--force는 그 변경을 버리므로 먼저 커밋하거나 stash로 임시 보관합니다. stash는 폴더끼리 공유되며, 원고 폴더에서 보관한 내용이 원본의 목록에도 보였습니다.

```bash
git stash list
```

```text
stash@{0}: WIP on drafts: 0cbd70d draft
```

네 번째는 worktree를 남겨 두고 브랜치부터 지우려던 경우입니다. 아래 명령은 drafts를 worktree가 사용 중이라는 이유로 실패했습니다.

```bash
git branch -d drafts
```

```text
error: cannot delete branch 'drafts' used by worktree at '~/lab/blog-drafts'
```

## 합친 뒤 폴더와 브랜치를 차례로 지웠습니다

검토를 마친 뒤 원본 폴더에서 drafts를 합쳤습니다. 실행 결과는 Fast-forward였고, 이때 원본 폴더에도 draft.md가 들어왔습니다.

```bash
git merge drafts
```

그다음 원고 폴더를 제거하고 브랜치를 지웠습니다. 이 순서로 실행하자 두 명령 모두 종료 코드 0으로 끝났습니다.

```bash
git worktree remove ../blog-drafts
git branch -d drafts
```

## 폴더를 손으로 옮긴 뒤 연결 정보가 끊겼습니다

폴더를 mv로 직접 옮기자 worktree 목록에 prunable 표시가 붙었습니다. 그 상태에서 아래 명령을 실행하니 연결 정보가 지워졌습니다.

```bash
git worktree prune
```

이후 옮긴 폴더에서는 저장소로 인식되지 않는 오류가 나왔습니다. 이 흐름은 직접 실행해 확인했습니다.

```text
fatal: not a git repository
```

폴더 이동에는 worktree의 move 명령을 쓰고, 이미 옮겼다면 prune 전에 옮긴 폴더에서 repair 명령을 쓰는 방법을 공식 문서에서 확인했습니다. 아래 두 명령은 직접 실행하지 않았습니다.

```bash
git worktree move ../blog-drafts ../blog-drafts-moved
```

```bash
git worktree repair
```

## 코드와 참고 문서

2027-01-01에 WSL2 Linux, git 2.43.0에서 위 생성·조회·실패·병합·정리 동작을 확인했으며, 다른 환경과 move·repair 실행 결과는 확인하지 않았습니다.

- [git worktree](https://git-scm.com/docs/git-worktree)
- [gitignore](https://git-scm.com/docs/gitignore)
