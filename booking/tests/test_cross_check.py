"""UI ↔ API 교차 검증 — 이 스위트의 중심.

화면만 보면 "성공 문구가 떴다" 까지만 안다. 서버에 정말 그 값으로 저장됐는지,
서버가 거절한 것을 화면이 제대로 전하는지는 반대편에서 봐야 안다.

  · 화면 → API : 화면에서 한 예약·문의가 서버에 그 값 그대로 남았는가
  · API → 화면 : 서버에 먼저 만든 상태를 화면이 어떻게 보여 주는가
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from playwright.sync_api import expect

from booking.api.platform import find_free_stay
from booking.pages.home_page import HomePage
from booking.pages.reservation_page import ReservationPage
from booking.support import require

pytestmark = [pytest.mark.ui, pytest.mark.cross]


def test_화면의_방_목록이_API_와_같다(page, platform_public):
    """기대값은 같은 순간의 API 응답이다. 방은 남이 바꿀 수 있어 코드에 적어 두지 않는다."""
    expected = [(r["type"], Decimal(r["roomPrice"])) for r in platform_public.rooms()]

    shown = HomePage(page).open().room_summaries()

    assert shown == expected


def test_화면에서_한_예약이_API_에_그대로_남는다(page, platform, guest):
    room_id, checkin, checkout = find_free_stay(platform)
    reservation = ReservationPage(page).open(room_id, checkin, checkout).start()

    reservation.fill(guest).submit()

    expect(reservation.confirmation).to_be_visible()
    expect(page.get_by_text(f"{checkin.isoformat()} - {checkout.isoformat()}")).to_be_visible()

    mine = [b for b in platform.bookings(room_id) if b["lastname"] == guest.lastname]
    assert len(mine) == 1, f"서버에 남은 내 예약 {len(mine)}건"
    assert mine[0]["firstname"] == guest.firstname
    assert mine[0]["bookingdates"] == {
        "checkin": checkin.isoformat(),
        "checkout": checkout.isoformat(),
    }
    # 공개 예약 현황에도 막힌 날짜로 반영됐는가 — 다른 손님이 보게 될 값
    assert (checkin, checkout) in platform.unavailable(room_id)


@pytest.mark.defect
@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="B-07 — 서버가 예약을 거절(409)하면 화면 전체가 'This page couldn't load' 로 내려간다",
)
def test_이미_잡힌_날짜로_예약하면_화면이_사유를_알려준다(page, platform, guest):
    room_id, checkin, checkout = find_free_stay(platform)
    taken = platform.create_booking(room_id, guest, checkin, checkout)
    require(taken.status == 201, f"API 선예약 실패: {taken.status}")
    reservation = ReservationPage(page).open(room_id, checkin, checkout).start().fill(guest)

    with page.expect_response(lambda r: r.url.endswith("/booking") and r.request.method == "POST") as res:
        reservation.submit()
    if res.value.status != 409:
        # 409 가 아니면 원인이 둘로 갈린다. 선예약이 초기화로 사라졌는가(데모 특성),
        # 아니면 같은 날짜가 두 번 잡혔는가(이중 예약 — 훨씬 심각). 판단 근거를 남긴다.
        mine = [b for b in platform.bookings(room_id) if b["lastname"] == guest.lastname]
        pytest.fail(
            f"전제 조건 실패: 서버가 겹치는 예약을 거절하지 않음({res.value.status}). "
            f"지금 이 방에 남은 내 예약 {len(mine)}건: {mine}"
        )

    # 거절 자체는 맞다(test_platform_api). 문제는 화면이 그것을 전하는 방식이다
    expect(reservation.errors).to_be_visible(timeout=5_000)
    expect(reservation.crash_screen).not_to_be_visible()


def test_화면에서_보낸_문의가_API_에_그대로_남는다(page, platform, guest):
    subject, description = "Cross check", "Sent from the UI by an automated check."
    home = HomePage(page).open()

    home.send_message(guest, subject, description)

    expect(home.contact).to_contain_text(f"Thanks for getting in touch {guest.full_name}!")
    mine = [m for m in platform.messages() if m["name"] == guest.full_name]
    assert len(mine) == 1, f"서버에 남은 내 문의 {len(mine)}건"
    detail = platform.get_message(mine[0]["id"]).json()
    assert {k: detail[k] for k in ("name", "email", "phone", "subject", "description")} == {
        "name": guest.full_name,
        "email": guest.email,
        "phone": guest.phone,
        "subject": subject,
        "description": description,
    }
