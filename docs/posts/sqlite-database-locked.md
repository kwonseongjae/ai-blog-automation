# sqlite database is locked: timeout을 늘려도 바로 실패한 경우까지 재현했다

sqlite database is locked는 다른 연결이 쓰는 중이라 작업을 진행하지 못할 때 만나는 오류입니다. 쓰기 묶음을 짧게 하고 대기 시간인 timeout과 WAL을 살펴보되, 읽고 나서 쓰는 묶음은 BEGIN IMMEDIATE로 시작합니다.

## 같은 DB에 연결 두 개를 열어 재현했습니다

작은 예제로 잠김 오류를 재현했습니다. 운영 중 겪은 사고 기록은 아니며, 같은 DB 파일에 연결 두 개를 열고 한쪽이 끝나기 전에 다른 쪽에서 작업했습니다.

첫 연결은 트랜잭션을 열고 데이터를 쓴 뒤 잠시 끝내지 않았습니다. 트랜잭션은 여러 작업을 한 묶음으로 처리하는 단위입니다.

그동안 두 번째 연결로 읽거나 썼습니다. 조건에 따라 작업이 성공하기도 했고, 아래 오류가 나기도 했습니다.

```text
sqlite3.OperationalError: database is locked
```

기본 저널 방식인 DELETE에서는 첫 연결을 BEGIN EXCLUSIVE로 시작했습니다. WAL 실험에서는 BEGIN IMMEDIATE로 시작했으므로, 결과를 볼 때 시작 방식도 함께 봐야 합니다.

## 대기 시간과 작업 종류에 따라 결과가 달랐습니다

DELETE에서는 두 번째 쓰기의 timeout을 바꿔 비교했습니다. 읽기도 별도로 시도했고, WAL에서는 읽기와 쓰기를 각각 확인했습니다.

| 방식·첫 연결 시작 | 두 번째 작업 | timeout | 재현 결과 |
|---|---|---|---|
| DELETE·EXCLUSIVE | 쓰기 | 0초 | 바로 실패 |
| DELETE·EXCLUSIVE, 2초 유지 | 쓰기 | 1초 | 1.0초 뒤 실패 |
| DELETE·EXCLUSIVE, 2초 유지 | 쓰기 | 5초 | 3.6초 뒤 성공 |
| DELETE·EXCLUSIVE | 읽기 | 0초 | 바로 실패 |
| WAL·IMMEDIATE | 읽기 | 0초 | 이전 값 1건 읽기 성공 |
| WAL·IMMEDIATE | 쓰기 | 0초 | 실패 |

첫 연결이 2초 동안 잡고 있던 조건에서도 성공까지 측정한 시간은 3.6초였습니다. 이를 정확히 2초 뒤 성공한다고 읽으면 안 됩니다. 다른 작업이 많은 PC에서는 더 걸릴 수 있습니다.

## timeout은 잠금이 풀리기를 기다릴 때 효과가 있었습니다

timeout은 잠금을 없애는 설정이 아니라 기다리는 시간입니다. 첫 연결이 작업을 끝낼 수 있는 상황에서는 두 번째 연결에 기다릴 여유를 줍니다.

재현에서는 첫 연결이 2초 동안 쓰기 묶음을 유지했습니다. 두 번째 연결은 timeout 1초에서 실패했고, 5초에서는 기다린 뒤 성공했습니다.

Python sqlite3.connect의 timeout 기본값이 5초라는 점은 공식 문서에서 확인했습니다. 값을 따로 쓰지 않았다고 해서 전혀 기다리지 않는 상태는 아닙니다.

다만 대기 시간을 늘리는 것만으로 모든 잠김 오류가 해결되지는 않았습니다. 잠금이 곧 풀릴 상황인지, 현재 묶음을 다시 시작해야 하는 상황인지 구분해야 합니다.

## WAL에서는 읽기가 성공했지만 쓰기는 막혔습니다

