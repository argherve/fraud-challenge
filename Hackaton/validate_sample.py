"""
validate_sample.py — Vérifie que detect_fraud correspond au sample_expected.json
"""
import json
import sys
import os

# Fix encoding for Windows terminals
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fraud_detection import detect_fraud, load_transactions

txs = load_transactions(os.path.join("data", "sample_transactions.csv"))
results = detect_fraud(txs)

with open(os.path.join("data", "sample_expected.json")) as f:
    expected = json.load(f)

print("=== Comparaison avec sample_expected.json ===\n")
print(f"Transactions chargées  : {len(txs)}")
print(f"Résultats générés      : {len(results)}")
print(f"Résultats attendus     : {len(expected)}\n")

# Afficher tous les résultats
print("--- Résultats complets ---")
for r in results:
    susp_str = "[SUSPECT]" if r["is_suspicious"] else "[NORMAL ]"
    print(f"  {r['transaction_id']:6s}  score={r['fraud_score']:.2f}  {susp_str}  {r['reason'][:70]}")

print("\n--- Comparaison ordre-par-ordre ---")
ok = 0
ko = 0
for i, (exp, got) in enumerate(zip(expected, results)):
    exp_tid = exp["transaction_id"]
    got_tid = got["transaction_id"]
    exp_susp = exp["is_suspicious"]
    got_susp = got["is_suspicious"]

    tid_match = "=" if exp_tid == got_tid else "!"
    susp_match = "OK" if got_susp == exp_susp else "KO"
    if got_susp == exp_susp:
        ok += 1
    else:
        ko += 1
        print(
            f"  [{i:2d}] {susp_match} tid={got_tid:6s}({tid_match}{exp_tid:6s}) "
            f"got={str(got_susp):5s} expected={str(exp_susp):5s} "
            f"score={got['fraud_score']:.2f}"
        )

print(f"\nResultat : {ok}/{ok+ko} correct ({100*ok/(ok+ko):.0f}%)")
if ko == 0:
    print("Succès ! Tous les résultats correspondent.")
