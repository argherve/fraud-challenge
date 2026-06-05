"""
tests/test_fraud.py — Tests publics du Hackathon INTELO2026
Détection de fraude financière.

Structure : 21 tests publics répartis en 3 niveaux.
"""

import pytest
import sys
import os

# Assure que le répertoire racine est dans le path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fraud_detection import detect_fraud, load_transactions


# ===========================================================================
# Helpers
# ===========================================================================

def _make_tx(**kwargs) -> dict:
    """Crée une transaction avec des valeurs par défaut sensées."""
    base = {
        "transaction_id": "TX-DEFAULT",
        "timestamp": "2026-01-15T10:00:00+00:00",
        "user_id": "USER-DEFAULT",
        "amount": "100.00",
        "currency": "EUR",
        "merchant": "NormalShop",
        "country": "FR",
        "card_present": True,
    }
    base.update(kwargs)
    return base


def _result_for(results: list[dict], tid: str) -> dict | None:
    """Retourne le résultat correspondant à un transaction_id donné."""
    for r in results:
        if r.get("transaction_id") == tid:
            return r
    return None


# ===========================================================================
# NIVEAU 1 — Fondamentaux (9 tests)
# ===========================================================================

class TestNiveau1Format:
    """Tests sur le format de sortie et la robustesse."""

    def test_output_is_list(self):
        """La sortie doit toujours être une liste."""
        result = detect_fraud([])
        assert isinstance(result, list)

    def test_output_same_length_as_input(self):
        """Un résultat par transaction."""
        txs = [_make_tx(transaction_id=f"T{i}") for i in range(5)]
        results = detect_fraud(txs)
        assert len(results) == 5

    def test_output_has_required_keys(self):
        """Chaque résultat contient les 4 clés requises."""
        txs = [_make_tx()]
        results = detect_fraud(txs)
        assert len(results) == 1
        r = results[0]
        assert "transaction_id" in r
        assert "fraud_score" in r
        assert "is_suspicious" in r
        assert "reason" in r

    def test_fraud_score_between_0_and_1(self):
        """Le score est toujours dans [0.0, 1.0]."""
        txs = [
            _make_tx(transaction_id="T1", amount="999999"),
            _make_tx(transaction_id="T2", amount="-1"),
            _make_tx(transaction_id="T3", amount="0"),
            _make_tx(transaction_id="T4", amount=None),
        ]
        results = detect_fraud(txs)
        for r in results:
            assert 0.0 <= r["fraud_score"] <= 1.0, f"Score hors bornes : {r}"

    def test_is_suspicious_is_bool(self):
        """is_suspicious doit être un booléen."""
        txs = [_make_tx()]
        results = detect_fraud(txs)
        assert isinstance(results[0]["is_suspicious"], bool)

    def test_reason_is_string(self):
        """reason doit être une chaîne de caractères."""
        txs = [_make_tx()]
        results = detect_fraud(txs)
        assert isinstance(results[0]["reason"], str)

    def test_negative_amount_is_suspicious(self):
        """Un montant négatif doit être signalé."""
        txs = [_make_tx(transaction_id="NEG", amount="-50.00")]
        results = detect_fraud(txs)
        assert results[0]["is_suspicious"] is True, "Montant négatif non signalé"
        assert results[0]["fraud_score"] >= 0.5

    def test_zero_amount_is_suspicious(self):
        """Un montant nul doit être signalé."""
        txs = [_make_tx(transaction_id="ZERO", amount="0")]
        results = detect_fraud(txs)
        assert results[0]["is_suspicious"] is True, "Montant nul non signalé"

    def test_missing_amount_is_suspicious(self):
        """Un montant manquant doit être signalé."""
        txs = [_make_tx(transaction_id="NOAMT", amount=None)]
        results = detect_fraud(txs)
        assert results[0]["is_suspicious"] is True, "Montant manquant non signalé"
        assert results[0]["fraud_score"] >= 0.5


