"""B&B 예약 사이트의 API — 화면 뒤의 서버가 무엇을 막고 무엇을 여는가.

restful-booker 와 같은 저자의 다른 서버다. 같은 입력(날짜 역전)을 이쪽은 막는다는 것을
나란히 두어, B-01 이 "원래 그런 도메인" 이 아니라 결함이라는 근거로 쓴다.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from booking.api.platform import find_free_stay
from booking.support import require

pytestmark = pytest.mark.api


def test_이미_잡힌_날짜와_겹치는_예약은_409로_거절한다(platform, guest):
    room_id, checkin, checkout = find_free_stay(platform)
    first = platform.create_booking(room_id, guest, checkin, checkout)
    require(first.status == 201, f"첫 예약 생성 실패: {first.status}")

    overlap = platform.create_booking(room_id, guest, checkin + timedelta(days=1), checkout + timedelta(days=1))

    assert overlap.status == 409


def test_체크아웃이_체크인보다_빠르면_409로_거절한다(platform, guest):
    room_id, checkin, checkout = find_free_stay(platform)

    res = platform.create_booking(room_id, guest, checkout, checkin)

    assert res.status == 409


def test_예약_상세는_인증_없이_볼_수_없다(platform, platform_public, guest):
    """아래 문의 메시지 결함(B-05)의 대조군. 같은 서버가 예약은 막는다."""
    room_id, checkin, checkout = find_free_stay(platform)
    created = platform.create_booking(room_id, guest, checkin, checkout)
    require(created.status == 201, f"예약 생성 실패: {created.status}")

    res = platform_public.get_booking(created.json()["bookingid"])

    assert res.status in (401, 403)


@pytest.mark.defect
@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="B-05 — 문의 메시지 상세(이메일·전화번호)가 인증 없이 열린다",
)
def test_문의_메시지_상세는_인증_없이_볼_수_없다(platform, platform_public, guest):
    sent = platform.send_message(guest, "Privacy check", "Automated check, please ignore this.")
    require(sent.ok, f"메시지 전송 실패: {sent.status}")
    mine = [m for m in platform.messages() if m["name"] == guest.full_name]
    require(len(mine) == 1, f"보낸 메시지를 목록에서 찾지 못함: {mine}")

    res = platform_public.get_message(mine[0]["id"])

    assert res.status in (401, 403), f"인증 없이 {res.status}: {res.text()[:200]}"
