# Two rounded 100s can hide a change

**MEERISE Quick check · Open Evidence Lab [#352](https://github.com/probityai/agent-evidence-vectors/issues/352#issuecomment-8285780299) · 1 January 2027**

In Lesotho, renewable electricity's share of generation rose in 2020 and fell in 2021. Each year a request for `100` matched at zero decimal places. Even the rounding warning was identical across the three responses.

| WDI year | Published share | Whole-percent display | Direction |
|---|---:|---:|---|
| [2019](study/data/boundary/LSO2019R.response.json) | 99.8651296536631% | 100% | Baseline |
| [2020](study/data/boundary/LSO2020R.response.json) | 99.878396707357% | 100% | Up |
| [2021](study/data/quick/L0.response.json) | 99.7862526718416% | 100% | Down |

**Proposed consumer regression.** Compare the decimal strings in `result.observed` before rounding the change. Keep the country, indicator, unit, definition and snapshot fixed. For an adjacent-year comparison require consecutive years and both observations. Use Bhutan 2020–2021 as an equal-value control and Lesotho 2021–2022 as a missing-value control.

The API passed the warning check. Across the [frozen snapshot](https://meerise.com/check-a-claim.php?snapshot=ea0bb7c2ca5cfe6ada450f9f7123548f036b031402e241821a153121e72b607f), all 17 rounded-up observations carried a warning and all 18 published 100s had none. These 35 observations form 25 consecutive-year pairs. **Eight increased, four decreased and 13 were equal at published precision.** This is a selected group of point estimates.

## Replay

[Download the ZIP](MEERISE-Quick-Check-20270101.zip) · [SHA-256](MEERISE-Quick-Check-20270101.zip.sha256) · [Methods and attribution](study/README.md) · [Pair records](study/results/pairs.json) · [42 requests](study/MEERISE.csv)

Run the first command inside the extracted folder or [study](study). It needs only Python 3.10+. The second checks the full evidence package with Python 3.12 and Node.js 22.

```sh
python -B pairs.py
python -B code/check.py
```

The recorded Semantic ABI, ReceiptOS and RVR checks cover individual API requests. The new pair test runs separately on the preserved responses. Local signatures bind our records. The public Quick check responses are unsigned and carry no human decision.

Pavlo Tvardovskyi (@pipavlo82) with Codex. Data from MEERISE and World Bank WDI (IEA, ITU). [Sources, scope and terms](study/README.md#evidence-and-attribution).
