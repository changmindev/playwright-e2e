"""restful-booker — 인증과 권한 경계.

권한 없는 수정·삭제는 "거절됐다" 만 보지 않는다. 거절된 뒤 **데이터가 그대로인지**까지 본다.
상태 코드만 403 을 주고 실제로는 바꿔 버리는 서버도 있기 때문이다.
대상은 언제나 이 테스트가 만든 예약이다(공유 데이터라 남의 예약은 건드리지 않는다).
"""

from __future__ import annotations

import pytest

from booking.data.accounts import BOOKER_ADMIN
from booking.data.guests import booker_payload

pytestmark = pytest.mark.api


def test_올바른_계정이면_토큰을_준다(booker):
    res = booker.create_token(*BOOKER_ADMIN)

    assert res.status == 200
    token = res.json().get("token")
    assert isinstance(token, str) and token


def test_틀린_계정이면_토큰을_주지_않는다(booker):
    res = booker.create_token(BOOKER_ADMIN[0], "wrong-password")

    body = res.json()
    assert "token" not in body
    assert body.get("reason") == "Bad credentials"
    # 현재 동작 고정: 실패인데 200 이다. 문서가 실패 응답을 정의하지 않아 결함으로 올리지 않았다
    # (docs/DEFECTS.md '결함이 아닌 것'). 서버가 401 로 바꾸면 이 줄이 먼저 알려 준다.
    assert res.status == 200


@pytest.mark.parametrize("credential", [None, "not-a-real-token"], ids=["토큰 없음", "틀린 토큰"])
@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_권한_없는_변경은_거절되고_데이터는_그대로다(booker, my_booking, method, credential):
    booking_id, original = my_booking

    if method == "PUT":
        res = booker.update(booking_id, booker_payload(firstname="Hacked"), credential)
    elif method == "PATCH":
        res = booker.patch(booking_id, {"firstname": "Hacked"}, credential)
    else:
        res = booker.delete(booking_id, credential)

    assert res.status == 403
    after = booker.get(booking_id)
    assert after.status == 200, "거절됐다는데 예약이 사라졌다"
    assert after.json() == original


def test_상태_확인은_문서대로_201을_준다(booker):
    # 문서(HealthCheck)가 201 Created 로 정의한다. 관례(200)와 달라도 문서가 기준이다
    assert booker.ping().status == 201
