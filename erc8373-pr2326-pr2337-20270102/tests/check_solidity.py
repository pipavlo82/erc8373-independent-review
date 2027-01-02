from run_tests import *
joint=root/'inputs/joint/assets/erc-8373'
source=(joint/'test/AsOfVectors.t.sol').read_text(encoding='utf-8')
fixture='pq-key-binding-v2.revocation-asof-vectors.json'
# Reuse only the upstream fixture reader and case construction. Instantiate v1 for the same inputs.
# Equality is evaluated on the three named fields that actually occur in whole_chain_v1.
check=r'''
    function test_v1_annotations_review() public {
        json = vm.readFile(ASOF);
        assertEq(_caseCount(), 30);
        uint256 misses;
        for (uint256 i = 0; i < 30; ++i) {
            (PQCutoffEnforcer enf, bytes32 artifact,) = _build(i);
            (PQDecision d, PQEvidence e,, PQRule rule) = enf.verifyArtifact(artifact, "");
            string memory decision = _v1(i, "decision");
            require(_eq(decision, "ADMIT") || _eq(decision, "REJECT"), "malformed annotation");
            if ((_eq(decision, "ADMIT") != (d == PQDecision.Admit)) ||
                (e != _asEvidence(_v1(i, "evidence"))) ||
                (rule != _asRule(_v1(i, "rule")))) {
                emit log_named_uint("v1 mismatch, zero-based case", i);
                ++misses;
            }
        }
        assertEq(misses, 0, "v1 annotation mismatches");
    }
    function _v1(uint256 i, string memory field) internal view returns (string memory) {
        return vm.parseJsonString(json, string.concat(_case(i), ".whole_chain_v1.", field));
    }
'''
res={}
for name,version,edited in [('sol_v1_master','master',True),('sol_v1_joint','joint',True),('sol_v1_before','p2326',False)]:
    dest=prepare(name,version)
    constructor='new PQCutoffEnforcer(cutoff, sub, ver, CLASSICAL'+('' if version=='master' else ', address(0), 0')+');'
    h='\n'.join(line for line in source.splitlines() if 'import {PQCutoffEnforcerV2}' not in line)
    h=h[:h.index('/// @notice')]+'contract ReviewV1Test is Test {\n    '+h[h.index('string constant ASOF'):h.index('    // ── The suite')]+check+h[h.index('    function _build('):]
    h=h.replace('new PQCutoffEnforcerV2(cutoff, sub, ver, CLASSICAL, address(0), 0);',constructor)
    assert 'PQCutoffEnforcerV2' not in h
    save(dest/'test/ReviewV1.t.sol',h+'\n')
    if edited and version=='master':
        shutil.copyfile(joint/fixture,dest/fixture)
    rc,log=run(dest,name,['--match-contract','^ReviewV1Test$'])
    ids=[int(x) for x in re.findall(r'v1 mismatch, zero-based case: (\d+)',log)]
    res[name]={'returncode':rc,'mismatch_indices':ids,'file_sha256':sha(dest/fixture),'harness_sha256':sha(dest/'test/ReviewV1.t.sol')}
    print(name,ids,flush=True)
    if 'test_v1_annotations_review()' not in log: print(log[-1100:]);break
save(root/'logs/solidity_annotations.json',json.dumps(res,indent=2)+'\n')
assert res['sol_v1_master']['returncode']==res['sol_v1_joint']['returncode']==0
assert res['sol_v1_before']['returncode']==1 and res['sol_v1_before']['mismatch_indices']==[0,1,4,5,19,20]
