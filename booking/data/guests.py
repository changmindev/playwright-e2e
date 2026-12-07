"""테스트가 만드는 데이터의 기준.

두 대상 모두 여러 사람이 같이 쓰는 공유 데모다. 그래서 이 스위트는
**자기가 만든 데이터만 다루고, 만든 것은 끝나면 지운다.**

자기 것을 알아보는 표식이 실행마다 바뀌는 성(`Run` + 임의 16진수 8자리)이다.
  · 검색 테스트가 남의 예약과 섞이지 않는다
  · 화면에서 만든 예약처럼 id 를 바로 알 수 없는 것도 이름으로 찾아 지울 수 있다
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass

FIRSTNAME = "Pwe2e"


def unique_lastname() -> str:
    return f"Run{secrets.token_hex(4)}"


@dataclass(frozen=True)
class Guest:
    """platform 예약·문의 폼에 넣는 사람.

    길이 제한(이름 3~18, 성 3~30, 전화 11~21)은 서버 검증 메시지로 확인한 값이다.
    """

    firstname: str
    lastname: str
    email: str = "pwe2e@example.com"
    phone: str = "01012345678"

    @property
    def full_name(self) -> str:
        # platform 이 예약 알림 메시지에 쓰는 이름 형식과 같다 ("이름 성")
        return f"{self.firstname} {self.lastname}"


def new_guest() -> Guest:
    return Guest(FIRSTNAME, unique_lastname())


def booker_payload(lastname: str | None = None, **overrides) -> dict:
    """restful-booker 예약 본문. 문서(CreateBooking)의 필드를 전부 채운 정상값."""
    body = {
        "firstname": FIRSTNAME,
        "lastname": lastname or unique_lastname(),
        "totalprice": 111,
        "depositpaid": True,
        "bookingdates": {"checkin": "2030-01-01", "checkout": "2030-01-05"},
        "additionalneeds": "Breakfast",
    }
    body.update(overrides)
    return body
