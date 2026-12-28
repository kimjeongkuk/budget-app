# 나만의 용돈 기입장 (budget-app)

수입과 지출을 터미널에서 기록하고 관리하는 파이썬 콘솔 가계부입니다.

> 필수 요구사항과 보너스 과제를 모두 구현했습니다. 단계별 수행 기록과 실행 화면(증적)은 7장에 있습니다.
> 로그와 화면의 PC 계정명은 가렸습니다.

## 1. 실행 환경

| 항목 | 내용 |
| --- | --- |
| 운영체제 / 터미널 | Windows / PowerShell (VS Code) |
| Python | 3.12.10 (3.10 이상 필요) |
| Git | 2.56.0.windows.4 |
| 외부 라이브러리 | 없음 (표준 라이브러리만 사용) |

## 2. 실행 방법

저장소 폴더(`budget-app`)에서 실행합니다. 설치할 것은 없습니다.

```powershell
python -m budget_app <command> [options]
python -m budget_app --help
python -m budget_app <command> --help
```

옵션은 `-limit`과 `--limit`처럼 하이픈 하나와 둘을 모두 쓸 수 있습니다. 이 문서의 예시는 `--`로 적었습니다.

## 3. 저장 파일 위치와 형식

- 기본 위치: `./data` (`--data-dir` 옵션으로 변경)
- 형식: JSONL (한 줄에 데이터 1건, UTF-8)
- 실행 기록은 같은 폴더의 `app.log`에, 백업은 `backups` 폴더에 남습니다.
- `data` 폴더는 개인 데이터이므로 `.gitignore`로 GitHub 업로드를 막았습니다.

| 파일 | 내용 | 한 줄의 예 |
| --- | --- | --- |
| `transactions.jsonl` | 거래 | `{"id": "TX-000001", "type": "expense", "date": "2024-01-15", "amount": 15000, "category": "food", "memo": "점심", "tags": ["meal"]}` |
| `categories.jsonl` | 카테고리 | `{"name": "food"}` |
| `budgets.jsonl` | 월 예산 | `{"month": "2024-01", "amount": 500000}` |
| `recurring.jsonl` | 반복 규칙 (보너스) | `{"id": "RC-000001", "type": "expense", "day": 31, "amount": 500000, "category": "etc", "memo": "월세"}` |

### 3-1. JSONL을 선택한 이유 (CSV와 비교)

| 비교 항목 | JSONL | CSV |
| --- | --- | --- |
| 데이터 타입 | 숫자, 문자, 리스트를 구분해 저장 | 모두 글자라서 읽을 때마다 변환 필요 |
| 태그 같은 목록 | `["meal", "회사"]`로 그대로 저장 | 쉼표로 이어 붙이고 다시 나눠야 함 |
| 항목 추가 | 새 항목을 넣어도 기본값을 두면 이전 줄을 읽을 수 있음 | 열 구성이 바뀌면 헤더와 모든 줄을 맞춰야 함 |
| 메모의 쉼표와 줄바꿈 | 자동으로 이스케이프되어 항상 한 줄에 1건 | 따옴표 처리가 필요하고 1건이 여러 줄이 될 수 있음 |
| 파일 크기 (10만 건) | 14,811KB | **5,827KB** (id 열 제외) |
| 한 줄씩 읽기 (10만 건) | 141ms | **103ms** |
| 엑셀에서 열기 | 바로 열기 어려움 | **쉬움** |

**선택: 저장은 JSONL, 교환은 CSV**

- 가계부 데이터에는 숫자(금액)와 리스트(태그)가 있습니다. 타입이 그대로 보존되는 JSONL이 변환 실수를 줄입니다.
- 한 줄이 항상 거래 1건이라 제너레이터로 한 줄씩 읽고, 손상된 줄의 번호를 정확히 알려 줄 수 있습니다.
- 대신 항목 이름이 줄마다 반복되어 파일이 약 2.5배 크고 읽기도 약 1.4배 느립니다. 개인 가계부 규모에서는 차이가 작다고 판단해 안전성을 우선했습니다.
- 엑셀과 주고받기 쉬운 CSV의 장점은 `import`와 `export`로 살렸습니다.

## 4. 주요 명령 예시

```powershell
# 거래 추가 (대화형)
python -m budget_app add

# 최신순 목록 (기본 10건)
python -m budget_app list
python -m budget_app list --limit 3

# 조건 검색 (여러 조건은 모두 만족해야 함)
python -m budget_app search --from 2026-12-21 --to 2026-12-31
python -m budget_app search --category food --type expense --tag meal
python -m budget_app search -q 저녁

# 월별 요약 (지출 상위 카테고리 기본 5개)
python -m budget_app summary --month 2026-12
python -m budget_app summary --month 2026-12 --top 3

# 월 예산 설정과 조회 (summary에 사용률과 초과 경고가 표시됨)
python -m budget_app budget set --month 2026-12 --amount 500000
python -m budget_app budget list

# 카테고리 관리 (add는 이름을 생략하면 대화형으로 입력)
python -m budget_app category add
python -m budget_app category list
python -m budget_app category remove hobby
python -m budget_app category remove rent --replace etc

# CSV 내보내기 (--month 또는 --from/--to 중 하나 이상 필수)
python -m budget_app export --out export.csv --month 2026-12

# CSV 가져오기
python -m budget_app import --from samples\import_sample.csv

# 거래 수정 (옵션 방식: 입력한 항목만 바뀜)
python -m budget_app update --id TX-000001 --amount 13000 --memo "저녁"

# 거래 삭제
python -m budget_app delete --id TX-000003

# 반복 내역 (규칙 등록 후 특정 월에 자동 생성)
python -m budget_app recurring add
python -m budget_app recurring list
python -m budget_app recurring apply --month 2026-02
python -m budget_app recurring remove --id RC-000001

# 백업과 복원 (복원하면 직전 상태도 자동 백업됨)
python -m budget_app backup
python -m budget_app restore --from data\backups\backup-20261228-114807.zip

# 저장 폴더를 바꿔서 실행 (--data-dir은 명령 앞에 쓴다)
python -m budget_app --data-dir mydata add
```

### 4-1. 핵심 명령의 실제 출력

7장의 증적 화면에서 핵심 부분만 글자로 옮겼습니다.

