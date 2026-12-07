"""restful-booker-platform(B&B 예약 사이트)의 API 클라이언트.

화면(automationintesting.online)이 쓰는 것과 같은 서버다. 화면에서 한 일을
여기서 확인하고, 여기서 만든 상태를 화면에서 확인한다 — 이 스위트의 교차 검증 축.

인증이 필요한 조회·삭제는 로그인한 컨텍스트(쿠키 보관)로, '인증 없이' 를
확인할 때는 로그인하지 않은 별도 컨텍스트로 호출한다.
"""

from __future__ import annotations

from datetime import date

from playwright.sync_api import APIRequestContext, APIResponse

from booking.data.accounts import PLATFORM_ADMIN
from booking.data.guests import Guest


class Platform:
    def __init__(self, request: APIRequestContext) -> None:
        self.request = request

    def login(self) -> "Platform":
        res = self.request.post(
            "/api/auth/login",
            data={"username": PLATFORM_ADMIN[0], "password": PLATFORM_ADMIN[1]},
        )
        if not res.ok:
            raise RuntimeError(f"관리자 로그인 실패: {res.status}")
        # 토큰은 Set-Cookie 로 오고, 컨텍스트가 쿠키를 보관해 이후 요청에 붙인다
        return self

    # ── 방 ──────────────────────────────────────────────────────
    def rooms(self) -> list[dict]:
        return self.request.get("/api/room").json()["rooms"]

    def unavailable(self, room_id: int) -> list[tuple[date, date]]:
        """방의 예약 불가 구간. 인증 없이 열리는 공개 정보다."""
        report = self.request.get(f"/api/report/room/{room_id}").json()["report"]
        return [(date.fromisoformat(r["start"]), date.fromisoformat(r["end"])) for r in report]

    # ── 예약 ────────────────────────────────────────────────────
    def create_booking(self, room_id: int, guest: Guest, checkin: date, checkout: date) -> APIResponse:
        return self.request.post(
            "/api/booking",
            data={
                "roomid": room_id,
                "firstname": guest.firstname,
                "lastname": guest.lastname,
                "depositpaid": False,
                "email": guest.email,
                "phone": guest.phone,
                "bookingdates": {"checkin": checkin.isoformat(), "checkout": checkout.isoformat()},
            },
        )

    def bookings(self, room_id: int) -> list[dict]:
        """관리자 전용 목록."""
        res = self.request.get("/api/booking", params={"roomid": str(room_id)})
        return res.json()["bookings"] if res.ok else []

    def get_booking(self, booking_id: int) -> APIResponse:
        return self.request.get(f"/api/booking/{booking_id}")

    def delete_booking(self, booking_id: int) -> APIResponse:
        return self.request.delete(f"/api/booking/{booking_id}")

    # ── 문의 메시지 ──────────────────────────────────────────────
    def send_message(self, guest: Guest, subject: str, description: str) -> APIResponse:
        return self.request.post(
            "/api/message",
            data={
                "name": guest.full_name,
                "email": guest.email,
                "phone": guest.phone,
                "subject": subject,
                "description": description,
            },
        )

    def messages(self) -> list[dict]:
        return self.request.get("/api/message").json()["messages"]

    def get_message(self, message_id: int) -> APIResponse:
        return self.request.get(f"/api/message/{message_id}")

    def delete_message(self, message_id: int) -> APIResponse:
        return self.request.delete(f"/api/message/{message_id}")

    # ── 정리 ────────────────────────────────────────────────────
    def cleanup(self, guest: Guest) -> list[str]:
        """이 손님 이름으로 남은 예약과 메시지를 모두 지운다.

        id 가 아니라 이름(실행마다 바뀌는 성)으로 찾는다. 화면에서 만든 예약은
        테스트가 id 를 받지 못하고, 예약을 만들면 서버가 알림 메시지
        ("You have a new booking!")를 같은 이름으로 따로 만들기 때문이다.
        """
        leftovers = []
        for room in self.rooms():
            for b in self.bookings(room["roomid"]):
                if b["lastname"] == guest.lastname:
                    res = self.delete_booking(b["bookingid"])
                    if res.status not in (200, 202, 404):
                        leftovers.append(f"booking {b['bookingid']}: {res.status}")
        for m in self.messages():
            if m["name"] == guest.full_name:
                res = self.delete_message(m["id"])
                if res.status not in (200, 202, 404):
                    leftovers.append(f"message {m['id']}: {res.status}")
        return leftovers


def find_free_stay(platform: Platform, nights: int = 2, attempts: int = 30) -> tuple[int, date, date]:
    """아무도 잡지 않은 (방, 체크인, 체크아웃) 을 공개 예약 현황에서 찾는다.

    날짜를 코드에 고정하지 않는 이유: 공유 데모라 남이 그 날짜를 먼저 잡을 수 있다.
    실제로 조사 중 방 하나가 3825년까지 막혀 있었다. 고정 날짜를 쓰면 남의 행동 때문에
    테스트가 깨진다. 그래서 2030년 이후의 임의 날짜를 골라 겹치지 않는 것을 쓴다.
    """
    import random
    from datetime import timedelta

    rooms = platform.rooms()
    if not rooms:
        raise RuntimeError("방이 하나도 없다 — 데모 데이터가 비어 있음")
    rng = random.Random()
    for _ in range(attempts):
        room_id = rng.choice(rooms)["roomid"]
        checkin = date(2030, 1, 1) + timedelta(days=rng.randrange(0, 3650))
        checkout = checkin + timedelta(days=nights)
        # 경계가 맞닿는 것도 겹침으로 본다(서버 판정 기준을 모르므로 보수적으로)
        if all(checkout < start or checkin > end for start, end in platform.unavailable(room_id)):
            return room_id, checkin, checkout
    raise RuntimeError(f"{attempts}회 시도에도 빈 날짜를 찾지 못함")
