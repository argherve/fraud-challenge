"""
fraud_detection.py — LBS Hackathon IT 2026
Détection de fraude financière par analyse comportementale et règles métier.
"""

import csv
from datetime import datetime, timezone
from collections import defaultdict
from math import radians, sin, cos, sqrt, atan2


# ---------------------------------------------------------------------------
# Données géographiques (latitude, longitude approx. par code pays ISO 3166-1)
# ---------------------------------------------------------------------------
COUNTRY_COORDS = {
    "AD": (42.5, 1.5), "AE": (24.0, 54.0), "AF": (33.0, 65.0),
    "AG": (17.1, -61.8), "AL": (41.0, 20.0), "AM": (40.0, 45.0),
    "AO": (-11.2, 17.9), "AR": (-34.0, -64.0), "AT": (47.5, 14.5),
    "AU": (-27.0, 133.0), "AZ": (40.5, 47.5), "BA": (44.0, 17.5),
    "BB": (13.2, -59.5), "BD": (24.0, 90.0), "BE": (50.8, 4.5),
    "BF": (13.0, -2.0), "BG": (43.0, 25.0), "BH": (26.0, 50.5),
    "BI": (-3.5, 30.0), "BJ": (9.3, 2.3), "BN": (4.5, 114.7),
    "BO": (-17.0, -65.0), "BR": (-10.0, -55.0), "BS": (24.3, -76.0),
    "BT": (27.5, 90.5), "BW": (-22.0, 24.0), "BY": (53.0, 28.0),
    "BZ": (17.3, -88.7), "CA": (56.0, -96.0), "CD": (-4.0, 25.0),
    "CF": (7.0, 21.0), "CG": (-1.0, 15.0), "CH": (47.0, 8.0),
    "CI": (6.0, -5.5), "CL": (-30.0, -71.0), "CM": (6.0, 12.0),
    "CN": (35.0, 105.0), "CO": (4.0, -72.0), "CR": (10.0, -84.0),
    "CU": (22.0, -80.0), "CV": (16.0, -24.0), "CY": (35.0, 33.0),
    "CZ": (50.0, 15.5), "DE": (51.0, 9.0), "DJ": (11.5, 43.0),
    "DK": (56.0, 10.0), "DM": (15.4, -61.4), "DO": (19.0, -70.7),
    "DZ": (28.0, 3.0), "EC": (-2.0, -77.5), "EE": (59.0, 25.0),
    "EG": (27.0, 30.0), "ER": (15.0, 39.0), "ES": (40.0, -4.0),
    "ET": (8.0, 38.0), "FI": (64.0, 26.0), "FJ": (-18.0, 178.0),
    "FR": (46.0, 2.0), "GA": (-1.0, 11.8), "GB": (54.0, -2.0),
    "GD": (12.1, -61.7), "GE": (42.0, 43.5), "GH": (8.0, -2.0),
    "GM": (13.5, -15.5), "GN": (11.0, -10.0), "GQ": (2.0, 10.0),
    "GR": (39.0, 22.0), "GT": (15.5, -90.3), "GW": (12.0, -15.0),
    "GY": (5.0, -59.0), "HN": (15.0, -86.5), "HR": (45.2, 15.5),
    "HT": (19.0, -72.3), "HU": (47.0, 20.0), "ID": (-5.0, 120.0),
    "IE": (53.0, -8.0), "IL": (31.5, 35.0), "IN": (20.0, 77.0),
    "IQ": (33.0, 44.0), "IR": (32.0, 53.0), "IS": (65.0, -18.0),
    "IT": (42.8, 12.8), "JM": (18.2, -77.4), "JO": (31.0, 36.0),
    "JP": (36.0, 138.0), "KE": (1.0, 38.0), "KG": (41.0, 75.0),
    "KH": (13.0, 105.0), "KI": (1.4, 173.0), "KM": (-12.2, 44.3),
    "KN": (17.3, -62.7), "KP": (40.0, 127.0), "KR": (37.0, 128.0),
    "KW": (29.5, 47.8), "KZ": (48.0, 68.0), "LA": (18.0, 103.0),
    "LB": (33.8, 35.8), "LC": (13.9, -60.9), "LI": (47.1, 9.6),
    "LK": (7.0, 81.0), "LR": (6.5, -9.5), "LS": (-29.5, 28.5),
    "LT": (56.0, 24.0), "LU": (49.8, 6.2), "LV": (57.0, 25.0),
    "LY": (25.0, 17.0), "MA": (32.0, -5.0), "MC": (43.7, 7.4),
    "MD": (47.0, 29.0), "ME": (42.5, 19.3), "MG": (-20.0, 47.0),
    "MH": (9.0, 168.0), "MK": (41.8, 22.0), "ML": (17.0, -4.0),
    "MM": (22.0, 98.0), "MN": (46.0, 105.0), "MR": (20.0, -12.0),
    "MT": (35.9, 14.4), "MU": (-20.3, 57.6), "MV": (3.2, 73.2),
    "MW": (-13.5, 34.0), "MX": (23.0, -102.0), "MY": (2.5, 112.5),
    "MZ": (-18.0, 35.0), "NA": (-22.0, 17.0), "NE": (16.0, 8.0),
    "NG": (10.0, 8.0), "NI": (13.0, -85.0), "NL": (52.5, 5.8),
    "NO": (62.0, 10.0), "NP": (28.0, 84.0), "NR": (-0.5, 167.0),
    "NZ": (-41.0, 174.0), "OM": (22.0, 57.5), "PA": (9.0, -80.0),
    "PE": (-10.0, -76.0), "PG": (-6.0, 147.0), "PH": (13.0, 122.0),
    "PK": (30.0, 70.0), "PL": (52.0, 20.0), "PT": (39.5, -8.0),
    "PW": (7.5, 134.6), "PY": (-23.0, -58.0), "QA": (25.5, 51.2),
    "RO": (46.0, 25.0), "RS": (44.0, 21.0), "RU": (60.0, 100.0),
    "RW": (-2.0, 30.0), "SA": (25.0, 45.0), "SB": (-8.0, 159.0),
    "SC": (-4.7, 55.5), "SD": (15.0, 30.0), "SE": (62.0, 15.0),
    "SG": (1.4, 103.8), "SI": (46.1, 14.8), "SK": (48.7, 19.5),
    "SL": (8.5, -11.5), "SM": (43.9, 12.5), "SN": (14.0, -14.0),
    "SO": (10.0, 49.0), "SR": (4.0, -56.0), "SS": (7.0, 30.0),
    "ST": (1.0, 7.0), "SV": (13.8, -88.9), "SY": (35.0, 38.0),
    "SZ": (-26.5, 31.5), "TD": (15.0, 19.0), "TG": (8.0, 1.2),
    "TH": (15.0, 101.0), "TJ": (39.0, 71.0), "TL": (-8.9, 125.7),
    "TM": (40.0, 60.0), "TN": (34.0, 9.0), "TO": (-20.0, -175.0),
    "TR": (39.0, 35.0), "TT": (11.0, -61.0), "TV": (-8.0, 178.0),
    "TZ": (-6.0, 35.0), "UA": (49.0, 32.0), "UG": (1.0, 32.0),
    "US": (38.0, -97.0), "UY": (-33.0, -56.0), "UZ": (41.0, 64.0),
    "VA": (41.9, 12.5), "VC": (13.3, -61.2), "VE": (8.0, -66.0),
    "VN": (16.0, 108.0), "VU": (-16.0, 168.0), "WS": (-13.6, -172.5),
    "XK": (42.6, 20.9), "YE": (15.0, 48.0), "ZA": (-29.0, 25.0),
    "ZM": (-15.0, 30.0), "ZW": (-20.0, 30.0),
}

