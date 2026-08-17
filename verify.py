#!/usr/bin/env python3
"""Rebuild every table in the README from chain data. No API keys, no dependencies beyond eth_utils.

    pip install eth-utils && python3 verify.py

Most public RPCs refuse eth_getLogs; flashbots serves it. The balance lookups used for the
"held vs emptied" discussion are omitted here — they are one eth_getBalance per address and
dominate runtime; nothing in the exclusion tiers depends on them.
"""
import bisect, json, math, os, time, urllib.request
from collections import Counter, defaultdict
from eth_utils import keccak

CONTRACT = "0xcB0b0531e86A9aC36Fa865cA8e3dbccF047FDA91"
RPC = "https://rpc.flashbots.net"
E = 10**18
TOPIC = "0x" + keccak(text="Deposited(address,uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint256)").hex()


def rpc(method, params, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(RPC, data=json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            r = json.load(urllib.request.urlopen(req, timeout=60))
            if "error" in r:
                raise RuntimeError(r["error"])
            return r["result"]
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def fetch_logs():
    if os.path.exists("deposited.json"):
        logs = json.load(open("deposited.json"))
        start = max(int(l["blockNumber"], 16) for l in logs) + 1
    else:
        logs, start = [], int(rpc("eth_getTransactionByHash", [
            "0x240bf1a83d08dd10ff28027f4bdd7f9c0fa7f57629a13cfaafdd6e708dcc641f"])["blockNumber"], 16)
    latest = int(rpc("eth_blockNumber", []), 16)
    b = start
    while b <= latest:
        e = min(b + 399, latest)
        logs += rpc("eth_getLogs", [{"address": CONTRACT, "fromBlock": hex(b),
                                     "toBlock": hex(e), "topics": [TOPIC]}])
        b = e + 1
        print(f"\r  {b - start:,} blocks", end="", flush=True)
    json.dump(logs, open("deposited.json", "w"))
    print(f"\r  {len(logs):,} deposits")
    return logs


logs = fetch_logs()
hw, wt, deps, first_block, first_amount, hours = {}, {}, Counter(), {}, {}, defaultdict(set)
for L in logs:
    a = "0x" + L["topics"][1][-40:]
    d = L["data"][2:]
    amount, new_weight = int(d[0:64], 16), int(d[3 * 64:4 * 64], 16)
    if new_weight >= wt.get(a, 0):
        wt[a], hw[a] = new_weight, amount
    deps[a] += 1
    hours[a].add(int(L["topics"][2], 16))
    if a not in first_block:
        first_block[a], first_amount[a] = int(L["blockNumber"], 16), amount

# Tier A
counts = Counter(hw.values())
identical = {a for a in hw if counts[hw[a]] >= 50}
ordered = sorted(hw.values())
def peers(v, frac=0.015):
    return (bisect.bisect_right(ordered, int(v * (1 + frac)))
            - bisect.bisect_left(ordered, int(v * (1 - frac))) - 1)
banded = {a for a, v in hw.items() if v >= 0.5 * E and deps[a] <= 3 and peers(v) >= 25}

# Tier B: same block AND amounts within 2%
by_block = defaultdict(list)
for a, b in first_block.items():
    by_block[b].append(a)
co_block = set()
for _b, addrs in by_block.items():
    if len(addrs) < 5:
        continue
    seq = sorted((first_amount[a], a) for a in addrs)
    i = 0
    while i < len(seq):
        j = i
        while j + 1 < len(seq) and seq[j + 1][0] <= seq[i][0] * 1.02:
            j += 1
        if j - i + 1 >= 5:
            co_block.update(a for _, a in seq[i:j + 1])
        i = j + 1

print(f"\naddresses            {len(hw):,}")
print(f"identical amount     {len(identical):,}")
print(f"staggered band       {len(banded):,}")
print(f"co-block burst       {len(co_block):,}   (tier B, adds {len(co_block - identical - banded):,})")
print(f"clean after tier A   {len(hw) - len(identical | banded):,}")
print(f"\npresence histogram   {dict(sorted(Counter(len(h) for h in hours.values()).items()))}")
print("\nscripted-gas needs one eth_getTransactionByHash per address; see the repo notes.")
