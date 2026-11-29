"""booking 스위트 공통 fixture.

대상 두 곳 모두 공유 데모다.
  · restful-booker : 10분마다 기본 데이터로 초기화된다(사이트 안내)
  · platform       : 다른 사람이 방·예약을 바꾼다(실측: 방 하나가 3825년까지 막혀 있었다)

그래서 세 가지를 지킨다.
  1. 남의 데이터를 기대값으로 쓰지 않는다. 기대값은 내가 보낸 값, 또는 같은 순간의 API 응답이다.
  2. 내가 만든 것만 고치고 지운다. 만든 것은 테스트가 끝나면 fixture 가 지운다.
  3. 정리 실패는 검증 결과를 덮지 않는다. 지우지 못한 것은 경고로만 남긴다.
"""

from __future__ import annotations

import warnings

import pytest
from playwright.sync_api import Playwright, expect

from booking.api.platform import Platform
from booking.api.restful_booker import RestfulBooker
from booking.data.accounts import BOOKER_URL, PLATFORM_URL
from booking.data.guests import Guest, booker_payload, new_guest
from booking.support import require

# expect 상한. 프로세스 전역 설정이라 saucedemo 와 같은 값으로 맞췄다
# (다른 값을 넣으면 어느 스위트가 먼저 도느냐에 따라 상한이 바뀐다).
EXPECT_TIMEOUT_MS = 15_000
ACTION_TIMEOUT_MS = 20_000
NAVIGATION_TIMEOUT_MS = 45_000


def pytest_configure(config: pytest.Config) -> None:
    expect.set_options(timeout=EXPECT_TIMEOUT_MS)


@pytest.fixture()
def page(page):
    """pytest-playwright 의 page 에 대기 상한만 얹는다.

    autouse 로 두지 않는다. API 테스트까지 브라우저를 띄우게 되기 때문이다.
    """
    page.set_default_timeout(ACTION_TIMEOUT_MS)
    page.set_default_navigation_timeout(NAVIGATION_TIMEOUT_MS)
    return page


def _cleanup_quietly(where: str, cleanup, what: str) -> None:
    """정리를 하되, 정리 실패가 테스트 결과(ERROR)로 번지지 않게 경고로만 남긴다.

    실측: 대상이 느린 날 정리 단계의 재로그인이 30초 시간 초과로 끝나, 검증은 통과한
    테스트가 teardown ERROR 로 집계된 적이 있다. 남은 데이터는 경고 문구의 표식으로 찾는다.
    """
    try:
        leftovers = cleanup()
    except Exception as exc:  # 네트워크 오류·시간 초과 등 무엇이든
        leftovers = [f"{type(exc).__name__}: {str(exc).splitlines()[0][:120]}"]
    if leftovers:
        warnings.warn(f"{where} 정리 실패({what}) — 직접 확인 필요: {leftovers}", stacklevel=2)


# ── restful-booker ─────────────────────────────────────────────────
@pytest.fixture()
def booker(playwright: Playwright):
    context = playwright.request.new_context(
        base_url=BOOKER_URL,
        # Accept 를 빼면 서버가 다른 형식으로 답하는 경우가 있어 명시한다
        extra_http_headers={"Accept": "application/json"},
    )
    client = RestfulBooker(context)
    yield client
    _cleanup_quietly("restful-booker", client.cleanup, f"id {client.created_ids}, 성 {client.sent_lastnames}")
    context.dispose()


@pytest.fixture()
def token(booker: RestfulBooker) -> str:
    """테스트마다 새로 받는다. 10분 초기화 뒤에도 유효한지 보장할 수 없어서다."""
    return booker.admin_token()


@pytest.fixture()
def my_booking(booker: RestfulBooker):
    """내가 만든 예약 하나. (id, 보낸 본문)."""
    payload = booker_payload()
    res = booker.create(payload)
    require(res.ok, f"예약 생성 실패: {res.status} {res.text()[:200]}")
    return res.json()["bookingid"], payload


# ── platform ───────────────────────────────────────────────────────
@pytest.fixture()
def guest() -> Guest:
    return new_guest()


@pytest.fixture()
def platform_public(playwright: Playwright):
    """로그인하지 않은 컨텍스트. '인증 없이 무엇이 보이는가' 를 볼 때 쓴다."""
    context = playwright.request.new_context(base_url=PLATFORM_URL)
    yield Platform(context)
    context.dispose()


@pytest.fixture()
def platform(playwright: Playwright, guest: Guest):
    """관리자로 로그인한 컨텍스트. 끝나면 이 테스트의 손님 이름으로 남은 것을 모두 지운다."""
    context = playwright.request.new_context(base_url=PLATFORM_URL)
    client = Platform(context).login()
    yield client
    # 테스트 도중 데모가 초기화되면 로그인이 풀려 있을 수 있어 다시 한다
    _cleanup_quietly("platform", lambda: client.login().cleanup(guest), f"성 {guest.lastname}")
    context.dispose()
