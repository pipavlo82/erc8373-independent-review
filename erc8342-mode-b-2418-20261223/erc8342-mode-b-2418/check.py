"""Purpose-built reader for the two equal invoices in the captured Mode B trials."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLAN = json.loads((ROOT / 'plan.json').read_text(encoding='utf8'))
TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'


def inputs():
    return json.loads((ROOT / 'data' / 'capture.json').read_bytes())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def uint(n):
    return type(n) is int and 0 <= n < 2**256


def match_positions(doc):
    msg = doc['invoices']['A']['message']
    terms = (msg['recipient'], msg['issuer'], msg['paymentToken'], msg['paymentAmount'])
    require(terms == (doc['recipient'], doc['issuer'], doc['token'], 5), 'unexpected terms')
    for inv in doc['invoices'].values():
        m = inv['message']
        require((m['recipient'], m['issuer'], m['paymentToken'], m['paymentAmount']) == terms,
                'expected equal terms')
    p = doc['payment']
    if p['status'] != 1:
        return []
    signature = [TRANSFER, *['0x' + a[2:].lower().zfill(64) for a in terms[:2]]]
    amount_word = '0x' + format(terms[3], '064x')
    return [pos for pos, log in enumerate(p['logs'])
            if log['address'] == terms[2] and log['topics'] == signature and log['data'] == amount_word]


def evaluate(doc, name):
    """The inputs are projections from the EVM run. See evm/verify.py for the bytes."""
    calls, events = PLAN[name], doc['events'][name]
    p = doc['payment']
    matches = match_positions(doc)
    inv = doc['invoices']
    labels = {x['invoiceHash']: k for k, x in inv.items()}
    require(len(labels) == len(inv), 'invoice hashes must be distinct')
    for event in events:
        require(len(event['order']) == 3 and all(map(uint, event['order'])), 'order')
        require(event['order'][:2] > [p['block'], p['txIndex']], 'expected a later transaction')
        require(uint(event['paymentLogIndex']), 'expected explicit uint256')
        require(event['registrar'] == doc['registrar'] and event['issuer'] == doc['issuer']
                and event['recipient'] == doc['recipient'], 'wrong comparison scope')
        require(event['invoiceHash'] in labels, 'unknown invoice')
    ordered = sorted(events, key=lambda e: e['order'])
    require(len({tuple(e['order']) for e in events}) == len(events), 'ambiguous event order')
    present = [labels[e['invoiceHash']] for e in ordered]
    # The plan identifies absent inputs. Missing output logs for submitted calls are errors.
    require(present == [label for label, index in calls if index is not None], 'incomplete history')
    reasons = {label: 'NO_INDEX' for label, index in calls if index is None}
    credited, earlier = {}, set()
    for event, label in zip(ordered, present):
        pos = event['paymentLogIndex']
        ref = event['paymentTxRef']
        key = (doc['chainId'], event['registrar'], event['issuer'], event['recipient'], ref, pos)
        if ref != p['hash']:
            verdict = 'OTHER_TRANSACTION'
        elif pos >= len(p['logs']):
            verdict = 'OUT_OF_RANGE'
        elif pos not in matches:
            verdict = 'NOT_MATCHING'
        elif key in earlier:
            verdict = 'EARLIER_COMMITMENT'
        else:
            verdict = 'CREDITED'
            credited[label] = pos
        earlier.add(key)
        reasons[label] = verdict
    return dict(matches=matches, matching_units=sum(int(p['logs'][i]['data'], 16) for i in matches),
                recorded=len(events), credited=credited, reason=reasons,
                free=[i for i in matches if i not in credited.values()])


def read_all(doc):
    require(set(doc['events']) == set(PLAN), 'case inventory')
    for name, calls in PLAN.items():
        ordered = sorted(doc['events'][name], key=lambda e: e['order'])
        require([e['paymentLogIndex'] for e in ordered] == [i for _, i in calls if i is not None],
                'record differs from plan')
    return {name: evaluate(doc, name) for name in PLAN}


if __name__ == '__main__':
    print(json.dumps(read_all(inputs()), indent=2, sort_keys=True))
