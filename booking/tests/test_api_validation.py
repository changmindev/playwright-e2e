"""restful-booker — 잘못된 입력을 서버가 막는가.

여기 있는 것은 전부 재현된 결함이라 `xfail(strict=True, raises=AssertionError)` 로 고정했다.
  · strict — 고쳐져서 통과하면 XPASS 가 실패로 떠 알려 준다
  · raises=AssertionError — 판정이 아니라 통신 단계에서 죽으면 실패로 올라온다

서버가 받아서는 안 될 예약을 받아 버리면 클라이언트가 그 id 를 기록해 두고
fixture 가 지운다. 결함 때문에 쓰레기 데이터를 남기지 않는다.
재현 절차와 판단 근거: docs/DEFECTS.md
"""

from __future__ import annotations

import pytest

from booking.data.guests import booker_payload

pytestmark = [pytest.mark.api, pytest.mark.defect]


def known_defect(defect_id: str, reason: str):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"{defect_id} — {reason}")


def assert_rejected(res) -> None:
    assert 400 <= res.status < 500, f"거절(4xx)을 기대했으나 {res.status}: {res.text()[:200]}"


@known_defect("B-01", "체크아웃이 체크인보다 빠른 예약을 그대로 받는다")
def test_체크아웃이_체크인보다_빠르면_거절한다(booker):
    res = booker.create(booker_payload(bookingdates={"checkin": "2030-01-05", "checkout": "2030-01-01"}))

    assert_rejected(res)


@known_defect("B-02", "필수값이 빠지면 400 이 아니라 500 으로 죽는다")
@pytest.mark.parametrize("missing", ["firstname", "lastname", "totalprice", "depositpaid", "bookingdates"])
def test_필수값이_빠지면_400으로_거절한다(booker, missing):
    payload = booker_payload()
    del payload[missing]

    res = booker.create(payload)

    assert res.status == 400, f"{missing} 누락 → {res.status}"


@known_defect("B-03", "금액에 문자열을 넣으면 받아서 null 로 저장한다")
def test_금액에_숫자가_아닌_값이면_거절한다(booker):
    res = booker.create(booker_payload(totalprice="abc"))

    assert_rejected(res)


@known_defect("B-04", "날짜가 아닌 값을 받아 '0NaN-aN-aN' 으로 저장한다")
def test_날짜_형식이_아니면_거절한다(booker):
    res = booker.create(
        booker_payload(bookingdates={"checkin": "not-a-date", "checkout": "2030-01-05"})
    )

    assert_rejected(res)
