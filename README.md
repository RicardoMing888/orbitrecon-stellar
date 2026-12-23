# OrbitRecon — Stellar payout reconciliation for messy finance sheets

Finance teams pay people on Stellar, then reconcile by hand in Excel. The sheet
is messy (Chinese/English headers, `1,250.00`, `$980.50`, negative rows), memos
get forgotten, amounts arrive short, and duplicates slip through. OrbitRecon
takes the expected-payout sheet you already have, compares it with Stellar
payments, and produces an Excel reconciliation workbook plus an exception list
a human can act on.

**Read-only by design.** OrbitRecon never holds keys, never signs, never moves
funds. It only reads payment data.

## How to run (one command, zero dependencies, Python 3.10+ stdlib only)

```bash
python3 app.py
```

Offline demo: reads `samples/expected_messy.csv` (messy Chinese headers) and
`samples/payments_horizon_like.json` (Horizon-shaped **demo** data — fake tx
hashes, not live Stellar), writes to `output/`:

- `reconciliation.xlsx` — Reconciliation / Exceptions / Summary sheets
- `reconciliation.csv`, `exceptions.csv`, `summary.json` (with evidence SHA-256)

Tests: `python3 -m unittest discover -s tests -v` (5 tests).

## Matching logic

1. Exact memo/reference match first.
2. Fallback: destination address + asset (handles forgotten memos).
3. Classifies every row: `MATCHED`, `UNDERPAID`, `OVERPAID`, `MISSING`,
   `ASSET_MISMATCH`, `ADDRESS_MISMATCH`; flags `POSSIBLE_DUPLICATE`,
   `UNMATCHED_PAYMENT`, and input errors (e.g. negative amounts are blocked).
4. Amounts are `Decimal`, never floats. Evidence hash seals the result set.

## Stellar integration — live testnet evidence

- **Implemented:** read-only Horizon fetch of an account's payments
  (`--horizon-account G... --network testnet|mainnet`), parsed into the same
  reconciliation pipeline. No account, key, or fee needed to read Horizon.
- **Verified on Stellar testnet (2026-12-24):** source account
  `GA4ZNMBVYFZ4U6YCHYPLGWW4TDMOSBAFJK7PO6J74YWYOVCGCBI5L7NP` funded free via
  Friendbot (test XLM, no monetary value), 4 memo payments sent and reconciled
  back from Horizon: MATCHED 4 / MISSING 1 (deliberate), evidence SHA-256
  `ab0675526a79156673345aa2e328bc7998ac0ab8acc11c78f1768d602f0ae857`.
  Tx hashes (verify at https://stellar.expert/explorer/testnet):
  - PAY-001 12.5 XLM `35a5ab93f3ee1480861dfd63667af8984e635ee568f578c5ed1c9f7b85b55eb8`
  - PAY-002 4 XLM `aee4739e3acc2b63607689ca620272a2edabbcc6eb38b1b61ba98b7aa468c780`
  - PAY-003 3 XLM `5bdedf375184a5e76677a68ecd7efea01fca5322776b29e8cdab2d2c4e334807`
  - PAY-004 2 XLM `87017b204504bb15ad7febdbf7a47baf18196d533cedefbfa25828978bc0b637`
- Reproduce: `python3 app.py --expected samples/expected_testnet.csv
  --horizon-account GA4ZNMBVYFZ4U6YCHYPLGWW4TDMOSBAFJK7PO6J74YWYOVCGCBI5L7NP
  --network testnet --out output-testnet`
- The offline demo sample (`samples/payments_horizon_like.json`) remains
  clearly labelled demo data with fake hashes; the testnet run above is real.

## Who it is for

Small teams, NGOs, marketplaces and freelancers who pay many people in XLM/USDC
on Stellar and close the books in Excel — especially teams whose source sheets
are not clean English CSVs.

## AI disclosure

Built with AI assistance (code, tests, docs) during the hackathon window;
design, scope and final review are human. No part of this README claims a live
deployment that does not exist.
