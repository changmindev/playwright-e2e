"""첫 화면 — 방 목록, 날짜 검색, 문의 폼."""

from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import expect

from booking.data.guests import Guest
from booking.pages.base_page import BasePage, to_pounds


class HomePage(BasePage):
    def open(self) -> "HomePage":
        self.page.goto(f"{self.BASE_URL}/")
        expect(self.room_cards.first).to_be_visible()
        return self

    # ── 방 목록 ──────────────────────────────────────────────────
    @property
    def room_cards(self):
        # 카드에 test id·role 이 없다. 목록 단위를 가르는 것이 이 클래스뿐이다
        return self.page.locator(".room-card")

    def room_summaries(self) -> list[tuple[str, Decimal]]:
        """화면에 보이는 (방 종류, 1박 요금) 목록. 화면 순서 그대로."""
        result = []
        for card in self.room_cards.all():
            kind = card.get_by_role("heading").inner_text().strip()
            price = to_pounds(card.get_by_text("per night").locator("..").inner_text())
            result.append((kind, price))
        return result

    def open_room(self, index: int = 0) -> None:
        self.room_cards.nth(index).get_by_role("link", name="Book now").click()

    # ── 날짜 검색 ────────────────────────────────────────────────
    @property
    def _date_inputs(self):
        # 'Check In' label 의 for="checkin" 과 짝이 될 id 가 입력칸에 없다.
        # label 로 찾을 수 없어(그 자체로 접근성 문제) 구역 안의 순서로 찾는다.
        return self.page.locator("#booking input")

    def search(self, checkin: str, checkout: str) -> None:
        """날짜는 화면 표기(DD/MM/YYYY) 그대로 넣는다."""
        for field, value in zip((self._date_inputs.nth(0), self._date_inputs.nth(1)), (checkin, checkout)):
            field.fill(value)
            field.press("Escape")  # 달력 팝업을 닫아야 다음 칸·버튼을 가리지 않는다
        self.page.get_by_role("button", name="Check Availability").click()

    # ── 문의 폼 ──────────────────────────────────────────────────
    @property
    def contact(self):
        return self.page.locator("#contact")

    def send_message(self, guest: Guest | None, subject: str = "", description: str = "") -> None:
        """guest 가 None 이면 빈 폼 그대로 제출한다."""
        if guest:
            self.contact.get_by_label("Name").fill(guest.full_name)
            self.contact.get_by_label("Email").fill(guest.email)
            self.contact.get_by_label("Phone").fill(guest.phone)
            self.contact.get_by_label("Subject").fill(subject)
            # 'Message' label 은 for="message" 인데 입력칸 id 는 description 이라 짝이 안 맞는다
            self.contact.locator("textarea").fill(description)
        self.contact.get_by_role("button", name="Submit").click()
