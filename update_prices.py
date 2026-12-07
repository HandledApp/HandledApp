#!/usr/bin/env python3
"""Weekly price refresh for the app.

Runs every Monday (about 6:00 a.m. Edmonton time) from GitHub Actions.
Reads Statistics Canada's official monthly average retail prices (table 18-10-0245-01, Alberta),
works out how each mapped product has moved since the first run, scales the app's starting
prices by that change, and writes prices.json. Standard library only.

Usage: python3 update_prices.py [--force] [--dry-run]
"""
import json, os, re, sys, urllib.request, datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
# Works whether the script sits in a 'tools' folder or beside prices.json at the top level.
ROOT = os.environ.get('KT_ROOT') or (HERE if os.path.exists(os.path.join(HERE, 'prices.json')) else os.path.dirname(HERE))


def tp(name):
    """Path of a helper file: tools/<name> if that folder exists, otherwise beside prices.json."""
    a = os.path.join('tools', name)
    return a if os.path.exists(os.path.join(ROOT, a)) else name
WDS = 'https://www150.statcan.gc.ca/t1/wds/rest/'
PID = 18100245
MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December']
ARGS = set(sys.argv[1:])


def week_key(now=None):
    """Monday of the price week. A price week starts Monday 6:00 a.m. Edmonton time."""
    now = now or datetime.datetime.now(ZoneInfo('America/Edmonton'))
    d = (now - datetime.timedelta(hours=6)).date()
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def post(path, body):
    req = urllib.request.Request(WDS + path, data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'grocery-helper-weekly-price-check'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode())


def load(name, default):
    try:
        with open(os.path.join(ROOT, name)) as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def tokens_match(tokens, text):
    for t in tokens:
        if t.startswith('!'):
            if re.search(t[1:].replace('|!', '|'), text, re.I):
                return False
        elif not re.search(t, text, re.I):
            return False
    return True


def pick_member(alts, members):
    """First alternative that matches exactly one Statistics Canada product wins."""
    for tokens in alts:
        hits = [m for m in members if tokens_match(tokens, m['memberNameEn'])]
        if len(hits) == 1:
            return hits[0]
    return None


def nice_date(d):
    return '%s %d, %d' % (MONTHS[d.month - 1], d.day, d.year)


def run():
    now = datetime.datetime.now(ZoneInfo('America/Edmonton'))
    wk = week_key(now)
    cur = load('prices.json', {})
    if cur.get('week') == wk and '--force' not in ARGS:
        print('Already done for the price week starting', wk)
        return 0
    mapping = load(tp('mapping.json'), {}).get('items', {})
    catalogue = load(tp('catalogue.json'), [])
    state = load(tp('state.json'), {'baseline': {}})
    if not catalogue:
        print('catalogue.json is missing'); return 1

    meta = post('getCubeMetadata', [{'productId': PID}])
    obj = meta[0]['object']
    dims = sorted(obj['dimension'], key=lambda d: d['dimensionPositionId'])
    geo = next((d for d in dims if 'geograph' in d['dimensionNameEn'].lower()), dims[0])
    prod = next((d for d in dims if d is not geo and 'product' in d['dimensionNameEn'].lower()), None) \
        or max((d for d in dims if d is not geo), key=lambda d: len(d['member']))
    alberta = next((m for m in geo['member'] if m['memberNameEn'].strip().lower() == 'alberta'), None)
    if not alberta:
        print('Alberta was not found in the table'); return 1

    def coord(prod_id):
        ids = []
        for d in dims:
            if d is geo: ids.append(alberta['memberId'])
            elif d is prod: ids.append(prod_id)
            else: ids.append(d['member'][0]['memberId'])
        ids += [0] * (10 - len(ids))
        return '.'.join(str(i) for i in ids)

    chosen = {}
    for name, alts in mapping.items():
        m = pick_member(alts, prod['member'])
        if m: chosen[name] = m
        else: print('No single match for', name)
    member_ids = sorted({m['memberId'] for m in chosen.values()})
    values, months = {}, {}
    for i in range(0, len(member_ids), 40):
        batch = member_ids[i:i + 40]
        res = post('getDataFromCubePidCoordAndLatestNPeriods',
                   [{'productId': PID, 'coordinate': coord(mid), 'latestN': 1} for mid in batch])
        for mid, r in zip(batch, res):
            if r.get('status') != 'SUCCESS':
                continue
            pts = r['object'].get('vectorDataPoint') or []
            if pts and pts[-1].get('value') not in (None, ''):
                try:
                    values[mid] = float(pts[-1]['value']); months[mid] = pts[-1]['refPer'][:7]
                except ValueError:
                    pass
    if not values:
        print('Statistics Canada returned no usable prices'); return 1

    base = {c['id']: c['price'] for c in catalogue}
    items, moved = {}, 0
    for c in catalogue:
        price = c['price']; m = chosen.get(c['name'])
        if m and m['memberId'] in values:
            key = str(m['memberId']); v = values[m['memberId']]
            if v <= 0: items[c['id']] = price; continue
            b = state['baseline'].setdefault(key, v)
            ratio = max(0.6, min(1.6, v / b))
            price = round(base[c['id']] * ratio + 1e-9, 2)
            if abs(price - c['price']) > 0.004: moved += 1
        items[c['id']] = price
    latest = max(months.values())
    y, mth = latest.split('-')
    out = {'week': wk, 'updated': nice_date(now.date()), 'dataMonth': '%s %s' % (MONTHS[int(mth) - 1], y),
           'note': 'Average Edmonton prices. Updated every Monday by the weekly check.',
           'items': items, 'add': cur.get('add', [])}
    print('Matched %d of %d products; %d prices differ from the starting prices; data month %s' %
          (len(chosen), len(mapping), moved, out['dataMonth']))
    if '--dry-run' in ARGS:
        return 0
    with open(os.path.join(ROOT, 'prices.json'), 'w') as f:
        json.dump(out, f, separators=(',', ':'))
    with open(os.path.join(ROOT, tp('state.json')), 'w') as f:
        json.dump(state, f, indent=1, sort_keys=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(run())
    except Exception as e:  # any failure leaves prices.json untouched so the app says "not posted yet"
        print('Price check failed:', repr(e)); sys.exit(1)