```text
> python -m budget_app add
날짜(YYYY-MM-DD): 2026-13-40
[오류] 날짜가 올바르지 않습니다.
[힌트] YYYY-MM-DD 형식으로 입력하세요. 예: 2024-01-15
...
[저장 완료] id=TX-000001

> python -m budget_app list
id        | 날짜       | 타입    | 카테고리  |      금액 | 메모          | 태그
----------+------------+---------+-----------+-----------+---------------+------------
TX-000001 | 2026-12-28 | expense | food      |    13,000 | 저녁          | #meal
TX-000002 | 2026-12-25 | income  | salary    | 3,000,000 | 월급          |
TX-000004 | 2026-12-20 | expense | etc       |   150,000 |               |
TX-000007 | 2026-11-25 | income  | salary    | 3,000,000 | 월급          |
TX-000006 | 2026-11-10 | expense | transport |    30,000 | 교통카드 충전 | #bus
TX-000005 | 2026-11-03 | expense | 경조사    |     8,500 | 친구 결혼식   | #meal #회사

> python -m budget_app budget set --month 2026-12 --amount 150000
[저장 완료] 2026-12 예산 150,000원

> python -m budget_app summary --month 2026-12
총 수입:    3,000,000원
총 지출:      163,000원
잔액:       2,837,000원
예산:         150,000원 (사용률 108.7%)
[경고] 예산을 13,000원 초과했습니다!
```

| 명령 | 실제 출력 |
| --- | --- |
| `search --category food --tag meal` | `[검색 결과] 1건` |
| `update --id TX-999999 --amount 1000` | `[오류] 없는 데이터입니다: id=TX-999999` |
| `category add` | `[저장 완료] category=hobby` |
| `category remove rent --replace etc` | `[이동 완료] 거래 1건: rent → etc` |
| `export --out export.csv --month 2026-12` | `[완료] export.csv (3 records)` |
| `import --from samples\import_sample.csv` | `[완료] imported=3, skipped=2` |
| `backup` | `[백업 완료] data\backups\backup-20261228-114807.zip` |
| `recurring apply --month 2026-02` | `[완료] 2026-02: 생성 1건, 이미 생성되어 건너뜀 0건` |
| `delete` (필수 옵션 누락) | `[오류] 필요한 항목이 없습니다: --id` (종료 코드 2) |

## 5. import/export CSV 스키마

UTF-8, 헤더 포함. import 시험용 파일은 `samples/import_sample.csv`에 있습니다.

| column | required | 설명 |
| --- | --- | --- |
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 |

```text
date,type,category,amount,memo,tags
2026-11-03,expense,food,8500,김밥,"meal,회사"
```

- 태그가 여러 개면 쉼표가 들어가므로 큰따옴표로 감쌉니다.
- CSV에는 id가 없어 가져올 때 새 id를 붙입니다. 같은 파일을 두 번 가져오면 거래가 중복 등록됩니다.

## 6. 요구사항 진행표

미션 문서의 "기능 요구 사항" 순서입니다.

| 순서 | 항목 | 상태 | 증적 |
| --- | --- | --- | --- |
| 0 | 개발 환경과 저장소 준비 | 완료 | 7-0 |
| 1 | 실행 및 입력 방식 | 완료 | 7-1, 7-16 |
| 2 | 데이터 모델 | 완료 | 7-2 |
| 3 | 입력 검증 | 완료 | 7-3, 7-6 |
| 4 | 저장 정책 | 완료 | 7-4 |
| 5 | 초기 실행 | 완료 | 7-5 |
| 6 | add | 완료 | 7-6 |
| 7 | list | 완료 | 7-7 |
| 8 | update / delete | 완료 | 7-8 |
| 9 | search | 완료 | 7-9 |
| 10 | summary | 완료 | 7-10 |
| 11 | budget | 완료 | 7-11 |
| 12 | category | 완료 | 7-12 |
| 13 | import / export | 완료 | 7-13 |
| 14 | 데코레이터 | 완료 | 7-14 |
| 15 | 예외 처리 및 종료 코드 | 완료 | 7-15 |
| 16 | 모듈화 | 완료 | 7-16 |
| 보너스 | 저장 원자성 강화 | 완료 | 7-4, 7-8 |
| 보너스 | 백업 (복원 포함) | 완료 | 7-17 |
| 보너스 | 출력 표 정렬 | 완료 | 7-18 |
| 보너스 | 반복 내역 | 완료 | 7-19 |
| 추가 | 저장 형식 비교, 10만 건 병목 분석 | 완료 | 3-1, 7-20 |
| 추가 | AI 사전평가와 보완 | 100% (16/16) | 7-21 |
| 추가 | 옵션 표기 `-` 지원 | 완료 | 7-22 |

### 6-1. 미션 요구사항 대조표

| 요구사항 | 결과 | 증적 |
| --- | --- | --- |
| 거래 추가, 저장 후 id 출력 | 충족 | 7-6 |
| 목록 최신순, `--limit`, 제너레이터 처리 | 충족 | 7-7 |
| 검색: 기간, 카테고리, 타입, 메모, 태그 | 충족 | 7-9 |
| 월별 요약: 총수입, 총지출, 잔액, TOP N, 데이터 없음 | 충족 | 7-10 |
| 예산 저장, 사용률, 초과 경고 | 충족 | 7-11 |
| 카테고리 추가, 조회, 삭제, 사용 중 처리 | 충족 | 7-12 |
| 수정: 옵션 방식으로 고정, 없는 id 처리 | 충족 | 7-8 |
| 삭제: 없는 id 처리 | 충족 | 7-8 |
| CSV 가져오기와 내보내기, 처리 건수 출력 | 충족 | 7-13 |
| 모든 명령의 도움말, 옵션 표기 규칙 (`-`와 `--` 모두 지원) | 충족 | 7-1, 7-16, 7-22 |
| dataclass 모델, 클래스 2개 이상 | 충족 | 7-2 |
| 날짜, 금액, 타입, 카테고리 검증과 재입력 | 충족 | 7-3, 7-6 |
| 파일 3개 이상으로 분리 저장, `--data-dir`로 위치 변경 | 충족 | 7-4, 7-5 |
| 초기 실행: 파일 자동 생성, 기본 카테고리(안 A) | 충족 | 7-5 |
| 임시 파일과 원자적 교체 | 충족 | 7-4, 7-8 |
| 데코레이터 1개 이상 구현과 적용 | 충족 | 7-14 |
| 원인 + 힌트 출력, 종료 코드 | 충족 | 7-15 |
| 모듈 3개 이상으로 분리 | 충족 | 7-16 |
| 표준 라이브러리만 사용, Python 3.10 이상 문법 | 충족 | 1 |
| README: 실행 방법, 저장 위치와 형식, 명령 예시, CSV 스키마 | 충족 | 2 ~ 5 |

## 7. 수행 기록과 증적

### 7-0. 개발 환경과 저장소 준비 (2026-12-23)

**버전 확인**

```text
> python --version
Python 3.12.10
> git --version
git version 2.56.0.windows.4
```

**GitHub 저장소 생성**

![GitHub 저장소 생성](docs/screenshots/02-create-repo.png)

**저장소 복제(clone)**

```text
> git clone https://github.com/kimjeongkuk/budget-app.git
Cloning into 'budget-app'...
warning: You appear to have cloned an empty repository.
```

