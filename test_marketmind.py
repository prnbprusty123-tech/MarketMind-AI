import pandas as pd
from marketmind.config import format_inr
from marketmind.db import init_db, get_agent_weights
from marketmind.market_data import compute_support_resistance_and_ranges

def test_core_modules():
    assert format_inr(25000000000) == "₹2,500.00 Cr"
    init_db()
    weights = get_agent_weights()
    assert len(weights) == 12
    sample = pd.DataFrame({
        "High": [105 + i for i in range(25)],
        "Low": [95 + i for i in range(25)],
        "Close": [100 + i for i in range(25)],
        "RSI14": [55.0] * 25,
        "ATR14": [3.5] * 25,
    })
    tech = compute_support_resistance_and_ranges(sample)
    assert tech["r1"] > tech["pivot"] > tech["s1"]
    assert "1 Day" in tech["ranges"] and "1 Year" in tech["ranges"]
    print("All core tests passed!")

if __name__ == "__main__":
    test_core_modules()
