import pandas as pd

from stocklab.rules import apply_filters, run_screen


def frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "company_id": [1, 2, 3],
            "name": ["A", "B", "C"],
            "market_cap_cr": [100.0, 5000.0, 20000.0],
            "composite": [70.0, 55.0, 40.0],
            "above_200dma": [1.0, 0.0, None],
        }
    )


def test_range_filters_are_inclusive():
    result = apply_filters(frame(), {"market_cap_cr": {"min": 100, "max": 5000}})
    assert list(result["company_id"]) == [1, 2]


def test_boolean_filter_ignores_missing_values():
    result = apply_filters(frame(), {"above_200dma": True})
    assert list(result["company_id"]) == [1]

    result = apply_filters(frame(), {"above_200dma": False})
    assert list(result["company_id"]) == [2]


def test_operator_strings():
    result = apply_filters(frame(), {"composite": ">= 55"})
    assert list(result["company_id"]) == [1, 2]


def test_run_screen_sorts_and_limits():
    result = run_screen(frame(), {"market_cap_cr": {"min": 100}}, limit=2)
    assert list(result["company_id"]) == [1, 2]
