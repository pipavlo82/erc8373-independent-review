# Minimized Counterexamples

- **Missing agent binding:** identical request bytes and hash queued under another agent; removing `agentId` from the registry key aliases the queue/status across agents. The corpus's copied-hash vectors detect this.
- **Missing request-hash binding:** two requests for one agent but distinct hashes; removing `requestHash` aliases their status. `03-distinct-hash-recovers` and the queue controls detect this.
- **Agent mismatch:** registry key has agent B while payload names agent A; removing agent equality causes `respond`.
- **Chain mismatch:** payload chain differs from current chain; removing chain equality causes `respond`.
- **Validator mismatch:** payload validator differs from the selected validator; removing validator equality causes `respond`.
- **Missing required fields:** `{"chainId":31337,"validator":"..."}` omits `agentId`; conditionally skipping equality when absent causes a response where combined-v0 requires refusal. Equivalent N3/N4 controls omit chain/validator.
- **Duplicate required root key:** `{"agentId":1,"agentId":2,...}` must parse-fail under the combined-v0 duplicate-key reading. Removing the gate allows last-wins and the test observes `respond`.
- **Escaped duplicate parser gap:** `{"agentId":1,"\u0061gentId":2,...}` decodes to the same root member name. Foundry returns last value 2, while exact-lexeme raw count sees one literal key.
- **Nested overcount:** `{"agentId":1,"extra":{"agentId":2,"agentId":3},...}` root parse yields 1; raw required-key count yields 3 and rejects.
- **Type coercion:** `{"agentId":"1",...}` is accepted by Foundry `parseJsonUint`, despite JSON string type.
- **Hash-pin survivor:** append one ASCII space to a valid vector, remove the asserted SHA-256 comparison, and the 11-test suite passes.
