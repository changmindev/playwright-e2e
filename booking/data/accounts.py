"""공개 데모 계정.

둘 다 대상 서비스가 스스로 공개한 연습용 값이다. 개인 계정이 아니다.
  · restful-booker : API 문서(https://restful-booker.herokuapp.com/apidoc) 의 CreateToken 예시
  · platform       : restful-booker-platform 저장소 README 의 Login 항목
"""

from __future__ import annotations

BOOKER_URL = "https://restful-booker.herokuapp.com"
PLATFORM_URL = "https://automationintesting.online"

BOOKER_ADMIN = ("admin", "password123")
PLATFORM_ADMIN = ("admin", "password")
