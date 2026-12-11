"""产品级和用户级模型日费用上限。金额只在测试里设置，不写进正式配置。"""
import re

import pytest
from fastapi import HTTPException

from app.services.model_cost_cap import release_model_call, reserve_model_call, reset_ledger


_CAP_ENV = (
    "MODEL_DAILY_COST_CAP_CNY",
    "MODEL_USER_DAILY_COST_CAP_CNY",
    "MODEL_ASSUMED_COST_PER_CALL_CNY",
    "MODEL_DAILY_COST_CAP_USD",
    "MODEL_USER_DAILY_COST_CAP_USD",
    "MODEL_ASSUMED_COST_PER_CALL_USD",
)


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    reset_ledger()
    for name in _CAP_ENV:
        monkeypatch.delenv(name, raising=False)
    yield
    reset_ledger()
    # 用例里直接写了 os.environ，结束时清掉，免得上限开关漏到后面的用例
    import os

    for name in _CAP_ENV:
        os.environ.pop(name, None)


def test_unset_cap_does_not_invent_a_budget_or_block():
    assert reserve_model_call("cn", "user-1") is None
    assert reserve_model_call("global", "user-1") is None


def test_product_cap_rejects_the_second_call_in_chinese():
    import os

    os.environ["MODEL_DAILY_COST_CAP_CNY"] = "1.5"
    os.environ["MODEL_ASSUMED_COST_PER_CALL_CNY"] = "1"
    assert reserve_model_call("cn", "user-1") == 1
    with pytest.raises(HTTPException) as caught:
        reserve_model_call("cn", "user-2")
    assert caught.value.status_code == 429
    assert caught.value.detail == {"error": "DAILY_COST_CAP_REACHED", "message": "今日模型费用已达上限，请明天再试。"}
    assert re.search(r"[\u4e00-\u9fff]", caught.value.detail["message"])


def test_user_cap_does_not_block_a_different_user():
    import os

    os.environ["MODEL_USER_DAILY_COST_CAP_CNY"] = "1"
    os.environ["MODEL_ASSUMED_COST_PER_CALL_CNY"] = "1"
    reserve_model_call("cn", "user-1")
    with pytest.raises(HTTPException):
        reserve_model_call("cn", "user-1")
    assert reserve_model_call("cn", "user-2") == 1


def test_global_cap_message_is_english_and_a_failed_call_is_released():
    import os

    os.environ["MODEL_DAILY_COST_CAP_USD"] = "2"
    os.environ["MODEL_ASSUMED_COST_PER_CALL_USD"] = "2"
    assert reserve_model_call("global", "user-1") == 2
    with pytest.raises(HTTPException) as caught:
        reserve_model_call("global", "user-1")
    assert caught.value.status_code == 429
    assert caught.value.detail["error"] == "DAILY_COST_CAP_REACHED"
    assert not re.search(r"[\u4e00-\u9fff]", caught.value.detail["message"])
    release_model_call("global", "user-1", 2)
    assert reserve_model_call("global", "user-1") == 2


def test_cap_without_a_per_call_cost_refuses_instead_of_guessing():
    import os

    os.environ["MODEL_DAILY_COST_CAP_CNY"] = "10"
    with pytest.raises(HTTPException) as caught:
        reserve_model_call("cn", "user-1")
    assert caught.value.status_code == 429
    assert caught.value.detail["error"] == "COST_NOT_CONFIGURED"
    assert "未配置" in caught.value.detail["message"]
