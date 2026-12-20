# 작업 이력 (2026-12-18)

이 문서는 2026-12-18에 진행한 작업의 결정 사항, 변경 내용, 검증 결과, 남은 작업을 정리한 것입니다.

## 1. 개요

- 현재 버전: `0.14.2`
- 작업 브랜치: `integrate/0.14` — **앞으로 모든 개발·수정 작업은 이 브랜치에서 진행** (2026-12-20 결정).
  `main`도 동일 커밋을 가리키며, 구 0.9.5 기반 포크 이력은 태그 `archive/pre-0.14`로 보존
- 작업 범위
  - 앱 표시 이름 등 브랜딩 정리 및 불필요한 UI/문서 정리
  - Ollama 연동 비활성화(소프트 제거)
  - Docker 빌드/실행 스크립트 정비
  - 사용자별 터미널 컨테이너 자동 프로비저닝 기능 추가

## 2. 결정 사항

| 항목 | 결정 |
|------|------|
| 앱 이름 | `Big Data Univ.` (`WEBUI_NAME` 환경변수로 변경 가능) |
| Ollama | 소프트 제거: 기본 비활성(`ENABLE_OLLAMA_API=false`) + 관리자 UI/스크립트 제거, 내부 코드는 유지 |
| 음악 생성 | 미포함 |
| 사용자 터미널 대상 | 모든 **활성** 사용자(관리자 포함). `pending`은 승인 시 생성 |
| 터미널 할당 방식 | 머신(Machines) 연결에 자동 등록 + 해당 사용자에게만 `read` 권한 부여 |
| 컨테이너 이름 | `{사용자명}-terminal` (사용자명 없으면 이메일 앞부분 → 표시 이름 → `user-<id 앞 8자>`), 소문자/허용 문자로 정규화, 중복 시 `-<id 앞 6자>` |
| 터미널 이미지 | 로컬에 있는 이미지만 사용 (자동 pull 안 함), `USER_TERMINAL_IMAGE`로 변경 가능 |
| 외부 포트 | 서비스 호스트 포트 **+1부터**, 사용 중이거나 예약된 포트는 건너뛰어 자동 할당. `USER_TERMINAL_PORT_BASE`로 고정 가능 |
| 작업 폴더 | 사용자별 볼륨 `{컨테이너명}-workspace` → `/workspace`, 사용자 삭제 시 함께 삭제 |
| 삭제 시점 | 사용자 **삭제** 시에만 제거 (아카이브/보관 시 유지) |
| 실패 정책 | best-effort: 실패해도 사용자 생성/삭제는 정상 처리하고 로그만 기록. 서버 시작 시 백필/고아 정리 |

## 3. 커밋 목록 (`integrate/0.14`)

| 커밋 | 내용 |
|------|------|
| `96cee39ea` | `chore: ignore .cline workspace` — 로컬 작업 노트 폴더를 git에서 제외 |
| `767bc3c68` | `feat(ollama): disable Ollama by default and hide Ollama UI/scripts (soft removal)` |
| `d3d7b2c79` | `feat(branding): rename app to Big Data Univ., drop splash/changelog/update-toast` |
| `80a80b82f` | `chore(run): add run.sh for big-data-univ image/container` |
| `363c156f0` | `chore(docker): exclude .cline from build context` |
| `ad027c5e0` | `fix(build): drop deleted third-party-notices import and fix duplicated brace in Connections` |
| `c16effff2` | `feat(terminals): auto-provision per-user terminal containers and machine connections` |

## 4. 주요 변경 내용

### 4.1 브랜딩 / UI 정리
- 표시 이름, 시작 배너, 브라우저 타이틀, 알림 제목, 오류 문구, 매니페스트를 `Big Data Univ.`로 통일
- `WEBUI_NAME` 환경변수로 표시 이름을 덮어쓸 수 있음 (기본값 `Big Data Univ.`)
- 첫 화면 슬라이드(온보딩), 체인지로그 모달, 업데이트 알림 제거
- 설정 → About의 외부 링크/제작자/저작권 표기 정리, 스폰서 안내 컴포넌트 제거
- 사용하지 않는 다국어 README, 보안 정책 문서 삭제

