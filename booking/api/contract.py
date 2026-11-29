"""restful-booker 응답 계약.

외부 스키마 라이브러리를 들이지 않고 문서(GetBooking)의 필드와 타입만 직접 대조한다.
필드가 몇 개 안 되고, 무엇을 보는지 테스트를 읽는 사람이 바로 알 수 있는 쪽을 골랐다.
"""

from __future__ import annotations

import re

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

#: 문서상 필수 필드와 타입. additionalneeds 는 문서엔 필수지만 실제론 빠져도 받아서
#: (docs/DEFECTS.md '결함이 아닌 것' 참고) 있으면 문자열인지만 본다.
REQUIRED = {
    "firstname": str,
    "lastname": str,
    "totalprice": int,
    "depositpaid": bool,
    "bookingdates": dict,
}


def booking_violations(body: dict) -> list[str]:
    """계약 위반을 전부 모아 돌려준다. 하나에서 멈추면 나머지를 못 본다."""
    problems = []
    for field, kind in REQUIRED.items():
        if field not in body:
            problems.append(f"{field} 없음")
        # bool 은 int 의 하위 타입이라 totalprice 에 true 가 와도 통과하지 않게 따로 막는다
        elif not isinstance(body[field], kind) or (kind is int and isinstance(body[field], bool)):
            problems.append(f"{field} 타입 {type(body[field]).__name__} (기대 {kind.__name__})")
    dates = body.get("bookingdates") or {}
    for key in ("checkin", "checkout"):
        value = dates.get(key)
        if not isinstance(value, str) or not ISO_DATE.match(value):
            problems.append(f"bookingdates.{key} 형식 {value!r} (기대 YYYY-MM-DD)")
    if "additionalneeds" in body and not isinstance(body["additionalneeds"], str):
        problems.append("additionalneeds 타입")
    unknown = set(body) - set(REQUIRED) - {"additionalneeds"}
    if unknown:
        problems.append(f"문서에 없는 필드 {sorted(unknown)}")
    return problems
