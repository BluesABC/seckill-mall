"""指标验证覆盖并发累加、累计bucket和固定标签边界。"""
from concurrent.futures import ThreadPoolExecutor
import pytest
from observability import Metrics


def test_concurrent_metrics_and_histogram():
    m=Metrics()
    def sample(_):m.request(503);m.observe('queue',.3)
    with ThreadPoolExecutor(8) as pool:list(pool.map(sample,range(1000)))
    output=m.render()
    assert 'status_class="5xx"} 1000' in output
    assert 'stage="queue",le="0.1"} 0' in output
    assert 'stage="queue",le="0.5"} 1000' in output
    assert 'stage="queue",le="+Inf"} 1000' in output
    with pytest.raises(ValueError):m.observe('user-provided',1)
