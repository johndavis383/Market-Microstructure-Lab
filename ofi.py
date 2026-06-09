import numpy as np
import pandas as pd
def event_ofi_contribution(prev_book_row, current_book_row):
    pbp, pbs = prev_book_row['bid_price_1'], prev_book_row['bid_size_1']
    cbp, cbs = current_book_row['bid_price_1'], current_book_row['bid_size_1']
    pap, pas_ = prev_book_row['ask_price_1'], prev_book_row['ask_size_1']
    cap, cas = current_book_row['ask_price_1'], current_book_row['ask_size_1']
    if cbp > pbp:
        bid_ofi = cbs
    elif cbp < pbp:
        bid_ofi = -pbs
    else:
        bid_ofi = cbs - pbs
    if cap > pap:
        ask_ofi = pas_
    elif cap < pap:
        ask_ofi = -cas
    else:
        ask_ofi = -(cas - pas_)
    return bid_ofi + ask_ofi
def compute_ofi_series(orderbook):
    bp = orderbook['bid_price_1'].values
    bs = orderbook['bid_size_1'].values
    ap = orderbook['ask_price_1'].values
    as_ = orderbook['ask_size_1'].values
    pbp, pbs = bp[:-1], bs[:-1]
    cbp, cbs = bp[1:],  bs[1:]
    pap, pas_ = ap[:-1], as_[:-1]
    cap, cas  = ap[1:],  as_[1:]
    bid_ofi = np.where(
        cbp > pbp, cbs,
        np.where(cbp < pbp, -pbs, cbs - pbs)
    )
    ask_ofi = np.where(
        cap > pap, pas_,
        np.where(cap < pap, -cas, -(cas - pas_))
    )
    contributions = bid_ofi + ask_ofi
    return np.concatenate([[0], contributions])
def aggregate_ofi_returns(messages, orderbook, ofi_arr, window_seconds=1):
    df = pd.DataFrame({
        'time': messages['time'].values,
        'ofi':  ofi_arr,
        'mid':  (orderbook['bid_price_1'].values + orderbook['ask_price_1'].values) / 2,
    })
    df['window'] = (df['time'] // window_seconds).astype(int)
    agg = df.groupby('window').agg(
        ofi=('ofi', 'sum'),
        last_mid=('mid', 'last'),
    ).reset_index()
    agg['ret_bps'] = (agg['last_mid'] / agg['last_mid'].shift(1) - 1) * 10000
    return agg.dropna().reset_index(drop=True)
