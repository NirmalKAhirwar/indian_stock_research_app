from stocklab.parser import parse_company_page

HTML = """
<html>
  <head><title>Test Widgets Ltd</title></head>
  <body>
    <div data-company-id="4242"></div>
    <h1>Test Widgets Ltd</h1>
    <span title="Broad Industry">Industrials</span>
    <span title="Industry">Industrial Products</span>
    <span>NSE: TESTWID</span>
    <span>BSE: 500001</span>

    <ul id="top-ratios">
      <li><span class="name">Market Cap</span><span class="nowrap value">1,234 Cr</span></li>
      <li><span class="name">Current Price</span><span class="nowrap value">₹ 250</span></li>
      <li><span class="name">High / Low</span><span class="nowrap value">₹ 300 / 150</span></li>
      <li><span class="name">Stock P/E</span><span class="nowrap value">20.5</span></li>
      <li><span class="name">ROCE</span><span class="nowrap value">18.0 %</span></li>
    </ul>

    <section id="profit-loss">
      <table class="data-table">
        <thead>
          <tr>
            <th class="text"></th>
            <th data-date-key="2023-03-31">Mar 2023</th>
            <th data-date-key="2024-03-31">Mar 2024</th>
            <th>TTM</th>
          </tr>
        </thead>
        <tbody>
          <tr><th>Sales +</th><td>900</td><td>1,200</td><td>1,300</td></tr>
          <tr><th>OPM %</th><td>14%</td><td>16%</td><td>17%</td></tr>
          <tr><th>Net Profit</th><td>80</td><td>120</td><td>130</td></tr>
          <tr><th>EPS in Rs</th><td>8.0</td><td>12.0</td><td>13.0</td></tr>
        </tbody>
      </table>
    </section>

    <section id="quarters">
      <table class="data-table">
        <thead>
          <tr>
            <th></th>
            <th data-date-key="2024-06-30">Jun 2024</th>
            <th data-date-key="2024-09-30">Sep 2024</th>
          </tr>
        </thead>
        <tbody>
          <tr><th>Sales</th><td>300</td><td>320</td></tr>
          <tr><th>Net Profit</th><td>30</td><td>33</td></tr>
        </tbody>
      </table>
    </section>

    <section id="balance-sheet">
      <table class="data-table">
        <thead>
          <tr>
            <th></th>
            <th data-date-key="2024-03-31">Mar 2024</th>
          </tr>
        </thead>
        <tbody>
          <tr><th>Equity Capital</th><td>10</td></tr>
          <tr><th>Reserves</th><td>490</td></tr>
          <tr><th>Borrowings</th><td>100</td></tr>
          <tr><th>Total Assets</th><td>600</td></tr>
        </tbody>
      </table>
    </section>

    <section id="cash-flow">
      <table class="data-table">
        <thead>
          <tr>
            <th></th>
            <th data-date-key="2024-03-31">Mar 2024</th>
          </tr>
        </thead>
        <tbody>
          <tr><th>Cash from Operating Activity</th><td>110</td></tr>
        </tbody>
      </table>
    </section>

    <section id="ratios">
      <table class="data-table">
        <thead>
          <tr>
            <th></th>
            <th data-date-key="2024-03-31">Mar 2024</th>
          </tr>
        </thead>
        <tbody>
          <tr><th>Debtor Days</th><td>45</td></tr>
          <tr><th>ROCE %</th><td>18</td></tr>
        </tbody>
      </table>
    </section>

    <section id="shareholding">
      <table class="data-table">
        <thead>
          <tr>
            <th></th>
            <th data-date-key="2024-06-30">Jun 2024</th>
          </tr>
        </thead>
        <tbody>
          <tr><th>Promoters</th><td>55.5</td></tr>
          <tr><th>FIIs</th><td>10</td></tr>
          <tr><th>Public</th><td>34.5</td></tr>
        </tbody>
      </table>
    </section>
  </body>
</html>
"""


def test_parses_company_snapshot():
    parsed = parse_company_page(HTML, url="https://www.screener.in/company/TESTWID/consolidated/")
    assert parsed.screener_id == 4242
    assert parsed.name == "Test Widgets Ltd"
    assert parsed.slug == "TESTWID"
    assert parsed.sector == "Industrials"
    assert parsed.industry == "Industrial Products"
    assert parsed.nse_code == "TESTWID"
    assert parsed.bse_code == "500001"
    assert parsed.top["market_cap_cr"] == 1234.0
    assert parsed.top["pe"] == 20.5
    assert parsed.top["high_52w"] == 300.0
    assert parsed.top["low_52w"] == 150.0


def test_parses_statements_and_skips_ttm():
    parsed = parse_company_page(HTML, url="/company/TESTWID/consolidated/")

    assert [row["period_end"].year for row in parsed.annual] == [2023, 2024]
    latest = parsed.annual[-1]
    assert latest["sales"] == 1200.0
    assert latest["opm_pct"] == 16.0
    assert latest["net_profit"] == 120.0
    assert latest["eps"] == 12.0
    assert "TTM" not in [row["period_label"] for row in parsed.annual]

    assert parsed.quarterly[-1]["sales"] == 320.0
    assert parsed.balance_sheet[-1]["borrowings"] == 100.0
    assert parsed.cash_flow[-1]["operating_cf"] == 110.0
    assert parsed.ratios[-1]["debtor_days"] == 45.0
    assert parsed.shareholding[-1]["promoters"] == 55.5
