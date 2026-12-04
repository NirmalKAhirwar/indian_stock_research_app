from stocklab.parser import _slug_from_url
from stocklab.scraper import _is_merged_name
from stocklab.universe import _slug_from_loc


def test_sitemap_entities_are_unescaped():
    assert _slug_from_loc("https://www.screener.in/company/M&amp;M/consolidated/") == "M&M"
    assert _slug_from_loc("https://www.screener.in/company/J&amp;KBANK/") == "J&KBANK"


def test_slug_from_loc_handles_numeric_and_id_urls():
    assert _slug_from_loc("https://www.screener.in/company/500001/") == "500001"
    assert _slug_from_loc("https://www.screener.in/company/id/4242/") == "id/4242"
    assert _slug_from_loc("https://www.screener.in/screens/") is None


def test_parser_slug_from_url_unescapes_entities():
    assert _slug_from_url("/company/M&amp;M/consolidated/") == "M&M"


def test_merged_company_detection():
    assert _is_merged_name("Advanta Ltd(Merged)")
    assert _is_merged_name("Apeejay Tea Ltd (Merged)")
    assert not _is_merged_name("Merged Micro Ltd")
    assert not _is_merged_name(None)