빈 저장소를 복제했다는 안내이며 오류가 아닙니다.

![clone 성공](docs/screenshots/03-clone-success.png)

**VS Code 작업 폴더 신뢰 설정**

처음 연 폴더라 제한 모드(Restricted Mode)로 열려, 직접 만든 폴더임을 확인하고 신뢰하도록 설정했습니다.

![작업 폴더 신뢰 설정](docs/screenshots/12-workspace-trust.png)

**`.gitignore`, `README.md` 생성**

![파일 생성과 git status](docs/screenshots/04-new-files-status.png)

**첫 커밋과 푸시**

```text
> git commit -m "Docs: README와 .gitignore 추가"
[main (root-commit) 694f7f2] Docs: README와 .gitignore 추가
 2 files changed, 20 insertions(+)
> git push -u origin main
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
```

![첫 커밋과 푸시](docs/screenshots/05-first-commit-push.png)

### 7-1. 실행 및 입력 방식 (2026-12-23)

- `__main__.py`: `python -m budget_app` 실행 시 가장 먼저 실행되며, `main()`의 반환값을 종료 코드로 사용합니다.
- `cli.py`: `argparse`로 명령과 옵션을 해석합니다. `--help` 화면은 `argparse`가 만들어 줍니다.
- 처음에는 옵션 표기를 `--`로 통일했고, 이후 `-`도 함께 지원하도록 보완했습니다(7-22).
- 현재 등록한 명령은 `add`, `list`, `delete`이며, 실제 기능은 각 단계에서 구현합니다.

| 시험 | 결과 |
| --- | --- |
| `--help` | 명령 3개와 공통 옵션 `--data-dir` 표시 |
| `delete --help` | 필수 옵션 `--id` 설명 표시 |
| `delete` (옵션 누락) | 필수 옵션이 없다는 오류로 차단 |
| `list --limit 3` | 명령과 옵션을 인식하고 준비 중 안내 출력 |

![실행 방식 확인](docs/screenshots/06-cli-help.png)

### 7-2. 데이터 모델 (2026-12-23)

`models.py`의 `Transaction`은 거래 1건을 나타내는 `dataclass`입니다.

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| id | str | Y | 거래 번호 |
| type | str | Y | income / expense |
| date | str | Y | YYYY-MM-DD |
| amount | int | Y | 양의 정수 |
| category | str | Y | 카테고리 |
| memo | str | N | 기본값: 빈 문자열 |
| tags | list[str] | N | 기본값: 빈 리스트 |

memo와 tags를 생략해도 기본값이 채워지는 것을 확인했습니다.

![Transaction 모델 확인](docs/screenshots/08-transaction-model.png)

### 7-3. 입력 검증 (2026-12-23)

`validators.py`에서 입력값을 검사합니다. 잘못된 값이면 원인과 해결 힌트를 담은 `InputError`가 발생합니다.

| 함수 | 막는 값의 예 |
| --- | --- |
| `parse_date` | 2024-13-40, 2024-02-30, 2024-1-5 |
| `parse_type` | income / expense 이외의 값 |
| `parse_amount` | 0, -500, 3.5, abc |
| `parse_category` | 등록되지 않은 카테고리 |

표준 라이브러리 `unittest`로 시험 5개를 실행해 모두 통과했습니다.

```powershell
python -m unittest discover tests -v
```

![입력 검증 시험 결과](docs/screenshots/09-validator-tests.png)

### 7-4. 저장 정책 (2026-12-24)

`storage.py`가 파일 읽기와 쓰기를 전담합니다.

| 클래스 | 저장 파일 |
| --- | --- |
| `TransactionRepository` | `transactions.jsonl` |
| `CategoryStore` | `categories.jsonl` |
| `BudgetStore` | `budgets.jsonl` |

- **스트리밍 읽기**: `read_jsonl()`은 `yield`를 사용하는 제너레이터입니다. 한 번에 한 줄만 메모리에 올리므로 파일이 커져도 메모리 사용량이 거의 늘지 않습니다.
- **원자적 교체**: `rewrite_jsonl()`은 임시 파일에 모두 쓴 뒤 `os.replace()`로 바꿉니다. 쓰는 도중 실패해도 원본이 남습니다.
- **손상 감지**: 읽을 수 없는 줄이 있으면 파일 이름과 줄 번호, 해결 힌트를 담은 오류를 냅니다.

저장소 시험 6개를 추가해 기존 5개와 함께 11개가 모두 통과했습니다. 시험은 임시 폴더에서 실행되어 실제 데이터를 건드리지 않습니다.

![저장소 시험 결과](docs/screenshots/10-storage-tests.png)

### 7-5. 초기 실행 (2026-12-28)

미션의 선택지 중 **안 A(기본 카테고리 자동 생성)** 로 정했습니다. 처음 실행해도 바로 거래를 입력할 수 있기 때문입니다.

- 명령을 실행하면 `service.py`의 `BudgetService.initialize()`가 저장 폴더와 파일 3개를 준비합니다.
- 카테고리 파일이 비어 있으면 `food`, `transport`, `rent`, `salary`, `etc`를 만들고 안내 문구를 출력합니다.
- 이미 카테고리가 있으면 기존 데이터를 바꾸지 않습니다.

`--data-dir`로 새 폴더를 지정해 확인했습니다. 첫 실행에만 초기화 문구가 나옵니다.

![초기 실행](docs/screenshots/13-initialize.png)

기본 폴더 `data`에도 파일 3개가 생성되었고, `git status`에는 `data`가 나오지 않아 GitHub 업로드 대상에서 제외된 것을 확인했습니다.

![저장 파일 3개와 git status](docs/screenshots/14-data-files.png)

### 7-6. add: 거래 추가 (2026-12-28)

- `cli.py`의 `run_add()`가 날짜, 타입, 카테고리, 금액, 메모, 태그를 차례로 입력받습니다.
- `ask()`는 검증 함수를 받아, 올바른 값이 들어올 때까지 원인과 힌트를 보여 주고 다시 묻습니다.
- `service.py`의 `add_transaction()`이 새 id를 붙여 저장하고, CLI가 그 id를 출력합니다.
- 입력 도중 Ctrl+C로 중단하면 저장하지 않고 종료합니다.

| 입력 | 결과 |
| --- | --- |
| 카테고리 `game` | 등록되지 않은 카테고리 오류와 사용 가능 목록 출력 후 재입력 |
| 금액 `-500` | 금액 오류와 힌트 출력 후 재입력 |
| 올바른 값 | `[저장 완료] id=TX-000001` 출력, `transactions.jsonl`에 한글 메모까지 저장 |

![거래 추가와 저장 확인](docs/screenshots/15-add.png)

잘못된 날짜 `2026-13-40`과 허용되지 않은 타입 `loan`도 다시 입력받으며, Ctrl+C로 취소하면 저장하지 않습니다.

