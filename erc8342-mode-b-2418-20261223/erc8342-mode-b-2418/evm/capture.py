"""Capture synthetic token payments on a disposable local Anvil chain."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time

import requests
from eth_account import Account
from eth_account.messages import encode_typed_data
from web3 import Web3
from web3.exceptions import ContractCustomError, MismatchedABI

from build import HERE, LOCK, build

CHAIN = 31337
EPOCH = 1798070400
TYPES = json.loads((HERE / 'types.json').read_text(encoding='utf8'))
NONCES = json.loads((HERE / 'nonces.json').read_text(encoding='utf8'))
PLAN = json.loads((HERE.parent / 'plan.json').read_text(encoding='utf8'))


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def hx(b):
    return '0x' + bytes(b).hex()


def rpc(w3, method, *params):
    answer = w3.provider.make_request(method, list(params))
    if 'error' in answer:
        raise RuntimeError([method, answer['error']])
    return answer['result']


@contextmanager
def local_chain():
    """Only use the process we start here. No remote endpoint argument."""
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = str(sock.getsockname()[1])
    anvil = os.environ.get('ANVIL_PATH', 'anvil')
    version = subprocess.check_output([anvil, '--version']).decode()
    ensure(LOCK['anvil'] in version.splitlines()[0], 'unexpected Anvil version')
    args = [anvil, '--quiet', '--host', '127.0.0.1', '--port', port,
            '--chain-id', str(CHAIN), '--timestamp', str(EPOCH), '--order', 'fifo',
            '--hardfork', 'cancun', '--no-mining', '--accounts', '4']
    env = {k: v for k, v in os.environ.items() if not any(
        k.upper().startswith(s) for s in ['ANVIL_', 'FOUNDRY_', 'ETH_', 'DAPP_'])}
    with requests.Session() as session:
        session.trust_env = False
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                env=env, cwd=HERE)
        try:
            w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:' + port, session=session,
                                       request_kwargs={'timeout': 8}))
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError('Anvil failed to start')
                if w3.is_connected():
                    break
                time.sleep(.05)
            ensure(w3.eth.chain_id == CHAIN and w3.eth.block_number == 0 and
                   w3.eth.get_block(0).timestamp == EPOCH and proc.poll() is None,
                   'unexpected local test chain')
            yield w3
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def mine(w3):
    rpc(w3, 'evm_setNextBlockTimestamp', EPOCH + 1 + w3.eth.block_number)
    rpc(w3, 'evm_mine')


def submit(w3, fn, sender):
    return fn.transact({'from': sender, 'nonce': w3.eth.get_transaction_count(sender, 'pending'),
                        'gas': 4500000, 'gasPrice': 3000000000})


def receipt(w3, h):
    r = w3.eth.get_transaction_receipt(h)
    ensure(r.status == 1, 'unexpected revert')
    return r


def deploy(w3, artifact, *args):
    factory = w3.eth.contract(abi=artifact['abi'], bytecode='0x' + artifact['evm']['bytecode']['object'])
    h = submit(w3, factory.constructor(*args), w3.eth.accounts[0])
    mine(w3)
    address = receipt(w3, h).contractAddress
    return w3.eth.contract(address=address, abi=artifact['abi'])


def make_invoice(w3, reg, token, issuer, payer, name):
    domain = dict(name='VerifiableInvoiceCommitment', version='1', chainId=CHAIN,
                  verifyingContract=reg.address)
    msg = dict(invoiceId='SYNTHETIC-' + name[0], issueDate=EPOCH, dueDate=0,
               paymentTerms='', purchaseOrderRef='', issuer=issuer,
               issuerTaxId=dict(scheme='OTHER', id='TEST-SELLER'), recipient=payer,
               recipientTaxId=dict(scheme='OTHER', id='TEST-PAYER'),
               paymentToken=token.address, paymentAmount=5, fiatCurrency='USD',
               fiatAmountMilliUnits=5000, fxRateScaled=100000000,
               fxOracle='0x' + '00' * 20, fxTimestamp=EPOCH, taxes=[], lineItems=[],
               allowanceCharges=[], jurisdiction='US', regulatoryData='0x', nonce=NONCES[name])
    full = dict(types=TYPES, primaryType='Invoice', domain=domain, message=msg)
    signed = encode_typed_data(full_message=full)
    ensure(reg.functions.domainSeparator().call() == signed.header, 'domain mismatch')
    values = dict(msg, nonce=int(msg['nonce']), regulatoryData=b'')
    for k in ('issuerTaxId', 'recipientTaxId'):
        values[k] = (msg[k]['scheme'], msg[k]['id'])
    ordered = tuple(values[field['name']] for field in TYPES['Invoice'])
    ensure(token.functions.hashOf(ordered).call() == signed.body, 'InvoiceHasher mismatch')
    digest = Web3.keccak(b'\x19' + signed.version + signed.header + signed.body)
    sig = Web3.to_bytes(hexstr=rpc(w3, 'eth_signTypedData_v4', issuer, full))
    if sig[-1] in (0, 1):
        sig = sig[:64] + bytes([sig[-1]+27])
    ensure(Account.recover_message(signed, signature=sig) == issuer, 'issuer mismatch')
    return dict(message=msg, structHash=hx(signed.body), invoiceHash=hx(digest), signature=hx(sig))


def capture_payment(w3, token, payer, issuer):
    ensure(token.functions.balanceOf(payer).call() == 10 and
           token.functions.balanceOf(issuer).call() == 0, 'opening balances')
    first = submit(w3, token.functions.priorTransaction(), w3.eth.accounts[0])
    tx = submit(w3, token.functions.payTwice(issuer), payer)
    mine(w3)
    prev, r = receipt(w3, first), receipt(w3, tx)
    ensure(prev.blockNumber == r.blockNumber and prev.transactionIndex == 0
           and r.transactionIndex == 1 and len(prev.logs) == 1, 'RPC offset')
    ensure(len(r.logs) == 9 and [e.logIndex for e in r.logs] == list(range(1, 10)),
           'unexpected log positions')
    ensure(token.functions.balanceOf(payer).call() == 0 and
           token.functions.balanceOf(issuer).call() == 10, 'closing balances')
    return dict(hash=hx(tx), status=r.status, block=r.blockNumber, txIndex=r.transactionIndex,
                logs=[dict(address=e.address, logIndex=e.logIndex, topics=[hx(t) for t in e.topics],
                           data=hx(e.data)) for e in r.logs])


def binding_args(inv, issuer, payer, tx, pos):
    return (inv['structHash'], issuer, payer, tx, pos, 0, '', b'', inv['signature'])


def trial(w3, reg, invoices, payment, issuer, payer, calls, name):
    tx = payment['hash']
    pending = []
    for label, idx in calls:
        args = binding_args(invoices[label], issuer, payer, tx, idx)
        if idx is None:
            try:
                reg.functions.commitInvoice(*(args[:4] + args[5:]))
            except MismatchedABI:
                continue
            raise ValueError('ABI unexpectedly accepted an omitted paymentLogIndex')
        pending.append((label, idx, submit(w3, reg.functions.commitInvoice(*args), payer)))
    if pending:
        mine(w3)
    events = []
    for label, idx, h in pending:
        r = receipt(w3, h)
        ensure(len(r.logs) == 1 and r.blockNumber > payment['block'], 'unexpected commitment')
        ev = reg.events.InvoiceCommitted().process_log(r.logs[0])
        a, inv = ev.args, invoices[label]
        expected = (inv['invoiceHash'], issuer, payer, tx, idx, inv['signature'])
        actual = (hx(a.invoiceHash), a.issuer, a.recipient, hx(a.paymentTxRef),
                  a.paymentLogIndex, hx(a.issuerSignature))
        ensure(expected == actual and ev.address == reg.address and
               (a.payloadMode, a.uri, a.encryptedPayload) == (0, '', b''), 'event readback')
        stored = reg.functions.getCommitment(a.invoiceHash, payer).call()
        ensure((stored[0], hx(stored[1]), stored[2]) == (issuer, tx, idx), 'storage readback')
        events.append(dict(invoiceHash=hx(a.invoiceHash), issuer=a.issuer, recipient=a.recipient,
                           registrar=ev.address, signature=hx(a.issuerSignature),
                           paymentTxRef=hx(a.paymentTxRef), paymentLogIndex=a.paymentLogIndex,
                           order=[r.blockNumber, r.transactionIndex, ev.logIndex],
                           commitmentTx=hx(h), topics=[hx(t) for t in r.logs[0].topics],
                           data=hx(r.logs[0].data)))
    ensure([e['order'][1] for e in events] == list(range(len(events))), 'transaction ordering')
    for label, idx in calls:
        if idx is None:
            zero = reg.functions.getCommitment(invoices[label]['invoiceHash'], payer).call()
            ensure(zero == ['0x'+'00'*20, b'\x00'*32, 0], 'unexpected storage entry')
    if name == 'collision':
        args = binding_args(invoices['B'], issuer, payer, tx, 8)
        try:
            reg.functions.commitInvoice(*args).call({'from': payer})
        except ContractCustomError as exc:
            ensure(str(exc.data).lower().startswith('0xbcae7828'), 'wrong duplicate error')
        else:
            raise ValueError('expected InvoiceAlreadyCommitted')
    return events


def capture(erc, oz):
    artifacts, codehash = build(erc, oz)
    with local_chain() as w3:
        payer, issuer = w3.eth.accounts[1:3]
        reg = deploy(w3, artifacts['InvoiceCommitmentRegistry'])
        token = deploy(w3, artifacts['Probe'], payer)
        invs = {k: make_invoice(w3, reg, token, issuer, payer, k) for k in ['A', 'B', 'B2']}
        payment = capture_payment(w3, token, payer, issuer)
        trials = {}
        for name, calls in PLAN.items():
            snap = rpc(w3, 'evm_snapshot')
            trials[name] = trial(w3, reg, invs, payment, issuer, payer, calls, name)
            ensure(rpc(w3, 'evm_revert', snap), 'restore after ' + name)
            ensure(w3.eth.block_number == payment['block'], 'incorrect snapshot')
        return dict(chainId=CHAIN, compiler_input_sha256=codehash, registrar=reg.address,
                    token=token.address, issuer=issuer, recipient=payer, invoices=invs,
                    payment=payment, events=trials, duplicate='InvoiceAlreadyCommitted')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('erc', type=Path, help='ERCs checkout with the seven pinned files')
    cli.add_argument('openzeppelin', type=Path, help='OpenZeppelin git checkout at the recorded revision')
    cli.add_argument('--save', type=Path, help='new output file for an independent comparison')
    args = cli.parse_args()
    run = capture(args.erc, args.openzeppelin)
    raw = (json.dumps(run, indent=2, sort_keys=True)+'\n').encode()
    if args.save:
        with args.save.open('xb') as file:
            file.write(raw)
    else:
        ensure((HERE.parent / 'data' / 'capture.json').read_bytes() == raw, 'capture differs')
    print('Captured', len(run['events']), 'trials.', 'SHA-256', hashlib.sha256(raw).hexdigest())
