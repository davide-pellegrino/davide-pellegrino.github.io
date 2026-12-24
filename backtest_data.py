"""Writes src/backtest.json, the data behind the backtest explorer, from the result tables of portfolio-risk-analyzer.

    python backtest_data.py ../portfolio-risk-analyzer

Returns and VaR are stored in basis points. Breaches are counted on the unrounded numbers and must match the published
backtest table, otherwise nothing is written.
"""
import csv, datetime as dt, json, os, sys

T = os.path.join(sys.argv[1], 'results', 'tables')
MODELS = (('Normal (rolling)', 'Normal'), ('EWMA normal', 'EWMA normal'), ('Historical simulation', 'Historical'), ('GARCH-t', 'GARCH-t'), ('Filtered HS', 'Filtered historical'))
rows = list(csv.reader(open(f'{T}/forecasts.csv')))
returns = {r[0]: float(r[1]) for r in list(csv.reader(open(f'{T}/portfolio_returns.csv')))[1:]}
table = {r['']: r for r in csv.DictReader(open(f'{T}/backtest_summary.csv'))}
days = rows[3:]; dates = [dt.date.fromisoformat(r[0]) for r in days]; pnl = [returns[r[0]] for r in days]
out = dict(start=dates[0].isoformat(), gaps=''.join(str((b - a).days) for a, b in zip(dates, dates[1:])), r=[round(x * 1e4) for x in pnl], models=[])
assert len(out['gaps']) == len(dates) - 1, 'a gap of ten days or more'
for name, short in MODELS:
    k = next(i for i, (a, b) in enumerate(zip(rows[0], rows[1])) if a == name and b == 'var_99')
    var = [float(r[k]) for r in days]; hit = [i for i, (x, v) in enumerate(zip(pnl, var)) if x < -v]; t = table[name]
    assert len(hit) == int(float(t['exceedances'])), f'{name}: {len(hit)} breaches, the table says {t["exceedances"]}'
    out['models'].append(dict(n=short, v=[round(x * 1e4) for x in var], b=hit, count=round(float(t['kupiec_p']), 4), apart=round(float(t['independence_p']), 4)))
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src', 'backtest.json')
json.dump(out, open(p, 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(dates), 'days,', {m['n']: len(m['b']) for m in out['models']}, os.path.getsize(p), 'bytes')
