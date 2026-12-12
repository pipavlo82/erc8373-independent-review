# A limited comparison with E-SHRINCS

Read against [Joseph Poon's E-SHRINCS topic](https://ethereum-magicians.org/t/e-shrincs-ephemeral-key-post-quantum-accounts-for-ethereum/30740) and the [ERC-8553 author update](https://ethereum-magicians.org/t/erc-8553-chained-winternitz-one-time-keys/30693/19). The snapshot covered all nine posts then listed in the E-SHRINCS topic. The comparison concerns lifecycle design. Its proposals and reported implementation results have not been validated here.

| Dimension | ERC-8553 at f0061f7c | E-SHRINCS discussion |
|---|---|---|
| Authority root | Account or verifier state records a current WOTS-T key hash and index. An optional ERC-8373 announcement supplies historical evidence. | An immutable stateless leanSPHINCS root underlies the address and authorizes establishment and replacement of the rolling key. |
| Routine transition | The current key authenticates an operation and next key in the chain, verifier, account and index context. Acceptance advances state before external interaction. | A rolling WOTS+C key authenticates a transaction and installs the next ephemeral key in chain-specific state. |
| Recovery | Optional second authority starts delayed replacement. A valid use by the current key can cancel. Thirty days is a reference configuration. A replacement closes the old index. | The root can issue a stateless transaction installing a fresh rolling key. Its availability, protection and usage assumptions are separate. |
| Non-reuse | A pre-release journal, current state and exclusive use are essential. The optional reservation mechanism requires its own finality and availability policy. | The proposal describes local fresh randomness, exclusive device coordination, key erasure and recovery via root mode. A new device cannot infer the unused status of another device's ephemeral key from the chain alone. |
| Lost delivery | A signer must avoid a changed message with a spent key. The lab tests replay of identical cached bytes only. | The proposal describes resubmitting saved raw bytes or using the stateless route to install fresh state. |
| Rollback exposure | Restoring authentic old storage can restore an obsolete view. A chain reorganization cannot retract disclosed material. | Stale copies of rolling state require a policy that prevents reuse. The root route supplies a recovery option and introduces a separate root-custody dependency. |

The stateless root does not turn the rolling key into a stateless primitive. Different constructions, parameter budgets, account models and finality assumptions prohibit a shared security denominator. E-SHRINCS code execution, signature testing and consensus review were NOT_RUN.
