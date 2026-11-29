"""restful-booker — 예약 생성·조회·수정·부분수정·삭제와 응답 계약.

기대값은 항상 내가 보낸 본문이다. 서버 응답끼리 비교하지 않는다
(생성 응답과 조회 응답이 똑같이 틀리면 둘을 비교해선 잡히지 않는다).
"""

from __future__ import annotations

import pytest

from booking.api.contract import booking_violations
from booking.data.guests import booker_payload

pytestmark = pytest.mark.api


def test_예약을_만들면_보낸_값을_그대로_돌려준다(booker):
    payload = booker_payload()

    res = booker.create(payload)

    assert res.status == 200
    body = res.json()
    assert isinstance(body["bookingid"], int)
    assert body["booking"] == payload


def test_만든_예약을_조회하면_보낸_값과_같다(booker, my_booking):
    booking_id, payload = my_booking

    res = booker.get(booking_id)

    assert res.status == 200
    assert res.json() == payload


@pytest.mark.contract
def test_조회_응답이_문서의_필드와_타입을_지킨다(booker, my_booking):
    booking_id, _ = my_booking

    body = booker.get(booking_id).json()

    assert booking_violations(body) == []


def test_전체_수정은_모든_필드를_바꾼다(booker, my_booking, token):
    booking_id, original = my_booking
    changed = booker_payload(
        lastname=original["lastname"],  # 정리·검색 표식은 유지
        firstname="Changed",
        totalprice=222,
        depositpaid=False,
        bookingdates={"checkin": "2030-02-01", "checkout": "2030-02-03"},
        additionalneeds="Late checkout",
    )

    res = booker.update(booking_id, changed, token)

    assert res.status == 200
    assert res.json() == changed
    assert booker.get(booking_id).json() == changed


def test_부분_수정은_보낸_필드만_바꾼다(booker, my_booking, token):
    booking_id, original = my_booking
    partial = {"firstname": "Partial", "totalprice": 999}

    res = booker.patch(booking_id, partial, token)

    assert res.status == 200
    assert booker.get(booking_id).json() == {**original, **partial}


def test_삭제하면_더_이상_조회되지_않는다(booker, my_booking, token):
    booking_id, _ = my_booking

    res = booker.delete(booking_id, token)

    assert res.status == 201  # 문서(DeleteBooking)가 정의한 성공 코드
    assert booker.get(booking_id).status == 404


def test_이름으로_검색하면_내_예약만_나온다(booker, my_booking):
    booking_id, payload = my_booking

    res = booker.search(firstname=payload["firstname"], lastname=payload["lastname"])

    assert res.status == 200
    # 성이 실행마다 바뀌므로 남의 예약이 섞여 나오면 그것 자체가 검색 오류다
    assert res.json() == [{"bookingid": booking_id}]
