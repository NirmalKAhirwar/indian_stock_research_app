from stocklab.cli import _task_rank


def test_task_rank_prefers_symbols_then_bse_then_ids():
    assert _task_rank("TCS") == 0
    assert _task_rank("M&M") == 0
    assert _task_rank("500001") == 1
    assert _task_rank("id/4242") == 2
