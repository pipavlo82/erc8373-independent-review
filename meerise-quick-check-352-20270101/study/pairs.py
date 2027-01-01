"""Consumer regression for MEERISE Quick check. Python 3.10+, offline, standard library."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from collections import Counter
import hashlib, json, sys

BASE = Path(__file__).resolve().parent
SNAP = 'ea0bb7c2ca5cfe6ada450f9f7123548f036b031402e241821a153121e72b607f'
FIELDS = ('country', 'metric', 'unit')
SOURCE = ('snapshotSha256', 'asOf', 'definition', 'publisher')
def need(condition, label):
    if not condition:
        raise ValueError(label)

def read(path):
    return json.loads((BASE/path).read_bytes())

def sha(path):
    return hashlib.sha256((BASE/path).read_bytes()).hexdigest()

def comparison(first, second):
    """Classify the reported point estimates in a single release, in chronological order."""
    a, b = first['claim'], second['claim']
    if any(a[f] != b[f] for f in FIELDS) or any(first['source'][f] != second['source'][f] for f in SOURCE):
        return 'INCOMPARABLE', None
    if b['year'] != a['year'] + 1:
        return 'NONADJACENT', None
    if any(q['availability'] != 'observed' or q['result'].get('observed') is None for q in (first, second)):
        return 'UNDETERMINED', None
    before, after = (Decimal(q['result']['observed']) for q in (first, second))
    need(before.is_finite() and after.is_finite(), 'non-finite observation')
    delta = after - before
    return ('UP' if delta > 0 else 'DOWN' if delta < 0 else 'EQUAL'), format(delta,'f')

def projection(q):
    return (q['result']['outcome'], q['result']['rounded'], q['matchBasis'], q['roundingWarning'])

def run():
    need(sha('data/snapshot.json') == SNAP, 'wrong snapshot')
    snap = read('data/snapshot.json')
    boundary = read('data/boundary/plan.json')
    need(boundary['snapshot'] == SNAP, 'wrong boundary plan')
    # Select from the snapshot before joining the saved HTTP results.
    chosen = {}
    denominator = 0
    for meter, meta in snap['metrics'].items():
        if not meta['unit'].startswith('%'):
            continue
        for country, observations in meta['values'].items():
            for year, value in observations.items():
                denominator += 1
                if Decimal(value).quantize(Decimal('1'), rounding=ROUND_HALF_UP) == 100:
                    chosen[country, meter, int(year)] = value
    need(denominator == 1750 and len(chosen) == 35, 'coverage')
    by_key, by_id, paths = {}, {}, {}
    for entry in boundary['rows']:
        code = entry['id']
        folder = 'quick' if entry['reuse'] else 'boundary'
        path = f'data/{folder}/{code}.response.json'
        q = read(path)
        claim, result = q['claim'], q['result']
        key = claim['country'], claim['metric'], claim['year']
        need(key in chosen and key not in by_key and code not in by_id, key)
        need(q['source']['snapshotSha256'] == SNAP and result['observed'] == chosen[key], code)
        need(claim['value'] == result['rounded'] == '100' and result['decimals'] == 0 and result['outcome'] == 'match', code)
        warn = Decimal(chosen[key]) < 100
        need(q['matchBasis'] == ('rounded' if warn else 'exact') and bool(q['roundingWarning']) == warn, code)
        by_key[key] = code
        by_id[code] = q
        paths[code] = path
    need(by_key.keys() == chosen.keys(), 'missing observation')
    pairs = []
    for (country, metric, year), left in sorted(by_key.items()):
        right = by_key.get((country, metric, year + 1))
        if right is None:
            continue
        a, b = by_id[left], by_id[right]
        direction, delta = comparison(a,b)
        need(direction in ('UP','DOWN','EQUAL'), 'comparison scope')
        pairs.append(dict(country=country, metric=metric, years=[year,year+1], ids=[left,right],
            paths=[paths[left],paths[right]], responseSha256=[sha(paths[left]),sha(paths[right])],
            observed=[a['result']['observed'],b['result']['observed']],
            sameMatchRoundedBasisAndWarning=projection(a)==projection(b),
            direction=direction, changePercentagePoints=delta))
    totals = Counter(p['direction'] for p in pairs)
    need(totals == {'UP':8,'DOWN':4,'EQUAL':13}, 'directions')
    need(sum(p['direction']!='EQUAL' and p['sameMatchRoundedBasisAndWarning'] for p in pairs)==10, 'same projection')
    # The two LSO changes have opposite signs despite the same four-field projection.
    first, middle, last = [by_id[i] for i in ('LSO2019R','LSO2020R','L0')]
    need(projection(first)==projection(middle)==projection(last), 'LSO reader inputs')
    need(comparison(first,middle)==('UP','0.0132670536939'), 'LSO 2019 to 2020')
    need(comparison(middle,last)==('DOWN','-0.0921440355154'), 'LSO 2020 to 2021')
    need(comparison(by_id['BTN2020R'],by_id['B0'])==('EQUAL','0'), 'equal control')
    need(comparison(last,read('data/quick/U0.response.json'))==('UNDETERMINED',None), 'missing row')
    need(comparison(middle,by_id['B0'])==('INCOMPARABLE',None), 'different country')
    need(comparison(first,last)==('NONADJACENT',None), 'gap')
    # Synthetic changes to the input context must block a comparison.
    for section, field in [('source','definition'), ('source','snapshotSha256'), ('claim','unit'), ('claim','metric')]:
        other = {**last, section:{**last[section],field:'other'}}
        need(comparison(middle,other)==('INCOMPARABLE',None), field)
    need(all(not q['approved'] and not q['signed'] and not q['tracked'] for q in by_id.values()), 'quick scope')
    return dict(snapshotSha256=SNAP, observations=denominator, displayed100=len(chosen),
        warningCount=sum(bool(q['roundingWarning']) for q in by_id.values()), adjacentPairs=len(pairs),
        counts=dict(totals), pairs=pairs)

if __name__=='__main__':
    measured = run()
    if sys.argv[1:]==['--json']:
        print(json.dumps(measured,ensure_ascii=False,indent=2))
    else:
        need(measured==read('results/pairs.json'), 'unexpected results')
        print('25 adjacent pairs: 8 UP, 4 DOWN, 13 EQUAL. All inputs and controls agree.')
        print('Lesotho 2019 to 2020: +0.0132670536939 pp. 2020 to 2021: -0.0921440355154 pp.')