![날짜와 타입 재입력, 입력 취소](docs/screenshots/28-add-invalid.png)

### 7-7. list: 목록 조회 (2026-12-28)

- 거래를 날짜 최신순으로 출력합니다. 날짜가 같으면 나중에 등록한 거래가 먼저 나옵니다.
- `--limit`의 기본값은 10이며, 1 이상의 정수가 아니면 원인과 힌트를 출력합니다.
- `service.py`의 `list_recent()`는 제너레이터 `iter_all()`에서 거래를 한 건씩 받아, `heapq.nlargest()`로 최근 N건만 메모리에 남깁니다. 파일 전체를 리스트로 만들지 않습니다.
- 출력 모양은 `formatter.py`로 분리했습니다. 천 단위 쉼표와 열 정렬을 외부 라이브러리 없이 처리합니다.

정렬을 확인하기 위해 날짜 순서를 섞어 시험용 거래 3건을 추가했습니다.

| 시험 | 결과 |
| --- | --- |
| `list` | 4건이 12-28, 12-25, 12-20, 12-05 순으로 출력 |
| `list --limit 2` | 최근 2건만 출력 |
| `list --limit 0` | 오류와 힌트 출력 |

![최신순 목록 조회](docs/screenshots/17-list.png)

### 7-8. update / delete: 수정과 삭제 (2026-12-28)

update는 미션의 두 방식 중 **안 A(옵션 기반)** 로 고정했습니다.

```text
update --id <id> [--date ...] [--type ...] [--category ...] [--amount ...] [--memo ...] [--tags ...]
delete --id <id>
```

- 입력한 옵션의 항목만 바꾸고 나머지는 그대로 둡니다. 새 값은 add와 같은 검증 함수로 검사합니다.
- 없는 id는 "없는 데이터"로 안내하고 0이 아닌 종료 코드로 끝냅니다.
- 거래를 한 건씩 읽어 임시 파일에 새로 쓴 뒤 `os.replace()`로 교체합니다. 도중에 실패해도 원본이 남습니다(보너스 과제 "저장 원자성 강화").

| 시험 | 결과 |
| --- | --- |
| 금액과 메모 수정 | 두 항목만 바뀌고 태그는 유지 |
| 없는 id 수정 | 오류와 힌트 출력 |
| 거래 삭제 | 해당 거래만 삭제 |
| 같은 id 다시 삭제 | 오류와 힌트 출력 |
| 자동 시험 | 서비스 시험 4개를 추가해 15개 모두 통과 |

![수정과 삭제](docs/screenshots/18-update-delete.png)

### 7-9. search: 검색 (2026-12-28)

| 조건 | 옵션 |
| --- | --- |
| 기간 | `--from`, `--to` (양 끝 날짜 포함) |
| 카테고리 | `--category` |
| 타입 | `--type` |
| 메모 키워드 | `-q` 또는 `--query` |
| 태그 | `--tag` |

- `models.py`의 `SearchFilter`가 조건을 담고, `matches()`가 거래 1건이 모든 조건에 맞는지 판단합니다.
- `service.py`의 `iter_matching()`은 조건에 맞는 거래만 한 건씩 내보내는 제너레이터입니다. 맞지 않는 거래는 메모리에 남기지 않고, 찾은 거래만 최신순으로 정렬합니다.
- 옵션 값도 add와 같은 검증 함수로 검사합니다.

| 시험 | 결과 |
| --- | --- |
| 기간 검색 | 2건, 최신순 출력 |
| `--type expense` | 지출 2건 |
| `-q 저녁` | 1건 |
| `--category food --tag meal` | 두 조건을 모두 만족하는 1건 |
| 시작일이 종료일보다 늦음 | 오류와 힌트 출력 |
| 자동 시험 | 검색 시험 1개를 추가해 16개 모두 통과 |

![조건 검색](docs/screenshots/19-search.png)

### 7-10. summary: 월별 요약 (2026-12-28)

- `summary --month YYYY-MM`으로 총수입, 총지출, 잔액(총수입 - 총지출)과 카테고리별 지출 TOP N을 출력합니다.
- `--top`의 기본값은 5입니다.
- `service.py`의 `summarize()`는 거래를 한 건씩 읽으며 합계만 누적합니다. 거래 목록을 메모리에 모으지 않습니다.
- 결과는 `models.py`의 `Summary`에 담고, 출력 모양은 `formatter.py`의 `format_summary()`가 만듭니다.

| 시험 | 결과 |
| --- | --- |
| 2026-12 요약 | 수입 3,000,000원, 지출 163,000원(150,000 + 13,000), 잔액 2,837,000원 |
| `--top 1` | 지출 1위 카테고리만 출력 |
| 거래가 없는 2026-01 | "데이터 없음" 출력 |
| 잘못된 월 2026-13 | 오류와 힌트 출력 |
| 자동 시험 | 요약 시험 1개를 추가해 17개 모두 통과 |

![월별 요약](docs/screenshots/20-summary.png)

### 7-11. budget: 예산 (2026-12-28)

- `budget set --month YYYY-MM --amount <금액>`으로 저장하고, `budget list`로 조회합니다. `budgets.jsonl`에 영구 저장됩니다.
- 같은 달의 예산을 다시 설정하면 새 금액으로 바뀝니다.
- 예산이 있는 달은 `summary`에 사용률(지출 ÷ 예산 × 100)을 표시하고, 지출이 예산보다 크면 초과 금액과 함께 경고합니다.

| 시험 | 결과 |
| --- | --- |
| 예산 500,000원, 지출 163,000원 | 사용률 32.6%, 경고 없음 |
| 예산 150,000원, 지출 163,000원 | 사용률 108.7%, 13,000원 초과 경고 |
| `budget list` | 다시 설정한 150,000원 한 줄만 출력 |
| 자동 시험 | 예산 시험 1개를 추가해 18개 모두 통과 |

![예산 사용률과 초과 경고](docs/screenshots/21-budget.png)

### 7-12. category: 카테고리 관리 (2026-12-28)

- `category add`는 이름을 물어보며, `category add hobby`처럼 바로 지정할 수도 있습니다. 빈 이름과 중복 이름은 막습니다.
- **사용 중인 카테고리 삭제**: 그냥 삭제하면 막고, `--replace <대체 카테고리>`를 지정하면 거래를 옮긴 뒤 삭제합니다.
- 거래를 먼저 옮기고 카테고리를 나중에 지웁니다. 도중에 멈춰도 없는 카테고리를 쓰는 거래가 생기지 않습니다.

