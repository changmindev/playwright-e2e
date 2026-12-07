"""방 예약 화면 — /reservation/{방 id}?checkin=...&checkout=..."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from playwright.sync_api import expect

from booking.data.guests import Guest
from booking.pages.base_page import BasePage, to_pounds


class ReservationPage(BasePage):
    def open(self, room_id: int, checkin: date, checkout: date) -> "ReservationPage":
        self.page.goto(
            f"{self.BASE_URL}/reservation/{room_id}"
            f"?checkin={checkin.isoformat()}&checkout={checkout.isoformat()}"
        )
        return self.ensure_ready()

    def ensure_ready(self) -> "ReservationPage":
        expect(self.summary).to_be_visible()
        return self

    # ── 요금 요약 ────────────────────────────────────────────────
    @property
    def summary(self):
        # 제목의 바로 위 상자. '.card' 로 찾으면 바깥 예약 카드까지 함께 잡힌다(카드 안의 카드)
        return self.page.get_by_role("heading", name="Price Summary").locator("..")

    def nights(self) -> int:
        match = re.search(r"x\s*(-?\d+)\s*night", self.summary.inner_text())
        if not match:
            raise ValueError(f"박수를 찾을 수 없음: {self.summary.inner_text()!r}")
        return int(match.group(1))

    def total(self) -> Decimal:
        text = self.summary.inner_text()
        return to_pounds(text[text.index("Total"):])

    # ── 예약 폼 ──────────────────────────────────────────────────
    @property
    def reserve_button(self):
        return self.page.get_by_role("button", name="Reserve Now")

    @property
    def firstname(self):
        return self.page.get_by_label("Firstname")

    def start(self) -> "ReservationPage":
        """첫 'Reserve Now' 는 입력 폼을 펼치기만 한다."""
        self.reserve_button.click()
        expect(self.firstname).to_be_visible()
        return self

    def fill(self, guest: Guest, **overrides: str) -> "ReservationPage":
        values = {
            "Firstname": guest.firstname,
            "Lastname": guest.lastname,
            "Email": guest.email,
            "Phone": guest.phone,
        }
        values.update(overrides)
        for label, value in values.items():
            self.page.get_by_label(label, exact=True).fill(value)
        return self

    def submit(self) -> None:
        """두 번째 'Reserve Now' 가 실제 제출. 결과 확인은 부르는 쪽이 한다
        (성공하면 확인 문구, 실패하면 오류 상자 — 한쪽을 여기서 단정하지 않는다)."""
        self.reserve_button.click()

    @property
    def confirmation(self):
        return self.page.get_by_text("Booking Confirmed")
