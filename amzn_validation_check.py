import pandas as pd
import numpy as np


def get_visible_size(row, side, price, bid_price_cols, bid_size_cols, ask_price_cols, ask_size_cols):
    if side == 1:
        pcols, scols = bid_price_cols, bid_size_cols
    else:
        pcols, scols = ask_price_cols, ask_size_cols
    for pcol, scol in zip(pcols, scols):
        if row[pcol] == price:
            return row[scol]
    return 0


def main(path='AMZN_5levels_train.csv'):
    df = pd.read_csv(path)

    flag_cols = [
        'NewLimitOrder_1=Yes_0=No',
        'PartialCancel_1=Yes_0=No',
        'FullDelete_1=Yes_0=No',
        'VisibleExecution_1=Yes_0=No',
        'HiddenExecution_1=Yes_0=No',
        'TradingHalt_1=Yes_0=No',
    ]

    print('=== 1) One-hot consistency ===')
    flag_sum = df[flag_cols].sum(axis=1)
    print('rows:', len(df))
    print('exactly_one:', int((flag_sum == 1).sum()))
    print('multi_hot:', int((flag_sum > 1).sum()))
    print('all_zero:', int((flag_sum == 0).sum()))
    print('event counts:\n', df[flag_cols].sum())

    print('\n=== 2) Spread/MidPrice alignment ===')
    spread_calc = df['AskPrice_1'] - df['BidPrice_1']
    mid_calc = (df['AskPrice_1'] + df['BidPrice_1']) / 2
    spread_err = (df['Spread'] - spread_calc).abs()
    mid_err = (df['MidPrice'] - mid_calc).abs()
    print('spread mismatches (>1e-9):', int((spread_err > 1e-9).sum()))
    print('mid mismatches (>1e-9):', int((mid_err > 1e-9).sum()))
    print('max spread abs err:', spread_err.max())
    print('max mid abs err:', mid_err.max())
    print('bid>=ask rows:', int((df['BidPrice_1'] >= df['AskPrice_1']).sum()))

    print('\n=== 3) Post-event snapshot evidence ===')
    bid_price_cols = ['BidPrice_1', 'BidPrice_2', 'BidPrice_3', 'BidPrice_4', 'BidPrice_5']
    bid_size_cols = ['BidSize_1', 'BidSize_2', 'BidSize_3', 'BidSize_4', 'BidSize_5']
    ask_price_cols = ['AskPrice_1', 'AskPrice_2', 'AskPrice_3', 'AskPrice_4', 'AskPrice_5']
    ask_size_cols = ['AskSize_1', 'AskSize_2', 'AskSize_3', 'AskSize_4', 'AskSize_5']

    evt_arr = np.select([
        df['NewLimitOrder_1=Yes_0=No'].eq(1),
        df['PartialCancel_1=Yes_0=No'].eq(1),
        df['FullDelete_1=Yes_0=No'].eq(1),
        df['VisibleExecution_1=Yes_0=No'].eq(1),
        df['HiddenExecution_1=Yes_0=No'].eq(1),
        df['TradingHalt_1=Yes_0=No'].eq(1),
    ], [1, 2, 3, 4, 5, 7], default=0)

    expected_sign = {1: +1, 2: -1, 3: -1, 4: -1}
    stats = {k: {'post_total': 0, 'post_match': 0, 'pre_total': 0, 'pre_match': 0} for k in [1, 2, 3, 4]}

    for i in range(1, len(df) - 1):
        et = int(evt_arr[i])
        if et not in expected_sign:
            continue

        side = int(df.iloc[i]['Direction_1=Buy_-1=Sell'])
        if side not in (1, -1):
            continue

        price = df.iloc[i]['Price']
        qty = df.iloc[i]['Size']

        prev = df.iloc[i - 1]
        curr = df.iloc[i]
        nxt = df.iloc[i + 1]

        prev_sz = get_visible_size(prev, side, price, bid_price_cols, bid_size_cols, ask_price_cols, ask_size_cols)
        curr_sz = get_visible_size(curr, side, price, bid_price_cols, bid_size_cols, ask_price_cols, ask_size_cols)
        next_sz = get_visible_size(nxt, side, price, bid_price_cols, bid_size_cols, ask_price_cols, ask_size_cols)

        if (prev_sz != 0) or (curr_sz != 0):
            stats[et]['post_total'] += 1
            if (curr_sz - prev_sz) == expected_sign[et] * qty:
                stats[et]['post_match'] += 1

        if (curr_sz != 0) or (next_sz != 0):
            stats[et]['pre_total'] += 1
            if (next_sz - curr_sz) == expected_sign[et] * qty:
                stats[et]['pre_match'] += 1

    names = {1: 'NewLimit', 2: 'PartialCancel', 3: 'FullDelete', 4: 'VisibleExec'}
    for et in [1, 2, 3, 4]:
        s = stats[et]
        post_rate = s['post_match'] / s['post_total'] if s['post_total'] else float('nan')
        pre_rate = s['pre_match'] / s['pre_total'] if s['pre_total'] else float('nan')
        print(f"{names[et]}: post_rate={post_rate:.4f}, pre_rate={pre_rate:.4f}, stats={s}")

    print('\n=== 4) Visible vs Hidden execution ===')
    vis_mask = df['VisibleExecution_1=Yes_0=No'].eq(1)
    hid_mask = df['HiddenExecution_1=Yes_0=No'].eq(1)

    level5_cols = bid_price_cols + bid_size_cols + ask_price_cols + ask_size_cols
    level5_change = df[level5_cols].ne(df[level5_cols].shift(1)).any(axis=1)

    # Exclude row 0 because there is no previous row to compare against.
    valid = df.index > 0

    print('visible changed (L5):', int((vis_mask & level5_change & valid).sum()), '/', int((vis_mask & valid).sum()))
    print('hidden changed (L5):', int((hid_mask & level5_change & valid).sum()), '/', int((hid_mask & valid).sum()))


if __name__ == '__main__':
    main()