### 4.2 Ollama 연동 비활성화
- `ENABLE_OLLAMA_API` 기본값 `false` → 모델 목록 조회에서 Ollama 자동 제외
- 관리자 Connections 화면에서 Ollama 연결 목록/추가 버튼/토글/관리 모달 제거
- 도커 보조 스크립트와 Ollama용 Compose 오버레이 삭제, `docker-compose.yaml`을 단일 서비스로 재작성
- 라우터/임베딩/웹검색 등 내부 코드는 유지 (환경변수로 재활성화 가능)

### 4.3 Docker / 실행 스크립트
- `run.sh`: 이미지·컨테이너 이름 `big-data-univ`, `3000:8080`, `host.docker.internal` 등록, 데이터 볼륨, `/var/run/docker.sock` 마운트
- `docker-compose.yaml`: 동일 구성의 단일 서비스 + 도커 소켓 마운트
- `.dockerignore`: `.cline` 제외

### 4.4 사용자 터미널 자동 프로비저닝
- 신규 모듈 `backend/open_webui/utils/user_terminals.py`
  - Docker Engine API를 `httpx` + unix socket으로 직접 호출 (추가 패키지 없음)
  - 포트 자동 할당(호스트 포트 + 1부터, 사용 중 포트 건너뜀, 시작 실패 시 다음 포트 재시도)
  - 컨테이너 생성/시작 후 준비 대기, 머신 연결(`machines.connections`) 등록, 제거, 시작 시 reconcile
  - 컨테이너 라벨: `com.bigdatauniv.terminal.managed`, `.owner`, `.username`
- 설정 (`backend/open_webui/config.py`, 환경변수로 초기값 지정 가능)
  - `user_terminals.enable` (`ENABLE_USER_TERMINALS`, 기본 `true`)
  - `user_terminals.image` (`USER_TERMINAL_IMAGE`)
  - `user_terminals.port_base` (`USER_TERMINAL_PORT_BASE`, 기본 `0` = 자동)
  - `user_terminals.name_suffix` (`USER_TERMINAL_NAME_SUFFIX`, 기본 `-terminal`)
- 훅 지점 (모두 best-effort)
  - 사용자 생성 시(`pending`이 아닌 경우) → 생성
  - 관리자 역할 변경(승인) → 생성
  - SCIM 활성화 → 생성
  - 아카이브 복원 → 생성/복구
  - 사용자 삭제 → 컨테이너·볼륨·연결 제거
- `backend/open_webui/main.py`: 시작 시 `reconcile_user_terminals` 백그라운드 실행, 종료 시 취소

## 5. 빌드 / 실행 중 발생한 문제와 수정

| 문제 | 원인 | 수정 |
|------|------|------|
| `npm run build` 실패: `Could not resolve "./scripts/third-party-notices.js"` | 정리 과정에서 삭제한 빌드 보조 스크립트를 `vite.config.ts`가 import | import와 해당 플러그인 제거, `APP_LICENSES`를 빈 배열로 대체 |
| Svelte 파싱 오류 `Unexpected token` (`Connections.svelte`) | 이전 편집으로 닫는 중괄호(`};`) 중복 | 중복 줄 제거 |
| 외부 포트 8081 바인딩 실패 (권한 거부) | Windows 제외 포트 범위(8081–8180)에 포함 | 테스트 인스턴스는 58081 사용, `run.sh` 기본값(3000)은 유지 |
| 컨테이너 내부에서 Docker API 접근 불가 | 도커 소켓 미마운트 | `/var/run/docker.sock` 마운트로 컨테이너 재생성 |

## 6. 검증 결과 (테스트 인스턴스)

- 이미지 빌드 성공, 컨테이너 `big-data-univ` healthy, `/health` → `{"status":true}`
- `/api/config` → 앱 이름 `Big Data Univ.`, 버전 `0.14.2`
- 시작 시 백필: 기존 활성 사용자용 `{이메일 앞부분}-terminal` 자동 생성, 포트 `58082`
- `pending` 사용자: 컨테이너/연결 미생성 확인
- 승인 후: `{이름}-terminal` 생성, 포트 자동 증가(58082 사용 중 → 58083), 머신 연결 및 사용자별 권한 등록, 터미널 `/api/config` 200 응답
- 사용자 삭제: 컨테이너·`-workspace` 볼륨·머신 연결 제거 확인
- 기존에 수동으로 만든 컨테이너 무영향

## 7. 남은 작업

