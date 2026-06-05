"""
test_advanced.py — Audit approfondi des cas limites pour les tests caches du hackathon.
"""
import sys
sys.path.insert(0, r'c:\Users\LBS-PC\Desktop\Hackaton')
from fraud_detection import detect_fraud

ok = 0
ko = 0


def check(desc, condition, note=''):
    global ok, ko
    if condition:
        print(f'  PASS  {desc}')
        ok += 1
    else:
        print(f'  FAIL  {desc}  {note}')
        ko += 1


def tx(tid, uid, amount, country='FR', currency='EUR', merchant='Shop',
        card=True, ts='2026-01-01T10:00:00+00:00'):
    return {
        'transaction_id': tid,
        'timestamp': ts,
        'user_id': uid,
        'amount': str(amount),
        'currency': currency,
        'merchant': merchant,
        'country': country,
        'card_present': card,
    }


# ==========================================================================
print('--- Plancher structurel ---')
# ==========================================================================

# user_id manquant + Amazon + carte presente
r = detect_fraud([{**tx('T', None, 500, merchant='Amazon'), 'user_id': None}])
check('user_id=None + Amazon + card=True => suspect', r[0]['is_suspicious'] is True)

# montant manquant + Amazon
r = detect_fraud([{**tx('T', 'U1', 100, merchant='Amazon'), 'amount': None}])
check('amount=None + Amazon => suspect', r[0]['is_suspicious'] is True)

# Doublon ID + Amazon + carte
r = detect_fraud([tx('DUP', 'U1', 100, merchant='Amazon'), tx('DUP', 'U1', 100, merchant='Amazon')])
check('Doublon ID + Amazon => 2e est suspect', r[1]['is_suspicious'] is True)

# Montant zero + trusted
r = detect_fraud([tx('Z', 'U1', 0, merchant='Amazon')])
check('Montant 0 + Amazon => suspect', r[0]['is_suspicious'] is True)

# Montant negatif + carte presente
r = detect_fraud([tx('NEG', 'U1', -50)])
check('Montant negatif => suspect', r[0]['is_suspicious'] is True)

# ==========================================================================
print('--- Historique len=1 ---')
# ==========================================================================

