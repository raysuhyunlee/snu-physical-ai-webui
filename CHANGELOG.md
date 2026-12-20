# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.14.2] - 2026-12-18

### Added

- 강좌(Course) 기능: 관리자 Settings → Courses에서 강좌 생성/모델 지정/자료 업로드, 새 채팅 화면 상단 강좌 탭에서 선택,
  강좌별 모델 고정(서버 강제), 강좌 자료 기반 RAG(로그인 사용자 전체 열람), 강좌 지식 컬렉션 공개 범위 자동 설정
- 사용자 터미널 자동 프로비저닝: 활성 사용자 승인 시 `{사용자명}-terminal` 컨테이너와 전용 볼륨을 생성하고
  머신 연결을 해당 사용자에게만 부여. 서비스 호스트 포트 + 1부터 빈 포트를 자동 할당하며,
  사용자 삭제 시 컨테이너·볼륨·연결을 함께 제거
- 서버 시작 시 터미널 백필 및 고아 컨테이너/연결 정리
- `run.sh` 및 `docker-compose.yaml`에 도커 소켓 마운트 추가
- 배포용 이미지(`Dockerfile.deploy`, `deploy/seed-entrypoint.sh`): 강좌·워크스페이스 모델·지식 기반·스킬·초기 계정·설정 등
  초기 데이터를 시드 아카이브로 포함. 빈 데이터 볼륨 최초 기동 시 자동 시드(`SEED_DATA_ON_START=auto|force|false`)
- 배포용 이미지 Docker Hub 게시: `wonseokthewonchoi/big-data-univ:deploy-20261220`(=`latest`, 비공개 저장소) —
  강좌 4·워크스페이스 모델 5·지식 8·스킬 3·업로드 파일 27개·벡터DB·임베딩 캐시 포함
- 강좌별 예시 프롬프트: `course.prompt_suggestions` 컬럼(마이그레이션 `d3p4r5o6m7p8`)과 관리자 Settings → Courses의
  Example Prompts 편집(추가/삭제/저장), 새 채팅 화면에서 강좌 프롬프트 우선 표시

### Changed

- 강좌 채팅 모델 고정: 강좌가 적용된 채팅에서는 모델을 직접 바꿀 수 없고(입력창에서 모델 선택기·모델 칩 제거,
  모델명은 새 채팅 상단 강좌명 아래에만 표시, `@모델`·`/model` 명령·`@` 모델 목록·URL 파라미터 무시) 강좌 모델로 서버에서 강제.
  새 채팅에서 선택한 강좌가 채팅에 저장되어 이후 유지됨
- 비관리자는 강좌에 할당된 모델만 사용할 수 있으며, 강좌 모델 미지정/비공개 시 명시적 오류로 차단
- 학생(일반 사용자) 제한: 폴더 기본 모델 선택·다중 모델 비교·Playground 노출 차단(관리자 전용)
- 기본 예시 프롬프트 제거 수정: 설정이 비어 있을 때 내장 기본 문장 6개가 다시 표시되던 문제 수정
- 정적 브랜드 자산 교체: 로고·파비콘(PNG/SVG/ICO)·스플래시·PWA/터치 아이콘을 `BDU` 모노그래프로 교체
- ko-KR 번역 오류 수정: 강좌 고정 모델 안내 문구 2건 복구
- 앱 표시 이름을 `Big Data Univ.`로 통일 (시작 배너, 타이틀, 알림, 오류 문구, 매니페스트 포함)
- 기동 시 정적 매니페스트가 `Open WebUI`로 덮어써지던 문제 수정 (`static/static/site.webmanifest` 통일)
- Ollama 연동을 기본 비활성화하고 관리자 화면/스크립트에서 제거
- 문서 정리: 설치 담당자용 한국어 `README.md`로 재작성, 프로젝트 변경 이력으로 `CHANGELOG.md` 갱신

### Removed

- 첫 화면 슬라이드(온보딩), 체인지로그 모달, 업데이트 알림
- 사용하지 않는 다국어 README 및 보안 정책 문서, 불필요한 도커 보조 스크립트/Compose 파일
- 음악 생성 관련 기능(미포함)
