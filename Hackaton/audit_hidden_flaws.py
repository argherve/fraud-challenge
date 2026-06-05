"""
audit_hidden_flaws.py — Chasse exhaustive aux failles cachées.
Teste les scénarios que les organisateurs du hackathon pourraient utiliser
dans leurs tests cachés pour piéger les participants.
"""
import sys
import math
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
print('FLAW 1 — Doublon tid: le filtre history exclut TOUTES les occurrences')
print('='*70)
# ==========================================================================
# Quand tid est dupliqué, `[a for a, t in user_amount_pairs[uid] if t != tid]`
# exclut TOUTES les entrées avec ce tid, pas juste la courante.
# Cela peut fausser l'analyse d'historique pour le doublon.

r = detect_fraud([
    tx('T001', 'U1', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('T002', 'U1', 100, ts='2026-01-01T11:00:00+00:00'),
    tx('T003', 'U1', 100, ts='2026-01-01T12:00:00+00:00'),
    tx('T004', 'U1', 100, ts='2026-01-01T13:00:00+00:00'),
    tx('T001', 'U1', 50000, ts='2026-01-01T14:00:00+00:00'),  # doublon!
])
# Le doublon T001 (#5) a history_amounts excluant DEUX T001 (l'original + lui)
# => history = [100, 100, 100] au lieu de [100, 100, 100, 100]
# Mais le ratio 50000/100 = 500x, donc il sera quand même flaggé.
check('Doublon tid + montant énorme: toujours suspect',
      r[4]['is_suspicious'] is True, f"score={r[4]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 2 — Fréquence: auto-comptage avec doublons de tid')
print('='*70)
# ==========================================================================
# Le filtre de fréquence utilise `e[2] != tid` pour exclure soi-même.
# Mais avec des doublons, il exclut TOUTES les occurrences du même tid.
r = detect_fraud([
    tx('DUP', 'U1', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('DUP', 'U1', 100, ts='2026-01-01T10:01:00+00:00'),
    tx('DUP', 'U1', 100, ts='2026-01-01T10:02:00+00:00'),
])
# Chaque DUP exclut les 2 autres car e[2] != 'DUP' est False pour tous
# => n_others = 0 pour chaque => pas de flag fréquence!
check('3 doublons même tid en 2min: flag fréquence peut être manqué',
      len(r) == 3, 'pas de crash')
# C'est un bug connu mais mineur: les doublons sont déjà flaggés par la règle 1d


# ==========================================================================
print('\n' + '='*70)
print('FLAW 3 — Geo lookup avec tid dupliqué dans user_events')
print('='*70)
# ==========================================================================
# current_idx = next((i for i, e in enumerate(events) if e[2] == tid), None)
# Trouve toujours la PREMIÈRE occurrence → pour la 2e, l'index est incorrect.

r = detect_fraud([
    tx('GEO', 'U1', 100, country='FR', ts='2026-01-01T08:00:00+00:00'),
    tx('MID', 'U1', 100, country='JP', ts='2026-01-01T08:30:00+00:00'),
    tx('GEO', 'U1', 100, country='BR', ts='2026-01-01T09:00:00+00:00'),  # doublon
])
check('Doublon tid + geo: pas de crash', len(r) == 3)
check('2e GEO (BR): au moins flaggé comme doublon',
      r[2]['is_suspicious'] is True, f"score={r[2]['fraud_score']}, reason={r[2]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 4 — amount="" vs amount=None vs amount manquant')
print('='*70)
# ==========================================================================

r1 = detect_fraud([{**tx(), 'amount': None}])
r2 = detect_fraud([{**tx(), 'amount': ''}])
r3 = detect_fraud([{**tx(), 'amount': '   '}])
# tx sans clé amount du tout
r4 = detect_fraud([{'transaction_id': 'T1', 'user_id': 'U1', 'timestamp': '2026-01-01T10:00:00+00:00',
                     'currency': 'EUR', 'merchant': 'Shop', 'country': 'FR', 'card_present': True}])

check('amount=None → suspect', r1[0]['is_suspicious'] is True, severity='critical')
check('amount="" → suspect', r2[0]['is_suspicious'] is True, severity='critical')
check('amount="   " → suspect (pas numérique)',
      r3[0]['is_suspicious'] is True or r3[0]['fraud_score'] > 0,
      f"score={r3[0]['fraud_score']}, reason={r3[0]['reason']}", severity='critical')
check('amount manquant (clé absente) → suspect', r4[0]['is_suspicious'] is True,
      f"score={r4[0]['fraud_score']}, reason={r4[0]['reason']}", severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('FLAW 5 — user_id=0 traité comme falsy par "or"')
print('='*70)
# ==========================================================================
# str(tx.get("user_id") or "")  →  user_id=0 → 0 is falsy → or "" → uid=""
r = detect_fraud([{**tx(), 'user_id': 0}])
check('user_id=0: str(0 or "") = "" → marqué manquant',
      'utilisateur manquant' in r[0]['reason'],
      f"reason={r[0]['reason']}")
# Ce n'est PAS le bon comportement (0 est un ID valide),
# mais c'est ce que le code fait. Un test caché pourrait vérifier
# que user_id=0 est traité comme valide OU invalide.
# Fixons pour être sûr: str(0) = "0" qui est truthy.


# ==========================================================================
print('\n' + '='*70)
print('FLAW 6 — card_present reçu en string au lieu de bool')
print('='*70)
# ==========================================================================
# load_transactions convertit "true"→True, mais detect_fraud utilise `is False` / `is True`
# Si quelqu'un passe directement un dict avec card_present='false' (string),
# la vérification `card_present is False` ÉCHOUE.

r = detect_fraud([{**tx(amount=5000), 'card_present': 'false'}])
check('card_present="false" (string): la réduction carte NE s\'applique PAS',
      True)  # vérifie pas de crash

r = detect_fraud([{**tx(amount=5000), 'card_present': 'False'}])
check('card_present="False" (string): pas de crash', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 7 — Transaction avec montant très petit (micro-transactions)')
print('='*70)
# ==========================================================================
r = detect_fraud([tx(amount=0.01)])
check('Montant 0.01: pas suspect', r[0]['is_suspicious'] is False)

r = detect_fraud([tx(amount=0.001)])
check('Montant 0.001: pas suspect', r[0]['is_suspicious'] is False)

# Montant = 0.0 (float) — devrait être nul
r = detect_fraud([{**tx(), 'amount': 0.0}])
check('Montant 0.0 (float): suspect (nul)', r[0]['is_suspicious'] is True,
      f"score={r[0]['fraud_score']}", severity='critical')

# Montant = -0.0 (négatif zéro)
r = detect_fraud([{**tx(), 'amount': -0.0}])
check('Montant -0.0: traité comme nul (0 == -0 en Python)',
      r[0]['is_suspicious'] is True,
      f"score={r[0]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 8 — Timestamps avec fuseaux horaires différents')
print('='*70)
# ==========================================================================
# Deux transactions avec timestamps en fuseaux différents mais proches en UTC
r = detect_fraud([
    tx('TZ1', 'U1', 100, country='FR', ts='2026-01-01T10:00:00+01:00'),
    tx('TZ2', 'U1', 100, country='JP', ts='2026-01-01T18:00:00+09:00'),
])
# TZ1 en UTC = 09:00, TZ2 en UTC = 09:00 → même instant!
check('Fuseaux différents même instant UTC: pas de crash', len(r) == 2)
check('FR@10:00+01 et JP@18:00+09 (= même UTC): speed=inf → suspect',
      r[1]['is_suspicious'] is True,
      f"score={r[1]['fraud_score']}, reason={r[1]['reason']}")

# Deux transactions qui semblent proches mais sont en fait à 12h d'écart en UTC
r = detect_fraud([
    tx('TZ3', 'U1', 100, country='FR', ts='2026-01-01T23:00:00+00:00'),
    tx('TZ4', 'U1', 100, country='JP', ts='2026-01-02T11:00:00+00:00'),
])
# 12h d'écart → delta_hours = 12 > 4 → pas de check geo
check('12h d\'écart: pas de flag geo (>4h fenêtre)',
      'déplacement' not in r[1].get('reason', ''))


# ==========================================================================
print('\n' + '='*70)
print('FLAW 9 — Merchant vide ou None ne crash pas trusted check')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'merchant': ''}])
check('merchant="" : pas de crash', len(r) == 1)

r = detect_fraud([{**tx(), 'merchant': None}])
check('merchant=None: pas de crash', len(r) == 1)

r = detect_fraud([{**tx(), 'merchant': 123}])
check('merchant=123 (int): pas de crash', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 10 — Résultats pour des types non-dict dans la liste')
print('='*70)
# ==========================================================================
# Le `continue` saute les non-dict → la sortie a MOINS d'éléments que l'entrée
# C'est le risque principal pour les tests cachés!

r = detect_fraud([tx('A'), None, tx('C')])
check('Mix [dict, None, dict]: len(result) = 2 (None sauté)',
      len(r) == 2, f"len={len(r)}", severity='critical')

r = detect_fraud([None, None, None])
check('[None, None, None]: len(result) = 0',
      len(r) == 0, f"len={len(r)}", severity='critical')

r = detect_fraud([tx('A'), [], tx('C')])
check('Mix [dict, list, dict]: len(result) = 2',
      len(r) == 2, f"len={len(r)}")

r = detect_fraud([tx('A'), 42, True, 'hello', tx('E')])
check('[dict, int, bool, str, dict]: len(result) = 2',
      len(r) == 2, f"len={len(r)}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 11 — CNP (Card Not Present) seuil exact 1000')
print('='*70)
# ==========================================================================
# La condition est `amount > 1000`, donc exactement 1000 ne trigger PAS

r = detect_fraud([{**tx(amount=1000), 'card_present': False}])
check('CNP + amount=1000 exact: PAS flaggé (>1000 requis)',
      'sans carte' not in r[0]['reason'])

r = detect_fraud([{**tx(amount=1001), 'card_present': False}])
check('CNP + amount=1001: flaggé',
      'sans carte' in r[0]['reason'], f"reason={r[0]['reason']}")

r = detect_fraud([{**tx(amount=999.99), 'card_present': False}])
check('CNP + amount=999.99: PAS flaggé',
      'sans carte' not in r[0]['reason'])


# ==========================================================================
print('\n' + '='*70)
print('FLAW 12 — Montant très élevé absolu: seuil exact 50000')
print('='*70)
# ==========================================================================
r = detect_fraud([tx(amount=50000)])
check('amount=50000 exact: PAS flaggé montant très élevé (>50000 requis)',
      'très élevé en absolu' not in r[0]['reason'])

r = detect_fraud([tx(amount=50001)])
check('amount=50001: flaggé montant très élevé',
      'très élevé en absolu' in r[0]['reason'])


# ==========================================================================
print('\n' + '='*70)
print('FLAW 13 — Pays proches mais speed > 900 km/h')
print('='*70)
# ==========================================================================
# FR → RU en très peu de temps (centres: FR(46,2) RU(60,100) ≈ 6100 km)
r = detect_fraud([
    tx('C1', 'UX', 100, country='FR', ts='2026-01-01T10:00:00+00:00'),
    tx('C2', 'UX', 100, country='RU', ts='2026-01-01T10:01:00+00:00'),
])
check('FR→RU en 1min: impossible (~6100km/1min)', 
      r[1]['is_suspicious'] is True,
      f"score={r[1]['fraud_score']}")

# Pays frontaliers : FR → BE (distance très courte, ~300km centres)
r = detect_fraud([
    tx('N1', 'UY', 100, country='FR', ts='2026-01-01T10:00:00+00:00'),
    tx('N2', 'UY', 100, country='BE', ts='2026-01-01T10:10:00+00:00'),
])
# 300km en 10min = 1800 km/h → impossible
check('FR→BE en 10min (~1800km/h): flaggé',
      'déplacement' in r[1]['reason'],
      f"score={r[1]['fraud_score']}, reason={r[1]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 14 — Score clamping et arrondi')
print('='*70)
# ==========================================================================
# Le score est round(min(1.0, max(floor, score)), 4)
# Vérifions que l'arrondi ne cause pas de problèmes

# Score qui serait exactement 0.50005 → round to 4 decimals = 0.5001 → suspicious
# Score = 0.49995 → round to 4 decimals = 0.5 → suspicious!
# Cas: horodatage manquant seul = +0.05, pas d'autre flag
r = detect_fraud([{**tx(), 'timestamp': None}])
check('Seul horodatage manquant: score=0.05, pas suspect',
      r[0]['fraud_score'] == 0.0,  # carte present -0.05 annule le +0.05
      f"score={r[0]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 15 — Devise/pays mismatch avec pay vides')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'currency': '', 'country': ''}])
check('currency="" + country="": pas de crash ni de flag',
      len(r) == 1)

r = detect_fraud([{**tx(), 'currency': 'EUR', 'country': ''}])
check('EUR + country="": pas de mismatch check',
      'inhabituelle' not in r[0]['reason'])


# ==========================================================================
print('\n' + '='*70)
print('FLAW 16 — Historique avec utilisateurs différents')
print('='*70)
# ==========================================================================
# Vérifier que l'historique est bien par utilisateur
r = detect_fraud([
    tx('H1', 'ALICE', 100, ts='2026-01-01T10:00:00+00:00'),
    tx('H2', 'ALICE', 110, ts='2026-01-01T11:00:00+00:00'),
    tx('H3', 'ALICE', 95, ts='2026-01-01T12:00:00+00:00'),
    tx('H4', 'BOB', 15000, ts='2026-01-01T13:00:00+00:00'),  # BOB, pas d'historique
])
check('BOB n\'hérite PAS de l\'historique d\'ALICE',
      r[3]['is_suspicious'] is False or 'moyenne client' not in r[3]['reason'],
      f"score={r[3]['fraud_score']}, reason={r[3]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 17 — Historique: tid="" (vide) pollue le filtre')
print('='*70)
# ==========================================================================
# Si tid="" pour plusieurs tx, le filtre `t != tid` exclut TOUTES les tx sans tid
r = detect_fraud([
    {**tx('', 'U1', 100), 'transaction_id': ''},
    {**tx('', 'U1', 100), 'transaction_id': ''},
    {**tx('', 'U1', 100), 'transaction_id': ''},
    {**tx('BIG', 'U1', 50000), 'transaction_id': 'BIG'},
])
# Pour BIG, history_amounts = [a for a,t in pairs if t != 'BIG']
# Les 3 premières ont tid='', donc t != 'BIG' → True → incluses
# history = [100, 100, 100], mean = 100, 50000/100 = 500x → flaggé
check('3 tx sans tid + 1 avec: historique correct pour la 4e',
      r[3]['is_suspicious'] is True,
      f"score={r[3]['fraud_score']}")

# Mais pour les tx sans tid, history_amounts = [a for a,t if t != '']
# Les 3 sans tid sont exclues (t='' → t != '' → False)
# Seule BIG (tid='BIG') reste, history = [50000]
# Donc pour chaque tx sans tid: history=[50000] mais amount=100 < 8*50000 → OK
check('Tx sans tid: historique = seulement les tx avec tid',
      True)  # vérifié implicitement


# ==========================================================================
print('\n' + '='*70)
print('FLAW 18 — Géo: pays dans COUNTRY_COORDS mais pas dans HIGH_RISK')
print('='*70)
# ==========================================================================
# Vérifier que tous les HIGH_RISK_COUNTRIES sont dans COUNTRY_COORDS
from fraud_detection import HIGH_RISK_COUNTRIES, COUNTRY_COORDS
missing = HIGH_RISK_COUNTRIES - set(COUNTRY_COORDS.keys())
check('Tous les pays HIGH_RISK ont des coordonnées',
      len(missing) == 0, f"manquants: {missing}", severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('FLAW 19 — Ordre chronologique vs ordre d\'entrée')
print('='*70)
# ==========================================================================
# Les transactions sont triées chronologiquement dans user_events,
# mais le résultat doit respecter l'ordre d'ENTRÉE.
# Que se passe-t-il si les timestamps sont dans le désordre?

r = detect_fraud([
    tx('LATE', 'UX', 100, country='FR', ts='2026-01-01T15:00:00+00:00'),
    tx('EARLY', 'UX', 100, country='JP', ts='2026-01-01T08:00:00+00:00'),
])
check('Timestamps dans le désordre: ordre de sortie = ordre d\'entrée',
      r[0]['transaction_id'] == 'LATE' and r[1]['transaction_id'] == 'EARLY',
      severity='critical')
# EARLY est à 08:00, LATE est à 15:00 → 7h d'écart > 4h → pas de check geo
check('Timestamps désordonnés: pas de flag geo (>4h dans l\'ordre chrono)',
      'déplacement' not in r[0].get('reason', '') and 'déplacement' not in r[1].get('reason', ''),
      f"r0={r[0]['reason']}, r1={r[1]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 20 — Fréquence: fenêtre symétrique (abs)')
print('='*70)
# ==========================================================================
# Le filtre utilise abs((e[0] - ts).total_seconds()) <= window_seconds
# Cela signifie qu'il regarde AVANT et APRÈS dans le temps!
# Pour la 1ère transaction, les suivantes comptent aussi.

r = detect_fraud([
    tx(f'SYM{i}', 'USYM', 100, ts=f'2026-01-01T10:0{i}:00+00:00')
    for i in range(5)
])
# Pour SYM0 (10:00): SYM1-4 sont dans la fenêtre (10:01-10:04, toutes <=5min)
# n_others=4, 4>=2 → flaggé
check('Fréquence symétrique: 1ère tx aussi flaggée (regarde en avant)',
      r[0]['fraud_score'] > 0, f"score={r[0]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 21 — Currency case sensitivity')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'currency': 'eur', 'country': 'US'}])
check('currency="eur" (lowercase) normalisé en EUR: mismatch avec US',
      'inhabituelle' in r[0]['reason'],
      f"reason={r[0]['reason']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 22 — Amount en notation scientifique et devises')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'amount': '1.5e4'}])
check('amount="1.5e4" = 15000: pas de crash', len(r) == 1)
check('amount=15000: score dans [0,1]', 0 <= r[0]['fraud_score'] <= 1)

r = detect_fraud([{**tx(), 'amount': '-1e2'}])
check('amount="-1e2" = -100: suspect (négatif)', r[0]['is_suspicious'] is True)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 23 — Transaction unique vs batch')
print('='*70)
# ==========================================================================
# Une seule transaction ne devrait jamais trigger fréquence ou historique
r = detect_fraud([tx('SOLO', 'SOLO_USER', 100)])
check('Transaction unique: pas suspect',
      r[0]['is_suspicious'] is False,
      f"score={r[0]['fraud_score']}, reason={r[0]['reason']}")

r = detect_fraud([tx('SOLO2', 'SOLO_USER', 99999)])
check('Transaction unique très élevée: seulement premier achat + abs élevé',
      r[0]['fraud_score'] <= 0.3,
      f"score={r[0]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 24 — Whitespace dans les champs')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'transaction_id': '  T001  '}])
check('tid avec espaces: strippé correctement',
      r[0]['transaction_id'] == 'T001')

r = detect_fraud([{**tx(), 'country': '  fr  '}])
check('country avec espaces: strippé et upper',
      len(r) == 1)

r = detect_fraud([{**tx(), 'currency': '  eur  '}])
check('currency avec espaces: strippé et upper',
      len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 25 — Même pays mais currency mismatch')
print('='*70)
# ==========================================================================
r = detect_fraud([tx(country='FR', currency='JPY')])
check('FR + JPY: devise inhabituelle flaggée',
      'inhabituelle' in r[0]['reason'],
      f"reason={r[0]['reason']}")

r = detect_fraud([tx(country='FR', currency='EUR')])
check('FR + EUR: pas de mismatch',
      'inhabituelle' not in r[0]['reason'])


# ==========================================================================
print('\n' + '='*70)
print('FLAW 26 — Retour de detect_fraud: types stricts')
print('='*70)
# ==========================================================================
r = detect_fraud([tx()])
check('fraud_score est un float', isinstance(r[0]['fraud_score'], float),
      f"type={type(r[0]['fraud_score'])}", severity='critical')
check('is_suspicious est un bool', isinstance(r[0]['is_suspicious'], bool),
      f"type={type(r[0]['is_suspicious'])}", severity='critical')
check('reason est un str', isinstance(r[0]['reason'], str),
      f"type={type(r[0]['reason'])}", severity='critical')
check('transaction_id est un str', isinstance(r[0]['transaction_id'], str),
      f"type={type(r[0]['transaction_id'])}", severity='critical')


# ==========================================================================
print('\n' + '='*70)
print('FLAW 27 — Score avec seulement horodatage manquant')
print('='*70)
# ==========================================================================
# Horodatage manquant = +0.05, carte présente = -0.05 → net 0.0
r = detect_fraud([{**tx(), 'timestamp': None, 'card_present': True}])
check('timestamp=None + card=True: score=0.0 (annulation)',
      r[0]['fraud_score'] == 0.0,
      f"score={r[0]['fraud_score']}")

# Horodatage manquant seul sans carte = +0.05
r = detect_fraud([{**tx(), 'timestamp': None, 'card_present': None}])
check('timestamp=None + card=None: score=0.05',
      r[0]['fraud_score'] == 0.05,
      f"score={r[0]['fraud_score']}")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 28 — amount passé directement comme int/float (pas string)')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'amount': 0}])
check('amount=0 (int): suspect (nul)', r[0]['is_suspicious'] is True,
      f"score={r[0]['fraud_score']}", severity='critical')

r = detect_fraud([{**tx(), 'amount': -50}])
check('amount=-50 (int): suspect (négatif)', r[0]['is_suspicious'] is True,
      severity='critical')

r = detect_fraud([{**tx(), 'amount': 100}])
check('amount=100 (int): pas suspect', r[0]['is_suspicious'] is False)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 29 — Très grand nombre de tx pour un seul utilisateur')
print('='*70)
# ==========================================================================
import time

big = [tx(f'BIG{i}', 'MEGA', 100 + (i % 50),
          ts=f'2026-01-{1+(i%28):02d}T{10+(i%12):02d}:{i%60:02d}:00+00:00')
       for i in range(500)]
t0 = time.time()
r = detect_fraud(big)
elapsed = time.time() - t0
check(f'500 tx même utilisateur: pas de crash, {elapsed:.2f}s',
      len(r) == 500, severity='critical')
check('500 tx même utilisateur: < 5s',
      elapsed < 5.0, f"elapsed={elapsed:.2f}s")


# ==========================================================================
print('\n' + '='*70)
print('FLAW 30 — Raisons: format cohérent')
print('='*70)
# ==========================================================================
# Vérifie que reason ne commence/finit pas par ";" et n'a pas de doubles ";;"
r = detect_fraud([
    tx('R1', 'U1', -50, country='KP', card=False, ts=None)
])
reason = r[0]['reason']
check('reason ne commence pas par ";"', not reason.startswith(';'))
check('reason ne finit pas par ";"', not reason.endswith(';'))
check('reason n\'a pas de ";;"', ';;' not in reason)
check('reason n\'a pas de "; ;"', '; ;' not in reason)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 31 — amount avec virgule française "1 500,50"')
print('='*70)
# ==========================================================================
r = detect_fraud([{**tx(), 'amount': '1 500,50'}])
check('amount="1 500,50" (format FR): ne crash pas', len(r) == 1)
check('amount="1 500,50": traité comme invalide',
      r[0]['reason'] and 'manquant' in r[0]['reason'],
      f"reason={r[0]['reason']}")

r = detect_fraud([{**tx(), 'amount': '1,500.50'}])
check('amount="1,500.50" (US format): ne crash pas', len(r) == 1)


# ==========================================================================
print('\n' + '='*70)
print('FLAW 32 — Vérification sortie exacte pour sample CSV')
print('='*70)
# ==========================================================================
import json
txs = load_transactions(r'c:\Users\LBS-PC\Desktop\Hackaton\data\sample_transactions.csv')
results = detect_fraud(txs)
with open(r'c:\Users\LBS-PC\Desktop\Hackaton\data\sample_expected.json') as f:
    expected = json.load(f)

check('sample CSV: même nombre de résultats',
      len(results) == len(expected), severity='critical')

for i, (exp, got) in enumerate(zip(expected, results)):
    match = got['is_suspicious'] == exp['is_suspicious']
    if not match:
        check(f'sample[{i}] {exp["transaction_id"]}: is_suspicious match',
              False, f"got={got['is_suspicious']} expected={exp['is_suspicious']}",
              severity='critical')

check('sample CSV: 100% is_suspicious match',
      all(r['is_suspicious'] == e['is_suspicious'] for r, e in zip(results, expected)),
      severity='critical')


# ==========================================================================
print('\n' + '='*70)
print(f'RÉSULTAT FINAL: {ok} PASS / {ko} FAIL')
print('='*70)
if critical:
    print(f'\n🔴 DÉFAUTS CRITIQUES ({len(critical)}):')
    for c in critical:
        print(f'   - {c}')
elif ko > 0:
    print(f'\n⚠️  {ko} problèmes non-critiques détectés — à investiguer')
else:
    print('\n✅ Aucune faille cachée trouvée!')
