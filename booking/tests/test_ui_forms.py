"""B&B 예약 사이트 화면 — 예약 폼·문의 폼의 입력 검증.

기대 메시지는 서버가 돌려준 문구를 실측해 고정했다. 메시지 순서는 서버가 보장하지
않아(문의 폼은 같은 요청에도 순서가 바뀌었다) 정렬해서 비교한다.

검증에 걸리는 입력만 넣으므로 이 파일의 테스트는 예약을 만들지 않는다.
혹시 검증이 뚫려 예약이 생겨도 platform fixture 가 손님 이름으로 찾아 지운다.
"""

from __future__ import annotations

from datetime import date

import pytest
from playwright.sync_api import expect

from booking.pages.home_page import HomePage
from booking.pages.reservation_page import ReservationPage

pytestmark = pytest.mark.ui

# 폼을 여는 데만 쓰는 날짜. 검증에서 막히므로 실제로 잡히지 않는다.
CHECKIN, CHECKOUT = date(2031, 3, 10), date(2031, 3, 12)


@pytest.fixture()
def reservation_form(page, platform) -> ReservationPage:
    room_id = platform.rooms()[0]["roomid"]
    return ReservationPage(page).open(room_id, CHECKIN, CHECKOUT).start()


def test_예약_폼을_비워서_내면_필수값_오류가_나온다(reservation_form):
    reservation_form.submit()

    expect(reservation_form.errors).to_be_visible()
    assert reservation_form.error_lines() == sorted(
        [
            "Firstname should not be blank",
            "Lastname should not be blank",
            "must not be empty",
            "must not be empty",
            "size must be between 3 and 18",
            "size must be between 3 and 30",
            "size must be between 11 and 21",
        ]
    )
    expect(reservation_form.confirmation).not_to_be_visible()


@pytest.mark.parametrize(
    ("label", "value", "message"),
    [
        ("Firstname", "ab", "size must be between 3 and 18"),
        ("Firstname", "a" * 19, "size must be between 3 and 18"),
        ("Lastname", "ab", "size must be between 3 and 30"),
        ("Phone", "0123", "size must be between 11 and 21"),
        ("Phone", "0" * 22, "size must be between 11 and 21"),
        ("Email", "not-an-email", "must be a well-formed email address"),
    ],
    ids=["이름 2자", "이름 19자", "성 2자", "전화 4자", "전화 22자", "이메일 형식"],
)
def test_한_칸만_틀리면_그_칸의_오류만_나온다(reservation_form, guest, label, value, message):
    reservation_form.fill(guest, **{label: value}).submit()

    expect(reservation_form.errors).to_have_text(message)


def test_문의_폼을_비워서_내면_항목별_오류가_나온다(page):
    home = HomePage(page).open()

    home.send_message(None)

    expect(home.errors).to_be_visible()
    assert home.error_lines() == sorted(
        [
            "Email may not be blank",
            "Message may not be blank",
            "Message must be between 20 and 2000 characters.",
            "Name may not be blank",
            "Phone may not be blank",
            "Phone must be between 11 and 21 characters.",
            "Subject may not be blank",
            "Subject must be between 5 and 100 characters.",
        ]
    )


@pytest.mark.defect
@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="B-06 — 체크아웃이 체크인보다 빠른 날짜로 검색하면 음수 박수·음수 금액이 나온다",
)
def test_날짜를_거꾸로_검색해도_금액이_음수가_되지_않는다(page):
    home = HomePage(page).open()
    home.search("15/12/2031", "10/12/2031")
    home.open_room(0)
    reservation = ReservationPage(page).ensure_ready()

    nights, total = reservation.nights(), reservation.total()

    assert nights > 0 and total > 0, f"{nights}박, 합계 £{total}"
