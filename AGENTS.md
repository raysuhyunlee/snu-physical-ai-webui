# 작업 규칙

- **작업 브랜치: `integrate/0.14`** — 모든 개발·수정·커밋은 이 브랜치에서 진행한다(2026-12-20 결정).
- `main`은 `integrate/0.14`와 같은 커밋을 가리키도록 유지한다. 검증 후 `integrate/0.14`를 푸시하고
  `main`을 같은 커밋으로 맞춘 뒤 함께 푸시한다.
  ```sh
  git branch -f main integrate/0.14
  git push origin integrate/0.14 main
  ```
- 구 0.9.5 기반 포크 이력은 태그 `archive/pre-0.14`로 보존한다(삭제하지 않는다).
- 작업 이력·결정 사항·검증 결과·남은 작업은 [`docs/WORK_HISTORY.md`](docs/WORK_HISTORY.md)에 기록한다.
- 앱 표시 이름은 `Big Data Univ.`이며 `WEBUI_NAME` 환경변수로 변경할 수 있다.
- 설치/운영 방법은 [`README.md`](README.md)를 참고한다.
