# ERC-8342 · Mode B comparison

Pavlo Tvardovskyi (@pipavlo82) · 23 December 2026

## Question

How many transfers match the payment terms? Separately, which invoice can claim which transfer under [PR 2418, §§3–5](https://github.com/ethereum/ERCs/blob/019499d61c558404c0251a00b7c1901a9b8e5ff6/ERCS/erc-8342.md#5-verification-procedure)?

[The original question](https://ethereum-magicians.org/t/28547/14) counted possible one-to-one pairings. This run evaluates actual references under the draft. [Javier’s expectations](https://ethereum-magicians.org/t/28547/15) were public before testing.

## Fixed inputs

Use one local chain, one registrar, one synthetic ERC-20 token and one successful transaction T. Two distinct invoices A and B name the same payer (recipient), payee (issuer), token and amount of 5 base units. T has seven unrelated logs before two matching transfers at receipt positions 7 and 8. An earlier transaction in the same block emits one log so the RPC log numbers differ. Neither transfer carries an invoice hash. Each trial starts from the same state after T. Use complete event histories within each trial.

## Three comparisons

| Trial | Evidence | Expected attribution |
| --- | --- | --- |
| distinct | A points to 7 and B points to 8 | A and B |
| missing | neither invoice has an index | neither |
| collision | A points to 7 before B points to 7 | A only, position 8 stays free |

Count the two matching transfers independently of these outcomes. For missing evidence, try to encode the call without a required integer. Do not submit a default value. Absence of an index is distinct from the integer zero.

## Controls

Reverse the order of the two commitments to 7, keeping T and both invoices fixed. Order events by their chain positions even when input rows are shuffled. Also test swapped valid references, a real zero that names an unrelated log, and the block-wide numbers used as local positions. Record any difference between registrar storage and invoice attribution. Test the suggested correction separately at the registrar with a fresh signature and nonce on the same B, without changing its original record.

## Evaluation

Use a Python reader and an independently coded Node.js calculation on the captured evidence. Compare per-invoice results, chosen positions, unmatched positions and transfer counts. For the EVM replay, validate the signed synthetic invoices against both the draft hashing library and off-chain typed-data encoding. Read the emitted events and stored records back from the unmodified registrar. Any discrepancy must be reported by trial and field.

Only the two-invoice comparison and these controls are in scope. We assume the synthetic issuer identity. No real payments, legal identity checks, fiscal conclusions, split payments, native ETH, Mode A or payment-side invoice hashes. The follow-up with a new nonce tests the registry and binding only. It does not decide accounting treatment or establish a second business invoice.
