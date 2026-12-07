# Parser Admission Analysis

## Scope and attribution

The observations below come from the Foundry 1.7.1 VM JSON cheatcodes used by `test/erc8004-request-binding/RequestBindingVectors.t.sol` and the test-only `CombinedProfileCheck` helper. The production `src/` tree contains no JSON request-payload parser. The reference validator accepts typed Solidity arguments; this replay does not establish how any off-chain production validator parses JSON. Do not attribute Foundry VM behavior to production.

## Direct Foundry 1.7.1 results

The isolated probe passed and reported: `vm.parseJsonUint` accepted both JSON number `1` and JSON string `"1"`; it rejected `1.0`, `1e0`, `true`, `-1`, and `null`. A malformed object was rejected by `parseJsonKeys`. The combined-v0 text requires an unsigned-integer field, so accepting a JSON string is a local test-harness/type-reading discrepancy. JSON strings and JSON numbers have different JSON types. This is not evidence about a production validator.

Top-level repeated `agentId` names were accepted by Foundry parsing and the last value was returned. Identical duplicates returned `1`; conflicting duplicates returned the second value `2`. An escaped spelling (`\u0061gentId`) decoded to the same key; the last value was returned, while the harness raw substring counter saw only one literal `"agentId"`. Thus the source raw-count duplicate gate rejects ordinary textual duplicates but misses escaped decoded duplicates.

With one top-level `agentId: 1` and two nested `agentId` members, a root-path parse returned the top-level `1`; the harness raw counter counted all three occurrences and rejected. A repeated optional `note` key was accepted by `parseJsonKeys` and is not covered by the required-name raw-count gate.

## Normative requirement versus hardening

- **Typed required fields:** combined-v0 says `agentId`, `chainId`, and `validator` are required typed values. JSON string `"1"` is not an unsigned-integer JSON value. The helper's coercion is a test-harness implementation defect against that typed intent. The combined-v0 profile is experimental; this does not amend ERC-8004.
- **Ordinary duplicate required root members:** the combined-v0 controls explicitly expect a parse failure for duplicate `agentId`. The Foundry parser itself is last-wins; the harness raw counter enforces the profile reading for ordinary spelling.
- **Escaped duplicate root names:** after JSON escape decoding, both spellings identify the same member name. The profile's duplicate-required-key rule should be applied to decoded names; the current raw substring implementation misses this case. A production parser policy is not established here.
- **Nested duplicate names:** the required profile fields are root request properties. Treating nested extension names as duplicates of root properties is not established by the text; the source raw count over-rejects this shape. A profile-wide duplicate rejection policy for every object would be an additional hardening rule and must be specified explicitly.
- **Optional duplicate names:** no combined-v0 rule establishes a required disposition. Rejecting all duplicates is a parser-hardening proposal; first-wins or last-wins behavior must not silently be treated as a normative ERC requirement.
- **First-wins versus last-wins:** independent Python and Node standard parsers in the prior baseline both used last-wins. A first-wins parser in the prior comparison was a model only. Foundry 1.7.1 also returned the last value. Agreement among these parsers does not settle the normative duplicate-key policy.

## Minimized examples

```json
{"agentId":"1","chainId":31337,"validator":"0x90F79bf6EB2c4f870365E785982E1f101E93b906"}
```

```json
{"agentId":1,"agentId":2,"chainId":31337,"validator":"0x90F79bf6EB2c4f870365E785982E1f101E93b906"}
```

```json
{"agentId":1,"\u0061gentId":2,"chainId":31337,"validator":"0x90F79bf6EB2c4f870365E785982E1f101E93b906"}
```

```json
{"agentId":1,"extra":{"agentId":2,"agentId":3},"chainId":31337,"validator":"0x90F79bf6EB2c4f870365E785982E1f101E93b906"}
```

## Evidence

See `parser/FOUNDRY_171_PARSER_PROBE.log`, `parser/FOUNDRY_171_PARSER_PROBE_EXPANDED.log`, `parser/DUPLICATE_JSON_PARSER_COMPARISON.json`, `parser/PARSER_VARIANTS.json`, and the Python/Node result files. One initial generated probe failed Solidity compilation because the source-generation step emitted literal newline markers; that failed log is retained separately and is not counted as parser evidence.
