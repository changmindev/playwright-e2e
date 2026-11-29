"""Page Object 공통 기반.

saucedemo 와 같은 원칙을 지킨다.
  1. 셀렉터는 이 계층 밖으로 새지 않는다.
  2. 명시적 sleep 을 쓰지 않는다. 대기는 expect() 의 자동 재시도에 맡긴다.

셀렉터는 label · role 을 먼저 쓴다. 이 사이트도 일부 입력칸에 `data-testid` 가 있지만
`get_by_test_id` 는 쓰지 않는다 — saucedemo 가 그 기준 속성을 프로세스 전역으로
`data-test` 로 바꿔 두기 때문에, 같은 세션에서 돌면 이쪽 테스트가 요소를 못 찾는다.
CSS 를 쓴 곳은 label 이 입력칸과 연결돼 있지 않은 경우뿐이고, 그 자리에 이유를 적었다.
"""

from __future__ import annotations

import re
from decimal import Decimal

from playwright.sync_api import Page

from booking.data.accounts import PLATFORM_URL


def to_pounds(text: str) -> Decimal:
    """'£-410' · '£240' 에서 금액만. 음수 부호를 버리지 않는다(B-06 이 음수다)."""
    match = re.search(r"£\s*(-?\d+(?:\.\d+)?)", text)
    if not match:
        raise ValueError(f"금액을 찾을 수 없음: {text!r}")
    return Decimal(match.group(1))


class BasePage:
    BASE_URL = PLATFORM_URL

    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def errors(self):
        """폼 검증 오류 상자.

        role="alert" 로 찾지 않는다. Next.js 가 화면 전환 안내용으로 같은 role 의
        빈 요소(route announcer)를 항상 붙여 두어, role 로는 두 개가 잡힌다.
        """
        return self.page.locator(".alert")

    def error_lines(self) -> list[str]:
        """오류 상자 안의 메시지를 줄 단위로. 서버가 순서를 보장하지 않아 정렬해 돌려준다."""
        text = "\n".join(self.errors.all_inner_texts())
        return sorted(line.strip() for line in text.splitlines() if line.strip())

    @property
    def crash_screen(self):
        """앱이 처리하지 못한 예외로 화면 전체가 내려갔을 때 나오는 문구."""
        return self.page.get_by_text(re.compile(r"This page couldn.t load"))
