"""Generate read-only attestation checks for the vectors that exercise that gate."""
from eth_abi import encode as abi
from eth_utils import to_checksum_address
from sources import check
from typed import ATTEST, RECEIPT


def gatecases(doc, parts):
    lines = ['// SPDX-License-Identifier: CC0-1.0','pragma solidity 0.8.24;',
             'import {IVerifiableAbstention as I} from "../contracts/IVerifiableAbstention.sol";',
             'import {LocalRegistry} from "./Base.sol";','import {Gate} from "./Gate.sol";']
    found = []
    for v in doc['vectors']:
        c = v['context']
        if c['policy']['independenceRequirement']!='attestation-required':
            continue
        t, data = parts(RECEIPT, v['receipt'])
        label = v['id']
        # Select cases by policy, with expected reason supplied only as an assertion.
        expected = v['expected']['attestationCheck']['reason'] or 'ALLOW'
        check(expected in ('ALLOW','ATTESTATION_MISSING','ATTESTATION_SIGNATURE_INVALID','ATTESTER_NOT_TRUSTED',
                           'ATTESTER_IS_EVALUATOR','ATTESTATION_BINDING_MISMATCH','ATTESTATION_NOT_YET_VALID',
                           'ATTESTATION_EXPIRED'),label+' known outcome')
        check(len(c['policy']['trustedAttesters'])==1,'single-trust test fixture')
        trusted=to_checksum_address(c['policy']['trustedAttesters'][0])
        if len(found)%6==0:
            if found:
                lines.append('}')
            lines.append('contract AttestationBatch%d is LocalRegistry {'%(len(found)//6))
        lines.extend(['    function test_gate_%s() public {'%label,'        vm.warp(%d);'%c['now'],
          '        I.VerdictReceipt memory r=abi.decode(hex"%s",(I.VerdictReceipt));'%abi([t],[data]).hex(),
          '        Gate.Evidence memory e;'])
        att = c.get('attestation')
        if att:
            t, data = parts(ATTEST, att['signed'])
            lines.extend(['        e.present=true; e.hasDigest=true;',
              '        e.a=abi.decode(hex"%s",(I.IndependenceAttestation));'%abi([t],[data]).hex(),
              '        e.displayed=%s;'%att['digest'],
              '        e.sig=hex"%s";'%att['signature'][2:]])
        lines.append('        (bool ready,,)=reg.isActionable(r); require(ready,"independent disclosure view");')
        lines.extend(['        require(Gate.evaluate(r,e,reg.domainSeparator(),%s)==Gate.Reason.%s);'%(trusted,expected),
                      '    }'])
        found.append(label)
    check(len(found)==14,'all fourteen attestation checks')
    return '\n'.join(lines+['}','']),found
