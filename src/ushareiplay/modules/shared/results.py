"""用例结果约定：区分「本轮让位」与真正的失败。"""

OPERATOR_DEFERRED = "operator_pending"


def operator_deferred_result() -> dict:
    """本轮未执行、稍后重试的让位结果（不是错误）。"""
    return {"deferred": OPERATOR_DEFERRED}


def is_operator_deferred(result) -> bool:
    """是否为操作员让位结果。"""
    if not isinstance(result, dict):
        return False
    return result.get("deferred") == OPERATOR_DEFERRED
