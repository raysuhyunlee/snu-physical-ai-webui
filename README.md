# Big Data Univ. WebUI

강의·연구 환경을 위해 커스터마이즈한 AI 웹 인터페이스입니다.

## 설치

도커 이미지를 빌드하고 새 컨테이너로 실행합니다.

```sh
sh run.sh
```

- 이미지 / 컨테이너 이름: `big-data-univ`
- 접속 주소: <http://localhost:3000>
- 데이터 볼륨: `big-data-univ` → `/app/backend/data`
- 도커 소켓 `-v /var/run/docker.sock:/var/run/docker.sock` 마운트 포함
  (사용자별 터미널 컨테이너 자동 생성에 사용)
- `run.sh`의 `host_port` 값을 바꾸면 외부 포트를 변경할 수 있습니다.
- 최초 접속 시 화면 안내에 따라 **관리자 계정을 생성**합니다.

---

## 배포용 이미지 (초기 데이터 포함)

강좌·워크스페이스 모델·지식 기반·스킬·계정 등 초기 데이터를 포함한 배포 전용 이미지입니다. (`Dockerfile.deploy` + `deploy/seed-entrypoint.sh`)

### A. Docker Hub에서 바로 받기 (권장)

이미 빌드·게시된 이미지를 사용합니다. 베이스 이미지나 Git 저장소 없이 이 이미지 하나에 강좌·자료·설정이 모두 포함되어 동작합니다.

| 항목 | 값 |
|------|-----|
| 저장소 | `wonseokthewonchoi/big-data-univ` (비공개 저장소, `docker login` 필요) |
| 태그 | `deploy-20261220` (고정, 권장), `latest` |
| 다이제스트 | `sha256:744aabb0297328426d8b317916288454a9cf1ec9a9e596a3d2ffd20882b5f73c` |
| 압축 크기 | 약 2.59GB (pull 시) |
| 스냅샷 기준 | 2026-12-20 12:18 |

```sh
docker login
docker pull wonseokthewonchoi/big-data-univ:deploy-20261220

docker run -d --name big-data-univ -p 3000:8080 \
  --add-host=host.docker.internal:host-gateway \
  -e WEBUI_SECRET_KEY="$(openssl rand -base64 32)" \
  -v big-data-univ:/app/backend/data \
  -v /var/run/docker.sock:/var/run/docker.sock \
  --restart unless-stopped \
  wonseokthewonchoi/big-data-univ:deploy-20261220
```

이미지에 포함된 초기 데이터(빈 데이터 볼륨 최초 기동 시 자동 시드):

| 항목 | 내용 |
|------|------|
| 강좌 | 4개 — 공통 입문 과정, 심화 과정 1~3 (강좌별 모델·지식 ID 매핑 포함) |
| 워크스페이스 모델 | 5개 — `BasicCourse_Model`, `SpeedTest_Model`, `Idol_Model`, `SmartItem_Model`, `DeepSeek-V4-Pro` |
| 지식 기반 | 8개 — 강좌별 `course:` 컬렉션 4개 포함 |
| 스킬 | 3개 — `idol-*` 가이드라인 스킬 |
| 업로드 파일 | 27개 (692KB) — 강좌 자료 원본(HTML/INO/MD 등) |
| 벡터DB | Chroma 13MB — 강좌 지식 임베딩 |
| 임베딩 캐시 | 1.1GB — 첫 기동 시 인터넷 없이 임베딩 모델 로드 |
| 계정 | 초기 관리자 2개 (스냅샷 시점 비밀번호) |
| 설정 | config 437행 (LLM 연결·API 키 포함) |
| 채팅 기록 | 없음 (스냅샷 시점 0건) |

### B. 직접 빌드하기

1. 베이스 이미지 빌드

   ```sh
   docker build --build-arg BUILD_HASH=$(git rev-parse --short HEAD) -t big-data-univ:v0.14.2 .
   ```

2. 초기 데이터 스냅샷 준비 — `deploy/seed-data/`, `deploy/seed-data.tar` (git에 커밋되지 않음)

   컨테이너를 잠시 중지하고 데이터 볼륨에서 `webui.db*`, `uploads/`, `vector_db/`, `cache/`(임베딩·whisper 등 모델 캐시)를 복사한 뒤, Docker 빌드 컨텍스트에서 Hugging Face 캐시의 심볼릭 링크를 보존하기 위해 tar 아카이브로 묶습니다.

   ```sh
   docker stop big-data-univ
   docker run --rm -v big-data-univ:/data:ro -v "$PWD/deploy/seed-data:/out" big-data-univ:v0.14.2 \
     sh -c 'cp -a /data/webui.db* /data/uploads /data/vector_db /data/cache /out/'
   docker run --rm -v "$PWD/deploy/seed-data:/seed:ro" -v "$PWD/deploy:/out" big-data-univ:v0.14.2 \
     sh -c 'tar -cf /out/seed-data.tar -C /seed webui.db uploads vector_db cache'
   docker start big-data-univ
   ```

3. 배포 이미지 빌드

   ```sh
   docker build -f Dockerfile.deploy -t big-data-univ:deploy-20261220 .
   ```

