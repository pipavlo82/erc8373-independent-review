# ERC-8342 · Two matching transfers, three attribution outcomes

**Pavlo Tvardovskyi (@pipavlo82) · 23 December 2026**

The same token payment transaction covers 10 units in every trial. Depending on the commitment evidence, the two invoices can account for 10, 0 or 5 of those units. All three outcomes agree with [Javier Mateos’s reply](https://ethereum-magicians.org/t/28547/15) to [my question](https://ethereum-magicians.org/t/28547/14).

I tested the draft [ethereum/ERCs #2418](https://github.com/ethereum/ERCs/pull/2418) at [019499d61c558404c0251a00b7c1901a9b8e5ff6](https://github.com/ethereum/ERCs/blob/019499d61c558404c0251a00b7c1901a9b8e5ff6/ERCS/erc-8342.md#4-binding-to-the-payment-transaction). The author had posted his expectations before this run. Both readers in this package are part of this one comparison.

## Results

Two distinct signed invoices, A and B, each call for 5 units from the same payer to the same issuer. One synthetic ERC-20 transaction T contains matching transfers at zero-based receipt positions 7 and 8. Neither transfer carries an invoice hash. I restored the same local snapshot after T for each trial.

| Trial | Submissions in chain order | Events recorded | Invoice attribution | Unused positions |
| --- | --- | ---: | --- | --- |
| **distinct** | A → 7, B → 8 | 2 | A → 7, B → 8 | none |
| **missing** | Both indices omitted | 0 | neither | 7, 8 |
| **collision** | A → 7, B → 7 | 2 | A → 7 only | 8 |
| reverse | B → 7, A → 7 | 2 | B → 7 only | 8 |
| swapped | A → 8, B → 7 | 2 | A → 8, B → 7 | none |
| zero | A → 0, B → 8 | 2 | B → 8 only | 7 |
| rpc | A → 8, B → 9 | 2 | A → 8 only | 7 |
| reissue | A → 7, B → 7, B2 → 8 | 3 | A → 7 and revised B → 8 | none |

**What the registrar did.** Both calls citing 7 produced events, and both references were retrievable from storage. Section 3.2 leaves payment verification to the reader. Under §5 steps 5–6, the earlier commitment takes priority for the same transfer, registrar, issuer and recipient in this setup. Reversing the two transactions in one block changed the winner. Reversing the order of the captured rows in a file preserved it. Neither reader reassigned a claim to the unused transfer.

**Missing evidence.** Omission fails at the ABI boundary. The Python client could not construct either call without the required integer. No transaction was submitted for this row. The two transfers still matched. A separate call with index 0 was recorded and pointed to a marker event. Zero is a real position.

**Index convention.** T follows another transaction with one log in the same block. Its two transfers occupy receipt positions 7 and 8 but have JSON-RPC block log numbers 8 and 9. Passing those numbers unchanged makes the first reference land on the other matching transfer. Position 9 lies outside T. This makes a useful interoperability check because one incorrect reference still matches the amount and parties.

**Correction.** A simulated call to register the same B digest and recipient again at 8 returned `InvoiceAlreadyCommitted`. In a separate snapshot I signed B with a new nonce, keeping all other invoice fields fixed. That produced a new digest B2. Its commitment to 8 succeeded and the original B still pointed to 7. B2 is a revision of the same example. This experiment makes no claim about fiscal supersession or invoice numbering.

My earlier counts of 1, 2 and 0 described possible complete one-to-one pairings without a priority rule. This draft asks which references a verifier can actually credit. Two possible pairings do not supply a missing index. Zero complete pairings can still leave one invoice credited.

## Replay from the ZIP

From the extracted directory with Python 3.12 and Node.js 22 on PATH, run

```sh
python -B reproduce.py
```

This offline command verifies the checksums, runs 16 reader tests, recalculates eight trials and compares the complete Python and Node.js outputs against the saved JSON. The Python reader checks projected commitment fields and scans in chain order. The Node.js reader reads the raw indexed topics and ABI words and searches the other events for an earlier reference. Neither uses the other reader’s results to decide attribution.

- [Protocol](PROTOCOL.md) and [ordered inputs](plan.json)
- [Capture](data/capture.json) with raw payment logs, signed synthetic invoices, event words and decoded fields
- [Python](data/python.json) and [Node.js](data/node.json) results
- [Rebuild instructions](evm/README.md) for the three typed signatures, 15 event projections, seven additional checks and fresh local EVM trials
- [Upstream baseline](data/upstream.txt) with 11 passing Foundry tests, counted separately

## Evidence limits

This is a synthetic Mode B test of the token-payment binding rules in §§4–5. The issuer identity is assumed, invoice lines are empty, and the registrar history is complete within each trial. The default replay starts from captured data. Verifying typed signatures and regenerating the local chain are separate steps. The fixture uses disposable local test accounts and public test nonces. No live payments, production keys, third-party invoice data or real identity verification are involved. Mode A, native ETH, split payments, cross-registrar reconciliation, payment-side invoice hashes and full ERC conformance are outside scope.
