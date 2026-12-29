# 썸수당

회사에선 대리님, 퇴근하면 내 애인(체험 중). 직장 연애 시뮬레이션 게임입니다.

월 30만 원 수당을 받고 100일 동안 가짜 연애를 하는 체험단 이야기입니다. 앱은 첫날 "100일째 이별 확률 97%"를 띄웁니다.

## 지금 상태

- 게임 화면: 1~11화, 특별화, 공통 엔딩 (`index.html`)
- 바로 하기: https://by-ash.github.io/sseom-sudang/
- 검사: `node --test`
- 대본: 1~11화와 공통 엔딩 초안 (`docs/story/`, 결말 내용 포함)
- 기획: `docs/superpowers/specs/`

## 만드는 방법

`python tools/build.py` 가 `docs/story/` 의 대본, `art/img/`, `tools/template.html` 로 `index.html` 을 만듭니다. (Pillow 필요)

흰 배경 그림은 `python tools/cutout.py 파일...` 로 배경을 투명하게 만듭니다.

배경음악(`art/audio/`)과 제목 화면 영상(`art/video/`)은 `index.html` 안에 넣지 않고 옆에 두고 불러옵니다. 함께 올려야 소리와 영상이 나옵니다.