4. 배포 서버에서 실행 — 빈 named volume이면 최초 기동 시 자동으로 시드됩니다.

   ```sh
   docker run -d --name big-data-univ -p 3000:8080 \
     --add-host=host.docker.internal:host-gateway \
     -e WEBUI_SECRET_KEY="$(openssl rand -base64 32)" \
     -v big-data-univ:/app/backend/data \
     -v /var/run/docker.sock:/var/run/docker.sock \
     --restart unless-stopped \
     big-data-univ:deploy-20261220
   ```

5. (선택) Docker Hub에 게시

   ```sh
   docker tag big-data-univ:deploy-20261220 <dockerhub-user>/big-data-univ:deploy-20261220
   docker push <dockerhub-user>/big-data-univ:deploy-20261220
   ```

   - 초기 계정·API 키가 포함되므로 **비공개 저장소** 사용을 권장합니다.

### 시드 동작 / 주의사항

| 환경 변수 | 기본값 | 설명 |
|-----------|--------|------|
| `SEED_DATA_ON_START` | `auto` | `auto`: DB(`webui.db`)가 없을 때만 시드, `force`: 항상 덮어씀, `false`: 비활성 |
| `SEED_DATA_DIR` | `/app/backend/data-seed` | 이미지에 포함된 시드 데이터 경로 |

- 데이터 볼륨은 반드시 **named volume**으로 마운트하세요. bind mount는 이미지에 내장된 임베딩/whisper 캐시가 복사되지 않습니다.
- 빈 볼륨(또는 볼륨 미지정) 최초 기동 시 `[seed]` 로그와 함께 자동으로 복사됩니다. 데이터가 이미 들어 있는 볼륨에서는 시드를 건너뜁니다(초기화하려면 `-e SEED_DATA_ON_START=force`).
- 스냅샷 기준 시각(2026-12-20 12:18) 이후 변경된 강좌·자료·설정은 이미지에 포함되지 않습니다. 최신 상태로 배포하려면 스냅샷 → 이미지 재빌드 → 재푸시가 필요합니다.
- 사용자별 터미널 컨테이너는 이미지에 포함되지 않으며 대상 서버에서 새로 생성됩니다. `-v /var/run/docker.sock:/var/run/docker.sock` 마운트와 대상 서버의 `ghcr.io/open-webui/open-terminal` 이미지가 필요합니다(없어도 강좌·채팅·RAG는 동작하며 터미널만 생성되지 않음). 불필요하면 `-e ENABLE_USER_TERMINALS=false`.
- LLM 채팅/RAG 답변 생성에는 config에 포함된 API 키와 외부 네트워크가 필요합니다.
- 이미지는 `linux/amd64` 전용입니다(ARM 서버에서는 에뮬레이션 필요).
- 배포 이미지에는 초기 관리자 계정(비밀번호 해시)과 LLM 연결/API 키 설정이 포함됩니다. 사설/비공개 레지스트리 또는 오프라인 배포 전용으로 사용하고, 배포 후 비밀번호와 API 키를 교체하세요.
- `WEBUI_SECRET_KEY`를 지정하지 않으면 컨테이너를 재생성할 때마다 키가 새로 생성되어 모든 사용자가 로그아웃됩니다.

---

## 환경 설정 (설치 후 1회)

관리자 계정으로 로그인 → **Admin Panel → Settings**

