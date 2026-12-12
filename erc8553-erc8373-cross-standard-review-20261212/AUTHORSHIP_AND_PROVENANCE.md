# Authorship and provenance

Pavlo Tvardovskyi (@pipavlo82) prepared this independent supporting evidence using AI-assisted development. Independence here means a separately derived expectation table and local implementation with no import of the target implementations or their expected results. Pavlo is also listed on the frozen ERC-8373 proposal. This work does not claim organizational independence from every proposal author.

* ERC-8553 lists Alexandros Titonis (@alextitonis). Credit him for the two additions on PR #2347. [Post 19](https://ethereum-magicians.org/t/erc-8553-chained-winternitz-one-time-keys/30693/19) explains their intent. The normative basis is the pinned Markdown.
* ERC-8373 lists Tiago Merlini (@TMerlini), babyblueviper (@babyblueviper1), Pavlo Tvardovskyi (@pipavlo82), Matthias Hauser (@0x2kNJ), Faisal Firdani (@zexoverz). The author line was retained exactly in SOURCE_PINS.json.
* Credit Joseph Angel Lerma (Chuggie T) for the related authority non-expansion work and original leaf-0 observation. That static cross-spec observation concerns distinct BLS-bound statements under one XMSS leaf. No conflicting one-time signatures were generated here. The observation motivates separation of registration evidence from signing continuity.
* Joseph Poon (@jcp) proposed the E-SHRINCS design discussed here. No implementation or claim of equivalent cryptographic strength is imported.

## Provenance by layer

The public snapshot records both PR heads, parents, observed bases, document SHA-256 and Git blob IDs. The two unmodified draft texts retain their CC0 waivers, and the short announcement diff is derived from the same CC0 source. No forum post bodies are redistributed. Snapshot identifiers for forum observations are provenance only. The historical PQ Wallet archive is referenced by digest. No copy, private adapter, original account implementation or private correspondence is distributed here.

The five disposable ML-DSA-65 public keys and detached synthetic signatures were generated in memory with pyca/cryptography using OpenSSL 4.1.1. No secret material is included. Signatures cover the SHA-256 identifier of the precise lab object. Only synthetic multi-use keys were used. The WOTS signing tests operate exclusively on allocations and opaque response bytes. The study covers one profile of FIPS 204. It did not execute a FIPS 205 companion, an XMSS proof, an ERC-8553 one-time signature or a production account.

The local checker includes a minimal subset of Paul Miller's @noble/post-quantum 0.8.0 and @noble/hashes 2.5.0 JavaScript, with original MIT notices in vendor/node_modules/@noble. The package descriptors are minimal local ES module descriptors. No downloaded installation scripts are required. The release candidate records provenance and notices for private review. It grants no rights to unshipped software and makes no claim about future licensing, integration, author approval or production safety.

## Independence record

history/ contains the initial 103-case table, its generator, inputs and local hash record. history/parent104/DERIVATION_LOCK.json identifies the preceding 104-row scope. DERIVATION_LOCK.json identifies the targeted extension. The reported independent recovery counterexample prompted the repair. The four query times and expected outcomes were supplied before derivation. All other boundary predictions follow the pinned terminal and admission rules. No third-party reviewer identity is inferred. These hashes establish byte identities. Local timestamps are process records without external timestamp authentication. The initial input check exposed an ID spelling mismatch for sign_stale_slot before execution. The generator spelling was corrected before freezing the 103 rows. The first comparison and its activation correction are described in the review. The original table was retained. No target vector expected value was used to construct either table.
