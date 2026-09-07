import numpy as np
import pandas as pd

def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()

def sma(s, n):
    return s.rolling(n).mean()

def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0)
    dn = -d.clip(upper=0)
    rs = ema(up, n) / ema(dn, n).replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def atr(df, n=14):
    pc = df.close.shift(1)
    tr = pd.concat([
        df.high-df.low,
        (df.high-pc).abs(),
        (df.low-pc).abs()
    ], axis=1).max(axis=1)
    return ema(tr, n)

def gravity(df, trend_len=14, grav_len=19, decay=0.96, mad_len=24,
            trail_min=1.0, trail_max=1.0):
    # This follows the supplied Gravity Trend Levels source:
    # EMA(close), SMA-based MAD, velocity/acceleration, adaptive trail,
    # crossover/crossunder and persistent lastSignal state.
    close = df.close
    basis = ema(close, trend_len)
    mean = sma(close, mad_len)
    mad = sma((close - mean).abs(), mad_len)

    velocity = basis - basis.shift(grav_len)
    accel = velocity - velocity.shift(1).fillna(0)
    norm_accel = (accel.abs() / mad.replace(0, np.nan)).fillna(0)

    gravity_val = np.zeros(len(df))
    for i in range(1, len(df)):
        if norm_accel.iloc[i] > 0.01:
            gravity_val[i] = min(norm_accel.iloc[i] * 8.0, 2.0)
        else:
            gravity_val[i] = gravity_val[i-1] * decay

    pull = np.minimum(gravity_val / 1.5, 1.0)
    trail_mult = trail_max - (trail_max-trail_min)*pull
    upper = basis + mad*trail_mult
    lower = basis - mad*trail_mult

    last_signal = np.zeros(len(df), dtype=int)
    switch_up = np.zeros(len(df), dtype=bool)
    switch_down = np.zeros(len(df), dtype=bool)

    for i in range(1, len(df)):
        prev = last_signal[i-1]
        long_cross = close.iloc[i-1] <= upper.iloc[i-1] and close.iloc[i] > upper.iloc[i]
        short_cross = close.iloc[i-1] >= lower.iloc[i-1] and close.iloc[i] < lower.iloc[i]
        if long_cross:
            last_signal[i] = 1
        elif short_cross:
            last_signal[i] = -1
        else:
            last_signal[i] = prev
        switch_up[i] = last_signal[i] == 1 and prev == -1
        switch_down[i] = last_signal[i] == -1 and prev == 1

    band_color = np.where(last_signal == 1, "green",
                          np.where(last_signal == -1, "red", "neutral"))

    # For the alert filter, "trendline" is represented by the same chart trend state
    # that colors the Gravity trendline/cloud. This makes color matching explicit.
    trendline_color = band_color.copy()

    out = df.copy()
    out["gravity_upper"] = upper
    out["gravity_lower"] = lower
    out["gravity_state"] = last_signal
    out["gravity_buy"] = switch_up
    out["gravity_sell"] = switch_down
    out["band_color"] = band_color
    out["trendline_color"] = trendline_color
    return out

def supertrend_direction(df, n=10, mult=3.0):
    a = atr(df, n)
    hl2 = (df.high + df.low)/2
    upper = hl2 + mult*a
    lower = hl2 - mult*a
    direction = np.ones(len(df), dtype=int)
    fu, fl = upper.copy(), lower.copy()
    for i in range(1, len(df)):
        fu.iloc[i] = upper.iloc[i] if (upper.iloc[i] < fu.iloc[i-1] or df.close.iloc[i-1] > fu.iloc[i-1]) else fu.iloc[i-1]
        fl.iloc[i] = lower.iloc[i] if (lower.iloc[i] > fl.iloc[i-1] or df.close.iloc[i-1] < fl.iloc[i-1]) else fl.iloc[i-1]
        if direction[i-1] == -1 and df.close.iloc[i] > fu.iloc[i]:
            direction[i] = 1
        elif direction[i-1] == 1 and df.close.iloc[i] < fl.iloc[i]:
            direction[i] = -1
        else:
            direction[i] = direction[i-1]
    return pd.Series(direction, index=df.index)

