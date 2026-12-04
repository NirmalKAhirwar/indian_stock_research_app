from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from stocklab.models import Base, Price
from stocklab.scraper import save_prices


def _payload(day: str, close: float, dma50: float) -> dict:
    return {
        "datasets": [
            {"metric": "Price", "values": [[day, close]]},
            {"metric": "DMA50", "values": [[day, dma50]]},
        ]
    }


def test_save_prices_inserts_and_replaces_rows():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine)

    with Session() as session:
        assert save_prices(session, 1, _payload("2026-01-01", 100.0, 90.0)) == 1
        session.commit()

        rows = list(session.scalars(select(Price)))
        assert len(rows) == 1
        assert rows[0].close == 100.0
        assert rows[0].dma50 == 90.0

        # A subsequent fetch replaces, rather than duplicates, price history.
        assert save_prices(session, 1, _payload("2026-01-02", 110.0, 95.0)) == 1
        session.commit()

        rows = list(session.scalars(select(Price)))
        assert len(rows) == 1
        assert rows[0].close == 110.0


def test_save_prices_ignores_empty_payload():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine)

    with Session() as session:
        assert save_prices(session, 1, {}) == 0
        assert save_prices(session, 1, None) == 0
