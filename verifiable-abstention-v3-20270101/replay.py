"""Read pinned release data, compute first, compare afterwards. Offline once inputs are present."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from reader import binding, read_receipt
from sources import HERE, SOURCES, archive, canonical, check, dump, inputs, sha
from typed import ATTEST, DOMAIN, RECEIPT, encode, kh, digest, signature

CORE = ('digest','structuralValid','bindingValid','isIndependent','fresh','effectiveVerdict',
        'effectiveReasonCode','disposition','actionAllowed','countsAsIndependentQualitySignal')
NOTES = ('consumerNote','consumerLabel','conflictNote','note')
SECONDARY = ('pairedReceipt','afterDeadline','alternativePolicyOutcome')


def match(expected, actual, path):
    """Count scalar leaves including null, without equating booleans to integers."""
    check(type(expected) is type(actual), path + " unexpected type")
    if isinstance(expected, dict):
        count = 0
        for k, v in expected.items():
            if k in NOTES:
                continue
            check(k in actual, path + "." + k + " missing")
            count += match(v, actual[k], path + "." + k)
        return count
    if isinstance(expected, list):
        check(len(expected) == len(actual), path + " lengths")
        return sum(match(a, b, path + f"[{i}]") for i, (a, b) in enumerate(zip(expected, actual)))
    check(expected == actual, f"{path} expected {expected!r}, got {actual!r}")
    return 1


def encodings(doc):
    domain, e, a = doc['domain'], doc['eip712'], doc['independenceAttestation']
    sample = doc['vectors'][0]['receipt']
    match(dict(typeString=RECEIPT, typeHash=kh(RECEIPT.encode()), fieldCount=len(sample),
               domainTypeString=DOMAIN, domainTypeHash=kh(DOMAIN.encode()),
               domainSeparator='0x' + encode(domain, RECEIPT, sample).header.hex()), e, 'eip712')
    match(dict(typeString=ATTEST, typeHash=kh(ATTEST.encode())), a, 'attestation')
    c = doc['criteriaHashEncoding']['workedExamples']
    u = doc['evidenceRuleHashEncoding']['workedExamples']
    for v in c.values():
        raw = v['preimage'].encode()
        match(dict(preimageByteLength=len(raw), criteriaHash=kh(raw), sha256OfSamePreimage=sha(raw)), v, 'criteria')
    for v in u.values():
        raw = v['identifier'].encode()
        match(dict(identifierByteLength=len(raw), evidenceRuleHash=kh(raw)), v, 'evidenceRule')
    return dict(criteriaExamples=len(c), evidenceExamples=len(u), domainSeparator=e['domainSeparator'],
                receiptTypeHash=e['typeHash'], attestationTypeHash=a['typeHash'])


def crosscheck(rows):
    """Use ethers in a separate process without passing it any expected outputs."""
    batch, checked = [], {}
    for label, domain, receipt, sig, c in rows:
        for kind in ('receipt','attestation'):
            if kind == 'receipt':
                typ, body, supplied, who = RECEIPT, receipt, sig, receipt['evaluator']
            else:
                if 'attestation' not in c:
                    continue
                att = c['attestation']
                typ, body, supplied = ATTEST, att['signed'], att.get('signature')
                who = body['attester']
            key = label + '/' + kind
            batch.append(dict(domain=domain, body=body, signature=supplied, kind=kind))
            msg = encode(domain, typ, body)
            checked[key] = dict(digest=digest(msg), signature=signature(msg, supplied, who))
    js = json.loads(subprocess.check_output(['node', str(HERE/'ethers-check.mjs')], input=canonical(batch)))
    check(js['version'] == '6.16.0', 'ethers version')
    match(list(checked.values()), js['results'], 'python/ethers')
    return dict(ethers=js['version'], comparisons=len(batch), rows=checked)


def secondary(domain, v, records):
    """The document nests some extra inputs inside expected. Keep them separate."""
    r, c, e = v['receipt'], v['context'], v['expected']
    def rerun(rr, cc, sig):
        return read_receipt(domain, rr, cc, sig, records, fixture=True)[0]
    results, count = {}, 0
    for k in SECONDARY:
        if k not in e:
            continue
        data = e[k].copy()
        if k == 'pairedReceipt':
            data = data['expected'].copy()
            patch = data.pop('contextPatch')
            q = e[k]['receipt']
            check(patch == {'expectedCriteriaHash': q['criteriaHash']}, 'paired criteria only')
            got = rerun(q, {**c, **patch}, None)
        elif k == 'alternativePolicyOutcome':
            got = rerun(r, {**c, 'policy': data.pop('policy')}, v.get('signature'))
            got['reasonCode'] = got['effectiveReasonCode']
        else:
            instant = data.pop('now')
            check(instant == r['reviewDeadline'] + 1, 'after deadline time')
            got = rerun(r, {**c, 'now': instant}, v.get('signature'))
        count += match(data, got, v['id'] + '.' + k)
        results[k] = {f:got[f] for f in data}
    return count, results


def replay_attempts(domain, v):
    attempts = v['context'].get('replayAttempts', [])
    if not attempts:
        return {}
    r = v['receipt']
    base = dict(expectedChainId=domain['chainId'], expectedSubjectId=r['subjectId'],
                expectedDeliverableHash=r['deliverableHash'], expectedTargetContract=r['targetContract'],
                expectedCriteriaHash=r['criteriaHash'])
    check(binding(domain, r, base) == (None, None), 'binding baseline')
    result = {}
    for item in attempts:
        field = item['change']
        key = 'expected' + field[0].upper() + field[1:]
        check(key in base and base[key] != item['value'], 'replay field')
        verdict, where = binding(domain, r, {**base, key:item['value']})
        check(where == field and verdict == item['error'], 'replay ' + field)
        result[field] = verdict
    return result


def release(doc, pin, info):
    domain, vectors = doc['domain'], doc['vectors']
    records = {digest(encode(domain, RECEIPT, v['receipt'])):v['receipt'] for v in vectors}
    rows = [(v['id'],domain,v['receipt'],v.get('signature'),v['context']) for v in vectors]
    info['encodings'] = encodings(doc)
    info['typedData'] = crosscheck(rows)
    computed = [(name, *read_receipt(d, r, c, sig, records, fixture=True)) for name,d,r,sig,c in rows]
    summary = {}
    leaves = 0
    for (name, got, trace), v in zip(computed, vectors):
        e = v['expected']
        check(set(CORE) <= e.keys(), name + ' core fields')
        direct = {k:val for k,val in e.items() if k not in SECONDARY}
        n = match(direct, got, name)
        more, details = secondary(domain, v, records)
        # Keep the published consumer projection distinct from observed EVM calls.
        aligned = {k:got[k] for k in direct if k not in NOTES}
        item = dict(computed=aligned, trace=trace, primaryLeaves=n, extraLeaves=more)
        if 'consumeResult' in aligned or 'consumeCalls' in aligned or 'retainedConsumeResult' in aligned:
            item['consumptionScope'] = 'fixture model only, see evm.json for observed calls'

        if details:
            item['secondary'] = details
        if v['context'].get('replayAttempts'):
            item['bindingControls'] = replay_attempts(domain, v)
        leaves += n + more
        summary[name] = item
    check(len(summary) == pin['count'] and len(summary['V10']['bindingControls']) == 4, 'expected coverage')
    by_id = {v['id']:v for v in vectors}
    a, b = by_id['V31'], by_id['V32']
    check(a['receipt'] == b['receipt'] and 'signature' not in a and 'signature' not in b and
          'attestation' not in a['context'] and 'attestation' in b['context'] and
          a['context'] == {k:v for k,v in b['context'].items() if k != 'attestation'}, 'published A/B identity')
    for name, expected in [('V31', 'HOLD'), ('V32', 'EXECUTE')]:
        v = by_id[name]
        strict, _ = read_receipt(domain, v['receipt'], v['context'], v.get('signature'), records)
        check(strict['rejectionReason'] == 'InvalidSignature' and summary[name]['computed']['disposition'] == expected,
              'unsigned model / strict ' + name)
        summary[name]['ifReceiptSignatureIsRequired'] = strict['disposition']
    v29 = by_id['V29']
    for name, delta, expected in (('V19',-1,'HOLD'),('V29',0,'EXECUTE'),('V30',719,'EXECUTE'),('V20',720,'HOLD')):
        v = by_id[name]
        check(v['receipt'] == v29['receipt'] and v.get('signature') == v29['signature'] and
              v['context'] == {**v29['context'],'now':v29['receipt']['observedAt']+delta} and
              summary[name]['computed']['disposition'] == expected, 'clock family ' + name)
    info.update(vectors=len(summary), coreLeaves=len(summary)*len(CORE), comparedScalarLeaves=leaves,
                dispositions=dict(Counter(o['disposition'] for _,o,t in computed)),
                receipts=dict(Counter(t['receiptSignature'] for _,o,t in computed)),
                attestations=dict(Counter(t['attestation']['signature'] for _,o,t in computed if t.get('attestation'))),
                attestationReasons=sorted({o['attestationCheck']['reason'] for _,o,t in computed
                                           if o.get('attestationCheck',{}).get('reason')}), cases=summary)
    return info


def provenance(old, current, witnesses, external, report):
    base = old['vectors']
    fresh = current['vectors']
    check(base == fresh[:len(base)] and old['domain'] == current['domain'] == witnesses['domain'], 'release continuity')
    check(old['witnessVectors']['mapping'] == current['witnessVectors']['mapping'], 'witness map')
    mapping = {}
    for name, rule in current['witnessVectors']['mapping'].items():
        y = witnesses['cases'][rule]
        v = fresh[int(name[1:])-1]
        old_r = y['receipt']
        r = v['receipt']
        changed = sorted(k for k in old_r if old_r[k] != r[k])
        check(changed == (['independence'] if name == 'V21' else ['evaluator']), name + ' migrated fields')
        check(set(r)-set(old_r) == {'evidenceRuleHash','observationFinality'}, 'new fields')
        old_c = y['context']
        check(set(v['context'])-set(old_c) == {'signer'} and
              [k for k in old_c if old_c[k] != v['context'][k]] == ['policy'], name + ' context migration')
        observed = report['cases'][name]['computed'][y['field']]
        match(y['expected'], observed, name + ' original targeted observation')
        mapping[name] = dict(rule=rule, field=y['field'], observed=observed, changedReceiptFields=changed)
    check(len(mapping) == len(witnesses['cases']) == 10, 'all ten witnesses')
    extras = {}
    check(len(external['vectors']) == len(fresh)-len(base) == 13, 'external vector count')
    for x, v in zip(external['vectors'],fresh[len(base):]):
        for k in ('receipt','context','signature','rule'):
            check((k in v) == (k in x) and v.get(k)==x.get(k), 'source alignment '+ k)
        match(x['expected'],v['expected'],x['id'])
        extras[x['id']] = v['id']
    return dict(overlap=len(base), migrated=mapping, imported=extras)


def supplement(doc, report):
    """Strict mode. V29 supplies the signed PASS. No context signer is used."""
    fixture = json.loads((HERE/'support.json').read_bytes())
    v = next(v for v in doc['vectors'] if v['id'] == fixture['receiptId'])
    r, sig, d = v['receipt'], v['signature'], doc['domain']
    now = fixture['now']
    ctx = {k:v0 for k,v0 in v['context'].items() if k not in ('signer','policy','now')}
    p = dict(independenceRequirement='attestation-required', requireFinalObservation=False,
             trustedAttesters=fixture['trustedAttesters'])
    ctx.update(now=now, policy=p)
    good = fixture['good']
    lo, hi = (good['signed'][k] for k in ('attestedAt','validUntil'))
    without_digest = {k:z for k,z in good.items() if k!='digest'}
    rows, records, summary = [], {}, {}
    def run(name, att, expected, *, clock=now, policy=p, supplied=sig, mode='strict'):
        c = {**ctx, 'now':clock, 'policy':policy}
        if att is not None:
            c['attestation'] = att
        out, trace = read_receipt(d,r,c,supplied,records)
        check('signer' not in c and 'attestation' not in c['policy'], 'no assumed signer')
        label = out.get('attestationCheck',{}).get('reason') or out.get('rejectionReason') or out['disposition']
        check(label == expected, name + ' reason ' + str(label))
        if expected.startswith('ATTEST'):
            check(out['disposition'] == 'HOLD' and out['effectiveReasonCode'] == 'INDEPENDENCE_REQUIRED',
                  name + ' hold')
        execute = expected == 'EXECUTE'
        check(out['actionAllowed'] == execute and
              out['countsAsIndependentQualitySignal'] == (execute and mode == 'strict'), name + ' permission')
        if att is not None and supplied is not None:
            check(trace['attestation']['signature']=='VALID', name + ' signature')
        summary[name] = dict(disposition=out['disposition'], effectiveReason=out['effectiveReasonCode'],
                             attestationCheck=out.get('attestationCheck'), digest=out['digest'],
                             counts=out['countsAsIndependentQualitySignal'], now=clock, policy=policy,
                             receiptSignature=trace['receiptSignature'], rejection=out.get('rejectionReason'))
        rows.append((name,d,r,supplied,c))
    run('A', None, 'ATTESTATION_MISSING')
    run('B', good, 'EXECUTE')
    run('C_wrong_display_digest', {**good, 'digest':'0x'+'00'*32}, 'ATTESTATION_DIGEST_MISMATCH')
    run('D_empty_window', fixture['emptyWindow'], 'ATTESTATION_INVALID_WINDOW')
    run('E_optional_digest_absent', without_digest, 'EXECUTE')
    run('F_before', good, 'ATTESTATION_NOT_YET_VALID', clock=lo-1)
    run('G_open', good, 'EXECUTE', clock=lo)
    run('H_last', good, 'EXECUTE', clock=hi-1)
    run('I_close', good, 'ATTESTATION_EXPIRED', clock=hi)
    run('J_untrusted', good, 'ATTESTER_NOT_TRUSTED', policy={**p,'trustedAttesters':[]})
    run('K_other_subject', fixture['otherSubject'], 'ATTESTATION_BINDING_MISMATCH')
    run('L_no_receipt_signature', good, 'InvalidSignature', supplied=None)
    run('M_disclosure_only', None, 'EXECUTE', policy=v['context']['policy'], mode='disclosure')
    check(rows[0][1:4] == rows[1][1:4] and rows[1][4] == {**rows[0][4],'attestation':good},
          'A/B must differ only by attestation')
    labels = set(report['attestationReasons'])
    added = {s['attestationCheck']['reason'] for s in summary.values() if s['attestationCheck']} - labels - {None}
    check(len(labels) == 7 and added == {'ATTESTATION_INVALID_WINDOW','ATTESTATION_DIGEST_MISMATCH'}, 'coverage')
    return dict(base=v['id'], receiptSignatureSHA256=sha(bytes.fromhex(sig[2:])), newReasons=sorted(added),
                cases=summary, typedData=crosscheck(rows))


def main(root, out):
    parsed = [archive(root, p) for p in SOURCES['releases']]
    summary = {}
    for pin, (files, doc, info) in zip(SOURCES['releases'],parsed):
        result = release(doc, pin, info)
        summary[pin['tag']] = result
        print(pin['tag'], result['vectors'], 'cases,', result['comparedScalarLeaves'],
              'scalar comparisons,',result['typedData']['comparisons'],'typed data cross-checks')
    (a, old, _), (b, current, report) = parsed
    check(all(a[k]==b[k] for k in a if k.startswith('contracts/')), 'changed contracts')
    summary['sources'] = provenance(old, current, *inputs(root), report)
    extra = supplement(current, report)
    print('Strict A/B:',extra['cases']['A']['disposition'],'->',extra['cases']['B']['disposition'],
          '| local controls:',len(extra['cases']),'| added:', ', '.join(extra['newReasons']))
    dump(out/'replay.json',summary)
    dump(out/'supplement.json',extra)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('inputs',type=Path)
    p.add_argument('results',type=Path)
    args = p.parse_args()
    main(args.inputs, args.results)