# Pays à risque élevé (fraude connue, blanchiment, sanctions)
HIGH_RISK_COUNTRIES = {
    "KP", "IR", "SY", "CU", "MM", "NG", "GH", "SD", "SO", "YE", "LY",
    "VE", "BY", "RU", "AF", "IQ",
}

# Seuil de score pour déclarer is_suspicious
SUSPICION_THRESHOLD = 0.5

# Mapping devise → pays attendus
CURRENCY_COUNTRY_MAP = {
    "XOF": {"TG", "BJ", "BF", "CI", "ML", "NE", "SN", "GW"},
    "XAF": {"CM", "CF", "CG", "GA", "GQ", "TD"},
    "EUR": {
        "FR", "DE", "IT", "ES", "PT", "BE", "NL", "AT", "FI",
        "IE", "GR", "LU", "SK", "SI", "EE", "LV", "LT", "CY", "MT",
        "AD", "MC", "SM", "VA", "ME", "XK",
    },
    "USD": {"US", "EC", "SV", "PA", "ZW", "TL", "MH", "PW", "FM", "TC", "BQ"},
    "GBP": {"GB", "GG", "JE", "IM", "SH", "FK", "GS"},
    "JPY": {"JP"},
    "CNY": {"CN"},
    "INR": {"IN", "BT"},
    "CAD": {"CA"},
    "AUD": {"AU", "CX", "CC", "NF", "KI", "NR", "TV", "TK"},
    "CHF": {"CH", "LI"},
    "SEK": {"SE"},
    "NOK": {"NO", "SJ", "BV"},
    "DKK": {"DK", "FO", "GL"},
    "PLN": {"PL"},
    "CZK": {"CZ"},
    "HUF": {"HU"},
    "RON": {"RO"},
    "BGN": {"BG"},
    "HRK": {"HR"},
    "RUB": {"RU"},
    "TRY": {"TR"},
    "BRL": {"BR"},
    "MXN": {"MX"},
    "ZAR": {"ZA"},
    "SGD": {"SG"},
    "HKD": {"HK"},
    "NZD": {"NZ", "CK", "NU", "TK", "PN"},
    "MYR": {"MY"},
    "THB": {"TH"},
    "IDR": {"ID"},
    "PHP": {"PH"},
    "VND": {"VN"},
    "KRW": {"KR"},
    "PKR": {"PK"},
    "BDT": {"BD"},
    "EGP": {"EG"},
    "MAD": {"MA"},
    "DZD": {"DZ"},
    "TND": {"TN"},
    "AED": {"AE"},
    "SAR": {"SA"},
    "QAR": {"QA"},
    "KWD": {"KW"},
    "BHD": {"BH"},
    "OMR": {"OM"},
    "JOD": {"JO"},
    "ILS": {"IL"},
    "NGN": {"NG"},
    "KES": {"KE"},
    "GHS": {"GH"},
    "ETB": {"ET"},
    "TZS": {"TZ"},
    "UGX": {"UG"},
    "COP": {"CO"},
    "ARS": {"AR"},
    "CLP": {"CL"},
    "PEN": {"PE"},
    "UAH": {"UA"},
    "CRC": {"CR"},
}

