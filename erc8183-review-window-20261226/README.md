# ERC-8183 · Who gets paid at expiry?

[Download the replay ZIP](ERC8183-Review-Window.zip?raw=true) · [SHA-256](ERC8183-Review-Window.zip.sha256) · [Forum results](https://ethereum-magicians.org/t/erc-8183-agentic-commerce/27902/515) · [Solidity example tested](https://github.com/ethereum/ERCs/blob/a078cab5cc8e9581c15f76c091ed96eed28f02f7/ERCS/erc-8183.md#L629-L705)

In the draft’s Solidity example, reversing two calls in the same block changed who received all 100 test units. Each run started from the same `Submitted` snapshot for its policy. Both transactions landed at `block.timestamp == expiredAt`.

| Order at expiry | Client as evaluator | Contract evaluator with review window |
| --- | --- | --- |
| Payout, then refund | Provider receives 100 | Client receives 100 |
| Refund, then payout | Client receives 100 | Client receives 100 |

The example allows a refund at expiry and leaves completion open until the job changes state. With the client acting as evaluator, a silent client can leave the provider unable to trigger completion.

The second experiment kept the core unchanged. The parties chose a contract evaluator and hook before funding. After a 600-second review window, anyone could relay the agreed file and two signatures until expiry. The same signed call succeeded one second before expiry and reverted at expiry. When nobody called, all 100 units remained in escrow.

**A reason code alone cannot establish how a job was evaluated.** The client could emit the same `TIMEOUT_UNASSESSED` reason as the contract. A reputation reader should also check the evaluator and agreed policy. The reviewer attested to file identity only.

## Reproduce

Verify the ZIP against the adjacent checksum file, extract it into a fresh directory and open `ERC8183-Review-Window`. The offline `compare.html` shows the recorded outcomes. Run the following commands inside that directory.

| Command | Scope |
| --- | --- |
| `python -IB replay.py --mode inspect` | Verify the inventory, source pins and stored results with Python 3.12. |
| `python -IB replay.py` | Rebuild, run Forge, execute fresh Anvil transactions and compare all five outputs byte for byte. |

The full replay also needs Node.js, Foundry 1.7.1 and Solc 0.8.30. See `REPLAY.md` for exact tool versions and compiler paths. Use `python3` on Ubuntu.

Replayed from this ZIP on Windows and Ubuntu under WSL, with only loopback networking in the Ubuntu run. Both runs passed 37 Forge tests including 512 fuzz runs, 39 Python checks and 19 Anvil scenarios. All five result files matched byte for byte.

This is a local experiment with synthetic signers controlled by one operator. It covers the linked draft example and one experimental policy. Third-party code retains its own licenses and notices inside the archive.