- [x] **강좌(Course) 기능** — 2026-12-18 구현 완료 (커밋 `feat(courses): add admin-managed courses with per-course model pinning and RAG materials`)
  - 강좌 = 지식(Knowledge) 컬렉션 1:1 매핑(`course:<이름>`), 관리자만 강좌/자료 편집, 인증 사용자 조회 가능
  - 강좌 지식 컬렉션은 모든 로그인 사용자에게 공개(`user:*` read)로 생성
  - 채팅 요청에 `course_id`를 실어 강좌 지식 컬렉션을 RAG 컨텍스트로 주입(legacy: `files`, native: `metadata.course_knowledge`)
  - 강좌별 모델 고정(`course.model_id`): 서버(`main.py`/`utils/chat.py`)와 클라이언트(`Chat.svelte`)에서 강제
  - 관리자 UI: Settings → Courses (`/settings/admin/courses`), 모델 미공개 시 경고 표시
  - 새 채팅 화면 상단 강좌 탭(`CourseSelector`) + 강좌명 헤드라인, 강좌 존재 시 비관리자 모델 선택기 숨김
  - DB 마이그레이션: `a1c0u2r3s4e5`(course 테이블) → `b2m0o3d4e5l6`(model_id) → `c0u1r2s3e4f5`(현재 head와 merge)
  - 2026-12-18 추가 — 모델 고정/제한 정책:
    - 강좌가 적용된 채팅은 모든 사용자(관리자 포함) 모델 변경 불가: 서버(`main.py`/`utils/actions.py`)에서 강좌 모델 강제,
      입력창(컴포저)에서는 모델 선택·표시 요소를 완전히 제거하고 `@모델`·`/model`·`?model=` 무시, 모델명은 새 채팅 상단 강좌명 아래에만 표시
    - 새 채팅에서 선택한 강좌를 채팅 `meta.course_id`에 저장하고, 저장된 채팅은 이후 선택과 무관하게 그 강좌·모델 유지
    - 강좌 모델 미지정(400)·모델 비공개(403) 시 명시적 오류로 차단
    - 일반 사용자는 강좌에 할당된 모델만 사용 가능(강좌 외 모델 요청 403)
    - 2026-12-20 수정: 새 채팅(`Placeholder.svelte`)과 기존 채팅(`Chat.svelte`) 입력창에 `lockedModelId`가 전달되지 않아
      모델 선택기가 계속 노출되던 문제 수정. 잠금 시 컴포저에서 모델 드롭다운/칩을 제거하고 `/model`·`@` 모델 목록도 숨김
- [x] **학생/관리자 선택 범위 구분** — 2026-12-20 완료 (커밋 `b655d78e0`)
  - 비관리자에게 폴더별 모델 선택·다중 모델 비교·Playground 노출 차단
    - `FolderModal.svelte`: 폴더 기본 모델 선택기를 관리자에게만 표시
    - `ModelSelector.svelte`: 다중 모델 비교(`canCompare`)를 관리자 전용으로 제한
    - `playground/+layout.svelte`: 비관리자는 `/`로 리다이렉트 (사이드바 메뉴도 기존부터 관리자 전용)
    - Workspace: 기존 권한 체계(`user.permissions.workspace.*` 기본 `false`)와 `Workspace.svelte` 리다이렉트로 이미 차단 (변경 없음)
  - 관리자/강의자는 기존 모델 편집 화면(시스템 프롬프트·지식·예시 프롬프트) 그대로 사용
- [x] **첫 화면/예시 프롬프트 정리** — 2026-12-20 완료 (커밋 `b22614f17`)
  - [x] 시작 화면의 모델명 영역을 선택된 강좌명으로 교체(없으면 기존 표시 유지)
  - [x] 기본 예시 프롬프트 비움 — `/api/config`에 `default_prompt_suggestions`가 없을 때 내장 기본 6문장으로 폴백하던 문제 수정(`?? []`), 관리자 모델 기본값/편집 미리보기도 동일 처리
  - [x] 강좌별 예시 프롬프트
    - `course.prompt_suggestions` JSON 컬럼 + 마이그레이션 `d3p4r5o6m7p8`(down: `c0u1r2s3e4f5`)
    - 관리자 Settings → Courses의 Example Prompts에서 추가/삭제/저장(모델 변경 시에도 유지)
    - 새 채팅 화면(`Placeholder.svelte`): 강좌 프롬프트 → 모델 프롬프트 → 액티비티 → 기본 순으로 표시
  - ko-KR 번역 복구: 커밋 `210bb027b`에서 깨진 강좌 고정 모델 안내 2건(`? ??? ...`) 수정
