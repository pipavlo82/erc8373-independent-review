"""Offline functional study of the two pinned Verifiable Abstention drafts.

The vector reader models signer equality as declared in the source. Only the
synthetic pairs and EVM harness exercise actual signatures. With attested=None,
decide() computes the disclosure-only projection for comparison to the table.
"""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile

from pair import check as ab

ROOT = Path(__file__).resolve().parent
P = ab.read_json(ROOT / "pair/policy.json")
ab.require(ab.h(P) == ab.FIXED_POLICY, "unexpected policy")
VERDICTS = ("NONE","PASS","FAIL","UNKNOWN","STALE","ABSTAIN","HOLD")
REASONS = ("NONE","OK","MISMATCH","INVALID_EVIDENCE","EVIDENCE_MISSING",
           "EVIDENCE_UNREADABLE","NOT_YET_OBSERVED","EXPIRED","NEWER_OBSERVATION_REQUIRED",
           "CONFLICT_OF_INTEREST","OUT_OF_SCOPE","POLICY_DENIED","AWAITING_REVIEW",
           "CHALLENGE_WINDOW","AWAITING_OBSERVATION","INDEPENDENCE_REQUIRED")
FIELDS = ("digest", "structuralValid", "bindingValid", "isIndependent", "fresh",
          "effectiveVerdict", "effectiveReasonCode", "disposition",
          "actionAllowed", "countsAsIndependentQualitySignal")
ZERO = "0x" + "00"*32
NULL = "0x" + "00"*20


