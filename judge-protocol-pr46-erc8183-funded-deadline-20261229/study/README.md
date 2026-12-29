# Judge Protocol #46 · What does a full refund tell us?

**The client recovered the entire budget in every history. The job record still depended on the order of the calls.** On all ten targets, the first successful call at the funding deadline determined whether the final state was `Rejected` or `Expired`. An observer who sees only the balances cannot distinguish them. The [updated ERC reference](#4-the-author-updated-the-reference-during-this-review) resolves the ordering difference in all seven time comparisons.

[Reviewed PR](https://github.com/vijaygopalbalasa/judge-protocol/pull/46) · [Reviewed commit](https://github.com/vijaygopalbalasa/judge-protocol/tree/a67d73a4892abdaf87a5087b0a74ae90080bf720) · [Published matrix](https://github.com/vijaygopalbalasa/judge-protocol/blob/a67d73a4892abdaf87a5087b0a74ae90080bf720/docs/conformance-matrix.md) · [Original observation by achemperety](https://github.com/ethereum/ERCs/pull/2439#issuecomment-8185608123)

Independent review by Pavlo Tvardovskyi · 29 December 2026 · Local EVM measurements

## 1. Which call closed the job?

We created one synthetic `Funded` job per target and restored the same funded snapshot before each order. E denotes that job’s `expiredAt`. The client claimed the refund, and the evaluator issued the rejection. Both calls in a history used the same timestamp. We recorded success, status and three token balance changes after **each** call.

| Timestamp | Rejection first | Refund claim first | Pairs with different terminal states |
| --- | --- | --- | --- |
| E − 1 second | Rejected | Claim fails, then rejected | 0/10 |
| E | Rejected | Expired | 10/10 |
| E + 1 second | Rejected | Expired | 10/10 |

In all 60 histories, exactly one call succeeded. Relative to the funded snapshot, the client gained 1,000,000 raw units, the provider received zero and the escrow lost 1,000,000. These are balance changes. Other jobs can already hold funds in an escrow. We observed no second payout in these histories.

[60 original histories and 6 control histories](results/orders.csv) · [Order pairs](results/pairs.csv) · [Observer](checks/observe.sol.inc)

The observer uses the project's target adapters, job getters and funding fixtures. It adds an independent order comparison and balance checks. This is a non-blind reproduction. It does not establish what happened in any actual customer job.

## 2. How the matrix compares

Both local Forge versions reproduced all **570 cells** of the [published table](evidence/upstream-table.md), including the reported reasons. The 411 passes, 132 differences and 27 inapplicable cells cover 30 draft checks, 19 optional hook checks and eight proposals per target. Only 29 checks contribute to the mandatory count. A difference on a proposed rule does not count against that draft score.

| Target | Mandatory draft checks | Deadline proposals |
| --- | ---: | ---: |
| Published reference | 25/29 | 3/8 |
| Circle, Arc testnet | 25/29 | 3/8 |
| ArcBounty, Arc mainnet | 25/29 | 3/8 |
| G2 Jobs, Arc mainnet | 28/29 | 5/8 |
| Virtuals V3, Base | 22/29 | 4/8 |
| BNB Chain, BSC | 28/29 | 4/8 |
| Reference proposed in #2144 | 29/29 | 3/8 |
| Narrowed #2144 | 26/29 | 3/8 |
| Base contracts at 142e669 | 23/29 | 4/8 |
| Reference proposed in #2439 at ba3ec88 | 25/29 | 7/8 |

[Per-target results](results/by-target.csv) · [Cell-by-cell comparison](results/matrix.csv) · [Captured fields](evidence/observations.json)

The eighth proposal checks rejection of a **Funded** job at E. The [test](https://github.com/vijaygopalbalasa/judge-protocol/blob/a67d73a4892abdaf87a5087b0a74ae90080bf720/contracts/test/conformance/ERC8183Conformance.sol#L540-L552) first requires that rejection succeed at E − 1, then checks for a revert at E. The paired histories above add the second call and examine actual state and balances. The deadline for a submitted job, `settleBy`, is a separate question.

## 3. One change to the reference fixture

We compared the vendored contract with [the Solidity block in ERCs #2439](https://github.com/ethereum/ERCs/blob/ba3ec88fc267618bbb06c9b055c230bd56bdf1bd/ERCS/erc-8183.md). Its differences were the attribution header and the contract name. For a local control we applied the [proposed timing condition](checks/guard.py) to that fixture only.

* At E − 1, rejection still closed the job in both orders.
* At E and E + 1, the client refund closed the job as `Expired` in both orders. A refused first rejection left the job `Funded` and the balances unchanged until the refund.
* The reference went from **7/8 to 8/8** on the proposed rules. The other 56 cells were unchanged, including all 30 draft checks and 19 optional hook checks. The mandatory score stayed at 25/29.

[All 57 comparisons](results/reference-change.csv) · [Earlier 100-unit reference cases](evidence/previous-reference.csv)

The six original and six modified histories agree with our earlier, separate 100-unit reference run on call success, terminal status and the recipient of the full budget. We compared the outcomes across budget sizes. We did not compare token amounts as if they were equal. No implementation was deployed or changed upstream.

## 4. The author updated the reference during this review

On 29 December at 14:06 UTC, [ERCs #2439 changed](https://github.com/ethereum/ERCs/pull/2439#issuecomment-8188126211). We fetched both Markdown revisions, checked their file digests and compiled the Solidity blocks extracted directly from each. The only Solidity change was the same deadline condition tested above. The text also specifies a named `settleBy(uint256)` view for contracts with a later settlement deadline. This reference uses the same deadline for both states, so the test makes no claim about that interface on other contracts.

| Reference | Proposed checks | Seconds where the two orders give different final states |
| --- | ---: | --- |
| [ba3ec88](https://github.com/ethereum/ERCs/blob/ba3ec88fc267618bbb06c9b055c230bd56bdf1bd/ERCS/erc-8183.md) | 7/8 | 4 of 7, at E through E + 3 |
| [9c6e8dd](https://github.com/ethereum/ERCs/blob/9c6e8dd3594362ca961bfdc5cb839ea4527f2f2e/ERCS/erc-8183.md) | 8/8 | 0 of 7 |

Both orders were run at every second from E − 3 to E + 3. The updated reference ended in `Rejected` before E and `Expired` from E onward. All 28 histories returned the entire budget to the client exactly once. The other 56 rule outcomes and reasons were unchanged. These runs overlap the central six cases per revision above. The 570-cell reproduction continues to describe the original PR #46 snapshot. A change to the ERC draft does not update deployed instances.

[28 histories](results/revision-orders.csv) · [Extracted results](evidence/revisions.json) · [Recompile both revisions](checks/revision.py)

## 5. Making the fork heights reproducible

The [generator](https://github.com/vijaygopalbalasa/judge-protocol/blob/a67d73a4892abdaf87a5087b0a74ae90080bf720/contracts/script/conformance-matrix.mjs#L154-L163) runs Forge first and asks for the current heights afterward. The adapters select the latest block when creating the forks. Those labels therefore do not establish the exact blocks used in the original run. We observed no matrix change when pinning the printed heights.

We first set the heights explicitly in three fixture call sites. We then tried a separate [generator patch](patches/pin-fork-heights.patch) on a fresh copy. It samples heights before the run, passes them to the fixtures and accepts explicit decimal overrides for replay. If sampling fails for one network, its targets have no RPC for that run. The height reads as unknown. A direct Forge invocation without an override retains the original behavior.

| Network | Chain | Pinned block | Fixture |
| --- | ---: | ---: | --- |
| Arc testnet | 5042002 | 79883189 | Circle |
| Arc mainnet | 5042 | 38915708 | ArcBounty and G2 Jobs |
| Base | 8453 | 76803285 | Virtuals V3 |
| BSC | 56 | 142184146 | BNB Chain |

[Block headers](evidence/block-headers.json) · [Patched generator output](evidence/pinned-table.md) · [Six pinning checks](checks/pin-check.mjs)

The generated Markdown matched the published file byte for byte on the review date, with SHA-256 `36ccf93e9f108cdf49cb773d0d8ce748fbaa590f8e216076d137dba00af471c0`. Future dates can change the first line. The patch pins block **numbers**. It does not enforce a block hash or prove archival state completeness.

The original BSC endpoint returned a header and then a missing trie node when Forge requested the historical state. We used [Alchemy's public BNB endpoint](https://www.alchemy.com/rpc/bnb) for the completed rerun after matching the header hash, timestamp and state root. The first incomplete run is excluded. The Arc fixtures replace native USDC with the project's mock. BNB uses the project's no-op hook for its core tests. Five targets are local deployments and five are local forks of four networks. The tests used public state reads and sent no public transactions.

## 6. Toolchain and scope

The [upstream CI job](https://github.com/vijaygopalbalasa/judge-protocol/actions/runs/52532321494/job/162528680508) used Node 22.24.0 and Foundry 1.11.0. We used those versions with native solc 0.8.28. The ordinary project suite had 764 passes, zero failures and 843 skips before and after the fork patch. That baseline leaves opt-in measurements disabled. The separate matrix runs explicitly enable them.

| Local check with Node 22.24.0 | Result |
| --- | --- |
| Original CLI with Foundry 1.11.0 | 38/38 |
| Patched CLI suite with Foundry 1.11.0 | 38/38 |
| Original CLI with Foundry 1.7.1 | 36/38 |
| Pinning tests | 6/6 |

On the older Forge, two CLI hook checks received a failure tagged `FOUNDRY::SKIP` where the newer version reported a skip. Switching Anvil alone did not change these outcomes. Both affected checks also failed with 1.7.1 on the parent `a217f807`. We found no evidence that #46 introduced this difference. We recommend documenting the tested version. This comparison does not establish a minimum compatible version.

[CLI and project logs](evidence/logs/) · [Evidence and replay instructions](REPLAY.md) · [Source pins](evidence/sources.json)

The target is PR #46 at `a67d73a4892abdaf87a5087b0a74ae90080bf720`. Its Git tree matches merge `d284ebf7758f7d24c06a4964983632fac64f06f6`. Later work on reputation hooks in #47 is outside this review. This report addresses the measured conformance cases only.

Judge Protocol is Vijay Gopal’s work. See the [upstream license](UPSTREAM-LICENSE.txt) and [notice](UPSTREAM-NOTICE.txt) for the upstream material and patch context.
