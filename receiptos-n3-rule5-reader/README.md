# ReceiptOS N3 Rule 5 reader

This standalone Python reader implements the five checks in the [draft 2 packet](../nosai-kvrm-receiptos-n3-rule5-draft2/README.md). It adapts the local observer I used in the [December review](https://github.com/pipavlo82/erc8373-independent-review/pull/1#issuecomment-8191957954) for the five-path interface proposed in [TSUNAGI #69](https://github.com/ogasurfproject-jpg/tsunagi/issues/69#issuecomment-8308418998).

This is a separate implementation by the ReceiptOS author. The cases and expected records were known before this version was written. The reader uses no code from the two packet readers and loads no expected answers. All six cases are synthetic variations of one receipt. Results concern the draft’s record format and stopping rules. They establish no real-world decision or selector result.

## Run

Use Python 3.10 or newer, with only the standard library. From the repository root, on a POSIX shell:

```sh
python3 -IB receiptos-n3-rule5-reader/check.py
p=nosai-kvrm-receiptos-n3-rule5-draft2/inputs/F
python3 -IB receiptos-n3-rule5-reader/read_n3.py \
  "$p/claim.json" "$p/config.json" "$p/evidence.json" "$p/receipt.json" "$p/registry.json"
```

The arguments are the five paths in the order shown. The reader uses their contents and ignores their names. It writes compact, sorted, ASCII JSON to stdout with no trailing newline.

| Exit | Meaning |
| --- | --- |
| 0 | A draft 2 record was produced, including a refutation or an undecided finding |
| 3 | A descriptor’s length or digest differs from a supplied file. The output is a transfer report, so request a clean copy |
| 2 | Invocation, I/O, malformed input or unsupported representation error. No record |

The profile covers the published fixture family. Registry bytes are checked for transfer integrity only. Claim, descriptor, receipt and configuration objects use UTF-8. When parsed, duplicate members and unsupported numbers are refused. The supported numbers are integers within the safe range and finite plain decimal fractions that round-trip to the same compact spelling in Python. Exponents, integral floats and alternate spellings such as `0.60` are outside the profile. This is a record reader for these fixtures, with no general schema-validation or runtime-execution claim.

## What the flags mean

Once the transfer, configuration pin and receipt identity checks succeed, the reader removes only the top-level `config_digest` in `runtime_config`. It compares the full remaining object to the pinned configuration and independently compares the stored digest to the digest of the remaining object. It always records both answers.

| Cases | Embedded equals pinned | Stored digest equals recomputed | Outcome |
| --- | --- | --- | --- |
| C | true | true | NOT_DECIDED / DRAFT_SCOPE_ENDED |
| D, H | false | true | REFUTED / CONFIG_BINDING_MISMATCH |
| E, G | false | false | REFUTED / CONFIG_BINDING_MISMATCH |
| F | true | false | REFUTED / CONFIG_BINDING_MISMATCH |

The six cases all reach rule 5. The local tests also cover earlier stops with the original A/B inputs, the same receipt under three evidence and claim combinations, six isolated transfer mismatches, a whitespace-only change to the pinned bytes, a nested member called `config_digest`, duplicate names and ambiguous number forms. Checks run on temporary copies. The [frozen A/B inputs](../nosai-kvrm-receiptos-n3-review-20261227/packet) and the [C–H corpus](https://github.com/pipavlo82/erc8373-independent-review/tree/5e3d8de1e859d4ae569e54f4d9efb75c183c2a87/nosai-kvrm-receiptos-n3-rule5-draft2) are read only.

## Reproduce the board score

Set `TSUNAGI` to a checkout of [the board tools](https://github.com/ogasurfproject-jpg/tsunagi/tree/c77ec2c915ef0b0566b530b775142d6bc104e285/tools/n3_rule5_draft2). Run from this repository’s root.

```sh
work=$(mktemp -d)
python3 -IB "$TSUNAGI/tools/tsunagi/n3_corpus_test.py" --batch "$work/in.json"
python3 -IB "$TSUNAGI/tools/tsunagi/adapters/record_files_batch.py" \
  "$work/in.json" "$work/out.json" -- python3 -IB receiptos-n3-rule5-reader/read_n3.py
python3 -IB "$TSUNAGI/tools/tsunagi/n3_corpus_test.py" --score "$work/out.json"
```

Tested with corpus `nosai-kvrm-n3-rule5-draft2-5e3d8de1`, SHA-256 `dc0f87f0eb6217cb8bdc144bf916cb6ac93176a6304d432b2e5e2fc1e7ccce7c`. The local result was 6 of 6. The board compares each record byte for byte and requires exit 0.

Credit to Toshikatsu Oga for the draft 2 packet and board integration, NFAI (@fed8eb-arch) for case F, and Robert Price for the original KVRM fixtures. This directory contains code and documentation under [CC0-1.0](../LICENSE.md). The original fixture licences remain in the source directories.