| 시험 | 결과 |
| --- | --- |
| `category add` 후 `hobby` 입력 | 저장 완료 |
| `category add hobby` 다시 실행 | 중복 오류와 힌트 출력 |
| 사용하지 않는 `hobby` 삭제 | 바로 삭제 |
| 등록되지 않은 이름 삭제 | 오류와 사용 가능 목록 출력 |
| 사용 중인 `rent` 삭제 | 사용 건수와 함께 삭제 차단 |
| `rent`를 `etc`로 대체해 삭제 | 거래 1건 이동 후 삭제, 검색으로 이동 확인 |
| 자동 시험 | 카테고리 시험 1개를 추가해 19개 모두 통과 |

![카테고리 추가와 목록](docs/screenshots/22-category-add.png)

![카테고리 삭제와 대체](docs/screenshots/23-category-remove.png)

### 7-13. import / export: CSV 가져오기와 내보내기 (2026-12-28)

- `csv_io.py`가 CSV 읽기와 쓰기를 전담합니다. 읽기는 `yield`로 한 줄씩, 쓰기는 거래를 한 건씩 받아 처리합니다.
- **export**: 기간 조건이 없으면 오류로 안내합니다. 확장자가 `.csv`가 아니면 쓰지 않아, 실수로 다른 파일을 덮어쓰는 것을 막습니다.
- **import**: 줄마다 add와 같은 검증을 하고, 잘못된 줄만 건너뛰며 줄 번호와 이유를 출력합니다.
- 파일이 없거나 필수 열이 없거나 UTF-8이 아니면 한 건도 추가하지 않습니다.

| 시험 | 결과 |
| --- | --- |
| 2026-12 내보내기 | 3 records, 파일 내용 확인 |
| 시험 파일 가져오기(5줄) | imported=3, skipped=2, 건너뛴 이유 출력 |
| 가져온 뒤 `list` | 11월 거래 3건이 추가되어 모두 6건 |
| 기간 없이 내보내기 | 오류와 힌트 출력 |
| 없는 파일 가져오기 | 오류와 힌트 출력 |
| 자동 시험 | CSV 시험 4개를 추가해 23개 모두 통과 |

![CSV 내보내기와 가져오기](docs/screenshots/24-import-export.png)

### 7-14. 데코레이터 (2026-12-28)

모든 명령에 공통인 기능 두 가지를 `decorators.py`로 분리했습니다.

| 데코레이터 | 역할 |
| --- | --- |
| `handle_errors` | 오류를 원인과 힌트로 바꿔 출력하고 종료 코드 1을 반환 |
| `log_execution` | 실행 시각, 명령, 종료 코드, 걸린 시간(ms)을 `data/app.log`에 기록 |

```python
@log_execution
@handle_errors
def run_command(service, args):
```

- 아래에 쓴 `handle_errors`가 먼저 덧씌워지고, `log_execution`이 그 바깥을 감쌉니다. 그래서 오류로 끝난 실행도 종료 코드와 함께 기록됩니다.
- **분리한 이유**: 명령 함수는 자기 일에만 집중하고, 공통 기능은 한 곳만 고치면 모든 명령에 적용됩니다.
- `functools.wraps`로 원래 함수의 이름과 설명을 유지했습니다.
- 명령 이름과 함수를 `HANDLERS` 표로 짝지어, 길어지던 `if` 분기를 없앴습니다.

성공 2건은 `exit=0`, 일부러 틀린 1건은 `exit=1`로 기록되었습니다. 데코레이터 시험 3개를 추가해 26개가 모두 통과했습니다.

![데코레이터 실행 기록](docs/screenshots/25-decorators.png)

### 7-15. 예외 처리 및 종료 코드 (2026-12-28)

모든 오류는 스택트레이스 대신 `[오류] 원인`과 `[힌트] 해결 방법`으로 출력합니다.

| 종료 코드 | 뜻 |
| --- | --- |
| 0 | 정상 종료 |
| 1 | 실행 중 오류 (없는 id, 잘못된 값, 손상된 파일, 입력 취소) |
| 2 | 명령을 잘못 입력함 (필수 옵션 누락, 없는 명령이나 옵션) |

- `argparse`의 영어 오류는 `KoreanParser`가 한국어 원인과 힌트로 바꿉니다.
- 파일 권한 문제 같은 `OSError`도 안내 문구로 처리합니다.
- 예상하지 못한 오류는 종류만 화면에 보이고, 자세한 내용은 `data/error.log`에 남깁니다.

| 시험 | 결과 |
| --- | --- |
| 정상 `list` | 종료 코드 0 |
| 없는 id 삭제 | 오류와 힌트, 종료 코드 1 |
| `--id` 없이 `delete` | 오류와 힌트, 종료 코드 2 |
| 없는 명령 `lst` | 오류와 힌트, 종료 코드 2 |
| 시험용 폴더의 파일을 일부러 손상 | 파일 이름과 줄 번호 안내, 종료 코드 1 |
| 자동 시험 | 4개를 추가해 30개 모두 통과 (모든 명령의 `--help` 포함) |

![종료 코드와 손상 파일 처리](docs/screenshots/26-exit-codes.png)

### 7-16. 모듈화 (2026-12-28)

```mermaid
flowchart TD
    U[사용자] --> CLI[cli.py<br/>명령과 입력 해석]
    CLI --> DEC[decorators.py<br/>오류 처리와 실행 기록]
    DEC --> SVC[service.py<br/>가계부 규칙]
    CLI --> VAL[validators.py<br/>입력 검증]
    CLI --> FMT[formatter.py<br/>출력 형식]
    SVC --> STO[storage.py<br/>JSONL 읽기와 쓰기]
    SVC --> CSV[csv_io.py<br/>CSV 읽기와 쓰기]
    STO --> DATA[(data 폴더)]
    MOD[models.py<br/>데이터 구조] -. 모든 계층이 사용 .- SVC
```

| 계층 | 파일 | 책임 |
| --- | --- | --- |
| CLI | `cli.py` | 명령과 옵션 해석, 대화형 입력, 결과 출력 |
| 서비스 | `service.py` | 요약, 검색, 카테고리 대체 같은 가계부 규칙 |
| 저장소 | `storage.py`, `csv_io.py` | 파일 읽기와 쓰기 |
| 모델 | `models.py` | 데이터의 모양 (`Transaction`, `SearchFilter`, `Summary`) |
| 공통 | `validators.py`, `formatter.py`, `decorators.py` | 입력 검증, 출력 형식, 오류 처리와 로그 |

- 의존 방향은 CLI → 서비스 → 저장소 한쪽입니다. 저장소는 화면을 모르고, 서비스는 `input()`과 `print()`를 쓰지 않습니다.
- **효과**: 저장 방식이 바뀌어도 저장소만, 화면 문구가 바뀌어도 CLI와 formatter만 고치면 됩니다. 서비스는 화면 없이 자동 시험할 수 있습니다.
- **타입 힌트**: 모든 함수에 입력과 출력 타입을 표시했습니다. 예를 들어 `parse_amount(text: str) -> int`는 글자를 받아 정수를 돌려준다는 약속이라, 이후 코드는 금액을 숫자로 믿고 계산할 수 있습니다.