WAL은 변경을 별도 파일에 먼저 쓰는 방식입니다. 첫 연결이 BEGIN IMMEDIATE로 쓴 뒤 끝내지 않은 동안에도 두 번째 연결의 읽기는 성공했습니다.

이때 읽힌 것은 아직 끝나지 않은 변경이 아니라 이전 값 1건이었습니다. 읽기가 성공했다는 결과와 새 변경이 보였다는 결과는 다릅니다.

같은 조건에서 두 번째 쓰기는 timeout 0초로 실패했습니다. WAL도 쓰기는 한 번에 하나이므로, 설정을 바꿔도 두 연결이 동시에 쓸 수는 없습니다.

WAL을 같은 PC 안에서 사용해야 하며 네트워크 폴더에서는 동작하지 않는다는 제한은 공식 문서에서 확인했습니다. 이 부분은 별도의 재현 결과로 다루지 않았습니다.

## 먼저 읽은 묶음은 timeout 5초여도 바로 실패했습니다

WAL에서 두 번째 연결을 BEGIN으로 시작하고 SELECT로 먼저 읽었습니다. 그사이 첫 연결이 한 줄을 쓰고 작업을 끝냈습니다.

이후 두 번째 연결에서 INSERT를 실행하자 timeout이 5초인데도 0.0초 만에 database is locked가 발생했습니다. 앞서 기다린 뒤 성공했던 쓰기와 다른 결과였습니다.

두 번째 연결은 이미 옛 상태를 읽은 묶음이라 기다려도 쓸 수 없었습니다. 이 경우에는 대기 시간을 더 주는 대신 묶음을 다시 시작해야 했습니다.

ROLLBACK으로 기존 묶음을 되돌린 뒤 BEGIN IMMEDIATE로 다시 시작하자 성공했습니다. 그래서 읽고 나서 쓸 묶음은 처음부터 BEGIN IMMEDIATE로 엽니다.

```python
conn = sqlite3.connect("app.db", timeout=10, isolation_level=None)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("BEGIN IMMEDIATE")
```

이 코드는 연결 설정과 묶음의 시작 부분입니다. 여기서도 쓰기 작업을 마친 뒤 commit이나 close를 빠뜨리지 않는지 확인해야 합니다.

## 설정을 바꾸기 전에 열린 작업부터 확인합니다

오류가 나오면 먼저 끝나지 않은 작업을 찾습니다. 이후 쓰기 묶음의 길이, 대기 시간, 읽기 방식, 묶음 시작 순서로 좁혀 갑니다.

![잠김 오류를 좁히는 순서](asset:flow)

1. commit이나 close를 빠뜨린 곳과 DB를 열어 둔 다른 프로그램을 찾습니다. DB 보기 도구도 포함합니다.
2. 쓰기 묶음 안에 네트워크 요청처럼 오래 걸리는 일이 있다면 밖으로 뺍니다.
3. 연결할 때 timeout을 지정합니다.
4. 읽기가 많으면 PRAGMA journal_mode=WAL을 적용합니다.
5. 그래도 바로 실패하면 읽고 나서 쓰는 묶음인지 확인하고 BEGIN IMMEDIATE로 시작합니다.

`-journal`이나 `-wal` 파일을 지워서 잠금을 풀려고 하지는 않습니다. 데이터가 손상될 수 있으므로, 파일 삭제 대신 연결과 작업이 끝나는 지점을 확인합니다.

## 코드와 참고 문서

2027-01-01에 WSL2 Linux, Python 3.12.3, SQLite 3.45.1에서 확인했으며, 운영 환경과 다른 실행 환경에서의 동작은 확인하지 않았습니다.

[전체 코드](https://github.com/kwonseongjae/ai-blog-automation/blob/main/samples/sqlite_locked_check.py)

- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [SQLite WAL](https://www.sqlite.org/wal.html)
- [SQLite 트랜잭션](https://www.sqlite.org/lang_transaction.html)
