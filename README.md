# ARCHIVE 99

브랜드별 색상표 조회 · 장바구니 · 주문 접수 · 한정 드롭 관리 · 쿠폰 이벤트가 들어 있는 단일 페이지 스토어입니다.
빌드 과정 없이 `index.html` + `assets/` 정적 파일로 동작합니다.

- 서비스 주소: https://okhi4532-rgb.github.io/archive99/
- 관리자 화면: 사이트 우상단 ⚙️ 관리자 (비밀번호는 소스에 있음 — 필요 시 변경)

## 배포 구조 (중요)

GitHub Pages는 **`gh-pages` 브랜치**를 바라보고 있습니다. (Pages 권한이 연결 App에 없어서 `main`이 아니라 `gh-pages`로 자동 활성화되었습니다.)

- `main` : 작업용 기본 브랜치 (기본 브랜치라서 GitHub 웹에서 파일을 고치면 여기에 커밋됩니다)
- `gh-pages` : 실제로 서비스되는 브랜치

그래서 파일을 수정할 때는 두 브랜치를 모두 갱신해야 사이트에 반영됩니다.

```bash
# main에 커밋한 뒤
git push origin main
git push origin main:gh-pages
```

## 데이터 저장 위치

장바구니 · 주문 · 상품 신청 · 한정 드롭은 모두 방문자 브라우저의 `localStorage`에만 저장됩니다.
서버가 없으므로 손님이 접수한 주문이 관리자 화면으로 모이지 않습니다. 실제 주문 수집이 필요하면
백엔드(폼 전송, Firebase, Supabase 등) 연동이 필요합니다.

## Google 로그인 게이트

`index.html`의 `GOOGLE_CLIENT_ID` 값이 비어 있으면 장바구니 담기와 주문 접수가 막힙니다
(모달에 "설정 대기"로 표시). Google Cloud Console에서 OAuth 클라이언트 ID를 발급해 넣고,
승인된 JavaScript 원본에 `https://okhi4532-rgb.github.io`를 추가하면 활성화됩니다.
