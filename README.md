# playwright-e2e

테스트 연습용으로 공개된 외부 서비스를 대상으로 한 Playwright 자동화 저장소입니다.
스위트가 두 개이고, 둘 다 **자동화가 실제 결함을 잡아내는지**까지 확인합니다.

| 스위트 | 무엇을 하나 | 결과 (2026-11-29, 로컬) |
|---|---|---|
| [`saucedemo/`](saucedemo/README.md) | 연습용 쇼핑몰 [Swag Labs](https://www.saucedemo.com) 의 화면 E2E. 결함이 심어진 계정으로 같은 검증을 한 번 더 돌려 결함 5건을 잡아냄 | 44건: 37 통과, 7 예상된 실패 |
| [`booking/`](booking/README.md) | 연습용 호텔 예약 [API](https://restful-booker.herokuapp.com) 와 [B&B 예약 사이트](https://automationintesting.online). 화면에서 한 예약을 API 로 확인하고, API 로 만든 상태를 화면에서 확인하는 **교차 검증**으로 결함 7건을 잡아냄 | 41건: 30 통과, 11 예상된 실패 |

"예상된 실패(xfailed)"는 실패가 아닙니다. 찾은 결함을 "실패해야 정상"으로 고정해 둔 것이라,
결함이 고쳐지면 그 테스트가 실패로 바뀌어 알려 줍니다.

대상은 내가 고칠 수 없는 외부 서비스라 언제든 바뀌거나 느려집니다.
그래서 목표를 "테스트를 통과시키기"가 아니라 **깨졌을 때 무엇이 깨졌는지 말할 수 있는 구조**에 뒀습니다.

> 내가 만든 제품을 대상으로 한 E2E 는 [loyalhub-e2e](https://github.com/changmindev/loyalhub-e2e) 에 있습니다.
> 대상을 고칠 권한이 있는지에 따라 테스트 설계가 달라져서 저장소를 나눴습니다.

---

## 바로 돌려 보기

Python 3.10 이상과 인터넷 연결이 필요합니다(대상이 실제 서비스입니다).
직접 돌려 본 환경은 macOS 의 Python 3.13 이고, CI 는 3.12 로 수집까지 확인합니다.

```bash
git clone https://github.com/changmindev/playwright-e2e.git && cd playwright-e2e
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium                             # 처음 한 번만

pytest                            # 전체 85건, 약 2분 30초 → 67 passed, 18 xfailed
pytest booking -m api             # 브라우저 없이 API 테스트만 (약 45초)
pytest saucedemo --headed         # 브라우저 창을 띄워 눈으로 보기
pytest -m defect                  # 결함을 고정한 테스트만
```

결과 끝의 `1 warning` 은 pytest-playwright 가 끌어오는 플러그인(pytest-base-url)이 pytest 9 에서 내는 폐기 예고이고, 이 저장소 코드와는 관계없습니다.

실패하면 `test-results/` 에 그 테스트의 스크린샷, 영상, trace 가 남습니다.
`playwright show-trace test-results/<테스트명>/trace.zip` 으로 실패 시점의 화면·네트워크·콘솔을 함께 봅니다.

### 돌렸는데 실패하면

코드 탓으로 보기 전에 먼저 봅니다.

1. **실패 메시지가 `TimeoutError` · `ECONNRESET` 인가.** 대상 서버가 응답하지 않았다는 뜻입니다.
   2026-11-29 전체를 11회 돌렸을 때 4회가 이렇게 1건씩 깨졌고, 모두 booking 대상 서버 쪽이었습니다([기록](booking/README.md#반복-실행)).
2. **소요 시간이 평소의 2배 가까운가.** 사이트가 느렸을 가능성이 큽니다.
   saucedemo 에서 이런 실행이 있었고 원인은 아직 추정입니다([기록](saucedemo/README.md#안정성-실측)).
3. **다시 돌리기 전에 `test-results/` 를 옮겨 두었는가.** 다음 실행이 시작되면 이 폴더가 비워집니다.

재시도 플러그인으로 덮지 않습니다. 덮으면 진짜 간헐 결함이 생겼을 때도 똑같이 덮이기 때문입니다.

사이트가 개편된 경우는 다르게 드러나게 해 뒀습니다. 요소를 못 찾아 죽은 결함 테스트는
"예상된 실패"가 아니라 진짜 실패로 올라옵니다.

---

## 구조를 이렇게 잡은 이유

```
playwright-e2e/
├── pytest.ini          # 루트 하나. pythonpath = . 와 마커 전부 여기 모임
├── requirements.txt    # 버전 고정
├── saucedemo/          # 스위트 = 파이썬 패키지
│   ├── pages/  data/  tests/  docs/
│   └── README.md
└── booking/
    ├── api/            # API 클라이언트 (화면 쪽 pages/ 와 같은 역할)
    ├── pages/  data/  tests/  docs/
    └── README.md
```

스위트를 패키지로 둡니다. 두 스위트 모두 `pages/`, `data/` 를 갖는데,
각 스위트 디렉터리를 통째로 `sys.path` 에 넣으면 `pages` 라는 이름이 겹쳐
한쪽이 에러 없이 남의 페이지 객체를 import 합니다. 그래서 `saucedemo.pages`, `booking.pages` 처럼 스위트 이름으로 한정합니다.

전역 상태는 따로 조심합니다. saucedemo 는 `get_by_test_id` 가 볼 속성을 프로세스 전역으로 `data-test` 로 바꿉니다.
booking 의 대상 사이트는 `data-testid` 를 쓰므로 같은 세션에서 충돌합니다.
그래서 booking 은 `get_by_test_id` 를 쓰지 않고 label·role 로 요소를 찾습니다.

---

## CI 가 테스트를 실행하지 않는 이유

`.github/workflows/ci.yml` 은 **문법 검사와 테스트 수집까지만** 합니다.

대상이 내가 통제할 수 없는 외부 서비스라, 그대로 돌리면 코드가 멀쩡해도 빨간불이 뜹니다.
빨간불이 일상이 되면 CI 는 아무도 안 보는 장식이 됩니다.
booking 은 여기에 더해, 실행할 때마다 공유 데모에 예약과 메시지를 만들었다 지웁니다.
푸시마다 남의 연습 환경에 데이터를 쓰는 것은 피했습니다.

그래서 CI 는 import 가 끊겼는지, 문법이 맞는지, 테스트가 수집되는지만 봅니다.
실제 실행은 사람이 돌리고, 결과를 위 표와 각 스위트 README 에 날짜와 함께 적습니다.

---

## 알려진 한계

- 대상이 외부 공개 서비스입니다. 바뀌거나 느려지면 영향을 받고, 이 위험은 0이 되지 않습니다.
- booking 의 대상은 여러 사람이 같이 쓰고 주기적으로 초기화됩니다. 테스트 도중 초기화되면 교차 검증이 실패할 수 있습니다.
- 브라우저는 Chromium 만 실행합니다.

---

## 스택

```
Python 3.13 · pytest 9.2 · Playwright 1.65 (sync API · APIRequestContext) · Page Object Model
```
