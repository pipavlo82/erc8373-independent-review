# ERC-8183 evaluator checks with more than two recipients

An independent review by Pavlo Tvardovskyi (@pipavlo82), with AI assistance · 29 December 2026 UTC

[Judge Protocol PR #39](https://github.com/vijaygopalbalasa/judge-protocol/pull/39) · [Test patch](checks/profile-credits.patch) · [Example adapters](checks/example-credits.patch) · [Reproduce](REPRODUCE.md) · [Recorded results](evidence/summary.json)

**The provider received 970,000 units, the platform received 20,000 and the evaluator retained 10,000. The test counted only 980,000.** Six of the ten checks failed on this fully distributed 1,000,000-unit job. They all call the same [payment assertion](https://github.com/vijaygopalbalasa/judge-protocol/blob/8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4/contracts/test/evaluator/ERC8183EvaluatorProfile.sol#L116-L125). The default local JudgeEvaluator configuration passes 10/10.

## What changes the score

The assertion adds the provider’s final balance to the increase in the evaluator’s balance. That works with a zero starting balance for the provider and a fee retained at the evaluator. The [ERC-8183 draft](https://eips.ethereum.org/EIPS/eip-8183#fees) allows an optional platform fee. The [reference escrow](https://github.com/vijaygopalbalasa/judge-protocol/blob/8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4/contracts/test/conformance/reference/AgenticCommerce.sol#L239-L256) can send funds to a third address. A second example uses a synthetic evaluator that either forwards its fee immediately or holds it for later collection. Its final recipients and amounts are identical in both runs.

Each row below runs the inherited checks on one local configuration. The two zero-evaluator-fee rows skip the fee collection check. Every row also has a separate assertion of the actual distribution. All six distribution assertions passed in each run.

| Configuration | Platform fee | Evaluator fee | Original | Hook only | With declared amounts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Judge, default | 0% | 1% | 10/10 | 10/10 | 10/10 |
| Judge, both fees | 2% | 1% | 4/10 | 4/10 | 10/10 |
| Judge, platform fee only | 2% | 0% | 4/9 | 4/9 | 9/9 |
| Judge, no fees | 0% | 0% | 9/9 | 9/9 | 9/9 |
| Synthetic, deferred collection | 0% | 1% | 10/10 | 10/10 | 10/10 |
| Synthetic, immediate forwarding | 0% | 1% | 4/10 | 4/10 | 10/10 |
| **Applicable assertions** | | | **41/58** | **41/58** | **58/58** |

[Distribution data](evidence/fees.csv) · [Original](evidence/master/fees-recheck.log) · [Hook only](evidence/master/fees-default.log) · [Declared amounts](evidence/master/fees-proposed.log)

The 17 failures are repeated uses of one assumption across three configurations. The six distribution checks are counted separately, so the corresponding Forge totals are 47 passed, 17 failed and 2 skipped before the change, then 64 passed and 2 skipped with the plans. The retained and collected amounts in the CSV describe different moments. Adding them would count the same fee twice.

## Suggested change

An adapter that expects several recipients can declare the amounts in advance. The [optional hook](checks/profile-credits.patch) snapshots each listed balance after funding and before delivery. It requires a complete allocation of the budget, one entry per recipient and a provider entry. On completion it checks the exact increase at each recipient. The [example patch](checks/example-credits.patch) opts the review fixtures into that behavior. Omitting a plan preserves the existing check. The patch changes tests and adapter documentation only.

[Seven controls](evidence/master/controls.log) passed. Five invalid plans were rejected, including a one-unit shift between recipients and a different treasury with the right total. Reordering the recipients and starting with positive balances both worked.

This method requires a known fee policy, a single token and no unrelated transfers during the observation. The declared plan is an input to the test. The balance check cannot establish that the policy itself was agreed. The [fixtures](checks/ReviewFees.t.sol) verify collection separately. A smaller documentation-only alternative would state the payment assumption explicitly.

## Deadline comparison

For each of two platform rates, [the deadline fixture](checks/ReviewDates.t.sol) tests Yes and No one second before the refund opens, at opening and one second later. At and after opening it runs both call orders. All [20 observations](evidence/timing.csv) matched before and after the change on both commits.

A No at T−1 emitted `JobRejected`. At T, attempting the decision first left the job Submitted until the refund emitted `JobExpired`. The client received the same 1,000,000 units in both histories. The event and status distinguish them. These cases follow [E4](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/517) and [G4](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/525).

## Two pinned revisions

| Revision | Original project tests | With the hook alone | Local Judge | Harness |
| --- | --- | --- | --- | --- |
| [PR head 36c02963](https://github.com/vijaygopalbalasa/judge-protocol/tree/36c029632e3239602f1596df384bed2963868a0d) | [448 passed, 330 skipped](evidence/pr39/upstream-all.log) | [448 passed, 330 skipped](evidence/pr39/all-proposed.log) | 10/10 | 21/21 |
| [Merged tree 8c1fd841](https://github.com/vijaygopalbalasa/judge-protocol/tree/8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4) | [612 passed, 405 skipped](evidence/master/upstream-all.log) | [612 passed, 405 skipped](evidence/master/all-proposed.log) | 10/10 | 21/21 |

No failures in those project suites. The 31 local profile and harness passes are included in the project totals. The full test names and outcomes matched within each revision. The two revisions share the same evaluator test tree. Their fee and deadline tables reproduce byte for byte.

All executions used local Foundry tests. We did not run the Arc or Base Sepolia forks, inspect deployed balances or move funds. The results concern what the test measures. They do not establish the quality of any evaluator’s decisions.

Judge Protocol is Vijay Gopal’s work. Its code and patch context retain the [MIT license](UPSTREAM-LICENSE.txt) and [notice](UPSTREAM-NOTICE.txt). The additional Solidity fixtures carry MIT identifiers. The review is independent.
