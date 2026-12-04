import pandas as pd

from stocklab.scoring import WEIGHTS, score_frame


def frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "company_id": list(range(1, 11)),
            "name": [f"Company {i}" for i in range(1, 11)],
            "sector": ["Industrials"] * 10,
            "revenue_cagr_3y": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "pe": [100, 90, 80, 70, 60, 50, 40, 30, 20, 10],
            "volatility": [90, 80, 70, 60, 50, 40, 30, 20, 10, 5],
        }
    )


def test_scores_are_bounded_and_weighted():
    scored = score_frame(frame())

    for pillar in WEIGHTS:
        assert scored[pillar].between(0, 100).all()

    expected = sum(scored[pillar] * weight for pillar, weight in WEIGHTS.items())
    assert (scored["composite"] - expected).abs().max() < 1e-9


def test_direction_is_respected():
    scored = score_frame(frame())

    # Highest growth ranks best.
    assert scored.loc[9, "growth"] > scored.loc[0, "growth"]
    # Lowest P/E ranks best.
    assert scored.loc[9, "valuation"] > scored.loc[0, "valuation"]
    # Lowest volatility ranks best.
    assert scored.loc[9, "risk"] > scored.loc[0, "risk"]


def test_missing_pillar_defaults_to_neutral():
    scored = score_frame(frame().drop(columns=["pe", "volatility"]))
    assert (scored["valuation"] == 50.0).all()
    assert (scored["risk"] == 50.0).all()


def test_empty_frame_returns_empty():
    empty = pd.DataFrame()
    assert score_frame(empty).empty