| 기능 | 키 발급처 |
|------|-----------|
| Gemini (채팅 / 이미지 생성) | [Google AI Studio](https://aistudio.google.com/apikey) |

### 1. 채팅 모델 설정 — Gemini `gemini-2.5-flash`

Gemini 채팅 모델은 **OpenAI 호환(OpenAI-compatible) 연결**로 추가합니다.

**Admin Panel → Settings → Connections → OpenAI API** 연결 추가:

- **API Base URL**: `https://generativelanguage.googleapis.com/v1beta/openai/`
- **API Key**: Google AI Studio 키
- 저장 후 모델 목록에서 사용할 모델(예: `gemini-2.5-flash`)을 선택

### 2. 이미지 생성 설정 — Gemini `gemini-3-pro-image-preview`

**Admin Panel → Settings → Images**

| 항목 | 값 |
|------|-----|
| Image Generation | **활성화(Enable)** |
| Image Generation Engine | `gemini` |
| Gemini API Base URL | `https://generativelanguage.googleapis.com/v1beta` |
| Gemini API Key | Google AI Studio 키 |
| Endpoint Method | `generateContent` |
| Model | `gemini-3-pro-image-preview` |

> **주의**: `gemini-*-image-*` 모델은 `generateContent` 방식을 사용합니다.
> 구형 `imagen-*` 계열은 `predict` 방식이므로 모델과 Endpoint Method를 반드시 맞춰야 합니다.

---

## 사용자 터미널 (자동 프로비저닝)

활성 사용자마다 **터미널 컨테이너**를 자동으로 생성해 해당 사용자 전용으로 연결합니다.

| 항목 | 동작 |
|------|------|
| 생성 시점 | 사용자가 **승인되어 활성화**될 때 (처음부터 활성 역할이면 즉시 생성) |
| 컨테이너 이름 | `{사용자명}-terminal` (사용자명이 없으면 이메일 앞부분 사용) |
| 외부 포트 | 이 서비스의 호스트 포트 **+1부터**, 이미 사용 중인 포트는 건너뛰어 자동 할당 |
| 작업 폴더 | 사용자별 볼륨 `{컨테이너명}-workspace` → `/workspace` |
| 사용자 삭제 | 컨테이너·볼륨·연결 자동 제거 (아카이브 시에는 유지) |
| 표시 범위 | 관리자 화면의 머신(Machines) 목록에 **해당 사용자에게만** 표시 |

관련 환경 변수:

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `ENABLE_USER_TERMINALS` | `true` | 기능 활성화 여부 |
| `USER_TERMINAL_IMAGE` | 터미널 컨테이너 이미지 | 사용할 이미지 (로컬에 있는 이미지만 사용) |
| `USER_TERMINAL_PORT_BASE` | `0` | `0`이면 서비스 호스트 포트를 자동 감지, 양수면 해당 포트 + 1부터 할당 |
| `USER_TERMINAL_NAME_SUFFIX` | `-terminal` | 컨테이너 이름 접미사 |

---

## 강좌(Course)

관리자가 강좌를 만들고 강좌별 모델과 강의 자료를 지정하면, 사용자는 새 채팅 화면 상단의 **강좌 탭**에서 강좌를 선택해 사용합니다.

### 관리자: 강좌 만들기

**Admin Panel → Settings → Courses** (`/settings/admin/courses`, 기존 `/admin/courses`도 이동됨)

1. **New Course**로 강좌 생성 — 강좌마다 별도의 지식(Knowledge) 컬렉션이 자동 생성됩니다.
2. **Model**에서 강좌에 사용할 모델을 선택합니다. 선택한 모델은 채팅 시 서버에서 강제 적용됩니다.
   - 선택한 모델이 일반 사용자에게 공개되어 있지 않으면 학생은 그 강좌를 사용할 수 없습니다.
     (Workspace → Models에서 모델 접근 권한을 확인하세요.)
3. **Materials**에서 강좌 자료(파일)를 업로드/제거합니다. 업로드된 자료는 강좌 지식 컬렉션에 인덱싱됩니다.
4. **Example Prompts**에서 새 채팅 화면에 표시할 강좌 예시 프롬프트를 추가/삭제하고 **Save prompts**로 저장합니다.
   - 강좌가 선택된 동안 새 채팅 화면에 이 프롬프트들이 표시됩니다(기본 예시 프롬프트는 비어 있음).

### 사용자: 강좌 선택

- 새 채팅 화면 상단에 강좌 탭이 표시되며, 항상 하나의 강좌가 선택됩니다(선택은 브라우저에 기억됨).
- 선택한 강좌의 이름과 **강좌에 지정된 모델**이 화면 상단에 표시되고, 채팅은 해당 강좌 자료를 RAG 컨텍스트로 사용합니다.
- 강좌가 선택된 채팅에서는 **모델을 직접 바꿀 수 없습니다** — 입력창(컴포저)에서 모델 선택기가 제거되고 모델명은 새 채팅 상단 강좌명 아래에만 표시되며, `@모델` 멘션·`/model` 명령·URL 파라미터도 적용되지 않습니다. 모델은 관리자/사용자 구분 없이 강좌 모델로 고정됩니다.
- 강좌에 모델이 지정되지 않았거나 그 모델이 사용자에게 공개되지 않은 경우 채팅이 차단되고 안내가 표시됩니다.
- 일반 사용자는 강좌에 할당된 모델만 사용할 수 있습니다.
- 새 채팅에서 선택한 강좌는 그 채팅에 저장되어, 이후 그 채팅은 항상 같은 강좌와 모델을 유지합니다.
- 강좌에 예시 프롬프트가 등록되어 있으면 새 채팅 화면에 그 프롬프트들이 표시됩니다.

### 학생(일반 사용자) 제한

- 폴더 기본 모델 선택, 다중 모델 비교(나란히 비교), Playground는 관리자 전용입니다.
- Workspace는 기본 권한 설정에서 일반 사용자에게 숨겨져 있습니다(권한을 부여하면 노출 가능).

---

## 기본 동작 / 제외된 기능

- **Ollama 연동**: 기본 비활성화(`ENABLE_OLLAMA_API=false`), 관리자 연결/모델 화면에서 숨김
- **첫 화면 슬라이드(온보딩)**, **체인지로그 모달**, **업데이트 알림** 제거
- **앱 표시 이름**: `Big Data Univ.` (`WEBUI_NAME` 환경변수로 변경 가능)

---

## 참고

- 모든 설정값은 DB에 저장되어 재시작 후에도 유지됩니다.
- 작업 이력과 남은 작업은 [`docs/WORK_HISTORY.md`](docs/WORK_HISTORY.md)를 참고하세요.
- 개발·유지보수 작업은 `integrate/0.14` 브랜치에서 진행합니다. `main`도 같은 커밋을 가리키며, 구 0.9.5 계보는 태그 `archive/pre-0.14`로 보존되어 있습니다.
