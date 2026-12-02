"""执行预算测试：截止后不得发起业务写；不是硬实时取消保证。"""
import time
import pytest
from fastapi import HTTPException
from agent import request_deadline
from test_agent import setup,TOKEN


def test_expired_budget_does_not_start_write(setup):
    make,calls=setup
    a=make()
    marker=request_deadline.set(time.monotonic()-1)
    try:
        with pytest.raises(HTTPException) as error:
            a.call(TOKEN,'PUT','/api/shop/cart',{})
        assert error.value.status_code==504
        assert calls==[]
    finally:request_deadline.reset(marker)


def test_model_returning_after_deadline_is_discarded(setup):
    make,_=setup
    a=make()
    class Slow:
        def invoke(self,_):
            request_deadline.set(time.monotonic()-1)
            return 'late'
    marker=request_deadline.set(time.monotonic()+10)
    try:
        with pytest.raises(HTTPException):a.model_call(Slow(),[])
    finally:request_deadline.reset(marker)