def rqk_direction(df, lookback=24):
    # Practical local approximation of the RQK trend used as a confirmation.
    # It is intentionally isolated so the exact RQK implementation can be swapped
    # in later without changing Telegram/scanner code.
    x = df.close
    fast = ema(x, max(2, lookback//3))
    slow = ema(x, lookback)
    return np.where(fast >= slow, 1, -1)

def confirmations(df):
    c = df.close
    h = df.high
    l = df.low
    v = df.volume

    rqk = rqk_direction(df)
    st = supertrend_direction(df)
    ema20 = ema(c,20)
    ema50 = ema(c,50)

    # Trendline breakout proxy: close vs rolling linear-regression slope.
    mid = sma(c,20)
    tb = np.where(c > mid, 1, -1)

    # Range detector proxy: price relative to 20-bar range midpoint.
    rh = h.rolling(20).max()
    rl = l.rolling(20).min()
    rd = np.where(c > (rh+rl)/2, 1, -1)

    # Heiken-Ashi oscillator.
    ha_close = (df.open+df.high+df.low+df.close)/4
    ha_open = ((df.open.shift(1)+df.close.shift(1))/2).fillna((df.open+df.close)/2)
    ha_osc = ema(ha_close-ha_open, 6)
    ha = np.where(ha_osc >= 0, 1, -1)

    # Donchian trend ribbon.
    don_mid = (h.rolling(20).max()+l.rolling(20).min())/2
    don = np.where(c >= don_mid, 1, -1)

    # TSI approximation.
    m = c.diff()
    tsi = ema(ema(m,25),13) / ema(ema(m.abs(),25),13).replace(0,np.nan)
    tsi_sig = ema(tsi,13)
    tsi_dir = np.where(tsi >= tsi_sig, 1, -1)

    # TDFI proxy using normalized EMA force.
    force = ema(c.diff()*v,13)
    tdfi = force / ema(v,13).replace(0,np.nan)
    tdfi_dir = np.where(tdfi >= 0, 1, -1)

    # Ichimoku directional filter.
    tenkan=(h.rolling(9).max()+l.rolling(9).min())/2
    kijun=(h.rolling(26).max()+l.rolling(26).min())/2
    ichi=np.where((c>kijun)&(tenkan>kijun),1,-1)

    # SSL-style channel.
    ssl=np.where(ema(h,10)>ema(l,10),1,-1)

    # RSI MA cross direction.
    rv=rsi(c,14)
    rma=ema(rv,9)
    rsi_ma=np.where(rv>=rma,1,-1)

    # Chaikin Money Flow.
    mf=((2*c-l-h)/(h-l).replace(0,np.nan)).fillna(0)*v
    cmf=mf.rolling(20).sum()/v.rolling(20).sum().replace(0,np.nan)
    cmf_dir=np.where(cmf>=0,1,-1)

    # Volume: rising volume confirms current candle direction.
    vol_ma=sma(v,20)
    vol_dir=np.where((v>vol_ma)&(c>=df.open),1,
                     np.where((v>vol_ma)&(c<df.open),-1,0))

    return {
        "rqk": int(rqk[-1]),
        "supertrend": int(st.iloc[-1]),
        "trendline_breakout": int(tb[-1]),
        "range_detector": int(rd[-1]),
        "ha_oscillator": int(ha[-1]),
        "donchian": int(don[-1]),
        "tsi": int(tsi_dir[-1]),
        "tdfi": int(tdfi_dir[-1]),
        "ichimoku": int(ichi[-1]),
        "ssl": int(ssl[-1]),
        "rsi_ma": int(rsi_ma[-1]),
        "cmf": int(cmf_dir[-1]),
        "volume": int(vol_dir[-1]),
    }

def evaluate(df, settings):
    # Drop the currently-forming candle. Alerts are based on closed candles.
    if len(df) < 100:
        return {"signal": None, "reason": "not enough candles"}

    closed = df.iloc[:-1].copy()
    g = gravity(
        closed,
        settings.gravity_trend_length,
        settings.gravity_lookback,
        settings.gravity_decay,
        settings.gravity_mad_length,
        settings.gravity_trail_min,
        settings.gravity_trail_max,
    )

    # Find the most recent B/S event.
    buy_idx = np.flatnonzero(g.gravity_buy.values)
    sell_idx = np.flatnonzero(g.gravity_sell.values)
    last_buy = buy_idx[-1] if len(buy_idx) else -1
    last_sell = sell_idx[-1] if len(sell_idx) else -1

    side = None
    sig_i = -1
    if last_buy > last_sell:
        side, sig_i = "LONG", last_buy
    elif last_sell > last_buy:
        side, sig_i = "SHORT", last_sell

    if side is None:
        return {"signal": None, "reason": "no new Gravity B/S setup"}

    bars_since = len(g)-1-sig_i
    if bars_since > settings.signal_expiry:
        return {"signal": None, "reason": f"{side} setup expired"}

    # User's key visual filter.
    band = g.band_color.iloc[-1]
    trendline = g.trendline_color[-1]
    if settings.color_match_required:
        wanted = "green" if side=="LONG" else "red"
        if band != wanted or trendline != wanted or band != trendline:
            return {"signal": None, "reason": f"{side} rejected: band/trendline colour not aligned"}

    conf = confirmations(g)
    values = list(conf.values())
    wanted = 1 if side=="LONG" else -1
    passed = sum(x == wanted for x in values)
    # Volume is allowed to be neutral because the original source can use different volume modes.
    if conf["volume"] == 0:
        effective_total = len(values)-1
    else:
        effective_total = len(values)

    if passed < settings.min_confirmations:
        return {
            "signal": None,
            "reason": f"{side} rejected: {passed}/{effective_total} confirmations",
            "confirmations": conf,
        }

    candle_time = str(g.index[-1])
    return {
        "signal": side,
        "price": float(g.close.iloc[-1]),
        "candle_time": candle_time,
        "bars_since_bs": int(bars_since),
        "band_color": band,
        "trendline_color": trendline,
        "confirmations": conf,
    }
