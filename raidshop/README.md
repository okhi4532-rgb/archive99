# RAID SHOP®

스트릿·명품옷 최저가 샵 **RAID SHOP**의 온라인 스토어입니다.

- 주소: https://okhi4532-rgb.github.io/raidshop/
- 브랜드: BAPE · DENIM TEARS · CHROME HEARTS · THOM BROWNE
- 색상표 원본에서 상품 사진을 개별 크롭해 상품 카드로 구성했습니다. (`tools/crop.py`)
- 정적 사이트(GitHub Pages)라 주문·문의·한정판 데이터는 방문자 브라우저의 `localStorage`에 저장됩니다.

## 구성

```
index.html          메인 셸
css/style.css       스타일
js/data.js          상품 카탈로그 (tools/gen_data.py 로 생성)
js/app.js           라우터 · 장바구니 · 주문/문의 · 관리자
assets/products/    상품 크롭 이미지 (127장)
assets/charts/      브랜드별 전체 색상표
tools/              크롭·데이터 생성 스크립트
```

## 관리자

사이트 우측 상단 **관리자** → 비밀번호 입력.
주문 관리(상태: 접수/배송중/완료/취소), 문의 내역(처리완료·답변 메모), 한정판 상품 추가·수정·삭제, 데이터 내보내기/초기화.

> 주문·문의는 브라우저 localStorage에만 남습니다. 실제 주문 수집은 인스타 DM·전화 등 별도 채널과 함께 운영해 주세요.
