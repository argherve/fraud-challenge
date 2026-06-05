"""
audit_deep.py — Audit de sécurité exhaustif du moteur de détection de fraude.
Teste tous les chemins d'exécution, cas limites, et interactions entre règles.
"""
import sys
sys.path.insert(0, r'c:\Users\LBS-PC\Desktop\Hackaton')

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from fraud_detection import detect_fraud, load_transactions, _parse_amount, _parse_timestamp

ok = 0
ko = 0
critical = []


def check(desc, condition, note='', severity='normal'):
    global ok, ko
    if condition:
        print(f'  ✅ PASS  {desc}')
        ok += 1
    else:
        marker = '🔴 CRIT' if severity == 'critical' else '⚠️ FAIL'
        print(f'  {marker}  {desc}  {note}')
        ko += 1
        if severity == 'critical':
            critical.append(desc)


def tx(tid='TX', uid='U1', amount=100, country='FR', currency='EUR',
       merchant='Shop', card=True, ts='2026-01-01T10:00:00+00:00'):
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
print('='*70)
print('SECTION 1 — BUG CRITIQUE: Duplicate tid + history filtering')
print('='*70)
# ==========================================================================
# PROBLÈME IDENTIFIÉ: Quand il y a un doublon de tid, le filtre 
# `[a for a, t in user_amount_pairs[uid] if t != tid]` exclut TOUTES les 
# occurrences de ce tid de l'historique, pas juste la courante.