# Commerçants de confiance (réducteurs de score)
TRUSTED_KEYWORDS = [
    "hotel", "hôtel", "airlines", "air ", "sncf", "ratp", "amazon",
    "apple", "google", "microsoft", "carrefour", "auchan", "fnac",
    "decathlon", "ikea", "uber", "netflix", "spotify", "booking",
    "airbnb", "paypal", "stripe", "visa", "mastercard", "total",
    "leclerc", "lidl", "aldi", "intermarché", "casino", "monoprix",
    "boulanger", "darty", "cdiscount", "orange", "sfr", "bouygues",
    "edf", "engie", "veolia", "sap", "oracle", "ibm", "dell", "hp",
]


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def _parse_amount(raw) -> float | None:
    """Convertit la valeur brute en float, retourne None si invalide."""
    if raw is None or raw == "":
        return None
    try:
        val = float(raw)
        # NaN et Inf ne sont pas des montants valides — les traiter comme manquants
        if val != val or val == float("inf") or val == float("-inf"):
            return None
        return val
    except (ValueError, TypeError):
        return None


def _parse_timestamp(raw) -> datetime | None:
    """Parse une chaîne ISO 8601 en datetime UTC, retourne None si invalide."""
    if not raw:
        return None
    try:
        s = str(raw).strip()
        if not s:
            return None
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Distance en km entre deux points géographiques (formule de Haversine)."""
    R = 6371.0
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlambda = radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlambda / 2) ** 2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))


def _distance_between_countries(c1: str, c2: str) -> float | None:
    """Retourne la distance en km entre deux pays (centres approx.), ou None."""
    coords1 = COUNTRY_COORDS.get(c1.upper() if c1 else "")
    coords2 = COUNTRY_COORDS.get(c2.upper() if c2 else "")
    if coords1 and coords2:
        return _haversine_km(*coords1, *coords2)
    return None


def _compute_stddev(values: list[float]) -> float:
    """Écart-type d'une liste de flottants (population)."""
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return variance ** 0.5


# ---------------------------------------------------------------------------
# Fonction principale
# ---------------------------------------------------------------------------

