"""restful-booker API 클라이언트.

UI 쪽 Page Object 와 같은 역할이다. 주소·헤더·인증 방식은 이 안에만 두고,
테스트는 "예약을 만든다 / 고친다" 수준으로만 말한다.

만든 예약의 id 는 `created_ids` 에 쌓아 두고 fixture 가 끝날 때 지운다.
결함 때문에 서버가 받아서는 안 될 예약을 받아 버린 경우도 똑같이 쌓인다.

보낸 성(`sent_lastnames`)도 따로 적어 둔다. 실측: 생성 요청이 클라이언트 쪽에서
연결 끊김(ECONNRESET)으로 끝났는데 서버에는 예약이 만들어져 있었다. 응답을 못 받으면
id 를 모르므로, 정리할 때 성으로 한 번 더 검색해 지운다.
"""

from __future__ import annotations

from playwright.sync_api import APIRequestContext, APIResponse

from booking.data.accounts import BOOKER_ADMIN


class RestfulBooker:
    def __init__(self, request: APIRequestContext) -> None:
        self.request = request
        self.created_ids: list[int] = []
        self.sent_lastnames: list[str] = []

    # ── 인증 ────────────────────────────────────────────────────
    def create_token(self, username: str, password: str) -> APIResponse:
        return self.request.post("/auth", data={"username": username, "password": password})

    def admin_token(self) -> str:
        res = self.create_token(*BOOKER_ADMIN)
        token = res.json().get("token") if res.ok else None
        if not token:
            raise RuntimeError(f"토큰 발급 실패: {res.status} {res.text()[:200]}")
        return token

    @staticmethod
    def auth(token: str | None) -> dict:
        """문서가 안내하는 방식 그대로 Cookie 헤더로 보낸다. None 이면 인증 없이."""
        return {"Cookie": f"token={token}"} if token else {}

    # ── 예약 ────────────────────────────────────────────────────
    def create(self, payload: dict) -> APIResponse:
        if isinstance(payload.get("lastname"), str):
            self.sent_lastnames.append(payload["lastname"])  # 요청 전에 적는다 — 응답이 안 올 수 있다
        res = self.request.post("/booking", data=payload)
        if res.ok:
            try:
                self.created_ids.append(res.json()["bookingid"])
            except (ValueError, KeyError):
                pass
        return res

    def get(self, booking_id: int) -> APIResponse:
        return self.request.get(f"/booking/{booking_id}")

    def search(self, **filters: str) -> APIResponse:
        return self.request.get("/booking", params=filters)

    def update(self, booking_id: int, payload: dict, token: str | None) -> APIResponse:
        return self.request.put(f"/booking/{booking_id}", data=payload, headers=self.auth(token))

    def patch(self, booking_id: int, partial: dict, token: str | None) -> APIResponse:
        return self.request.patch(f"/booking/{booking_id}", data=partial, headers=self.auth(token))

    def delete(self, booking_id: int, token: str | None) -> APIResponse:
        return self.request.delete(f"/booking/{booking_id}", headers=self.auth(token))

    def ping(self) -> APIResponse:
        return self.request.get("/ping")

    # ── 정리 ────────────────────────────────────────────────────
    def cleanup(self) -> list[str]:
        """만든 예약을 지운다. 이미 없는 것(테스트가 지웠거나 10분 초기화)은 넘어간다.

        지우지 못한 것은 예외로 터뜨리지 않고 돌려준다 — 정리 실패가 본 검증의
        결과를 덮으면 안 되기 때문이다. fixture 가 경고로 남긴다.
        """
        if not self.created_ids and not self.sent_lastnames:
            return []
        ids = set(self.created_ids)
        for lastname in self.sent_lastnames:
            found = self.search(lastname=lastname)
            if found.ok:
                ids.update(item["bookingid"] for item in found.json())
        if not ids:
            self.sent_lastnames.clear()
            return []
        token = self.admin_token()
        leftovers = []
        for booking_id in sorted(ids):
            res = self.delete(booking_id, token)
            # 201 = 문서상 삭제 성공 코드. 404·405 = 이미 없음
            if res.status not in (201, 404, 405):
                leftovers.append(f"{booking_id}: {res.status}")
        self.created_ids.clear()
        self.sent_lastnames.clear()
        return leftovers
