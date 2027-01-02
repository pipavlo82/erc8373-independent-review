// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.20;
import {Test} from "forge-std/Test.sol";
import {PQCutoffEnforcer} from "../src/PQCutoffEnforcer.sol";
import {PQCutoffEnforcerV2} from "../src/PQCutoffEnforcerV2.sol";
import {PQDecision, PQEvidence, PQReason, PQRule} from "../src/IPQKeyBindingConsumer.sol";
import {VectorAnchorSubstrate,VectorCompanionVerifier} from "./CutoffVectors.t.sol";

contract ReviewBoundaryTest is Test {
    bytes32 constant GEN = bytes32("genesis");
    uint64 constant C = 1000;
    uint64 constant A = 100;
    uint64 constant B = 800;
    uint64[13] times=[uint64(99),100,101,499,500,501,600,799,800,801,999,1000,1001];
    function test_profile_boundaries() public {
        vm.warp(2000);
        for (uint256 v=1;v<=2;v++) {
            _check(v,false,0);
            _check(v,true,50);
            _check(v,true,100);
            _check(v,true,500);
            _check(v,true,1100);
        }
    }
    function _check(uint256 v,bool present,uint64 date) internal {
        VectorAnchorSubstrate sub=new VectorAnchorSubstrate();
        VectorCompanionVerifier ver=new VectorCompanionVerifier();
        PQCutoffEnforcer e=v==1 ? new PQCutoffEnforcer(C,sub,ver,address(this),address(0),0)
            : PQCutoffEnforcer(new PQCutoffEnforcerV2(C,sub,ver,address(this),address(0),0));
        sub.anchor(GEN,A,address(this));
        e.registerBindingWithHolderDate(GEN,0,hex"12",true,B,present,date);
        for (uint256 i=0;i<times.length;i++) {
            uint64 t=times[i];
            bytes32 id=bytes32(uint256(t));
            sub.anchor(id,t,address(this));
            bool active=v==2 && present && t>A;
            uint64 h=date>A?date:A;
            assertEq(e.effectiveCutoffAt(t),active && h<C?h:C,"cutoff");
            if(v==2){
                (bool exists,uint64 value)=PQCutoffEnforcerV2(address(e)).holderDateAt(t);
                assertEq(exists,active,"presence of H");
                if(exists)assertEq(value,h,"H");
            }
            // Direct decision conditions. No companion, no revocations, no terminal record.
            bool admit=t<C && !(v==2 && present && t>A && t>=date);
            _assertDecision(e,id,t,admit);
        }
    }
    function _assertDecision(PQCutoffEnforcer e,bytes32 id,uint64 t,bool admit) internal view {
        (PQDecision d,PQEvidence ev,PQReason reason,PQRule rule)=e.verifyArtifact(id,"");
        assertEq(d==PQDecision.Admit,admit,"admission");
        assertTrue(ev==(admit?PQEvidence.Verified:PQEvidence.Refuted),"evidence");
        assertTrue(reason==(t<B?PQReason.PreBaseline:PQReason.ResolvedAtAnchorTime),"reason");
        assertEq(e.inForceBindingAt(t),t<B?bytes32(0):GEN,"resolved");
        if(!admit)assertTrue(rule==PQRule.PostCutoffNoValidCompanion,"refusal");
        else assertTrue(rule==(t<B?PQRule.PreBaselineLegacyAdmit:PQRule.AnchoredBeforeCutoff),"admission rule");
    }
}