def detect_fraud(transactions: list[dict]) -> list[dict]:
    """
    Analyse un lot de transactions et retourne un résultat par transaction.

    Chaque résultat :
        {
            "transaction_id": str,
            "fraud_score":    float (0.0 – 1.0),
            "is_suspicious":  bool,
            "reason":         str,
        }
    """
    # Sécurité : toujours retourner une liste, même si l'entrée est invalide
    if not isinstance(transactions, list):
        return []

    # --- 1. Pré-calcul de l'historique par utilisateur ---
    # user_amounts[uid] = list of (amount, tid) — pour exclure la tx courante
    user_amount_pairs: dict[str, list[tuple[float, str]]] = defaultdict(list)
    user_events: dict[str, list[tuple[datetime, str, str]]] = defaultdict(list)
    # user_events[uid] = [(timestamp, country, transaction_id), ...]

    seen_ids: set = set()   # détection de doublons d'ID

    # Premier passage : collecter les données propres
    for tx in transactions:
        if not isinstance(tx, dict):
            continue
        uid = str(tx.get("user_id") or "").strip()
        amount = _parse_amount(tx.get("amount"))
        ts = _parse_timestamp(tx.get("timestamp"))
        country = str(tx.get("country") or "").strip().upper()
        tid = str(tx.get("transaction_id") or "").strip()

        if amount is not None and amount > 0:
            user_amount_pairs[uid].append((amount, tid))
        if ts and country:
            user_events[uid].append((ts, country, tid))

    # Trier les événements chronologiquement par utilisateur
    for uid in user_events:
        user_events[uid].sort(key=lambda x: x[0])

    # --- 2. Analyse transaction par transaction ---
    results = []
    seen_ids_ordered: list = []  # pour respecter l'ordre de traitement

    for tx in transactions:
        # Robustesse maximale : si tx n'est pas un dict, on le saute silencieusement
        # (on ne produit PAS de résultat fantôme pour les entrées invalides non-dict)
        if not isinstance(tx, dict):
            continue

        tid = str(tx.get("transaction_id") or "").strip()
        uid = str(tx.get("user_id") or "").strip()
        amount = _parse_amount(tx.get("amount"))
        ts = _parse_timestamp(tx.get("timestamp"))
        country = str(tx.get("country") or "").strip().upper()
        merchant = str(tx.get("merchant") or "").strip()
        card_present = tx.get("card_present")
        currency = str(tx.get("currency") or "").strip().upper()

        score = 0.0
        reasons = []
        # Plancher structurel : certaines anomalies garantissent toujours is_suspicious=True
        # même après les réductions (commerçant de confiance, carte présente).
        structural_floor = 0.0

        # ----------------------------------------------------------------
        # NIVEAU 1 — Anomalies structurelles
        # ----------------------------------------------------------------

        # 1a. Montant manquant, nul ou négatif
        if amount is None:
            score = max(score, 0.7)
            structural_floor = max(structural_floor, SUSPICION_THRESHOLD)
            reasons.append("montant manquant ou non numérique")
        elif amount <= 0:
            score = max(score, 0.8)
            structural_floor = max(structural_floor, SUSPICION_THRESHOLD)
            if amount == 0:
                reasons.append("montant nul (0)")
            else:
                reasons.append(f"montant négatif ({amount:.2f})")

        # 1b. Identifiant de transaction manquant
        if not tid:
            score = max(score, 0.6)
            structural_floor = max(structural_floor, SUSPICION_THRESHOLD)
            reasons.append("identifiant de transaction manquant")

        # 1c. Utilisateur manquant — plancher garanti, non effaçable par les réductions
        if not uid:
            score = max(score, 0.65)
            structural_floor = max(structural_floor, SUSPICION_THRESHOLD)
            reasons.append("identifiant utilisateur manquant")

        # 1d. Doublon exact de transaction_id
        if tid:
            if tid in seen_ids:
                score = max(score, 0.9)
                structural_floor = max(structural_floor, SUSPICION_THRESHOLD)
                reasons.append("transaction dupliquée (même ID)")
            else:
                seen_ids.add(tid)
                seen_ids_ordered.append(tid)

        # 1e. Timestamp manquant (signal faible seul)
        if ts is None:
            score += 0.05
            reasons.append("horodatage manquant ou invalide")

        # 1f. Montant anormalement élevé en absolu (> 50 000 quelle que soit la devise)
        if amount is not None and amount > 50_000:
            score += 0.1
            reasons.append(f"montant très élevé en absolu ({amount:,.0f})")

        # ----------------------------------------------------------------
        # NIVEAU 2 — Logique métier
        # ----------------------------------------------------------------

        if amount is not None and amount > 0 and uid:
            # Historique SANS la transaction courante (évite la dilution)
            history_amounts = [a for a, t in user_amount_pairs[uid] if t != tid]

            if len(history_amounts) >= 3:
                mean_amt = sum(history_amounts) / len(history_amounts)
                std_amt = _compute_stddev(history_amounts)
                if mean_amt > 0 and amount > 3 * mean_amt:
                    ratio = amount / mean_amt
                    contrib = min(0.6, 0.15 * (ratio / 3))
                    score += contrib
                    reasons.append(
                        f"montant {ratio:.1f}× supérieur à la moyenne client ({mean_amt:.0f})"
                    )
                # Détection par Z-score (écart-type)
                elif std_amt > 0 and (amount - mean_amt) / std_amt > 4:
                    z = (amount - mean_amt) / std_amt
                    score += min(0.3, 0.05 * z)
                    reasons.append(
                        f"montant anormal : Z-score={z:.1f} (écart-type={std_amt:.0f})"
                    )
            elif len(history_amounts) == 2:
                mean_amt = sum(history_amounts) / 2
                if mean_amt > 0 and amount > 5 * mean_amt:
                    ratio = amount / mean_amt
                    score += min(0.25, 0.1 * (ratio / 5))
                    reasons.append(
                        f"montant {ratio:.1f}× supérieur à l'historique limité ({mean_amt:.0f})"
                    )
            elif len(history_amounts) == 1:
                # Historique d'une seule transaction : seuil plus conservateur (×8)
                hist_amt = history_amounts[0]
                if hist_amt > 0 and amount > 8 * hist_amt:
                    ratio = amount / hist_amt
                    contrib = min(0.30, 0.10 * (ratio / 8))
                    score += contrib
                    reasons.append(
                        f"montant {ratio:.1f}× supérieur à la seule transaction historique ({hist_amt:.0f})"
                    )
            elif len(history_amounts) == 0 and amount > 5000:
                # Premier achat très élevé, pas d'historique → signal faible
                score += 0.1
                reasons.append("premier achat de montant très élevé, sans historique")

        # Fréquence de transactions suspecte : >= 2 autres transactions en 5 minutes
        if ts and uid:
            window_seconds = 5 * 60
            events_in_window = [
                e for e in user_events[uid]
                if abs((e[0] - ts).total_seconds()) <= window_seconds
                and e[2] != tid  # ne pas compter soi-même
            ]
            n_others = len(events_in_window)
            if n_others >= 2:
                # min(0.55, 0.11 * total) → 5 tx en 5 min = 0.55 (résiste à -0.05 carte)
                contrib = min(0.55, 0.11 * (n_others + 1))
                score += contrib
                reasons.append(
                    f"{n_others + 1} transactions en 5 min pour cet utilisateur"
                )

        # Incohérence géographique : deux pays distants en moins de 4 heures
        if ts and uid and country:
            events = user_events[uid]
            current_idx = next(
                (i for i, e in enumerate(events) if e[2] == tid), None
            )
            if current_idx is not None:
                for prev_ts, prev_country, _prev_tid in reversed(events[:current_idx]):
                    delta_hours = abs((ts - prev_ts).total_seconds()) / 3600
                    if delta_hours > 4:
                        break
                    if prev_country and prev_country != country:
                        dist_km = _distance_between_countries(prev_country, country)
                        if dist_km is not None:
                            if delta_hours > 0:
                                speed = dist_km / delta_hours
                            else:
                                speed = float("inf")
                            if speed > 900:
                                score += 0.55  # assez fort pour survivre à -0.05 (carte)
                                reasons.append(
                                    f"déplacement physiquement impossible : "
                                    f"{prev_country}→{country} "
                                    f"({dist_km:.0f} km en {delta_hours:.2f}h, "
                                    f"{speed:.0f} km/h)"
                                )
                            elif speed > 500:
                                score += 0.3
                                reasons.append(
                                    f"déplacement très rapide : "
                                    f"{prev_country}→{country} "
                                    f"({dist_km:.0f} km en {delta_hours:.2f}h, "
                                    f"{speed:.0f} km/h)"
                                )
                        break

        # Pays à risque élevé
        if country and country in HIGH_RISK_COUNTRIES:
            score += 0.2
            reasons.append(f"pays à risque élevé ({country})")

        # Carte non présente + montant élevé
        # Un achat CNP (Card-Not-Present) > 1 000 est un signal fort de fraude
        if card_present is False and amount is not None and amount > 1000:
            score += 0.50
            reasons.append(f"transaction sans carte pour un montant élevé ({amount:.0f})")

        # Devise manquante sur une transaction valide
        if not currency and amount is not None and amount > 0:
            score += 0.05
            reasons.append("devise manquante")

        # ----------------------------------------------------------------
        # NIVEAU 3 — Finesse : ajustements pour éviter les faux positifs
        # ----------------------------------------------------------------

        # Commerçants connus légitimes → légère réduction de score
        merchant_lower = merchant.lower()
        if any(kw in merchant_lower for kw in TRUSTED_KEYWORDS):
            score = max(0.0, score - 0.1)

        # Carte présente → contexte plus sûr
        if card_present is True:
            score = max(0.0, score - 0.05)

        # Devise cohérente avec le pays
        if currency and country:
            expected_countries = CURRENCY_COUNTRY_MAP.get(currency, set())
            if expected_countries and country not in expected_countries:
                score += 0.05
                reasons.append(
                    f"devise {currency} inhabituelle pour le pays {country}"
                )

        # Contexte de voyage légitime : commerçant de confiance dans un pays étranger
        # (ex: hôtel ou compagnie aérienne → voyage normal, réduire l'alarme géo)
        if any(kw in merchant_lower for kw in ["hotel", "hôtel", "airlines", "air "]):
            # Réduction supplémentaire sur les alertes de déplacement rapide
            # (mais pas les impossibles)
            score = max(0.0, score - 0.05)

        # ----------------------------------------------------------------
        # Clamp final du score (avec plancher structurel)
        # ----------------------------------------------------------------
        # Les réductions (commerçant de confiance, carte présente) ne peuvent pas
        # effacer les anomalies structurelles garantissant la suspicion.
        score = round(min(1.0, max(structural_floor, score)), 4)
        is_suspicious = score >= SUSPICION_THRESHOLD

        # Construire la raison lisible
        if reasons:
            reason_text = "; ".join(reasons)
        else:
            reason_text = "aucune anomalie détectée"

        results.append({
            "transaction_id": tid,
            "fraud_score": score,
            "is_suspicious": is_suspicious,
            "reason": reason_text,
        })

    return results