r = detect_fraud([
    tx('H1', 'ALICE', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('H2', 'ALICE', 1000, ts='2026-01-02T10:00:00+00:00'),
])
check('Historique x10 => score > 0', r[1]['fraud_score'] > 0)

r = detect_fraud([
    tx('H1', 'BOB', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('H2', 'BOB', 5000, ts='2026-01-02T10:00:00+00:00'),
])
check('Historique x50 => score >= 0.25', r[1]['fraud_score'] >= 0.25)

r = detect_fraud([
    tx('H1', 'CARL', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('H2', 'CARL', 700, ts='2026-01-02T10:00:00+00:00'),
])
check('Historique x7 (< seuil x8) => pas suspect', r[1]['is_suspicious'] is False)

# ==========================================================================
print('--- Historique len>=3 ---')
# ==========================================================================

r = detect_fraud([
    tx('H1', 'DAN', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('H2', 'DAN', 110, ts='2026-01-02T10:00:00+00:00'),
    tx('H3', 'DAN', 95, ts='2026-01-03T10:00:00+00:00'),
    tx('H4', 'DAN', 5000, ts='2026-01-04T10:00:00+00:00'),
])
check('3 historiques puis x50 => suspect', r[3]['is_suspicious'] is True)

r = detect_fraud([
    tx('H1', 'EVA', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('H2', 'EVA', 110, ts='2026-01-02T10:00:00+00:00'),
    tx('H3', 'EVA', 95, ts='2026-01-03T10:00:00+00:00'),
    tx('H4', 'EVA', 130, ts='2026-01-04T10:00:00+00:00'),
])
check('3 historiques + montant normal => pas suspect', r[3]['is_suspicious'] is False)

# ==========================================================================
print('--- Voyage geographique ---')
# ==========================================================================

# Voyage impossible : FR -> JP en 30 min
r = detect_fraud([
    tx('G1', 'GHOST', 100, country='FR', ts='2026-01-01T10:00:00+00:00'),
    tx('G2', 'GHOST', 1000, country='JP', currency='JPY', card=False, ts='2026-01-01T10:30:00+00:00'),
])
check('FR->JP en 30min => suspect', r[1]['is_suspicious'] is True)

# Voyage rapide mais pas impossible : FR -> DE en 1h (~850 km/h > 500)
r = detect_fraud([
    tx('R1', 'FLYER', 100, country='FR', ts='2026-01-01T08:00:00+00:00'),
    tx('R2', 'FLYER', 200, country='DE', currency='EUR', ts='2026-01-01T09:00:00+00:00'),
])
check('FR->DE en 1h => score > 0 (voyage rapide)', r[1]['fraud_score'] > 0)

# Voyage lent : FR -> GB en 4h (~112 km/h, train normal)
r = detect_fraud([
    tx('S1', 'TRAIN', 100, country='FR', ts='2026-01-01T08:00:00+00:00'),
    tx('S2', 'TRAIN', 150, country='GB', currency='GBP', ts='2026-01-01T12:00:00+00:00'),
])
check('FR->GB en 4h (train) => score faible', r[1]['fraud_score'] < 0.3)

# Meme pays pas de flag geo
r = detect_fraud([
    tx('C1', 'LOCAL', 100, country='FR', ts='2026-01-01T10:00:00+00:00'),
    tx('C2', 'LOCAL', 150, country='FR', ts='2026-01-01T10:30:00+00:00'),
])
check('Meme pays FR -> FR => pas de flag geo', r[1]['fraud_score'] == 0.0)

# ==========================================================================
print('--- Frequence suspecte ---')
# ==========================================================================

# 5 transactions en 5 min
burst = [
    tx(f'F{i}', 'BURST', 50, ts=f'2026-01-01T10:0{i}:00+00:00')
    for i in range(5)
]
r = detect_fraud(burst)
check('5 tx en 5min => au moins 1 suspect', any(x['is_suspicious'] for x in r))
check('5 tx en 5min => score croissant F1->F5', r[4]['fraud_score'] >= r[0]['fraud_score'])

# ==========================================================================
print('--- Pays a risque eleve ---')
# ==========================================================================

r = detect_fraud([tx('KP1', 'U1', 100, country='KP')])
check('Pays KP => score > normal', r[0]['fraud_score'] > 0)

r = detect_fraud([tx('KP2', 'U1', 5000, country='KP', card=False)])
check('KP + CNP + 5000 =\u003e tres suspect', r[0]['fraud_score'] > 0.6)

# ==========================================================================
print('--- Faux positifs ---')
# ==========================================================================

# Client riche toujours au meme montant
vip = [
    tx(f'VIP{i}', 'VIP', 10000, ts=f'2026-01-{10+i}T10:00:00+00:00')
    for i in range(6)
]
r = detect_fraud(vip)
check('VIP 10000 EUR regulier => 0 faux positifs', sum(x['is_suspicious'] for x in r) == 0)

# Transactions normales diverses (montants similaires, pays stable)
normals = [
    tx('N1', 'NORM', 120, ts='2026-01-01T10:00:00+00:00'),
    tx('N2', 'NORM', 130, ts='2026-01-02T10:00:00+00:00'),
    tx('N3', 'NORM', 115, ts='2026-01-03T10:00:00+00:00'),
    tx('N4', 'NORM', 125, ts='2026-01-04T10:00:00+00:00'),
]
r = detect_fraud(normals)
check('Transactions normales regulieres => 0 faux positifs', sum(x['is_suspicious'] for x in r) == 0)

# ==========================================================================
print('--- Robustesse types ---')
# ==========================================================================

# Amounts de types differents
r = detect_fraud([
    {**tx('INT', 'U1', 0), 'amount': 150},        # int
    {**tx('FLT', 'U2', 0), 'amount': 150.0},       # float
    {**tx('SCI', 'U3', 0), 'amount': '1.5e2'},     # science notation
    {**tx('STR', 'U4', 0), 'amount': '150.00'},    # string
])
check('Amounts int/float/sci/str -> 0 suspect (tous 150)', sum(x['is_suspicious'] for x in r) == 0)

# Ordre conserve
txs = [tx(f'ORD{i}', f'U{i}', 100+i) for i in range(8)]
r = detect_fraud(txs)
check('Ordre de sortie respecte', all(r[i]['transaction_id'] == f'ORD{i}' for i in range(8)))

# Score toujours dans [0,1]
extreme_txs = [
    {**tx('EX1', None, None, country='KP', card=False, merchant=''), 'amount': None, 'user_id': None},
    tx('EX2', 'U1', -99999, country='KP', card=False),
    tx('EX3', 'U1', 999999, country='RU', card=False),
]
r = detect_fraud(extreme_txs)
check('Scores extremes dans [0,1]', all(0.0 <= x['fraud_score'] <= 1.0 for x in r))

# ==========================================================================
print(f'\n=== {ok} PASS / {ko} FAIL ===')