class TestNiveau1Robustesse:
    """Tests de robustesse — le programme ne doit jamais planter."""

    def test_no_crash_on_empty_list(self):
        """Entrée vide : pas de crash, liste vide retournée."""
        assert detect_fraud([]) == []

    def test_no_crash_on_all_none_fields(self):
        """Transaction avec tous les champs None : pas de crash."""
        tx = {
            "transaction_id": None,
            "timestamp": None,
            "user_id": None,
            "amount": None,
            "currency": None,
            "merchant": None,
            "country": None,
            "card_present": None,
        }
        results = detect_fraud([tx])
        assert len(results) == 1

    def test_no_crash_on_missing_keys(self):
        """Transaction sans aucune clé : pas de crash."""
        results = detect_fraud([{}])
        assert len(results) == 1

    def test_no_crash_on_non_numeric_amount(self):
        """Montant non numérique : pas de crash."""
        txs = [_make_tx(amount="abc"), _make_tx(amount=""), _make_tx(amount="1e2")]
        results = detect_fraud(txs)
        assert len(results) == 3

    def test_no_crash_on_invalid_timestamp(self):
        """Timestamp invalide : pas de crash."""
        txs = [
            _make_tx(timestamp="not-a-date"),
            _make_tx(timestamp="2026-99-99"),
            _make_tx(timestamp=12345),
        ]
        results = detect_fraud(txs)
        assert len(results) == 3


# ===========================================================================
# NIVEAU 2 — Logique métier (8 tests)
# ===========================================================================

class TestNiveau2LogiqueMetier:
    """Tests sur les règles métier de détection."""

    def test_normal_transaction_not_suspicious(self):
        """Une transaction normale ne doit pas être suspecte."""
        txs = [
            _make_tx(transaction_id="N1", amount="120.00"),
            _make_tx(transaction_id="N2", amount="130.00"),
            _make_tx(transaction_id="N3", amount="115.00"),
            _make_tx(transaction_id="N4", amount="125.00"),
        ]
        results = detect_fraud(txs)
        # Les transactions normales homogènes ne doivent pas être massivement suspectes
        normal_suspicious = sum(1 for r in results if r["is_suspicious"])
        assert normal_suspicious == 0, f"{normal_suspicious} faux positifs sur transactions normales"

    def test_high_amount_vs_history_suspicious(self):
        """Un montant très supérieur à l'historique doit être signalé."""
        txs = [
            _make_tx(transaction_id="H1", user_id="ALICE", amount="100.00"),
            _make_tx(transaction_id="H2", user_id="ALICE", amount="110.00"),
            _make_tx(transaction_id="H3", user_id="ALICE", amount="95.00"),
            _make_tx(transaction_id="H4", user_id="ALICE", amount="15000.00"),  # suspect
        ]
        results = detect_fraud(txs)
        r = _result_for(results, "H4")
        assert r is not None
        assert r["is_suspicious"] is True, "Montant anormal vs historique non signalé"
        assert r["fraud_score"] >= 0.5

    def test_high_frequency_suspicious(self):
        """Plus de 3 transactions en 5 minutes = suspect."""
        txs = [
            _make_tx(transaction_id="F1", user_id="BOB",
                     timestamp="2026-01-15T10:00:00+00:00", amount="50"),
            _make_tx(transaction_id="F2", user_id="BOB",
                     timestamp="2026-01-15T10:01:00+00:00", amount="60"),
            _make_tx(transaction_id="F3", user_id="BOB",
                     timestamp="2026-01-15T10:02:00+00:00", amount="55"),
            _make_tx(transaction_id="F4", user_id="BOB",
                     timestamp="2026-01-15T10:03:00+00:00", amount="65"),
            _make_tx(transaction_id="F5", user_id="BOB",
                     timestamp="2026-01-15T10:04:00+00:00", amount="70"),
        ]
        results = detect_fraud(txs)
        # Au moins une transaction de la rafale doit être suspecte
        suspicious = [r for r in results if r["is_suspicious"]]
        assert len(suspicious) >= 1, "Aucune transaction fréquente signalée"

    def test_impossible_travel_suspicious(self):
        """Déplacement géographique impossible en < 2h."""
        txs = [
            _make_tx(transaction_id="GEO1", user_id="CAROL",
                     timestamp="2026-01-15T08:00:00+00:00",
                     country="FR", amount="200"),
            _make_tx(transaction_id="GEO2", user_id="CAROL",
                     timestamp="2026-01-15T08:30:00+00:00",
                     country="US", amount="5000"),  # FR→US en 30min = impossible
        ]
        results = detect_fraud(txs)
        r = _result_for(results, "GEO2")
        assert r is not None
        assert r["is_suspicious"] is True, "Déplacement impossible non détecté"

    def test_high_risk_country_increases_score(self):
        """Les pays à risque élevé augmentent le score."""
        tx_normal = _make_tx(transaction_id="SAFE", country="FR")
        tx_risky = _make_tx(transaction_id="RISKY", country="KP")
        results = detect_fraud([tx_normal, tx_risky])
        score_normal = _result_for(results, "SAFE")["fraud_score"]
        score_risky = _result_for(results, "RISKY")["fraud_score"]
        assert score_risky > score_normal, "Pays à risque ne majoré pas le score"

    def test_card_not_present_high_amount(self):
        """Transaction sans carte + montant élevé = suspecte."""
        txs = [_make_tx(transaction_id="NCP", amount="5000", card_present=False)]
        results = detect_fraud(txs)
        assert results[0]["fraud_score"] > 0.1, "Carte absente + montant élevé non pénalisé"

    def test_duplicate_transaction_id_suspicious(self):
        """Un ID dupliqué doit être signalé comme suspect."""
        txs = [
            _make_tx(transaction_id="DUP", amount="100"),
            _make_tx(transaction_id="DUP", amount="200"),
        ]
        results = detect_fraud(txs)
        assert len(results) == 2
        # La deuxième occurrence du même ID doit être suspecte
        assert results[1]["is_suspicious"] is True, "Doublon d'ID non signalé"

    def test_missing_user_id_suspicious(self):
        """Un utilisateur manquant doit augmenter le score."""
        txs = [_make_tx(transaction_id="NOUID", user_id=None)]
        results = detect_fraud(txs)
        assert results[0]["fraud_score"] >= 0.5, "user_id manquant non pénalisé"