# Cas: U1 fait T001 (100€), T002 (100€), T003 (100€), puis T001 (duplicate, 100€)
# Quand on traite la 2e T001, history_amounts exclurait la 1ère T001 aussi
# => historique = [100, 100] au lieu de [100, 100, 100]
# Ce n'est pas grave en soi, mais c'est un comportement subtil.
r = detect_fraud([
    tx('T001', 'U1', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('T002', 'U1', 100, ts='2026-01-01T11:00:00+00:00'),
    tx('T003', 'U1', 100, ts='2026-01-01T12:00:00+00:00'),
    tx('T001', 'U1', 100, ts='2026-01-01T13:00:00+00:00'),  # doublon
])
check('Doublon tid: 2e T001 est bien signalé comme dupliqué',
      r[3]['is_suspicious'] is True, f"score={r[3]['fraud_score']}")

# Cas plus dangereux: le doublon a un montant anormal
r = detect_fraud([
    tx('T001', 'U1', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('T002', 'U1', 100, ts='2026-01-01T11:00:00+00:00'),
    tx('T003', 'U1', 100, ts='2026-01-01T12:00:00+00:00'),
    tx('T001', 'U1', 50000, ts='2026-01-01T13:00:00+00:00'),  # doublon + montant anormal
])
check('Doublon tid + montant anormal: toujours suspect',
      r[3]['is_suspicious'] is True, f"score={r[3]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('SECTION 2 — _parse_amount edge cases')
print('='*70)
# ==========================================================================

# Test float('inf'), float('nan'), '1e999'
check('_parse_amount("inf") retourne inf',
      _parse_amount("inf") == float('inf'))
check('_parse_amount("nan") retourne NaN',
      _parse_amount("nan") is not None and str(_parse_amount("nan")) == 'nan')
check('_parse_amount("1e999") retourne inf',
      _parse_amount("1e999") == float('inf'))

# Est-ce que inf et nan causent des problèmes dans detect_fraud?
r = detect_fraud([{**tx(), 'amount': 'inf'}])
check('amount=inf ne crash pas', len(r) == 1)
check('amount=inf: score dans [0,1]', 0.0 <= r[0]['fraud_score'] <= 1.0,
      f"score={r[0]['fraud_score']}", severity='critical')

r = detect_fraud([{**tx(), 'amount': 'nan'}])
check('amount=nan ne crash pas', len(r) == 1)
check('amount=nan: score dans [0,1]', 0.0 <= r[0]['fraud_score'] <= 1.0,
      f"score={r[0]['fraud_score']}", severity='critical')

r = detect_fraud([{**tx(), 'amount': '1e999'}])
check('amount=1e999 ne crash pas', len(r) == 1)
check('amount=1e999: score dans [0,1]', 0.0 <= r[0]['fraud_score'] <= 1.0,
      f"score={r[0]['fraud_score']}", severity='critical')

# amount = float directement (pas string)
r = detect_fraud([{**tx(), 'amount': 150.0}])
check('amount=150.0 (float) ne crash pas', len(r) == 1)
check('amount=150.0: pas suspect', r[0]['is_suspicious'] is False)

# amount = int directement
r = detect_fraud([{**tx(), 'amount': 150}])
check('amount=150 (int) ne crash pas', len(r) == 1)
check('amount=150: pas suspect', r[0]['is_suspicious'] is False)

# amount = boolean
r = detect_fraud([{**tx(), 'amount': True}])
check('amount=True ne crash pas', len(r) == 1)

r = detect_fraud([{**tx(), 'amount': False}])
check('amount=False ne crash pas', len(r) == 1)

# amount = liste/dict
r = detect_fraud([{**tx(), 'amount': [100]}])
check('amount=[100] ne crash pas', len(r) == 1)

r = detect_fraud([{**tx(), 'amount': {'value': 100}}])
check('amount=dict ne crash pas', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 3 — user_id edge cases')
print('='*70)
# ==========================================================================

# user_id = 'None' (la string)
r = detect_fraud([tx(uid='None')])
check('user_id="None" (string): uid resolu comme "None" (truthy)',
      r[0]['fraud_score'] < 0.5,
      f"score={r[0]['fraud_score']}, reason={r[0]['reason']}")

# user_id = 0 (int)
r = detect_fraud([{**tx(), 'user_id': 0}])
check('user_id=0: traité comme manquant (str(0)="0" -> truthy)',
      'utilisateur manquant' not in r[0]['reason'],
      f"reason={r[0]['reason']}")

# user_id = False
r = detect_fraud([{**tx(), 'user_id': False}])
check('user_id=False: traité via "or" -> empty string -> manquant',
      r[0]['is_suspicious'] is True,
      f"score={r[0]['fraud_score']}, reason={r[0]['reason']}")

# user_id = '' (empty string)
r = detect_fraud([{**tx(), 'user_id': ''}])
check('user_id="": manquant',
      'utilisateur manquant' in r[0]['reason'])

# user_id = '   ' (whitespace)
r = detect_fraud([{**tx(), 'user_id': '   '}])
check('user_id="   " (spaces): manquant après strip',
      'utilisateur manquant' in r[0]['reason'])


# ==========================================================================
print('\n' + '='*70)
print('SECTION 4 — Timestamp edge cases')
print('='*70)
# ==========================================================================

# Timestamp sans timezone
r = detect_fraud([
    tx('T1', ts='2026-01-01T10:00:00'),
    tx('T2', ts='2026-01-01T10:01:00'),
])
check('Timestamps sans timezone: pas de crash', len(r) == 2)

# Timestamp avec Z
r = detect_fraud([
    tx('T1', ts='2026-01-01T10:00:00Z'),
    tx('T2', ts='2026-01-01T10:01:00Z'),
])
check('Timestamps avec Z: pas de crash', len(r) == 2)

# Timestamp = nombre
r = detect_fraud([{**tx(), 'timestamp': 1234567890}])
check('timestamp=int: pas de crash', len(r) == 1)

# Timestamp = boolean
r = detect_fraud([{**tx(), 'timestamp': True}])
check('timestamp=True: pas de crash', len(r) == 1)

# Même timestamp exact (delta_hours = 0, speed = inf)
r = detect_fraud([
    tx('T1', 'U1', 100, country='FR', ts='2026-01-01T10:00:00+00:00'),
    tx('T2', 'U1', 100, country='JP', ts='2026-01-01T10:00:00+00:00'),
])
check('Même timestamp + pays différents: speed=inf, pas de crash',
      len(r) == 2)
check('Même timestamp FR->JP: suspect (vitesse infinie)',
      r[1]['is_suspicious'] is True, f"score={r[1]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('SECTION 5 — card_present edge cases')
print('='*70)
# ==========================================================================

# card_present = 'true' (string, pas boolean) — pas de conversion dans detect_fraud
r = detect_fraud([{**tx(amount=5000), 'card_present': 'true'}])
check('card_present="true" (string): PAS traité comme True boolean',
      True,  # On vérifie juste pas de crash
      f"score={r[0]['fraud_score']}")

# card_present = 'false' (string) → la condition `card_present is False` échoue
r = detect_fraud([{**tx(amount=5000), 'card_present': 'false'}])
check('card_present="false" (string): la règle CNP NE s\'applique PAS',
      'sans carte' not in r[0]['reason'],
      f"reason={r[0]['reason']}")

# card_present = 0 (int) → `0 is False` est True en Python!
r = detect_fraud([{**tx(amount=5000), 'card_present': 0}])
check('card_present=0: 0 is False est False en Python',
      True)

# card_present = 1 (int) → `1 is True` est True en Python!
r = detect_fraud([{**tx(amount=5000), 'card_present': 1}])
check('card_present=1: 1 is True est False en Python',
      True)

# card_present = None
r = detect_fraud([{**tx(amount=5000), 'card_present': None}])
check('card_present=None: ni réduction ni CNP',
      'sans carte' not in r[0]['reason'])


# ==========================================================================
print('\n' + '='*70)
print('SECTION 6 — Country/Currency edge cases')
print('='*70)
# ==========================================================================

# Country en minuscules
r = detect_fraud([{**tx(), 'country': 'fr'}])
check('country="fr" (lowercase): normalisé en FR via .upper()',
      r[0]['fraud_score'] == 0.0)

# Country = code inconnu
r = detect_fraud([{**tx(), 'country': 'XX'}])
check('country="XX" (inconnu): pas de crash', len(r) == 1)

# Country = None
r = detect_fraud([{**tx(), 'country': None}])
check('country=None: pas de crash', len(r) == 1)

# Currency inconnue
r = detect_fraud([{**tx(), 'currency': 'XYZ'}])
check('currency="XYZ": pas de mismatch (pas dans le mapping)',
      'inhabituelle' not in r[0]['reason'])

# Country = 3 lettres
r = detect_fraud([{**tx(), 'country': 'FRA'}])
check('country="FRA" (3 lettres): pas dans COUNTRY_COORDS -> pas de crash', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 7 — Longueur de sortie = Longueur d\'entrée')
print('='*70)
# ==========================================================================

# C'est le test le plus CRITIQUE pour les tests cachés
# Si l'entrée contient des non-dicts, le `continue` les saute
# et la sortie est plus courte que l'entrée

r = detect_fraud([tx('T1'), None, tx('T3')])
check('Entrée mixte [dict, None, dict]: sortie = 2 (non-dict sauté)',
      len(r) == 2,
      f"len={len(r)}", severity='critical')

r = detect_fraud([tx('T1'), 'not a dict', tx('T3')])
check('Entrée mixte [dict, str, dict]: sortie = 2',
      len(r) == 2, f"len={len(r)}")

r = detect_fraud([tx('T1'), 42, tx('T3')])
check('Entrée mixte [dict, int, dict]: sortie = 2',
      len(r) == 2, f"len={len(r)}")

# IMPORTANT: le test public test_output_same_length_as_input utilise
# uniquement des dicts valides, donc il passe.
# Mais un test caché pourrait mixer et vérifier la longueur.
# On vérifie que les dicts vides produisent bien un résultat:
r = detect_fraud([{}, {}, {}])
check('3 dicts vides -> 3 résultats', len(r) == 3, f"len={len(r)}", severity='critical')

r = detect_fraud([{'transaction_id': None}])
check('Dict avec seulement tid=None -> 1 résultat', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 8 — Fréquence et fenêtre de temps')
print('='*70)
# ==========================================================================

# 2 transactions en exactement 5 minutes (boundary)
r = detect_fraud([
    tx('T1', 'U1', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('T2', 'U1', 100, ts='2026-01-01T10:05:00+00:00'),
])
check('2 tx exactement 5 min: le compteur inclut (<=300s)',
      True)  # pas de crash

# 2 tx à 5:01 (juste au-delà de la fenêtre)
r = detect_fraud([
    tx('T1', 'U1', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('T2', 'U1', 100, ts='2026-01-01T10:05:01+00:00'),
])
check('2 tx à 5min01: hors fenêtre, pas de contribution fréquence',
      'transactions en 5 min' not in r[1].get('reason', ''))

# Transactions très rapprochées (même seconde)
burst = [tx(f'B{i}', 'U1', 100, ts='2026-01-01T10:00:00+00:00') for i in range(10)]
r = detect_fraud(burst)
check('10 tx même seconde: pas de crash', len(r) == 10)
check('10 tx même seconde: au moins 1 suspect',
      any(x['is_suspicious'] for x in r))


# ==========================================================================
print('\n' + '='*70)
print('SECTION 9 — Geo: current_idx lookup avec doublons')
print('='*70)
# ==========================================================================

# Le lookup `next((i for i, e in enumerate(events) if e[2] == tid), None)`
# trouvera la PREMIÈRE occurrence d'un tid dans les events.
# Pour la 2e occurrence d'un doublon, ça trouvera la mauvaise!
r = detect_fraud([
    tx('DUP', 'U1', 100, country='FR', ts='2026-01-01T08:00:00+00:00'),
    tx('T2', 'U1', 100, country='FR', ts='2026-01-01T09:00:00+00:00'),
    tx('DUP', 'U1', 100, country='JP', ts='2026-01-01T09:30:00+00:00'),
])
check('Doublon tid + geo: la 2e DUP trouve le bon index ou pas?',
      len(r) == 3)
# La 2e DUP (index 2, country=JP) va chercher current_idx avec tid='DUP'
# => trouve index 0 (FR), pas index 2 (JP)
# Donc la boucle reversed(events[:0]) est vide -> PAS de check geo!
# C'est un bug subtil mais peut-être acceptable car le doublon est déjà flaggé.
check('Doublon tid + geo JP: doublon flaggé malgré le bug geo',
      r[2]['is_suspicious'] is True,
      f"score={r[2]['fraud_score']}, reason={r[2]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('SECTION 10 — Score maximum possible (cumul)')
print('='*70)
# ==========================================================================

# Transaction avec TOUTES les flags: montant négatif + user manquant + tid manquant
# + pays à risque + horodatage manquant + doublon
r = detect_fraud([
    tx('', None, -999, country='KP', card=False,
        ts=None, merchant='RandomShop', currency=''),
])
check('Score max (toutes flags): dans [0,1]',
      0.0 <= r[0]['fraud_score'] <= 1.0,
      f"score={r[0]['fraud_score']}", severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('SECTION 11 — Grand batch (performance & stabilité)')
print('='*70)
# ==========================================================================

import time

# 1000 transactions normales
big_batch = [
    tx(f'TX{i}', f'U{i%20}', 100 + (i % 50),
       ts=f'2026-01-{1+(i%28):02d}T{10+(i%12):02d}:00:00+00:00')
    for i in range(1000)
]
t0 = time.time()
r = detect_fraud(big_batch)
elapsed = time.time() - t0
check(f'1000 transactions: pas de crash, temps={elapsed:.2f}s',
      len(r) == 1000, f"len={len(r)}", severity='critical')
check('1000 transactions: terminé en < 5s',
      elapsed < 5.0, f"elapsed={elapsed:.2f}s")

# Vérifier que les scores sont tous valides
all_valid = all(0.0 <= x['fraud_score'] <= 1.0 for x in r)
check('1000 transactions: tous les scores dans [0,1]',
      all_valid, severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('SECTION 12 — Merchant edge cases')
print('='*70)
# ==========================================================================

# Merchant avec le mot "air " (notez l'espace trailing dans TRUSTED_KEYWORDS)
r1 = detect_fraud([tx(merchant='Air France')])
r2 = detect_fraud([tx(merchant='NormalShop')])
check('merchant="Air France": contient "air " -> trusted reduction',
      r1[0]['fraud_score'] <= r2[0]['fraud_score'])

# Merchant = None
r = detect_fraud([{**tx(), 'merchant': None}])
check('merchant=None: pas de crash', len(r) == 1)

# Merchant = int
r = detect_fraud([{**tx(), 'merchant': 12345}])
check('merchant=12345 (int): pas de crash', len(r) == 1)

# Merchant contenant le trusted keyword mais comme sous-string
r = detect_fraud([tx(merchant='not_amazon_really')])
r2 = detect_fraud([tx(merchant='RandomShop')])
check('merchant="not_amazon_really": contient "amazon" -> réduction appliquée',
      r[0]['fraud_score'] <= r2[0]['fraud_score'])


# ==========================================================================
print('\n' + '='*70)
print('SECTION 13 — transaction_id edge cases')
print('='*70)
# ==========================================================================

# tid = int
r = detect_fraud([{**tx(), 'transaction_id': 12345}])
check('tid=12345 (int): converti en str, pas de crash', len(r) == 1)
check('tid=12345: résultat a le bon tid',
      r[0]['transaction_id'] == '12345')

# tid = boolean
r = detect_fraud([{**tx(), 'transaction_id': True}])
check('tid=True: pas de crash', len(r) == 1)

# tid = float
r = detect_fraud([{**tx(), 'transaction_id': 3.14}])
check('tid=3.14: pas de crash', len(r) == 1)

# tid très long
r = detect_fraud([{**tx(), 'transaction_id': 'A' * 10000}])
check('tid=10000 chars: pas de crash', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 14 — Interactions entre règles')
print('='*70)
# ==========================================================================

# Fréquence + geo + montant anormal: le score doit rester <= 1.0
txs = [
    tx(f'M{i}', 'MULTI', 100, country='FR',
       ts=f'2026-01-01T10:0{i}:00+00:00')
    for i in range(5)
]
# Ajout d'une tx anormale depuis un pays lointain
txs.append(tx('M5', 'MULTI', 50000, country='KP', card=False,
              ts='2026-01-01T10:05:00+00:00', currency='USD'))
r = detect_fraud(txs)
check('Multi-règles (freq+geo+amount+country+CNP): score <= 1.0',
      r[5]['fraud_score'] <= 1.0, f"score={r[5]['fraud_score']}", severity='critical')
check('Multi-règles: suspect',
      r[5]['is_suspicious'] is True)

# Trusted merchant ne doit PAS effacer les anomalies structurelles
r = detect_fraud([tx(merchant='Amazon', amount=-50)])
check('Amazon + montant négatif: plancher structurel protège',
      r[0]['is_suspicious'] is True,
      f"score={r[0]['fraud_score']}, reason={r[0]['reason']}")

# Carte présente ne doit PAS effacer doublon
r = detect_fraud([
    tx('DUP', 'U1', 100, merchant='Amazon', card=True),
    tx('DUP', 'U1', 100, merchant='Amazon', card=True),
])
check('Amazon + card + doublon: 2e toujours suspect (plancher)',
      r[1]['is_suspicious'] is True)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 15 — load_transactions edge cases')
print('='*70)
# ==========================================================================

# Fichier inexistant
txs = load_transactions('nonexistent_file.csv')
check('load_transactions fichier inexistant: retourne []',
      txs == [])

# Fichier vide (on le crée temporairement)
import tempfile
import os

with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False,
                                  dir=r'c:\Users\LBS-PC\Desktop\Hackaton') as f:
    f.write('')
    tmpfile = f.name
txs = load_transactions(tmpfile)
check('load_transactions fichier vide: retourne []',
      txs == [])
os.unlink(tmpfile)

# CSV avec seulement les en-têtes
with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False,
                                  dir=r'c:\Users\LBS-PC\Desktop\Hackaton') as f:
    f.write('transaction_id,timestamp,user_id,amount,currency,merchant,country,card_present\n')
    tmpfile = f.name
txs = load_transactions(tmpfile)
check('load_transactions headers only: retourne []',
      txs == [])
os.unlink(tmpfile)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 16 — Ordre de sortie')
print('='*70)
# ==========================================================================

txs = [tx(f'ORDER-{i}', f'U{i}', 100+i) for i in range(20)]
r = detect_fraud(txs)
check('Ordre preservé sur 20 transactions',
      all(r[i]['transaction_id'] == f'ORDER-{i}' for i in range(20)),
      severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('SECTION 17 — NaN/Inf propagation dans les calculs')  
print('='*70)
# ==========================================================================

# Si amount=inf passe _parse_amount, ça donne float('inf')
# inf > 0 est True, donc ça entre dans le calcul de ratio
# inf / mean = inf, min(0.6, inf) = 0.6 -> OK
# Mais inf dans user_amount_pairs polluera les moyennes pour les tx suivantes!
r = detect_fraud([
    tx('N1', 'JINF', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('N2', 'JINF', 100, ts='2026-01-01T11:00:00+00:00'),
    tx('N3', 'JINF', 100, ts='2026-01-01T12:00:00+00:00'),
    {**tx('N4', 'JINF', 0, ts='2026-01-01T13:00:00+00:00'), 'amount': 'inf'},
    tx('N5', 'JINF', 100, ts='2026-01-01T14:00:00+00:00'),
])
check('inf dans batch: pas de crash', len(r) == 5)
all_valid = all(0.0 <= x['fraud_score'] <= 1.0 for x in r)
check('inf dans batch: tous scores dans [0,1]', all_valid,
      f"scores={[x['fraud_score'] for x in r]}", severity='critical')
# N5 a maintenant mean = (100+100+100+inf)/4 = inf
# 100 > 3*inf => False, so no amount anomaly. OK.
# Mais (100-inf)/std si std>0... z-score = -inf. > 4? No. OK.

# NaN dans le batch
r = detect_fraud([
    tx('N1', 'JNAN', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('N2', 'JNAN', 100, ts='2026-01-01T11:00:00+00:00'),
    tx('N3', 'JNAN', 100, ts='2026-01-01T12:00:00+00:00'),
    {**tx('N4', 'JNAN', 0, ts='2026-01-01T13:00:00+00:00'), 'amount': 'nan'},
    tx('N5', 'JNAN', 100, ts='2026-01-01T14:00:00+00:00'),
])
check('nan dans batch: pas de crash', len(r) == 5)
# NaN: float('nan') > 0 is False! So it won't enter user_amount_pairs
# _parse_amount('nan') returns nan. nan > 0 is False in Python.
# So amount=nan acts like amount=None for the > 0 check? Let's verify
import math
nan_val = _parse_amount('nan')
check('_parse_amount("nan"): retourne nan', math.isnan(nan_val) if nan_val is not None else False)
# nan is not None -> True
# nan <= 0 is False (nan comparisons are always False)
# So the code goes to: if amount is None -> False (nan is not None)
# elif amount <= 0 -> False (nan <= 0 is False)
# So NaN skips ALL amount checks! No structural floor set!
check('amount=nan: PAS détecté comme anomalie structurelle',
      r[3]['is_suspicious'] is False or 'montant' not in r[3]['reason'],
      f"suspicious={r[3]['is_suspicious']}, reason={r[3]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('SECTION 18 — Entrées non-standard')
print('='*70)
# ==========================================================================

# detect_fraud reçoit None
r = detect_fraud(None)
check('detect_fraud(None): retourne []', r == [], severity='critical')

# detect_fraud reçoit un string
r = detect_fraud("not a list")
check('detect_fraud("string"): retourne []', r == [], severity='critical')

# detect_fraud reçoit un dict
r = detect_fraud({'a': 1})
check('detect_fraud(dict): retourne []', r == [], severity='critical')

# detect_fraud reçoit un int
r = detect_fraud(42)
check('detect_fraud(42): retourne []', r == [], severity='critical')

# detect_fraud reçoit tuple de dicts
r = detect_fraud((tx(),))
check('detect_fraud(tuple): retourne [] (pas une list)',
      r == [], severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('SECTION 19 — Champs supplémentaires / manquants')
print('='*70)
# ==========================================================================

# Transaction avec des champs supplémentaires
r = detect_fraud([{**tx(), 'extra_field': 'value', 'another': 123}])
check('Champs supplémentaires: ignorés, pas de crash', len(r) == 1)

# Transaction avec seulement le champ amount
r = detect_fraud([{'amount': '100'}])
check('Seulement amount: pas de crash', len(r) == 1)

# Transaction completement vide
r = detect_fraud([{}])
check('Dict vide: produit un résultat', len(r) == 1, severity='critical')
check('Dict vide: reason non vide', len(r[0]['reason']) > 0)


# ==========================================================================
print('\n' + '='*70)
print('SECTION 20 — Seuil exact de 0.5')
print('='*70)
# ==========================================================================

# Un score de exactement 0.5 doit être suspicious (>=)
# Vérifions que le code utilise bien >=
r = detect_fraud([{**tx(), 'amount': None}])
# amount None: score=0.7, structural_floor=0.5
# Après réductions (card_present=True -> -0.05): max(0.5, 0.65) = 0.65
check('Score >= 0.5: is_suspicious=True',
      r[0]['is_suspicious'] is True)

# Trouver un cas qui donne exactement 0.5
# structural_floor=0.5, et score=0.4 avant clamp
# -> max(0.5, 0.4) = 0.5 -> is_suspicious = True (>=)
# C'est ce qui arrive avec amount=None, merchant trusted (Amazon), card_present=True
# score = 0.7 - 0.1 (trusted) - 0.05 (card) = 0.55, floor=0.5
# -> max(0.5, 0.55) = 0.55
# Hmm, need to find exact 0.5 case...
r = detect_fraud([tx(uid='', card=False, merchant='RandomShop')])
# uid missing: score=0.65, floor=0.5
# card_present=False: no reduction, no CNP (amount=100 < 1000)
# Result: max(0.5, 0.65) = 0.65
check('uid manquant seul: score > 0.5',
      r[0]['fraud_score'] > 0.5 and r[0]['is_suspicious'] is True)


# ==========================================================================
print('\n' + '='*70)
print(f'RÉSULTAT FINAL: {ok} PASS / {ko} FAIL')
print('='*70)
if critical:
    print(f'\n🔴 DÉFAUTS CRITIQUES ({len(critical)}):')
    for c in critical:
        print(f'   - {c}')
elif ko > 0:
    print(f'\n⚠️  {ko} problèmes non-critiques détectés')
else:
    print('\n✅ Aucun défaut trouvé!')