각 파일의 역할 설명과 완성된 명령 10개를 확인했습니다.

![모듈 역할과 전체 명령](docs/screenshots/27-modules.png)

### 7-17. 보너스: 백업과 복원 (2026-12-28)

- `backup`은 저장 파일 3개를 `backup-날짜-시간.zip`으로 묶어 `data/backups`에 보관합니다. 같은 초에 다시 실행해도 이전 백업을 덮어쓰지 않습니다.
- `restore --from <ZIP>`은 백업 시점으로 되돌립니다. 되돌리기 직전 상태도 자동으로 백업해, 파일을 잘못 골라도 다시 돌아올 수 있습니다.
- 저장 파일이 손상되어 다른 명령이 실패하는 상태에서도 백업과 복원은 동작합니다.

| 시험 | 결과 |
| --- | --- |
| 백업 후 TX-000001 삭제 | 목록이 6건에서 5건으로 줄어듦 |
| 복원 | 직전 상태 자동 백업 후 6건으로 되돌아옴 |
| 자동 시험 | 백업 시험 3개를 추가해 33개 모두 통과 (손상 파일 복원, 잘못된 ZIP 포함) |

![백업, 삭제, 복원](docs/screenshots/29-backup-restore.png)

### 7-18. 보너스: 출력 표 정렬 (2026-12-28)

- 한글은 터미널에서 영어의 두 배 폭을 차지하지만 `len()`은 한 글자로 셉니다. 그래서 한글이 섞이면 열이 어긋납니다.
- `formatter.py`의 `display_width()`가 표준 라이브러리 `unicodedata`로 넓은 글자를 2칸으로 계산합니다.
- `format_table()`이 열마다 가장 긴 값에 폭을 맞추고, 금액은 오른쪽으로 정렬합니다. `list`, `search`, `summary`, `budget list`가 같은 함수를 씁니다.
- 출력 모양은 formatter가 전담하므로 서비스와 저장소 코드는 바꾸지 않았습니다.

카테고리 `경조사`를 추가해 영어 카테고리와 섞어 확인했습니다. 형식 시험 3개를 추가해 36개가 모두 통과했습니다.

![한글이 섞인 표 정렬](docs/screenshots/30-table.png)

이 단계부터 출력에 제목 줄이 추가되었습니다. 앞 단계의 증적 화면은 당시의 출력 모양입니다.

### 7-19. 보너스: 반복 내역 (2026-12-28)

월세나 월급처럼 매달 반복되는 내역을 규칙으로 등록하고, `recurring apply --month YYYY-MM`으로 그 달의 거래를 만듭니다.

- **없는 날짜 처리**: 31일 규칙을 2월에 적용하면 그 달의 마지막 날로 맞춥니다. 윤년도 `calendar.monthrange()`로 계산합니다.
- **중복 방지**: 만든 거래에 규칙 번호(예: `RC-000001`)를 태그로 붙이고, 같은 달에 그 태그가 있으면 건너뜁니다. 거래의 이 태그를 지우면 다시 만들어질 수 있습니다.
- 규칙이 쓰는 카테고리도 삭제를 막고, `--replace`로 함께 옮깁니다. 규칙 파일도 백업에 포함됩니다.

| 시험 | 결과 |
| --- | --- |
| 매월 32일 입력 | 오류와 힌트 출력 후 재입력 |
| 31일 규칙을 2026-02에 적용 | 2026-02-28 거래 1건 생성 |
| 같은 달에 다시 적용 | 생성 0건, 건너뜀 1건 |
| 규칙이 쓰는 카테고리 삭제 | 거래 2건, 반복 규칙 1건을 알리고 차단 |
| 자동 시험 | 반복 내역 시험 4개를 추가해 40개 모두 통과 |

![반복 규칙 등록](docs/screenshots/31-recurring-add.png)

![반복 거래 생성과 중복 방지](docs/screenshots/32-recurring-apply.png)

### 7-20. 대용량 확장성: 10만 건 병목 분석 (2026-12-28)

`tools/benchmark.py`가 임시 폴더에 시험용 거래 10만 건을 만들어 측정합니다. 실제 데이터는 건드리지 않습니다.

```powershell
python tools\benchmark.py
```

**측정 결과** (Windows, Python 3.12.10)

| 작업 | 시간 | 최대 메모리 | 처리량 |
| --- | --- | --- | --- |
| list (최근 10건) | 184ms | 57KB | 전체 읽기 1회 |
| search (12분의 1 일치) | 206ms | 5,125KB | 전체 읽기 1회 + 결과 정렬 |
| summary (한 달) | 182ms | 52KB | 전체 읽기 1회 |
| add (1건 추가) | 187ms | 52KB | 전체 읽기 1회 + 한 줄 쓰기 |
| **update (1건 수정)** | **603ms** | 72KB | 전체 읽기 최대 2회 + 전체 쓰기 1회 |
| 한꺼번에 읽기 (비교용) | 231ms | **56,035KB** | 전체를 리스트로 만듦 |

- **메모리**: 제너레이터로 읽는 list는 한꺼번에 읽을 때의 약 1/1,000인 57KB만 씁니다.
- **시간**: 모든 명령이 파일을 처음부터 끝까지 읽으므로 거래 수에 비례해 늘어납니다(O(N)). 100만 건이면 list는 약 2초, update는 약 6초로 추정합니다. 제너레이터는 메모리를 줄이지만 읽는 시간까지 줄이지는 못합니다.

**병목 지점과 개선 방안**

| 순위 | 병목 지점 | 원인 | 개선 방안 | 기대 효과 |
| --- | --- | --- | --- | --- |
| 1 | `update`, `delete` | 1건을 고쳐도 `rewrite_jsonl()`이 전체를 다시 씀 | 변경 내용만 끝에 추가하고, 읽을 때 마지막 기록을 적용한 뒤 주기적으로 정리 | 쓰기량이 전체 N줄에서 1줄로 감소 |
| 2 | `add` | 새 id를 만들려고 `last_number()`가 전체를 읽음 | 마지막 번호를 별도 파일에 저장 | 전체 읽기가 없어져 거래 수와 무관해짐 |
| 3 | `list`, `summary` | 한 달만 필요해도 모든 달을 읽음 | `transactions-2026-12.jsonl`처럼 월별로 파일 분리 | 1년 치가 고르게 있으면 읽는 양이 약 1/12 |
| 4 | `search` | 찾은 거래를 모두 모아 정렬 | `--limit` 옵션을 추가해 list처럼 상위 N건만 유지 | 메모리가 결과 수와 무관해짐 |

**현재 구조의 한계**

