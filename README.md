# WhitelistCurator — Independent Audit

A second pass over the [WhitelistCurator](https://etherscan.io/address/0xcb0b0531e86a9ac36fa865ca8e3dbccf047fda91)
depositor set, built on top of [mikeyrambo/WhitelistCurator-Early-Analysis](https://github.com/mikeyrambo/WhitelistCurator-Early-Analysis).

That repo shipped first, published its data CC0, and stated its limitations honestly — including
that no funding-source or external-wallet analysis was applied. This one picks up exactly there:
four additional detectors, a per-row verdict on all three of its published lists, and the full
exclusion sets behind them.

This is an audit, not a competing list. It deliberately does not publish its own ranked roster of
"good" addresses — deciding who deserves the allowlist is the contract author's call, not a
third party's. What it publishes is the machinery: what to subtract, and why.

**Snapshot:** 2026-08-18, hour 25 of the contract. 15,680 addresses, 22k+ deposits.

---

## Headline

Running the additional detectors over the already-published lists:

| Published list | Rows | Flagged, near-conclusive tier |
|---|---:|---:|
| `early_core_full` | 1,000 | **789 (78.9%)** |
| `early_core_soft_clean` — the *cleaned* list | 490 | **309 (63.1%)** |
| `whales_100` | 510 | **456 (89.4%)** |

The whale list is the one worth looking at first. **404 of its 510 rows sit between 90 and 100 ETH** —
a single farm that spreads its amounts in 0.1 ETH steps (95.2, 95.3, 95.4 … 100.1) so that no two
wallets are byte-identical. It defeats a same-value check by construction, and it defeats a
same-second check because the deposits are spread across hours.

Per-row verdicts for every address in all three lists: [`data/audit_of_early_analysis.csv`](data/audit_of_early_analysis.csv).

---

## Detectors

Two tiers, published separately and never merged into one number. A single flat "sybil score" is
what makes a list impossible to argue with, and arguing with it is the point.

### Tier A — near-conclusive

| Detector | Flagged | Rule |
|---|---:|---|
| Identical amount | 7,542 | ≥50 addresses share a byte-identical high-water mark. 2,030 wallets sent exactly 0.45 ETH; 1,001 sent exactly 14.0. |
| Staggered band | 5,582 | ≥25 addresses within ±1.5% of each other, ≤3 deposits each. Catches the farms that vary amounts specifically to beat the check above. |
| Scripted gas | 808 | A round hardcoded `gasLimit`. `estimateGas` returns 114,501 or 83,967 — it never returns 90,000. Largest group: 124 addresses sharing `gasLimit 91,600` and a 0.1 gwei tip exactly. Coverage is partial (1,797 addresses profiled), so this is a floor. |

**Union: 10,677 addresses (68.1%). Clean remainder: 5,003.**

### Tier B — suggestive, not exclusion-grade

| Detector | Flagged | Adds beyond Tier A |
|---|---:|---:|
| Co-block burst | 6,241 | 2,102 |

Five or more addresses whose *first* deposit lands in the same block within 2% of each other. This
is the same-second idea from the upstream repo, tightened with amount similarity — on Ethereum every
transaction in a block shares one timestamp, so "same second" and "same block" are the same thing.

It is deliberately **not** folded into the headline exclusion. Inspecting what it uniquely catches:
one-shot deposits of 0.10–0.12 ETH during hours running 1,900 deposits each. That is also what
ordinary retail piling in at the minimum looks like. Use it as a sort key or a review queue, not as
a verdict.

**Union with Tier A: 12,778 (81.5%). Clean remainder: 2,901.**

---

## What the upstream repo caught that this one missed

Credit where it is due: the same-second signal found a farm this analysis had walked straight past.
Ten wallets at 2.194 / 2.216 / 2.249 / 2.275 / 2.284 ETH — obviously coordinated, and invisible to
a staggered-band check that carried a 5 ETH floor. The floor was set to protect the small-amount
long tail and was simply too high. It is now 0.5 ETH with a tighter ±1.5% window, and those wallets
are flagged.

That correction is why this repo exists in this shape rather than as a competing list.

---

## Two findings the address lists do not show

**1. "The capital was really held" does not survive a two-minute round trip.**

The contract's NatSpec makes one capital claim: *every high-water mark on this list was real balance
at the moment it was recorded.* The EOA gate does block atomic flash-loan composition. It does not
block renting.

| Time | Amount | Movement |
|---|---:|---|
| 12:01:23 | 11.7939 | arrives from an exchange hot wallet |
| 12:01:59 | 11.7900 | **deposit recorded**, refunded same transaction |
| 12:03:35 | 11.7940 | sent straight back to an exchange deposit address |

`0x46eafae9f77c91d6b77b7b88aaa3469f7caa0cef` held that balance for **132 seconds** and currently
holds 0.0028 ETH. It ran the same pattern earlier with 6.37 ETH.

**The counter-example matters just as much.** The 786 ETH deposit cited in the original thread,
`0x2fe4093c894749e596f458764c377bf4f1337b58`, also shows a near-empty wallet today — but its funding
came from `WrappedTokenGatewayV3`, Aave's WETH gateway. That was its own supplied capital, withdrawn
and returned, not borrowed from a venue. Identical balance signature, opposite meaning. **A low
balance alone is not evidence of anything**, which is why no address is excluded on that basis here.

**2. Almost nobody returns.**

| Distinct hours present | Addresses |
|---:|---:|
| 1 | 15,303 |
| 2 | 339 |
| 3 | 29 |
| 4 or more | 9 |

97.6% of the field deposited in exactly one hour and never came back. Of 15,680 addresses, **38**
have shown up in three or more distinct hours. If the intent is to reward people who kept showing up
rather than people who arrived once with size, that cohort is small enough to inspect by hand.

A related misreading is widespread: credit telescopes (`delta = new high-water − old`), so climbing
0.5 → 2.6 ETH across 22 transactions earns exactly what a single 2.6 ETH transaction earns. One
address spent 120 deposits inside one hour for zero additional weight.

---

## Files

| File | Rows | What it is |
|---|---:|---|
| `data/audit_of_early_analysis.csv` | 2,000 | per-row verdict on all three upstream lists |
| `data/excluded_identical_amount.csv` | 7,542 | Tier A exclusion set |
| `data/excluded_staggered_band.csv` | 5,582 | Tier A exclusion set |
| `data/excluded_scripted_gas.csv` | 808 | Tier A exclusion set |
| `data/flagged_co_block_burst_tier_b.csv` | 6,241 | Tier B, review queue — not an exclusion |
| `data/earliest_entrants.csv` | 1,000 | Tier A removed, ranked by first-seen hour, carrying entry multiplier |
| `data/summary.json` | — | every count on this page |

Exclusions are published in full. An exclusion nobody can check is an assertion.

Subtract the Tier A sets from any list — the upstream one, your own, whatever you index yourself —
and you get the same result this analysis would give you, without having to trust it.

---

## Limitations

- **Gas coverage is partial.** 1,797 of 15,680 addresses profiled. The 808 figure is a floor.
- **No detector proves common ownership.** Identical amounts and shared hardcoded gas make
  coordination overwhelmingly likely. They are not signatures. The only on-chain proof of a link is
  a bridge order that names both sides in one event, and that is not applied at scale here.
- **Clean is not human.** A patient farm that varies amounts, uses a real wallet UI, and funds from
  independent sources passes every check in this repo.
- **Snapshot, not final.** The contract can settle any hour after 24. Every number moves.

## Reproduce

```
python3 verify.py            # pulls Deposited logs, rebuilds every table above
```

Most public RPCs refuse `eth_getLogs`; `rpc.flashbots.net` serves it. Balance lookups dominate the
runtime — cache them.

## License

CC0, same as upstream. Take it, fork it, argue with it.
