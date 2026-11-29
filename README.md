# playwright-e2e

외부 사이트를 대상으로 한 Playwright 자동화 저장소입니다. 스위트가 둘이고 성격이 다릅니다.

| 스위트 | 무엇을 하나 | 결과 (2026-11-29 낮, 로컬) |
|---|---|---|
| [`saucedemo/`](saucedemo/README.md) | 자동화 연습용 쇼핑몰 [Swag Labs](https://www.saucedemo.com) 의 **E2E 테스트**. 결함이 심어진 계정으로 같은 검증을 한 번 더 돌려, 자동화가 제품 결함 5건을 실제로 잡아내는지 확인 | 44건: 37 통과, 7 예상된 실패(xfailed) |
| [`naver_weather/`](naver_weather/README.md) | 네이버 날씨에서 서울·강원·경기의 현재 날씨와 시간별 강수량을 **수집하고 그 값이 쓸 수 있는 값인지 검증**. E2E 테스트가 아니라 수집·검증 | 53건: 53 통과 |

xfailed 7건은 실패가 아닙니다. 찾은 결함 5건을 "실패해야 정상"으로 고정해 둔 것이라,
결함이 고쳐지면 그때 실패로 바뀌어 알려 줍니다.

대상은 내가 통제할 수 없는 사이트라 화면이 언제든 바뀌고, 고쳐 달라고 할 수도 없습니다.
그래서 목표를 "테스트를 통과시키기"가 아니라 **깨졌을 때 무엇이 깨졌는지 말할 수 있는 구조**에 뒀습니다.

> 내가 만든 제품을 대상으로 한 E2E 는 [loyalhub-e2e](https://github.com/changmindev/loyalhub-e2e) 에 있습니다.
> 대상을 고칠 권한이 있는지에 따라 테스트 설계가 달라져서 저장소를 나눴습니다.

---

## 바로 돌려 보기

Python 3.10 이상과 인터넷 연결이 필요합니다(대상이 실제 사이트입니다).
직접 돌려 본 버전은 macOS 의 Python 3.13 이고, CI 는 3.12 로 수집까지 확인합니다.
브라우저 내려받기(`playwright install`)는 처음 한 번만 합니다.

```bash
git clone https://github.com/changmindev/playwright-e2e.git && cd playwright-e2e
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

pytest                            # 전체 97건, 약 45~50초 → 90 passed, 7 xfailed
pytest saucedemo --headed         # 브라우저 창을 띄워 눈으로 보기
python -m naver_weather.report    # 테스트 없이 수집만 → out/report.html
```

자주 쓰는 변형:

```bash
pytest naver_weather              # 스위트 하나만
pytest -m defect                  # 마커로 고르기: defect(결함 7건) · contract · range · consistency
```

결과 끝의 `1 warning` 은 pytest-playwright 가 끌어오는 플러그인(pytest-base-url)이 pytest 9 에서 내는 폐기 예고이고, 이 저장소 코드와는 관계없습니다.

실패하면 `test-results/` 에 그 테스트의 스크린샷, 영상, trace 가 남습니다.
trace 는 실패 시점의 화면과 네트워크, 콘솔을 함께 담고 있어 `playwright show-trace test-results/<테스트명>/trace.zip` 으로 열어 봅니다.

### 돌렸는데 실패하면

대상이 외부 사이트라, 코드 탓으로 보기 전에 세 가지를 먼저 봅니다.

1. **소요 시간이 평소의 2배 가까운가.** 그렇다면 사이트가 느렸을 가능성이 큽니다.
   2026-11-29 새로 클론한 환경의 첫 `pytest saucedemo` 가 `1 failed, 1 error`(88초)로 끝났고,
   같은 환경에서 바로 다시 돌리자 전부 통과했습니다(38초). 클론 직후에만 생기는 문제인지 보려고
   새 클론을 두 번 더 만들어(작업 브랜치, GitHub main) 7회 돌렸지만 재현되지 않았습니다(전부 통과, 36~44초).
   그래서 사이트 쪽 일시 지연으로 보고 있지만, 아티팩트가 없어 확정은 못 했습니다.
   재시도 플러그인으로 덮지 않고 기록으로 남기는 이유는 [saucedemo/README.md](saucedemo/README.md#안정성-실측) 에 있습니다.
2. **다시 돌리기 전에 `test-results/` 를 옮겨 두었는가.** 다음 실행이 시작되면 이 폴더가 비워집니다.
   위 첫 실행의 원인을 못 밝힌 이유가 이것입니다.
3. **23시대에 `naver_weather` 를 돌렸는가.** 그 시간엔 표가 내일 0시부터 시작해 모양이 다릅니다.
   이 때문에 한 번 깨졌고 고쳤지만([기록](naver_weather/README.md#만들면서-잡은-것)),
   실행 시각에 따라 화면이 달라지는 스위트라는 점은 그대로입니다.

사이트가 개편된 경우는 다르게 드러나도록 해 뒀습니다. `naver_weather` 는 `contract` 마커 테스트가 깨지고,
`saucedemo` 는 결함 계정 테스트가 "예상된 실패"가 아니라 진짜 실패로 올라옵니다
(요소를 못 찾아 죽은 것을 결함 재현으로 세지 않습니다).

---

## 구조를 이렇게 잡은 이유

```
playwright-e2e/
├── pytest.ini          # 루트 하나. pythonpath = . 와 마커 전부 여기 모임
├── requirements.txt    # 버전 고정
├── saucedemo/          # 스위트 = 파이썬 패키지
│   ├── pages/  data/  tests/  docs/
│   └── README.md
└── naver_weather/
    ├── collector.py  report.py       # 수집과 HTML 리포트
    ├── pages/  data/  tests/
    └── README.md
```

스위트를 패키지로 둡니다. 스위트마다 `pages/`, `data/` 를 각자 갖는데,
각 스위트 디렉터리를 통째로 `sys.path` 에 넣으면 `pages` 라는 이름이 겹칩니다.
먼저 올라간 쪽이 이기고 다른 스위트는 에러 없이 남의 페이지 객체를 import 합니다.
테스트만 이상하게 실패해서 원인을 찾기 아주 어려운 종류의 고장입니다.
그래서 `saucedemo.pages`, `naver_weather.pages` 처럼 스위트 이름으로 한정합니다.

전역 상태는 따로 조심합니다. `saucedemo` 는 `get_by_test_id` 가 볼 속성을
`data-test` 로 바꾸는데, 이 설정은 프로세스 전역이라 세션이 끝날 때까지 남습니다.
지금은 `naver_weather` 가 `get_by_test_id` 를 쓰지 않아 문제가 없지만,
`data-testid` 를 쓰는 스위트를 새로 넣으면 여기서 충돌합니다(`saucedemo/conftest.py` 에 적어 뒀습니다).

---

## CI 가 테스트를 실행하지 않는 이유

`.github/workflows/ci.yml` 은 **문법 검사와 테스트 수집까지만** 합니다.

CI 러너는 해외 IP 에서 돌고, 대상 사이트는 지역과 시간대, 접속 환경에 따라 다른 화면을 줍니다.
그대로 돌리면 코드가 멀쩡해도 빨간불이 뜨고, 빨간불이 일상이 되면 CI 는 아무도 안 보는 장식이 됩니다.
그래서 CI 는 "코드가 깨졌는가"만 봅니다. import 가 끊겼는지, 문법이 맞는지, 테스트가 수집되는지.
실제 실행은 사람이 의도를 갖고 돌리고, 그 결과를 위 표와 각 스위트 README 에 날짜와 함께 적습니다.

---

## 알려진 한계

- 대상이 외부 공개 사이트입니다. 사이트가 바뀌거나 느려지면 영향을 받고, 이 위험은 0이 되지 않습니다.
- 위 결과는 한국에서 낮 시간대에 돌린 값입니다. 다른 지역이나 23시대에는 다른 결과가 나올 수 있습니다.
- 브라우저는 Chromium 만 실행합니다.
- 간헐적 실패(saucedemo 에서 2026-08 반복 실행 중 2회, 2026-11-29 새 환경 첫 실행 1회)의 원인은 아직 추정("사이트가 그날 느렸다")입니다. 다음에 재현되면 아티팩트를 먼저 확보합니다.

---

## 스택

```
Python 3.13 · pytest 9.2 · Playwright 1.65 (sync API) · Page Object Model
```
