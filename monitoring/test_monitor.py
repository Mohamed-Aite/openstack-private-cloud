"""Tests de monitor.py avec une API OpenStack simulée : python3 -m unittest"""
import datetime
import json
import os
import tempfile
import unittest
from unittest import mock

import monitor

JOUR = datetime.datetime(2026, 4, 10, 10, 0)
A, B, C = "ACTIVE", "SHUTOFF", "PAUSED"


class TestMonitor(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.chemin = os.path.join(dossier.name, "sla.json")

    def verifier(self, maintenant=JOUR, erreur=None, **statuts):
        instances = {f"id-{nom}": (nom, statut) for nom, statut in statuts.items()}
        with mock.patch.object(monitor, "lire_instances",
                               return_value=instances, side_effect=erreur):
            self.ok = monitor.verifier_instances(self.chemin, maintenant)
        with open(self.chemin, encoding="utf-8") as fichier:
            return json.load(fichier)

    def test_toutes_actives(self):
        sla = self.verifier(centos=A, saas=A, cirros=A)
        self.assertEqual(sla["disponibilite_actuelle"], 100.0)
        self.assertTrue(sla["sla_respecte"])

    def test_une_panne_sur_trois(self):
        sla = self.verifier(centos=A, saas=C, cirros=A)
        self.assertEqual(sla["disponibilite_actuelle"], 66.67)
        self.assertFalse(sla["sla_respecte"])
        self.assertEqual(sla["instances"]["id-saas"]["disponibilite"], 0.0)
        self.assertEqual(sla["instances"]["id-centos"]["disponibilite"], 100.0)

    def test_seuil_sur_une_journee(self):
        for pannes, respecte in ((1, True), (2, False)):
            if os.path.exists(self.chemin):
                os.remove(self.chemin)
            for i in range(288):
                sla = self.verifier(centos=B if i < pannes else A)
            self.assertEqual(sla["sla_respecte"], respecte)

    def test_moyenne_ne_cache_pas_une_panne(self):
        for i in range(100):
            sla = self.verifier(vm1=B if i == 0 else A, vm2=A, vm3=A)
        self.assertGreater(sla["disponibilite_actuelle"], 99.5)
        self.assertFalse(sla["sla_respecte"])

    def test_nouveau_jour(self):
        self.verifier(centos=B)
        sla = self.verifier(JOUR + datetime.timedelta(days=1), centos=A)
        self.assertEqual(sla["verifications_totales"], 1)
        self.assertTrue(sla["sla_respecte"])
        self.assertEqual(sla["historique"][0]["date"], "2026-04-10")
        self.assertFalse(sla["historique"][0]["sla_respecte"])

    def test_instance_disparue(self):
        self.verifier(centos=A)
        sla = self.verifier()
        self.assertEqual(sla["instances"]["id-centos"]["statut"], "ABSENTE")
        self.assertFalse(sla["sla_respecte"])

    def test_api_en_panne(self):
        self.verifier(centos=A)
        sla = self.verifier(erreur=ConnectionError("API injoignable"))
        self.assertFalse(self.ok)
        self.assertEqual(sla["erreurs_api"], 1)
        self.assertEqual(sla["verifications_totales"], 1)

    def test_aucune_donnee(self):
        sla = self.verifier(erreur=ConnectionError("API injoignable"))
        self.assertIsNone(sla["disponibilite_actuelle"])
        self.assertIsNone(sla["sla_respecte"])

    def test_ancien_format(self):
        with open(self.chemin, "w", encoding="utf-8") as fichier:
            json.dump({"objectif_disponibilite": 99.9, "verifications_totales": 5,
                       "verifications_reussies": 0, "disponibilite_actuelle": 0.0,
                       "sla_respecte": False, "derniere_mise_a_jour": ""}, fichier)
        sla = self.verifier(centos=A)
        self.assertEqual(sla["objectif_disponibilite"], 99.9)
        self.assertEqual(sla["disponibilite_actuelle"], 100.0)


if __name__ == "__main__":
    unittest.main()
