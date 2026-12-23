"""Verify the captured typed documents and compare raw events to their projections."""
import json
from pathlib import Path

from eth_abi import encode
from eth_account import Account
from eth_account.messages import encode_typed_data
from web3 import Web3

HOME = Path(__file__).resolve().parent
TYPES = json.loads((HOME / 'types.json').read_bytes())
PLAN = json.loads((HOME.parent / 'plan.json').read_bytes())
NONCES = json.loads((HOME / 'nonces.json').read_bytes())


def need(ok, label):
    if not ok:
        raise ValueError(label)


def hx(value):
    return '0x' + value.hex()


def validate(doc):
    need(doc['chainId'] == 31337, 'chain')
    domain = {'name': 'VerifiableInvoiceCommitment', 'version': '1',
              'chainId': doc['chainId'], 'verifyingContract': doc['registrar']}
    invoices = doc['invoices']
    need(set(invoices) == set(NONCES) == {'A', 'B', 'B2'} and len(set(NONCES.values())) == 3, 'inventory')
    for name, inv in invoices.items():
        msg = inv['message']
        need(msg['nonce'] == NONCES[name], 'nonce')
        need(msg['recipient'] == doc['recipient'] and msg['issuer'] == doc['issuer']
             and msg['paymentToken'] == doc['token'] and msg['paymentAmount'] == 5, 'terms')
        encoded = encode_typed_data(full_message={
            'types': TYPES, 'primaryType': 'Invoice', 'domain': domain, 'message': msg})
        digest = Web3.keccak(b'\x19' + encoded.version + encoded.header + encoded.body)
        need(hx(encoded.body) == inv['structHash'] and hx(digest) == inv['invoiceHash'], 'typed data')
        need(Account.recover_message(encoded, signature=inv['signature']) == msg['issuer'], 'issuer')
    need(len({v['invoiceHash'] for v in invoices.values()}) == 3, 'document digests')
    need(set(PLAN) == set(doc['events']), 'scenario names')
    topic = hx(Web3.keccak(text='InvoiceCommitted(bytes32,address,address,bytes32,uint256,uint8,string,bytes,bytes)'))
    count = 0
    for name, calls in PLAN.items():
        expected = [(label, pos) for label, pos in calls if pos is not None]
        actual = sorted(doc['events'][name], key=lambda e: e['order'])
        need(len(expected) == len(actual), 'submission count')
        for n, ((label, position), event) in enumerate(zip(expected, actual)):
            inv = invoices[label]
            need(event['order'] == [doc['payment']['block'] + 1, n, n], 'trial order')
            need(event['registrar'] == domain['verifyingContract'], 'registry')
            topics = [topic, inv['invoiceHash']] + [
                hx(encode(['address'], [doc[k]])) for k in ('issuer', 'recipient')]
            need(event['topics'] == topics, 'indexed fields')
            need(event['paymentTxRef'] == doc['payment']['hash'] and event['paymentLogIndex'] == position,
                 'payment binding')
            for k in ('issuer', 'recipient'):
                need(event[k] == doc[k], k)
            for k in ('invoiceHash', 'signature'):
                need(event[k] == inv[k], k)
            data = encode(['bytes32', 'uint256', 'uint8', 'string', 'bytes', 'bytes'],
                          [bytes.fromhex(doc['payment']['hash'][2:]), position, 0, '', b'',
                           bytes.fromhex(inv['signature'][2:])])
            need(hx(data) == event['data'], 'non-indexed fields')
            count += 1
    return len(invoices), count


if __name__ == '__main__':
    docs, logs = validate(json.loads((HOME.parent / 'data' / 'capture.json').read_bytes()))
    print(f'{docs} typed signatures and {logs} InvoiceCommitted event projections agree.')
