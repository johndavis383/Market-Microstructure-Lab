import numpy as np
import pandas as pd

def classify_trades_lobster(messages):
    trades = messages[messages['type'].isin([4, 5])].copy()
    trades['aggressor_side'] = -trades['direction']
    return trades[['time', 'price', 'size', 'aggressor_side']].reset_index(drop=True)

def classify_trades_lee_ready(messages, orderbook):
    trade_idx = messages[messages['type'].isin([4, 5])].index
    trades = messages.loc[trade_idx, ['time', 'price', 'size']].copy()
    prev_idx = np.maximum(trade_idx.values - 1, 0) 
    bids = orderbook.loc[prev_idx, 'bid_price_1'].values
    asks = orderbook.loc[prev_idx, 'ask_price_1'].values
    mids = (bids + asks) / 2   
    prices = trades['price'].values
    aggressor = np.where(prices > mids, 1,
                np.where(prices < mids, -1, 0))
    for i in range(len(aggressor)):
        if aggressor[i] == 0:
            for j in range(i-1, -1, -1):
                if prices[i] > prices[j]:
                    aggressor[i] = 1
                    break
                elif prices[i] < prices[j]:
                    aggressor[i] = -1
                    break
            else:
                aggressor[i] = 1    
    trades['aggressor_side'] = aggressor
    return trades.reset_index(drop=True)

def decompose_spread(trades, orderbook, messages):
    trade_msg_idx = messages[messages['type'].isin([4, 5])].index.values
    prev_idx = np.maximum(trade_msg_idx - 1, 0)    
    prev_bids = orderbook.iloc[prev_idx]['bid_price_1'].values
    prev_asks = orderbook.iloc[prev_idx]['ask_price_1'].values
    pre_trade_mid = (prev_bids + prev_asks) / 2
    post_bids = orderbook.iloc[trade_msg_idx]['bid_price_1'].values
    post_asks = orderbook.iloc[trade_msg_idx]['ask_price_1'].values
    post_trade_mid = (post_bids + post_asks) / 2
    q = trades['aggressor_side'].values
    dp = post_trade_mid - pre_trade_mid
    dq = q[1:] - q[:-1]
    q_aligned = q[1:]
    dp_aligned = dp[1:]
    X = np.column_stack([q_aligned, dq])
    coeffs, residuals, rank, sv = np.linalg.lstsq(X, dp_aligned, rcond=None)
    alpha, beta = coeffs
    y_pred = X @ coeffs
    ss_res = ((dp_aligned - y_pred) ** 2).sum()
    ss_tot = ((dp_aligned - dp_aligned.mean()) ** 2).sum()
    r_squared = 1 - ss_res / ss_tot    
    total_spread = 2 * (alpha + beta)    
    return {
        'alpha': alpha,
        'beta': beta,
        'r_squared': r_squared,
        'total_spread_estimate': total_spread,
        'adverse_selection_fraction': alpha / (alpha + beta) if (alpha + beta) > 0 else None,
        'inventory_fraction': beta / (alpha + beta) if (alpha + beta) > 0 else None,
    }