- **색인이 없습니다.** id나 날짜로 바로 찾아갈 수 없어 항상 처음부터 읽습니다.
- **동시 실행을 막지 않습니다.** 두 프로그램이 동시에 수정하면 나중에 끝난 쪽이 앞의 변경을 덮어쓸 수 있습니다. 잠금 파일이 필요합니다.
- **여러 파일을 한 번에 바꾸지 못합니다.** 파일 하나의 교체는 안전하지만, 거래와 카테고리를 함께 바꾸는 작업은 두 번에 나뉩니다. 그래서 거래를 먼저 옮기고 카테고리를 나중에 지웁니다.

**판단**: 하루 10건씩 써도 10만 건은 약 27년 치입니다. 개인 가계부에서는 지금 구조로 충분합니다. 수십만 건 이상이거나 여러 명이 함께 쓴다면 표준 라이브러리 `sqlite3`로 옮겨 색인과 트랜잭션을 쓰는 것이 맞습니다. 파일 접근이 `storage.py`에 모여 있어, 바꿀 범위도 주로 이 파일로 한정됩니다.

![10만 건 측정 결과](docs/screenshots/33-benchmark.png)

### 7-21. AI 사전평가와 보완 (2026-12-28)

동료평가 전에 코디세이의 네이토 사전평가를 받아 부족한 점을 보완했습니다.

| 시도 | 시각 | 결과 |
| --- | --- | --- |
| 1차 | 14:54 | 88% (14/16 항목 통과) |
| 2차 | 15:06 | 100% (16/16 항목 통과) |

| 1차 지적 | 부족한 점 | 보완한 내용 |
| --- | --- | --- |
| 항목 #14 | JSONL과 CSV의 장단점 비교와 선택 이유가 없음 | 3-1에 비교표와 선택 근거 추가 |
| 항목 #15 | 10만 건일 때의 병목, 개선 방안, 구조 한계가 구체적이지 않음 | 측정 도구를 만들어 실제 수치를 재고 7-20에 분석 추가 |
| 항목 #1 (통과) | 실행 증적 요약이 본문에 더 드러나면 좋음 | 4-1에 핵심 명령의 실제 출력 추가 |

1차 결과:

![사전평가 1차 88%](docs/screenshots/34-pre-evaluation-1.png)

통과하지 못한 두 항목:

![사전평가 1차 지적 사항](docs/screenshots/35-pre-evaluation-fail.png)

보완 후 2차 결과:

![사전평가 2차 100%](docs/screenshots/36-pre-evaluation-2.png)

### 7-22. 옵션 표기 규칙 보완 (2026-12-28)

- **발견**: 최종 점검에서 미션의 제약 사항은 "옵션 표기는 `-`로 통일"인데, 같은 문서의 실행 예시는 `--limit`, `--id`처럼 `--`를 쓰는 것을 확인했습니다. 기존 구현은 `--`만 받았습니다.
- **판단**: 한쪽만 고르면 다른 쪽 기준에 맞지 않으므로 두 표기를 모두 지원하기로 했습니다.
- **구현**: `KoreanParser.add_argument()`가 `--limit`을 등록할 때 `-limit`도 함께 등록합니다. 한 곳에서 처리하므로 모든 명령의 모든 옵션에 똑같이 적용되고, 새 옵션을 추가해도 자동으로 두 표기가 됩니다.

```text
> python -m budget_app list -limit 2
> python -m budget_app list --limit 2      (두 명령의 결과가 같음)
> python -m budget_app summary -month 2026-12 -top 1
> python -m budget_app list -help
  -h, --help, -help     show this help message and exit
  --limit LIMIT, -limit LIMIT
                        출력할 건수 (기본값: 10)
```

두 표기의 결과가 같은지 확인하는 시험 1개를 추가해 41개가 모두 통과했습니다.

![두 가지 옵션 표기](docs/screenshots/37-option-style.png)

## 8. 트러블슈팅

### 8-1. `git clone`에서 Repository not found

- **문제**: clone이 실패했고, 폴더가 생기지 않아 이어서 실행한 `cd budget-app`도 실패했습니다.

  ```text
  remote: Repository not found.
  fatal: repository 'https://github.com/kimjeongkuk/budget-app.git/' not found
  ```

- **원인 가설**: GitHub에 저장소가 없거나, 이름이 다르거나, 비공개 저장소에 대한 권한이 없습니다.
- **확인**: GitHub의 새 저장소 화면에서 `budget-app`이 사용 가능한 이름으로 표시되어, 저장소가 아직 없음을 확인했습니다.
- **해결**: GitHub에서 저장소를 만든 뒤 다시 clone하여 성공했습니다.
- **배운 점**: `git clone`은 이미 있는 저장소를 복사할 뿐, 새로 만들지 않습니다.

![clone 오류](docs/screenshots/01-clone-error.png)

### 8-2. 다른 프로젝트 폴더 안에서 clone 실행

- **문제**: 처음에 `react-crud-app` 폴더 안에서 clone을 실행했습니다.
- **확인**: 프롬프트 경로가 `...\Projects\react-crud-app>`이었고, `git status`도 React 프로젝트의 상태를 보여 주었습니다.
- **해결**: 상위 `Projects` 폴더로 이동한 뒤 clone했습니다.
- **배운 점**: 저장소 안에 다른 저장소가 들어가지 않도록, clone 전에 현재 위치를 확인합니다.

### 8-3. `python -m budget_app --help`에 아무것도 나오지 않음

- **문제**: 명령을 실행해도 오류도 출력도 없었습니다.
- **원인 가설**: 가장 먼저 실행되는 `__main__.py`가 비어 있습니다.
- **확인**: 파일 목록에서 `__main__.py`의 크기가 `0`이었습니다. 이후 코드를 넣으려고 파일을 열 때 이름을 `__amin__.py`로 잘못 입력해 다른 파일이 생긴 것도 발견했습니다.
- **해결**: `__main__.py`에 코드를 저장한 뒤 도움말이 정상 출력되었습니다.
- **배운 점**: `python -m 패키지`는 `__main__.py`라는 정확한 이름의 파일만 실행합니다.

![파일 이름 오타](docs/screenshots/07-filename-typo.png)

### 8-4. `Expand-Archive`에서 경로가 없다는 오류

- **문제**: 증적 파일의 압축을 풀 때 `ArchiveCmdletPathNotFound` 오류가 났고, 이어진 커밋은 `nothing to commit`으로 끝났습니다.
- **원인 가설**: 압축 파일이 다운로드 폴더에 없습니다.
- **확인**: `dir`로 다운로드 폴더를 조회했을 때 해당 파일이 나오지 않았습니다.
- **해결**: 파일을 먼저 다운로드하고 `dir`로 확인한 뒤 압축을 풀어 정상 처리했습니다.
- **배운 점**: 앞 명령이 실패하면 다음 명령으로 넘어가지 않고 원인부터 확인합니다.