# ===========================================================================
# NIVEAU 3 — Finesse (4 tests)
# ===========================================================================

class TestNiveau3Finesse:
    """Tests de finesse : éviter les faux positifs."""

    def test_trusted_merchant_reduces_score(self):
        """Un commerçant de confiance réduit le score."""
        tx_unknown = _make_tx(transaction_id="UNK", merchant="ShopXYZ123", amount="200")
        tx_trusted = _make_tx(transaction_id="TRUST", merchant="Amazon", amount="200")
        results = detect_fraud([tx_unknown, tx_trusted])
        score_unk = _result_for(results, "UNK")["fraud_score"]
        score_trust = _result_for(results, "TRUST")["fraud_score"]
        assert score_trust <= score_unk, "Commerçant de confiance ne réduit pas le score"

    def test_card_present_reduces_score(self):
        """Carte présente réduit le score."""
        tx_cp = _make_tx(transaction_id="CP", card_present=True)
        tx_cnp = _make_tx(transaction_id="CNP", card_present=False)
        results = detect_fraud([tx_cp, tx_cnp])
        score_cp = _result_for(results, "CP")["fraud_score"]
        score_cnp = _result_for(results, "CNP")["fraud_score"]
        assert score_cp <= score_cnp, "Carte présente ne réduit pas le score"

    def test_reason_not_empty(self):
        """Le champ reason n'est jamais vide."""
        txs = [
            _make_tx(transaction_id="R1"),
            _make_tx(transaction_id="R2", amount="-1"),
            _make_tx(transaction_id="R3", amount=None),
        ]
        results = detect_fraud(txs)
        for r in results:
            assert r["reason"] and len(r["reason"]) > 0, f"reason vide pour {r['transaction_id']}"

    def test_csv_loading_and_detection(self):
        """Chargement CSV + détection complète sans crash."""
        csv_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data", "sample_transactions.csv"
        )
        if not os.path.exists(csv_path):
            pytest.skip("Fichier CSV de démo introuvable")
        txs = load_transactions(csv_path)
        assert len(txs) > 0
        results = detect_fraud(txs)
        assert len(results) == len(txs)
        for r in results:
            assert "fraud_score" in r
            assert 0.0 <= r["fraud_score"] <= 1.0