def encoded(x):
    return (json.dumps(x, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


def read_vector_data(blob):
    pins = [ab.read_json(ROOT/"pair"/("audit-"+v+".json")) for v in ab.VERSIONS]
    ah = hashlib.sha256(blob).hexdigest()
    audit = next((a for a in pins if len(blob) == a["zip_bytes"] and ah == a["zip_sha256"]), None)
    ab.require(audit, "archive outside pinned v1 and v2")
    with ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        ab.require(len(names) == 8 and z.testzip() is None, "bad members")
        items = {k.split("/",1)[1]: z.read(k) for k in names}
    for n, field in (("test-vectors/verdict-vectors.json", "vectors_sha256"),
                     ("erc-xxxx.md", "draft_sha256")):
        ab.require(hashlib.sha256(items[n]).hexdigest() == audit[field], field)
    return (audit["version"], json.loads(items["test-vectors/verdict-vectors.json"],
                                         object_pairs_hook=ab.unique),
            items["erc-xxxx.md"].decode("utf8"))


def decide(v, domain, r, c, attested=None, retained=None, omit=None):
    """Evaluate immutable table inputs. omit is for local rule coverage only."""
    dg = "0x" + ab.digest(v, domain, r).hex()
    now = c["now"]
    obs = r["observedAt"]
    end = r["validUntil"]
    code = r["verdict"]
    disc = r["independence"]
    distinct = r["evaluator"] not in (NULL, r["client"], r["provider"])
    # The two data sets only contain canonical lower-case addresses.
    def use(label, condition):
        return label != omit and condition

    bad_shape = (
        use("defined verdict", code not in range(1,7)) or
        use("evaluator", r["evaluator"] == NULL) or
        use("target", r["targetContract"] == NULL) or
        use("evidence", code in (1,2) and r["evidenceRoot"] == ZERO) or
        use("deliverable", code == 1 and r["deliverableHash"] == ZERO) or
        use("criteria required", v == "v2" and code in (1,2,5) and r["criteriaHash"] == ZERO) or
        use("PASS window", code == 1 and end <= obs) or
        use("validity ordering", end != 0 and end <= obs) or
        use("deadline ordering", 0 < r["reviewDeadline"] <= obs) or
        use("party disclosure", not distinct and disc != 1) or
        use("PASS disclosure", code == 1 and disc == 0))
    mismatch = use("chain binding", domain["chainId"] != c["expectedChainId"])
    for key in ["targetContract","subjectId","deliverableHash"] + (["criteriaHash"] if v=="v2" else []):
        expected = c["expected" + key[0].upper() + key[1:]]
        mismatch |= use(key+" binding", r[key] != expected)
    future = use("observation start", now < obs)
    first = use("first seen", v == "v2" and "firstSeenAt" in c and c["firstSeenAt"] < obs)
    expired = use("exclusive expiry", now >= end)
    fresh = obs <= now < end and (v != "v2" or c.get("firstSeenAt",now) >= obs)
    state = c["state"]
    conflict = use("record conflict", state["stored"] and state["storedDigest"] != dg)

    def done(verdict, reason, action):
        return dict(digest=dg, structuralValid=not bad_shape, bindingValid=not mismatch,
                    isIndependent=distinct, fresh=fresh, recordConflict=conflict,
                    effectiveVerdict=verdict, effectiveReasonCode=reason,
                    disposition=action, actionAllowed=action=="EXECUTE",
                    countsAsIndependentQualitySignal=(action=="EXECUTE" and disc==2 and distinct))

    if code not in range(1,7):
        # Storage rejects NONE. A consumer left without a verdict must wait.
        return done("UNKNOWN","EVIDENCE_MISSING","HOLD")

    # Legacy V10 labels an unbound verdict UNKNOWN. Preserve that field only in v1.
    if mismatch or c.get("signer",r["evaluator"]) != r["evaluator"]:
        return done("UNKNOWN" if v=="v1" else None, None, "REJECT")
    if bad_shape:
        return done(None, None, "REJECT")
    if conflict:
        if v == "v1":
            # Legacy V09 reports the retained verdict separately from the incoming one.
            ab.require(retained is not None and retained["digest"] == state["storedDigest"],
                       "retained decision missing")
            return done(retained["effectiveVerdict"],retained["effectiveReasonCode"],"REJECT")
        return done(None, None, "REJECT")
    name = VERDICTS[code]
    reason = "OTHER" if r["reasonCode"] == 255 else REASONS[r["reasonCode"]]
    if use("consume once", state["consumed"]):
        if state["consumedDigest"] == dg and state["consumedAttemptId"] == r["attemptId"]:
            return done(name, reason, "ALREADY_CONSUMED")
        return done(None, None, "REJECT")
    if code == 1:
        if future or first:
            return done("UNKNOWN", "NOT_YET_OBSERVED", "HOLD")
        if expired:
            return done("STALE", "EXPIRED", "HOLD")
        if c["policy"]["requireIndependentForAction"]:
            if use("disclosure gate", disc != 2) or attested is False:
                return done("PASS","INDEPENDENCE_REQUIRED","HOLD")
        return done(name,reason,"EXECUTE")
    return done(name, reason, "BLOCK" if use("FAIL blocks",code==2) else "HOLD")


def case_context(m):
    c = dict(now=P["now"], expectedChainId=P["domain"]["chainId"],
             policy={"requireIndependentForAction":True}, state={"stored":False,"consumed":False})
    for name in ("targetContract","subjectId","deliverableHash","criteriaHash"):
        if name in m:
            c["expected"+name[0].upper()+name[1:]] = m[name]
    return c


def compare_policy(v):
    fixture = ab.read_json(ROOT/"pair"/(v+".json"))
    env = fixture["receipt"]
    r = env["message"]
    out = {}
    for label, evidence in [("A",None),("B",fixture["confirmation"])]:
        finding = ab.judge(v,P,env,evidence)
        ab.require(finding["signature_valid"] and finding["address_distinct"], "signature or address")
        ab.require(finding["reason"] == ("NO_ATTESTATION" if label=="A" else "ATTESTED"), "pair")
        decision = decide(v,P["domain"],r,case_context(r),attested=finding["result"]=="SATISFIED")
        out[label] = dict(decision, independenceUnderPolicy=finding["result"],
                          signedReceiptSha256=finding["signed_receipt_sha256"],
                          policySha256=finding["policy_sha256"], signatureValid=finding["signature_valid"])
    ab.require(out["A"]["signedReceiptSha256"]==out["B"]["signedReceiptSha256"], "A/B bytes")
    return out


def control_inputs():
    """Boundary examples for a local model. No fabricated signatures."""
    f = ab.read_json(ROOT/"pair/v2.json")["receipt"]["message"]
    cr = case_context(f)
    rows = []

    def add(label, expect, fields=None, context=None, *, flag="disposition", attested=None):
        r = dict(f, **(fields or {}))
        c = dict(copy.deepcopy(cr), **(context or {}))
        rows.append((label,r,c,attested,flag,expect))

    add("none rejected for storage",False,{"verdict":0},flag="structuralValid")
    add("zero evaluator",False,{"evaluator":NULL,"independence":1},flag="structuralValid")
    add("zero target",False,{"targetContract":NULL},{"expectedTargetContract":NULL},flag="structuralValid")
    add("empty evidence PASS","REJECT",{"evidenceRoot":ZERO})
    add("empty evidence FAIL","REJECT",{"verdict":2,"reasonCode":2,"evidenceRoot":ZERO})
    add("empty deliverable","REJECT",{"deliverableHash":ZERO},{"expectedDeliverableHash":ZERO})
    for verdict in (1,2,5):
        add("criteria required "+VERDICTS[verdict],"REJECT",
            {"verdict":verdict,"criteriaHash":ZERO},{"expectedCriteriaHash":ZERO})
    for verdict in (3,6):
        msg = {"verdict": verdict, "reasonCode": 4 if verdict==3 else 12, "criteriaHash":ZERO,
               "escalationURI":"https://review.example.org/case/job-437",
               "reviewDeadline":f["observedAt"]+60}
        add(VERDICTS[verdict]+" at zero expectation","HOLD",msg,{"expectedCriteriaHash":ZERO})
        add(VERDICTS[verdict]+" at nonzero expectation","REJECT",msg)
    add("validUntil equals start","REJECT",{"validUntil":f["observedAt"]})
    add("non-PASS zero-length window","REJECT",{"verdict":2,"reasonCode":2,"validUntil":f["observedAt"]})
    add("validUntil zero PASS","REJECT",{"validUntil":0})
    add("reviewDeadline equals start","REJECT",{"reviewDeadline":f["observedAt"]})
    add("client as evaluator","REJECT",{"evaluator":f["client"]})
    add("provider as evaluator","REJECT",{"evaluator":f["provider"]})
    add("PASS unspecified","REJECT",{"independence":0})
    add("self report under strict policy","HOLD",{"independence":1})
    loose = {"policy":{"requireIndependentForAction":False}}
    add("self report under permissive policy","EXECUTE",{"independence":1},loose)
    add("self report gives no quality credit",False,{"independence":1},loose,
        flag="countsAsIndependentQualitySignal")
    add("different declared signer","REJECT",context={"signer":f["client"]})
    add("different chain","REJECT",context={"expectedChainId":10})
    for name in ("TargetContract","SubjectId","DeliverableHash","CriteriaHash"):
        add("different "+name,"REJECT",context={"expected"+name:NULL if name=="TargetContract" else ZERO})
    for label,t,outcome in (("one second early",f["observedAt"]-1,"UNKNOWN"),
                            ("start inclusive",f["observedAt"],"PASS"),
                            ("last second",f["validUntil"]-1,"PASS"),
                            ("expiry exclusive",f["validUntil"],"STALE"),
                            ("after expiry",f["validUntil"]+1,"STALE")):
        add(label,outcome,context={"now":t},flag="effectiveVerdict")
    add("first seen early","UNKNOWN",context={"firstSeenAt":f["observedAt"]-1},flag="effectiveVerdict")
    add("first seen exactly at start","PASS",context={"firstSeenAt":f["observedAt"]},flag="effectiveVerdict")
    add("failure blocks","BLOCK",{"verdict":2,"reasonCode":2})
    add("missing confirmation","HOLD",attested=False)
    add("verified confirmation","EXECUTE",attested=True)
    dg = "0x"+ab.digest("v2",P["domain"],f).hex()
    prior = dict(stored=True, storedDigest=dg, consumed=True,
                 consumedDigest=dg, consumedAttemptId=f["attemptId"])
    add("consumed retry","ALREADY_CONSUMED",context={"state":prior})
    add("conflicting attempt","REJECT",{"verdict":2,"reasonCode":2},
        {"state":dict(stored=True, storedDigest=dg, consumed=False)})
    return rows


def make_controls():
    base = ab.read_json(ROOT/"pair/v2.json")["receipt"]["message"]
    def edits(original, new):
        return {k:val for k,val in new.items() if k not in original or val != original[k]}
    return [dict(name=name, field=field, expected=wanted,
                 receiptPatch=edits(base,r),contextPatch=edits(case_context(base),c),
                 attested=att, observed=decide("v2",P["domain"],r,c,attested=att)[field])
            for name,r,c,att,field,wanted in control_inputs()]


# Labels and the scope of this comparison follow the output linked from #14.
# Each rule is omitted in our own pure reader, never in a shipping verifier.
RULES = {
    "s2_evaluator":"evaluator", "s2_target":"target", "s3_evidence":"evidence",
    "s3_deliverable":"deliverable", "s3_window":"PASS window",
    "s4_criteria":"criteria required", "s5_validUntil":"validity ordering",
    "s5_deadline":"deadline ordering", "s6_independence":"party disclosure",
    "s7_unspecified":"PASS disclosure", "b_chain":"chain binding",
    "b_targetContract":"targetContract binding", "b_subjectId":"subjectId binding",
    "b_deliverableHash":"deliverableHash binding", "b_criteriaHash":"criteriaHash binding",
    "f_now_before_observed":"observation start", "f_first_seen":"first seen",
    "f_expired":"exclusive expiry", "p_independence":"disclosure gate",
    "i_conflict":"record conflict", "i_consumed":"consume once",
}


def sensitivity(doc):
    """Compare the printed rule labels on the reader and its supplemental probes."""
    inputs = []
    for row in doc["vectors"]:
        r, c, name = row["receipt"], row["context"], row["id"]
        inputs.append((name, r, c))
        if "alternativePolicyOutcome" in row["expected"]:
            inputs.append((name+".alternate", r, dict(c,policy={"requireIndependentForAction":True})))
        for patch in c.get("replayAttempts", []):
            ctx = case_context(r)
            key = patch["change"]
            ctx["expected"+key[0].upper()+key[1:]] = patch["value"]
            inputs.append((name+"."+key,r,ctx))
        if name == "V07":
            inputs.append((name+".afterDeadline", r, dict(c,now=r["reviewDeadline"]+1)))
        if name == "V11":
            pair = row["expected"]["pairedReceipt"]
            inputs.append((name+".paired", pair["receipt"], dict(c, **pair["expected"]["contextPatch"])))
    outcomes = {}
    for label, exc in RULES.items():
        def changed(r, c, att=None):
            args = ("v2",doc["domain"],r,c)
            plain = decide(*args,attested=att)
            modified = decide(*args,attested=att,omit=exc)
            return [k for k in (*FIELDS, "recordConflict") if plain[k] != modified[k]]
        original = {key:fields for key,r,c in inputs if (fields:=changed(r,c))}
        probes = {name:fields for name,r,c,att,flag,_ in control_inputs()
                  if flag in (fields:=changed(r,c,att))}
        outcomes[label] = {"rule":exc,"original":original,"additional":probes}
    return outcomes

def witness_sheet():
    """Reusable model inputs for the ten rule labels without a source witness."""
    names = {
        "f_expired":"expiry exclusive", "f_now_before_observed":"one second early",
        "s2_evaluator":"zero evaluator","s2_target":"zero target",
        "s3_deliverable":"empty deliverable","s3_evidence":"empty evidence PASS",
        "s3_window":"validUntil zero PASS","s5_deadline":"reviewDeadline equals start",
        "s5_validUntil":"non-PASS zero-length window","s7_unspecified":"PASS unspecified",
    }
    rows = {}
    for key, title in names.items():
        [(name,r,c,att,field,expect)] = [data for data in control_inputs() if data[0]==title]
        correct = decide("v2",P["domain"],r,c,attested=att)
        alternate = decide("v2",P["domain"],r,c,attested=att,omit=RULES[key])
        ab.require(correct[field] == expect and alternate[field] != expect, "witness "+key)
        rows[key] = {"name":name,"receipt":r,"context":c,
                     "field":field,"expected":expect,"withoutRule":alternate[field]}
    return {"domain":P["domain"], "source":"pair/v2.json receipt.message",
            "scope":"Unsigned model inputs. Implicit signer equals evaluator. Disclosure gate only.",
            "cases":rows}


def package(blob):
    v, doc, spec = read_vector_data(blob)
    domain = doc["domain"]
    rows = doc["vectors"]
    got = {}
    strict = {}
    table = {}
    for line in spec.splitlines():
        m = re.match(r"^\| (V\d\d(?:, V\d\d)*) \| .(0x[a-f0-9]{16})", line)
        if m:
            for key in m[1].split(", "):
                ab.require(key not in table,"duplicated digest prefix")
                table[key] = m[2]
    for row in rows:
        name = row["id"]
        r, c = row["receipt"], row["context"]
        actual = decide(v,domain,r,c,retained=got.get("V01"))
        # Compute first. Read expected fields only here.
        diff = [k for k in FIELDS if actual[k] != row["expected"][k]
                or type(actual[k]) is not type(row["expected"][k])]
        ab.require(not diff, name+" mismatch "+str(diff))
        if v == "v2":
            ab.require(actual["recordConflict"] == (row["expected"].get("recordResult",{}).get("error") == "AttemptConflict"),
                       "stored record conflict "+name)
        got[name] = actual
        ab.require(actual["digest"].startswith(table[name]), name+" printed prefix")
        other = decide(v,domain,r,c,attested=False,retained=got.get("V01"))
        if other != actual:
            strict[name] = other
    ab.require(set(got)==set(table), "digest table coverage")
    extras = {}
    for row in rows:
        name = row["id"]
        r,c,e = row["receipt"],row["context"],row["expected"]
        if "alternativePolicyOutcome" in e:
            alt = e["alternativePolicyOutcome"]
            other = decide(v,domain,r,dict(c,policy=alt["policy"]))
            for key in ("disposition","actionAllowed","countsAsIndependentQualitySignal"):
                if key in alt:
                    ab.require(alt[key] == other[key],name+" alt "+key)
            ab.require(other["effectiveReasonCode"]=="INDEPENDENCE_REQUIRED", name+" reason")
            extras[name+"-strictDisclosure"] = other["disposition"]
        if name=="V07":
            for inc in (0,1):
                t = r["reviewDeadline"]+inc
                actual = decide(v,domain,r,dict(c,now=t))
                ab.require(actual["disposition"]=="HOLD", "review deadline")
                extras[name+"-deadline+"+str(inc)]=actual["disposition"]
        if name=="V10":
            for patch in c["replayAttempts"]:
                k = patch["change"]
                context = case_context(r)
                if v=="v1":
                    context.pop("expectedCriteriaHash",None)
                context["expected"+k[0].upper()+k[1:]] = patch["value"]
                x=decide(v,domain,r,context)
                ab.require(x["disposition"]=="REJECT" and not x["bindingValid"],"V10 "+k)
                extras["rebind-"+k]=x["disposition"]
    result = {"version":v,"sha256":hashlib.sha256(blob).hexdigest(),
              "projectionFields":list(FIELDS),"addressDisclosureProjection":got,
              "additionalAttestationRequiredButAbsent":strict,
              "printedDigestPrefixes":table, "supplemental":extras}
    if v=="v2":
        other = rows[10]
        pair = other["expected"]["pairedReceipt"]
        ctx = dict(other["context"],**pair["expected"]["contextPatch"])
        ab.require(pair["receipt"]==rows[0]["receipt"],"paired receipt mismatch")
        projection=decide(v,domain,pair["receipt"],ctx)
        ab.require(all(projection[k]==val for k,val in pair["expected"].items()
                       if k!="contextPatch"), "V11 paired fields")
        strict_pair=decide(v,domain,pair["receipt"],ctx,attested=False)
        result["pairedV11"]={"tableProjection":projection,"missingAttestation":strict_pair,
                             "sameAsV01":projection==got["V01"]}
        for index in [3,6]:
            x=rows[index]
            c=dict(x["context"], expectedCriteriaHash=rows[0]["receipt"]["criteriaHash"])
            obs=decide(v,domain,x["receipt"],c)
            ab.require(obs["disposition"]=="REJECT" and x["receipt"]["escalationURI"],
                       "wrong criteria treatment")
            extras[x["id"]+"-requireCriteriaA"] = obs["disposition"]
        for t,want in ((1798023479,"UNKNOWN"),(1798023480,"PASS"),(1798024199,"PASS"),
                       (1798024200,"STALE"),(1798024201,"STALE")):
            x=rows[0]
            y=decide(v,domain,x["receipt"],dict(x["context"],now=t),attested=True)
            ab.require(y["effectiveVerdict"]==want,"time boundary")
            extras["V01-at-"+str(t)] = [y[k] for k in ("effectiveVerdict","effectiveReasonCode","disposition")]
        result["sensitivity"]=sensitivity(doc)
        missing = {k for k,row in result["sensitivity"].items() if not row["original"]}
        ab.require(len(missing) == 10 and len(RULES) == 21, "source sensitivity changed")
        # Each selected witness changes the actual asserted field, not just a diagnostic.
        result["extraWitnesses"] = {k:next(iter(result["sensitivity"][k]["additional"]))
                                    for k in sorted(missing)}
        ab.require(result["extraWitnesses"] == {k:t["name"] for k,t in witness_sheet()["cases"].items()},
                   "source witness labels")
        ab.require(all(row["additional"] for row in result["sensitivity"].values()),
                   "unobserved local rule")
    return result


def run():
    cases = make_controls()
    ab.require(all(x["observed"]==x["expected"] for x in cases),"supplemental controls")
    return {"policy":P["id"],"clock":P["now"],
            "synthetic":{v:compare_policy(v) for v in ab.VERSIONS},"controls":cases}


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("archive",type=Path,nargs="?")
    parser.add_argument("--print-only",action="store_true")
    parser.add_argument("--witnesses",action="store_true")
    args=parser.parse_args()
    if args.witnesses and args.archive:
        parser.error("choose an archive or --witnesses")
    result=package(args.archive.read_bytes()) if args.archive else witness_sheet() if args.witnesses else run()
    target="source-"+result["version"] if args.archive else "witnesses" if args.witnesses else "consumer"
    if args.print_only:
        print(encoded(result).decode(),end="")
    else:
        ab.require(encoded(result)==(ROOT/"results"/(target+".json")).read_bytes(),
                   "replay differs: "+target)
        print("MATCH",target)