![압축 파일 경로 오류](docs/screenshots/11-zip-not-found.png)

### 8-5. `IndentationError`로 실행되지 않음

- **문제**: `add`를 실행하자 `IndentationError: unindent does not match any outer indentation level`이 나왔습니다.
- **원인 가설**: 오류가 가리킨 `validators.py` 51번째 줄 `def parse_tags`의 들여쓰기가 맞지 않습니다.
- **확인**: 파일 끝에 함수를 덧붙이는 과정에서 `def` 앞에 공백이 들어간 상태였습니다.
- **해결**: 들여쓰기가 올바른 내용으로 파일 전체를 교체한 뒤 정상 실행되었습니다.
- **배운 점**: 파이썬은 줄 앞 공백으로 코드 구조를 구분합니다. 오류 메시지의 파일 이름과 줄 번호부터 확인합니다.

![들여쓰기 오류](docs/screenshots/16-indentation-error.png)

## 9. 커밋 이력

| 날짜 | 커밋 | 내용 |
| --- | --- | --- |
| 2026-12-23 | `694f7f2` | Docs: README와 .gitignore 추가 |
| 2026-12-23 | `00e4e55` | Docs: 환경 준비 수행 기록과 증적 추가 |
| 2026-12-23 | `215622d` | Feat: 명령줄 실행 구조와 도움말 구현 |
| 2026-12-23 | `234d564` | Feat: 거래 데이터 모델 추가 |
| 2026-12-23 | `8cee833` | Feat: 입력 검증과 시험 코드 추가 |
| 2026-12-23 | `b65ffbd` | Docs: 1~3번 수행 기록과 증적 추가 |
| 2026-12-24 | `bbe91f1` | Feat: JSONL 저장소와 제너레이터 읽기 구현 |
| 2026-12-24 | `421b1d5` | Docs: 저장 정책 수행 기록과 누락 증적 보완 |
| 2026-12-28 | `b1d841d` | Feat: 초기 실행 시 저장 파일과 기본 카테고리 자동 생성 |
| 2026-12-28 | `6f5f164` | Docs: 초기 실행 수행 기록과 증적 추가 |
| 2026-12-28 | `aeefe03` | Feat: 대화형 거래 추가 기능 구현 |
| 2026-12-28 | `3707809` | Docs: 거래 추가 수행 기록과 증적 추가 |
| 2026-12-28 | `b071dae` | Feat: 최신순 거래 목록 조회 구현 |
| 2026-12-28 | `aaf5ae7` | Docs: 목록 조회 수행 기록과 증적 추가 |
| 2026-12-28 | `b7fe193` | Feat: 거래 수정과 삭제 구현 |
| 2026-12-28 | `f2072ec` | Docs: 수정과 삭제 수행 기록과 증적 추가 |
| 2026-12-28 | `86fa1d6` | Feat: 조건별 거래 검색 구현 |
| 2026-12-28 | `b26dcba` | Docs: 검색 수행 기록과 증적 추가 |
| 2026-12-28 | `2bef1f4` | Feat: 월별 요약과 지출 상위 카테고리 구현 |
| 2026-12-28 | `dc33867` | Docs: 월별 요약 수행 기록과 증적 추가 |
| 2026-12-28 | `7e50b4c` | Feat: 월 예산 설정과 초과 경고 구현 |
| 2026-12-28 | `3b02fb0` | Docs: 예산 수행 기록과 증적 추가 |
| 2026-12-28 | `1fc60b9` | Feat: 카테고리 추가, 조회, 삭제 구현 |
| 2026-12-28 | `1840a35` | Docs: 카테고리 관리 수행 기록과 증적 추가 |
| 2026-12-28 | `96b0972` | Feat: CSV 가져오기와 내보내기 구현 |
| 2026-12-28 | `452a5f8` | Docs: CSV 입출력 수행 기록과 증적 추가 |
| 2026-12-28 | `0446c2d` | Refactor: 오류 처리와 실행 기록을 데코레이터로 분리 |
| 2026-12-28 | `4b003f7` | Docs: 데코레이터 수행 기록과 증적 추가 |
| 2026-12-28 | `66df7e4` | Feat: 한국어 오류 안내와 종료 코드 정리 |
| 2026-12-28 | `db079ec` | Docs: 예외 처리 수행 기록과 증적 추가 |
| 2026-12-28 | `1df3556` | Docs: 모듈화 기록과 요구사항 대조표 추가 |
| 2026-12-28 | `c528d33` | Feat: 데이터 백업과 복원 구현 |
| 2026-12-28 | `5c2d421` | Docs: 백업과 복원 수행 기록과 증적 추가 |
| 2026-12-28 | `05ca920` | Feat: 한글 폭을 고려한 표 정렬 구현 |
| 2026-12-28 | `b1594fe` | Docs: 표 정렬 수행 기록과 증적 추가 |
| 2026-12-28 | `3016457` | Feat: 반복 내역 등록과 월별 자동 생성 구현 |
| 2026-12-28 | `bc5d1a4` | Docs: 반복 내역 기록 추가와 README 최종 정리 |
| 2026-12-28 | `45c10c8` | Feat: 대용량 성능 측정 도구 추가 |
| 2026-12-28 | `4455a34` | Docs: 저장 형식 비교와 대용량 병목 분석 추가 |
| 2026-12-28 | `0e76bc7` | Docs: 사전평가 결과와 보완 과정 추가 |

마지막 보완 커밋(7-22)은 자기 번호를 미리 알 수 없어 표에 없습니다. `git log --oneline`에서 확인할 수 있습니다.

## 10. 과제 목표 정리

| 과제 목표 | 이 프로젝트에서의 답 | 코드 |
| --- | --- | --- |
| 파일 저장과 CRUD, 검색, 요약, 입출력 | JSONL 파일로 나누어 저장하고, 10가지 명령으로 추가, 조회, 수정, 삭제한다 | `storage.py`, `service.py`, `csv_io.py` |
| 계층별 책임 | CLI는 입력과 출력, 서비스는 규칙, 저장소는 파일, 모델은 데이터의 모양을 맡는다 | 7-16의 구조 그림 |
| 제너레이터 스트리밍 | `yield`로 한 줄씩 꺼내므로 파일이 커져도 전체를 메모리에 올리지 않는다 | `read_jsonl()`, `iter_all()`, `iter_matching()` |
| 데코레이터로 공통 관심사 분리 | 오류 처리와 실행 기록을 한 곳에 두고 모든 명령에 덧씌운다 | `handle_errors`, `log_execution` |
| 타입 힌트의 이점 | 함수가 받는 값과 돌려주는 값을 약속해, 잘못된 사용을 코드만 보고 알 수 있다 | `parse_amount(text: str) -> int` |
