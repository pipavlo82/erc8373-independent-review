# MEERISE Quick check · two readings of 100%

Pavlo Tvardovskyi (@pipavlo82) · 1 January 2027 · AI-assisted replay with Codex

**A pair of matching rounded figures can hide a change in either direction.** In Lesotho, the share of electricity generated from renewable sources rose in 2020 and fell in 2021. All three Quick check responses to `100` agree on the match, displayed number, rounding basis and warning.

| Year | Published value (%) | Display at zero decimals | Change from previous year (percentage points) |
|---|---:|---:|---:|
| [2019](data/boundary/LSO2019R.response.json) | 99.8651296536631 | 100 | — |
| [2020](data/boundary/LSO2020R.response.json) | 99.878396707357 | 100 | +0.0132670536939 |
| [2021](data/quick/L0.response.json) | 99.7862526718416 | 100 | −0.0921440355154 |

This tests a consumer of the [public API](https://meerise.com/check-a-claim.php?api=1). The warning worked. The possible error is in a downstream summary that equates matching display values with “unchanged”. The guide already advises using the observed figures for changes.

## Run the regression offline

From this directory, with Python 3.10 or newer and its standard library, run

```sh
python -B pairs.py
```

[The test](pairs.py) selects all observations that display as 100%, pairs consecutive years within the same country and indicator, and checks the results against [25 saved pairs](results/pairs.json). Every pair includes both input paths and both response hashes. The comparison uses the full decimal strings before rounding a change. With the same unit, definition and snapshot, subtract the earlier observation from the later one. Record a missing observation as undetermined. A change of unit, series, geography or release requires a separate comparison policy.

| Displayed values | Increased | Decreased | Equal as published |
|---|---:|---:|---:|
| Both 100%, consecutive years | 8 | 4 | 13 |
| Of those, both rounded up with the same warning | 6 | 4 | 0 |

Two other increases went from a rounded 100 to an exact source value of 100. The 13 equal pairs all had published values of 100 in both years. No missing calendar year was bridged. These pairs overlap and were selected for their display value. The counts do not estimate the frequency of errors in ordinary use.

## Reproduce all recorded checks

With Python 3.12 and Node.js 22, run

```sh
python -B code/check.py
```

The command checks the manifest, rederives the selected fields from the saved observations using Decimal, checks the World Bank rows and runs a second implementation using JavaScript BigInt. It checks all 25 pair deltas and the recorded RVR results, packet contents, commitments and local signatures. It works without network access, private keys or project checkouts.

[Request table](MEERISE.csv) · [Summary](results/summary.json) · [Evidence checks](results/independent.json) · [File hashes](SHA256SUMS)

### Sampling and scope

The [initial plan](data/plan.json) covered ten public Quick check requests, including variants of the same observation at different declared precisions. After inspecting the snapshot I selected [all 35 country, indicator and year combinations](data/boundary/plan.json) that round to 100% at zero decimal places. Three requests were identical to earlier captures, so I reused those responses and obtained 32 more. The 42 distinct API requests were made on 1 January 2027 between 18:13:48 and 18:29:40 UTC. This is a frozen API study. I did not test the live page rendering, commission a review or create a tracked job.

| Percentage series | Observations | Rounded to 100 from below, warning present | Published 100, no warning |
|---|---:|---:|---:|
| Internet use, IT.NET.USER.ZS | 1,139 | 14 | 15 |
| Renewable electricity output, EG.ELC.RNEW.ZS | 611 | 3 | 3 |
| Both | 1,750 | 17 | 18 |

The displayed-100 subset spans nine countries. The snapshot supplies the 1,750 observations. Only the 35 selected observations were queried with `100` for this comparison. The separate ten-request sample also includes lower displayed values, mismatches and a missing observation. `exact` means equality to the source as published. The precision of the underlying measurement is unknown.

For Denmark, I would cite the [2024 indicator](data/quick/DR.response.json) as “The ITU estimate for internet use in Denmark was 99.8% of the population in 2024 (World Bank WDI).” The reference period is the preceding three months. For Lesotho the denominator is electricity generated. A claim about total energy consumption would require a different indicator.

### Three separate predicates

| Predicate | Verified | Refuted | Insufficient evidence |
|---|---:|---:|---:|
| Selected response fields agree with an offline calculation | 42 | 0 | 0 |
| The submitted number agrees at its declared precision | 39 | 2 | 1 |
| The submitted number equals the published value | 19 | 22 | 1 |

For [Lesotho in 2021](data/quick/L2.response.json), the same number supplied as `100.00` differs from the two-decimal result of `99.79`. [Bhutan](data/quick/B2.response.json) has 100 in the published source. For [Lesotho 2022](data/quick/U0.response.json) the missing-data report is itself reproducible, while the two numeric predicates remain undetermined. The 25 pair comparisons are a separate consumer regression and are excluded from the 126 single-request predicates.

### What each layer checked

- **Semantic ABI.** The local mapping explicitly declares a record, a number at a given precision or a literal numeric equality, with country, indicator, year, unit, definition and snapshot. It produced 100 compatible, 24 contradicted and two insufficient-evidence assessments. Controls include changes to the denominator, source, year, warning and human approval. No general natural-language understanding is assumed.
- **RVR v0.** Both Python and TypeScript produced the same 126 structured bundles and replay results under the generic SHA256_EQUALS profile. `REPRODUCED` includes the 24 refutations and two unavailable-value findings. Withholding a payload previously committed as present gave `CANNOT_RECOMPUTE`. Comparing the 24 unequal cases against hypothetical perfect-match bundles gave `DIVERGED`.
- **ReceiptOS Verify v2.** The local verifier checked 124 signed packets, including the report of missing evidence. The two absent numeric artifacts ran through the RVR adapter alone. Different scopes, countries, signatures and attachments were rejected by the corresponding checks.
- **ReceiptOS System.** A local lab recorded one synthetic operation per response. Each binds the input, source hashes and saved results. The original run used a local worker and a local Witness v2 model. All 42 produced `VERIFIED_SCOPED` for the recorded effect and `NONE` for execution authority. The saved negative controls include changing the effect bytes. The [portable verifier](code/offline.mjs) checks the 42 supplied capsules including three signatures per case, plus the 124 Verify signatures. The capsule checks cover recorded evidence. They do not repeat the original worker execution, observe production infrastructure or demonstrate independent operation of the signing roles.

The same operator controlled the test keys. The raw HTTP responses were unsigned. Local signing records what was captured and processed. It cannot attest the HTTP origin independently or imply that MEERISE approved our interpretation. The WDI comparison uses the same upstream series as MEERISE. No independent measurement of electricity or internet use is claimed.

### Optional public runtime replay

[Runtime pins](data/runtime.json) list the exact public files. To repeat the public engines, prepare these two checkouts below one directory called RUNTIME. Preserve the original LF bytes and install the Verify dependencies with its lockfile. The published results used Python 3.12.10, Node 22.15.0 and Bun 1.3.14.

- `RUNTIME/core` at [ReceiptOS Verify e142bc7](https://github.com/pipavlo82/receiptos-verify/tree/e142bc7b4275ef1d7addd1d23e3de8d04d682229). The four tested Semantic ABI sources match [d15c666](https://github.com/trustless-ai/semantic-abi/tree/d15c666dfccff17f7350fe97d2fc7b71cb2cbaee).
- `RUNTIME/standalone-rvr` at [RVR a6c6ca9](https://github.com/pipavlo82/recomputable-verification-receipts/tree/a6c6ca9008407c3c703f1a6b3fab544e42c17d93). The eight shared files match the copy vendored by Verify. The TypeScript driver preserves the function bodies and adds a local entry point to a disposable copy.

```sh
python -B code/check.py --native RUNTIME --bun bun
```

The public package includes the recorded outputs and offline checks. It omits the private lab environment, private keys and website files. The original local experiment is preserved separately. The [public System page](https://re4ctor.com/receiptos-system) displays a different fixed example.

### Evidence and attribution

- [Original question](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8219884841), [Pico’s Lesotho observation](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8248806779), [MEERISE follow-up](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8285780299) and [Pico’s follow-up](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8287864822). Credit to biz2fix and piiiico for the original cases and distinction between reported and measurement precision.
- [MEERISE snapshot](https://meerise.com/check-a-claim.php?snapshot=ea0bb7c2ca5cfe6ada450f9f7123548f036b031402e241821a153121e72b607f) · [captured bytes](data/snapshot.json) · [catalog coverage extract](data/catalog.json). The collection contains the unchanged data snapshot and response bodies, plus our plans, metadata, extracted coverage and calculations. The two batches of responses are in [quick](data/quick) and [boundary](data/boundary). Additional outputs are in [results/extra](results/extra).
- World Bank, World Development Indicators. [Initial URLs](data/retrieved.json), [missing observation](data/retrieved-2022.json) and [batch URLs](data/boundary/wdi.json) include hashes of the captured WDI responses. Series credits are International Energy Agency, IEA Energy Statistics Data Browser, and International Telecommunication Union, World Telecommunication/ICT Indicators Database. The full snapshot also includes a population series credited to UN Population Division, national statistical offices, Eurostat and UN Statistics Division.
- The MEERISE catalog identifies the WDI observations as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We selected, compared, rounded and calculated changes from the published observations. Third-party material retains its original attribution and terms. The repository's CC0 dedication applies to our original review contributions. No endorsement is implied.