- [x] **배포용 이미지 (초기 데이터 포함)** — 2026-12-20 구현 (`Dockerfile.deploy`, `deploy/seed-entrypoint.sh`)
  - 시드 스냅샷: `webui.db`(계정 2·강좌 4·워크스페이스 모델 5·지식 8·스킬 3·access_grant 15·config 437), `uploads/`, `vector_db/`, `cache/`
  - Hugging Face 캐시의 심볼릭 링크는 Windows 빌드 컨텍스트에서 전송 불가 → `deploy/seed-data.tar`로 묶어 `ADD`로 이미지에 포함
  - `SEED_DATA_ON_START=auto|force|false`: 빈 named volume 최초 기동 시 자동 시드, 기존 DB가 있으면 건너뜀
  - `static/static/site.webmanifest`를 브랜드명으로 수정(기동 시 브랜드 manifest가 덮어써지던 문제 해결)
  - 검증: 새 볼륨·임시 포트에서 `[seed]` 로그/`/health`/`/api/config`(Big Data Univ., 0.14.2)/DB 카운트/브랜드 manifest 확인, HF 재다운로드 없음
  - 산출물: `big-data-univ:deploy-20261220`(`v0.14.2-seed`, 8.25GB), 베이스 `big-data-univ:v0.14.2`(`BUILD_HASH=ca31b27a4`, 6.11GB)
  - Docker Hub 게시: `wonseokthewonchoi/big-data-univ` — 태그 `deploy-20261220`, `latest` (동일 다이제스트
    `sha256:744aabb0297328426d8b317916288454a9cf1ec9a9e596a3d2ffd20882b5f73c`), 압축 크기 약 2.59GB, 저장소 비공개 전환
  - 게시 이미지 재검증(로컬 이미지 ID = 원격 다이제스트): 이미지 내부 `/app/backend/data-seed/`에
    `webui.db`(계정 2·강좌 4·모델 5·지식 8·스킬 3·파일 27·knowledge_file 25·access_grant 15·config 437·채팅 0),
    `uploads` 27개(692KB), `vector_db` 13MB, `cache` 1.1GB 포함 확인
  - 스냅샷 기준 시각: 2026-12-20 12:18 — 이후 변경분(강좌·자료·설정)은 이미지에 미포함, 필요 시 스냅샷→재빌드→재푸시
- [x] **배포 이미지 최신 데이터 재스냅샷·재푸시** — 2026-12-20 검증 완료 (현재 데이터와 일치, 재작업 불필요)
  - 로컬/원격 다이제스트(`sha256:744aabb…b5f73c`) 일치, 시드 아카이브·DB 내용이 실행 컨테이너 데이터와 동일(강좌 4·모델 5·지식 8·파일 27 등)
  - 이후 강좌·자료·설정 또는 코드를 변경하면 스냅샷 → `Dockerfile.deploy` 재빌드 → 재푸시 필요 (2026-12-20 코드 변경분은 게시 이미지에 미포함)
- [x] **정적 이미지 자산 교체** — 2026-12-20 완료 (커밋 `4d6bfd2b1`)
  - 로고·파비콘(PNG/SVG/ICO)·스플래시·PWA/터치 아이콘을 `BDU` 모노그래프(파란 그라데이션)로 교체, 기존 픽셀 크기 유지
- [x] 최종 검증(타입 체크, 도커 빌드, 스모크 테스트) 후 `main` 반영 — 2026-12-20 완료
  - 타입 체크(`npm run check`): 기존 업스트림 코드의 strict 오류 5561건은 그대로, 이번 변경 영역 신규 오류 0건
  - 도커 빌드: `big-data-univ:v0.14.2` (`fdd17f906c5c`, `BUILD_HASH=4d6bfd2b1`) 성공
  - 스모크 테스트(임시 컨테이너, `ENABLE_USER_TERMINALS=false`):
    - 신규 볼륨: `/health` 200, `/api/config`(Big Data Univ., 0.14.2), alembic `d3p4r5o6m7p8`, `course.prompt_suggestions` 컬럼 확인
    - 시드 DB 복사본 업그레이드: `c0u1r2s3e4f5` → `d3p4r5o6m7p8`, 데이터 건수 유지(강좌 4·모델 5·지식 8·파일 27 등)
    - `/static/favicon.png` md5 = 새 브랜드 자산과 일치
    - `Courses` ORM으로 예시 프롬프트 생성·수정·재조회·삭제 라운드트립 확인
  - `main`을 `integrate/0.14`로 교체(구 0.9.5 계보는 `archive/pre-0.14` 태그로 보존) 후 `origin/main`·`origin/integrate/0.14` 푸시 완료(`--force-with-lease`)

