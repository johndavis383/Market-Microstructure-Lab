import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt
def load_lobster_data(data_dir='lobster'):
    messages = pd.read_csv('lobster/message_book.csv', names=['time', 'type', 'order_id', 'size', 'price', 'direction'], header=None)
    messages['price'] = messages['price'] / 10000
    book_cols = []
    for i in range(1, 11):
        book_cols += [f'ask_price_{i}',f'ask_size_{i}',f'bid_price_{i}',f'bid_size_{i}']    
    orderbook = pd.read_csv('lobster/order_book.csv', names=book_cols, header=None)
    for c in orderbook.columns:
        if 'price' in c:
            orderbook[c] = orderbook[c] / 10000
    orderbook['time'] = messages['time'].values   
    return messages, orderbook
def parse_time(time_str):
    parts = time_str.strip().split(':')
    seconds = int(parts[2]) if len(parts) > 2 else 0
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + seconds
def lob_state_at(t,messages,orderbook):
    if isinstance(t,str):
        t = parse_time(t)
    idx = messages['time'].searchsorted(t, side='right') - 1
    if idx < 0:
        return None
    return messages.iloc[idx], orderbook.iloc[idx]
def plot_lob(orderbook_row, levels=10, title=None, ax=None):
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 6))   
    bid_prices = [orderbook_row[f'bid_price_{i}'] for i in range(1, levels+1)]
    bid_sizes  = [orderbook_row[f'bid_size_{i}']  for i in range(1, levels+1)]
    ask_prices = [orderbook_row[f'ask_price_{i}'] for i in range(1, levels+1)]
    ask_sizes  = [orderbook_row[f'ask_size_{i}']  for i in range(1, levels+1)]    
    ax.barh(bid_prices, [-s for s in bid_sizes], height=0.005,
            color='#3a7d44', alpha=0.8, label='Bids')
    ax.barh(ask_prices, ask_sizes, height=0.005,
            color='#bd1f36', alpha=0.8, label='Asks')    
    mid = (bid_prices[0] + ask_prices[0]) / 2
    spread = ask_prices[0] - bid_prices[0]
    ax.axhline(mid, color='gray', linestyle=':', alpha=0.5)    
    ax.set_xlabel('Size (shares)  —  bids left, asks right')
    ax.set_ylabel('Price ($)')
    title = title or f'LOB  |  mid ${mid:.2f}  |  spread ${spread:.2f}'
    ax.set_title(title)
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)
    return ax