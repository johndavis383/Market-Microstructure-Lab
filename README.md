# market_microstructure_lab

Order-book microstructure analysis on real Nasdaq data: limit-order-book reconstruction, order flow imbalance as a return predictor, spread decomposition into adverse-selection and inventory components, and a naïve market-making simulator. Reproduces the canonical empirical result from Cont-Kukanov-Stoikov (2014) and decomposes the bid-ask spread following Madhavan-Smidt (1991) and Huang-Stoll (1997).

Built to develop intuition for what actually happens inside a limit order book and to engage with the foundational microstructure literature with real data in hand.

---

## Demo

![SPY orderbook through the day](images/lob_evolution.png)
*AAPL's order book at three moments on 2012-06-21. Spread tightens from $0.61 at the open to ~$0.05 by mid-day. The bid side is thin and fragmented at the open, then deepens as market-makers settle into steady-state quoting.*

![OFI predicts returns](images/ofi_scatter.png)
*Order flow imbalance vs. next-second mid-price returns. R²=0.31 at 1-second windows, slope of 0.0007 bps per share of imbalance. Reproduces the central finding of Cont-Kukanov-Stoikov (2014): visible order flow at the top of the book explains a third of short-term price variation.*

![Market-maker PnL](images/market_maker_pnl.png)
*Inventory-aware market-maker simulation. Naive symmetric quoting lost $30K across 27K fills; adding inventory-based quote skew reduced losses by 29% to $22K while keeping inventory mean-reverting near zero. Adverse selection still dominates net PnL — the foundational lesson of providing liquidity into informed flow.*

---

## What's inside

```
market_microstructure_lab/
├── lobster/                       # raw LOBSTER message + orderbook CSVs
├── lob_utils.py                   # data loading, time-indexed LOB lookup, plotting
├── ofi.py                         # vectorized OFI computation + aggregation
├── spread.py                      # trade classification, Madhavan-Smidt, Huang-Stoll
├── market_maker.py                # naive + inventory-skewed market-maker sim
├── microstructure_lab.ipynb       # the narrative notebook
├── images/                        # rendered figures
├── requirements.txt
└── README.md
```

The notebook walks top-to-bottom through the analysis. Each section corresponds to one of the modules above.

---

## Empirical findings

**AAPL, 2012-06-21, 400,391 events across the trading day.**

| Result | Value |
|---|---|
| Mean spread | $0.15 (2.6 bps relative) |
| Median spread | $0.15 |
| Buyer-initiated trades | 47.8% |
| Seller-initiated trades | 52.2% |
| OFI vs return correlation (1-sec) | 0.556 |
| OFI vs return R² (1-sec) | 0.31 |
| OFI slope | 0.0007 bps per share of imbalance |
| Lee-Ready agreement with truth | 95.3% |
| Adverse selection (Madhavan-Smidt) | 86% of spread |
| Inventory cost (Madhavan-Smidt) | 14% of spread |
| Effective spread (Huang-Stoll) | $0.094 (61% of quoted) |
| MM PnL (symmetric quoting) | -$30,513 across 27K fills |
| MM PnL (inventory-skewed) | -$21,698 across 25K fills |

The AAPL data shows a *monotonically tightening* spread through the day rather than the canonical U-shape — a known modern empirical regularity in the most liquid US equities, where closing-auction competition tightens spreads into the close rather than widening them.

---

## Math

### Order flow imbalance

Following Cont-Kukanov-Stoikov (2014), OFI at level 1 measures changes in top-of-book bid/ask through the lens of how each event changes the book. Computed event-by-event from before/after L1 state:

- Best bid price increases → +new size (someone bid more aggressively)
- Best bid price decreases → -previous size (bid was cancelled or lifted)
- Best bid price unchanged → +/- size change at same price
- Symmetric logic on the ask side with sign flipped

Net OFI in a window is the sum of contributions. Positive = bid pressure (bullish), negative = ask pressure (bearish).

The empirical model:
$$r_t = \beta \cdot OFI_t + \epsilon_t$$

where $r_t$ is the mid-price return and $OFI_t$ is the order flow imbalance in the same window.

### Madhavan-Smidt spread decomposition

The bid-ask spread compensates a market-maker for two things: trading against informed flow (adverse selection) and carrying inventory (liquidity provision). These have different signatures in price dynamics — adverse selection is *permanent*; inventory cost is *transitory*.

Madhavan-Smidt (1991) identifies the two components via:

$$\Delta p_t = \alpha \cdot q_t + \beta \cdot (q_t - q_{t-1}) + \epsilon_t$$