## 8. 운영 참고

```sh
# 이미지 재빌드 + 컨테이너 재생성 (데이터 볼륨 유지)
docker build -t big-data-univ:v0.14.2 .
docker rm -f big-data-univ
docker run -d --name big-data-univ \
  -p 3000:8080 \
  --add-host=host.docker.internal:host-gateway \
  -v big-data-univ:/app/backend/data \
  -v /var/run/docker.sock:/var/run/docker.sock \
  --restart unless-stopped \
  big-data-univ:v0.14.2
```

- 사용자 터미널 기능 비활성화: `-e ENABLE_USER_TERMINALS=false`
- 터미널 포트 기준 고정: `-e USER_TERMINAL_PORT_BASE=58081`
- 배포용 이미지(초기 데이터 시드 포함): `docker build -f Dockerfile.deploy -t big-data-univ:deploy-20261220 .`
  - 시드 아카이브는 `deploy/seed-data.tar`(gitignore 대상, 계정·API 키 포함)이며, 빈 데이터 볼륨 최초 기동 시 자동 시드
  - Docker Hub 게시본 받기(비공개 저장소 → `docker login` 필요):
    `docker pull wonseokthewonchoi/big-data-univ:deploy-20261220`
  - 오프라인 전달: `docker save wonseokthewonchoi/big-data-univ:deploy-20261220 -o big-data-univ_deploy_20261220.tar`
    → 대상 서버에서 `docker load -i big-data-univ_deploy_20261220.tar`
  - 대상 서버 실행: 빈 named volume(`-v big-data-univ:/app/backend/data`)이면 최초 기동 시 자동 시드
  - 자세한 절차와 주의사항은 [`README.md`](../README.md)의 "배포용 이미지" 절 참고
- 자세한 설치/설정 방법은 [`README.md`](../README.md) 참고
- **브랜치 정책**: 모든 개발·수정 작업은 `integrate/0.14`에서 진행한다. 검증 후 `integrate/0.14`를 푸시하고
  `main`도 같은 커밋으로 맞춘다(`git branch -f main integrate/0.14 && git push origin integrate/0.14 main`).
  구 0.9.5 계보는 태그 `archive/pre-0.14`로 보존한다.


## 9. 2026-12-20 추가 작업 (`integrate/0.14`)

| 커밋 | 내용 |
|------|------|
| `b22614f17` | `feat(courses): add per-course example prompts` — 강좌별 예시 프롬프트(DB·마이그레이션·관리자 UI·새 채팅 화면), 기본 예시 프롬프트 폴백 제거, ko-KR 번역 복구 |
| `b655d78e0` | `feat(chat): restrict student model selection, compare and playground to admins` — 폴더 기본 모델 선택·다중 모델 비교·Playground를 관리자 전용으로 제한 |
| `4d6bfd2b1` | `feat(branding): replace static brand assets with BDU monogram` — 로고/파비콘/스플래시/PWA 아이콘 교체 |

- 이미지: 베이스 `big-data-univ:v0.14.2` 재빌드(`fdd17f906c5c`, 6.11GB, `BUILD_HASH=4d6bfd2b1`). 배포용 이미지(`deploy-20261220`)는 시드·구성 변경이 없어 재빌드/재푸시하지 않음(필요 시 `Dockerfile.deploy`로 재빌드 후 새 태그로 게시)
- 문서: `README.md`(강좌 예시 프롬프트, 학생 제한), `CHANGELOG.md` 갱신
- 반영: `main` = `integrate/0.14` = `origin/main` (2026-12-20 푸시 완료), 구 `main` 헤드는 태그 `archive/pre-0.14`(`e65eec6f9`)로 보존
- 브랜치 정책(2026-12-20 결정): 현 상태(`main` = `integrate/0.14`)를 유지하며, 향후 모든 작업은 `integrate/0.14` 브랜치에서 진행