# ---------------------------------------------------------------------------
# Lecture du CSV (fournie par les organisateurs — ne pas modifier)
# ---------------------------------------------------------------------------

def load_transactions(filepath: str) -> list[dict]:
    """Charge les transactions depuis un fichier CSV."""
    transactions = []
    try:
        with open(filepath, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Normalisation basique
                for k, v in row.items():
                    if isinstance(v, str):
                        row[k] = v.strip()
                # card_present : convertir en booléen
                cp = row.get("card_present", "").lower()
                if cp in ("true", "1", "yes", "oui"):
                    row["card_present"] = True
                elif cp in ("false", "0", "no", "non"):
                    row["card_present"] = False
                else:
                    row["card_present"] = None
                transactions.append(row)
    except FileNotFoundError:
        pass  # retourne liste vide si le fichier est absent
    except Exception:
        pass  # robustesse maximale
    return transactions


# ---------------------------------------------------------------------------
# Point d'entrée (test rapide en local)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    import json

    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_transactions.csv"
    txs = load_transactions(path)
    if not txs:
        print("Aucun fichier trouvé — utilisation des données de démo.", file=sys.stderr)
        txs = [
            {
                "transaction_id": "T001",
                "timestamp": "2026-06-05T10:00:00+00:00",
                "user_id": "U1",
                "amount": "150.00",
                "currency": "EUR",
                "merchant": "Carrefour",
                "country": "FR",
                "card_present": True,
            },
            {
                "transaction_id": "T002",
                "timestamp": "2026-06-05T10:01:00+00:00",
                "user_id": "U1",
                "amount": "-50.00",
                "currency": "EUR",
                "merchant": "SomeMerchant",
                "country": "FR",
                "card_present": False,
            },
            {
                "transaction_id": "T003",
                "timestamp": "2026-06-05T10:30:00+00:00",
                "user_id": "U1",
                "amount": "15000.00",
                "currency": "USD",
                "merchant": "LuxuryStore",
                "country": "US",
                "card_present": False,
            },
            {
                "transaction_id": "T004",
                "timestamp": "",
                "user_id": "",
                "amount": "",
                "currency": "XOF",
                "merchant": "",
                "country": "TG",
                "card_present": None,
            },
        ]
        for tx in txs:
            if not isinstance(tx.get("card_present"), bool):
                cp = str(tx.get("card_present", "")).lower()
                tx["card_present"] = True if cp in ("true", "1") else (
                    False if cp in ("false", "0") else None
                )

    results = detect_fraud(txs)
    print(json.dumps(results, indent=2, ensure_ascii=False))
