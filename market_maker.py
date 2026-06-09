import numpy as np
import pandas as pd
class MarketMaker:    
    def __init__(self, max_position=10000, quote_size=100):
        self.inventory = 0 
        self.cash = 0 
        self.max_position = max_position
        self.quote_size = quote_size
        self.history = []    
    def desired_quotes(self, bid, ask, spread):
        inv_skew = -0.00001 * self.inventory
        our_bid = bid + spread/4 + inv_skew
        our_ask = ask - spread/4 + inv_skew
        post_bid = self.inventory < self.max_position
        post_ask = self.inventory > -self.max_position        
        return our_bid if post_bid else None, our_ask if post_ask else None    
    def detect_fills(self, trade_price, trade_size, trade_side,
                     our_bid, our_ask):
        if trade_side == 1 and our_ask is not None and trade_price >= our_ask:
            fill_size = min(trade_size, self.quote_size)
            return our_ask, -fill_size
        if trade_side == -1 and our_bid is not None and trade_price <= our_bid:
            fill_size = min(trade_size, self.quote_size)
            return our_bid, fill_size 
        return None, 0    
    def record(self, time, mid, our_bid, our_ask, fill_price, fill_size):
        if fill_size != 0:
            self.cash -= fill_price * fill_size
            self.inventory += fill_size
        equity = self.cash + self.inventory * mid
        self.history.append({
            'time': time,
            'mid': mid,
            'our_bid': our_bid,
            'our_ask': our_ask,
            'fill_price': fill_price,
            'fill_size': fill_size,
            'inventory': self.inventory,
            'cash': self.cash,
            'equity': equity,
        })

def simulate_day(messages, orderbook, trades, max_position=10000, quote_size=100):
    mm = MarketMaker(max_position=max_position, quote_size=quote_size)
    trade_msg_idx = messages[messages['type'].isin([4, 5])].index.values
    prev_idx = np.maximum(trade_msg_idx - 1, 0)  
    for i, trade_row in trades.iterrows():
        idx = prev_idx[i]
        bid = orderbook.iloc[idx]['bid_price_1']
        ask = orderbook.iloc[idx]['ask_price_1']
        mid = (bid + ask) / 2
        spread = ask - bid
        our_bid, our_ask = mm.desired_quotes(bid, ask, spread)
        fill_price, fill_size = mm.detect_fills(
            trade_row['price'], trade_row['size'], trade_row['aggressor_side'],
            our_bid, our_ask
        )
        mm.record(trade_row['time'], mid, our_bid, our_ask, fill_price, fill_size)
    closing_mid = orderbook.iloc[-1][['bid_price_1', 'ask_price_1']].mean()
    mm.cash += mm.inventory * closing_mid  # close out at mid
    mm.inventory = 0
    
    return mm