Where $q_t$ is the signed trade direction (+1 = buy-initiated, -1 = sell-initiated). The coefficient $\alpha$ captures permanent impact (adverse selection); $\beta$ captures the transitory component (inventory). The fractions $\alpha / (\alpha + \beta)$ and $\beta / (\alpha + \beta)$ give the decomposition.

### Huang-Stoll three-way decomposition

Huang-Stoll (1997) extends the picture by adding a third component — *order processing cost* (fixed costs of providing liquidity: technology, fees, profit margin). The effective half-spread decomposes as:

$$S/2 = \pi_a + \pi_i + \pi_o$$

Recovered via a two-step procedure: $\pi_a$ from the longer-horizon mid-price change, $\pi_i$ from the immediate transitory impact, and $\pi_o$ as the residual against the realized effective spread.

The simplified implementation here produces an anomalous negative inventory component on AAPL — a known artifact of not correcting for trade-direction persistence. The full Huang-Stoll specification with the $(1 - 2\rho)$ correction would resolve this. The dominant adverse-selection finding holds in either case.

### Lee-Ready trade classification

For data without explicit aggressor flags, the Lee-Ready (1991) algorithm infers direction from price vs prevailing mid: trades above mid are buyer-initiated, below mid seller-initiated, with a tick-test fallback for mid-trades. LOBSTER provides the truth via its direction column, so Lee-Ready was implemented for validation. Agreement with LOBSTER truth: 95.3% after correcting pre-trade vs post-trade book alignment (the most common silent bug in Lee-Ready implementations).

### Market-making simulator

Walks through trades chronologically, posts symmetric or inventory-skewed quotes around the prevailing mid, detects fills when market trades execute at or beyond the quotes, and tracks PnL and inventory state through the day. Closing position is liquidated at the closing mid.

Key simplifications (biased optimistic for the market-maker):
- Zero latency on quote updates
- Front-of-queue at our quote price (we always trade before resting orders)
- No exchange fees or rebates
- No rejected orders or partial fills beyond `quote_size`

Inventory-skew strategy adjusts both bid and ask by $-c \cdot I$, where $I$ is current inventory and $c$ is a small constant. When long, both quotes shift down — discouraging further buying, encouraging selling. When short, the opposite. This is the bare minimum of inventory risk management and is what differentiates the two versions in the demo.

---

## Running it

```bash
python -m venv .venv
.venv\Scripts\activate              # Windows
# source .venv/bin/activate          # Mac/Linux
pip install -r requirements.txt
jupyter notebook microstructure_lab.ipynb
```

LOBSTER sample data must be downloaded from [https://lobsterdata.com/info/DataSamples.php](https://lobsterdata.com/info/DataSamples.php) and placed in `lobster/`. The default expects AAPL Level 10 from 2012-06-21 (free academic sample), saved as `message_book.csv` and `order_book.csv`.

---

## What this isn't

This isn't a market-making system. The simulator is a pedagogical tool that demonstrates *why* naïve market-making loses money on directional days. To make money, real market-makers need: latency in microseconds, exchange relationships and rebates, sophisticated flow prediction (and not just OFI — much richer signals), inventory risk infrastructure, and capital. None of that is here.

This isn't a complete microstructure system either. Missing pieces include:
- Multi-level OFI (the paper analyzes levels 1-10, this analyzes only level 1)
- Cross-venue analysis (real US equity trading is fragmented across ~15 exchanges + dark pools; this is just Nasdaq)
- Event-conditional models (intraday seasonality, news adjustments, opening/closing auction dynamics)
- Out-of-sample validation across days and tickers (one stock, one day)

Each is a meaningful extension; this is the foundational layer.

---

## References

- Cont, R., Kukanov, A., & Stoikov, S. (2014). *The Price Impact of Order Book Events*. Journal of Financial Econometrics, 12(1), 47–88.
- Madhavan, A., & Smidt, S. (1991). *A Bayesian Model of Intraday Specialist Pricing*. Journal of Financial Economics, 30(1), 99–134.
- Huang, R., & Stoll, H. (1997). *The Components of the Bid-Ask Spread: A General Approach*. Review of Financial Studies, 10(4), 995–1034.
- Lee, C. M. C., & Ready, M. (1991). *Inferring Trade Direction from Intraday Data*. Journal of Finance, 46(2), 733–746.
- Glosten, L., & Milgrom, P. (1985). *Bid, Ask and Transaction Prices in a Specialist Market with Heterogeneously Informed Traders*. Journal of Financial Economics, 14(1), 71–100.
- LOBSTER data: [https://lobsterdata.com](https://lobsterdata.com)
