# 나만의 용돈 기입장 (budget-app)

수입과 지출을 터미널에서 기록하고 관리하는 파이썬 콘솔 가계부입니다.

> 진행 중인 문서입니다. 기능을 완성할 때마다 해당 항목에 실행 결과(증적)를 추가합니다.
> 로그와 화면의 PC 계정명은 가렸습니다.

## 1. 실행 환경

| 항목 | 내용 |
| --- | --- |
| 운영체제 / 터미널 | Windows / PowerShell (VS Code) |
| Python | 3.12.10 (3.10 이상 필요) |
| Git | 2.56.0.windows.4 |
| 외부 라이브러리 | 없음 (표준 라이브러리만 사용) |

## 2. 실행 방법

구현 후 작성

## 3. 저장 파일 위치와 형식

구현 후 작성

## 4. 주요 명령 예시

구현 후 작성

## 5. import/export CSV 스키마

UTF-8, 헤더 포함

| column | required | 설명 |
| --- | --- | --- |
| date | Y | YYYY-MM-DD |
| type | Y | income / expense |
| category | Y | 등록된 카테고리 |
| amount | Y | 양수 정수 |
| memo | N | 문자열 |
| tags | N | 쉼표(,) 구분 문자열 |

## 6. 요구사항 진행표

미션 문서의 "기능 요구 사항" 순서입니다.

| 순서 | 항목 | 상태 | 증적 |
| --- | --- | --- | --- |
| 0 | 개발 환경과 저장소 준비 | 완료 | 7-0 |
| 1 | 실행 및 입력 방식 | 예정 | |
| 2 | 데이터 모델 | 진행 중 | |
| 3 | 입력 검증 | 예정 | |
| 4 | 저장 정책 | 예정 | |
| 5 | 초기 실행 | 예정 | |
| 6 | add | 예정 | |
| 7 | list | 예정 | |
| 8 | update / delete | 예정 | |
| 9 | search | 예정 | |
| 10 | summary | 예정 | |
| 11 | budget | 예정 | |
| 12 | category | 예정 | |
| 13 | import / export | 예정 | |
| 14 | 데코레이터 | 예정 | |
| 15 | 예외 처리 및 종료 코드 | 예정 | |
| 16 | 모듈화 | 예정 | |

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
