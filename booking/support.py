"""테스트 보조 함수."""

from __future__ import annotations

import pytest


def require(condition: bool, message: str) -> None:
    """전제 조건 확인. 깨지면 AssertionError 가 아니라 pytest 실패로 끝낸다.

    결함 테스트는 `xfail(raises=AssertionError)` 로 고정돼 있다. 판정이 아니라
    준비 단계(예약 생성 등)가 틀어진 것까지 assert 로 쓰면, 그것도 "결함 재현"
    으로 조용히 세어진다. 준비가 틀어진 것은 실패로 드러나야 한다.
    """
    if not condition:
        pytest.fail(f"전제 조건 실패: {message}")
