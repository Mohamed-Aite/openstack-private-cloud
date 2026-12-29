import datetime
import json
import os
import sys

import openstack

# Chemin absolu par défaut (obligatoire pour l'automatisation avec Cron)
CHEMIN_SLA = os.environ.get("SLA_FILE", "/opt/stack/sla.json")
OBJECTIF_PAR_DEFAUT = 99.5


def nouveau_rapport(objectif, date, historique=None):
    return {
        "objectif_disponibilite": objectif,
        "date": date,
        "verifications_totales": 0,
        "verifications_reussies": 0,
        # Inconnus (null) tant qu'aucune instance n'a été vérifiée
        "disponibilite_actuelle": None,
        "sla_respecte": None,
        "erreurs_api": 0,
        "derniere_mise_a_jour": None,
        "instances": {},
        "historique": historique or [],
    }


def charger_rapport(chemin, date):
    """Lit le rapport du jour, ou en commence un nouveau si la date a changé."""
    if not os.path.exists(chemin):
        return nouveau_rapport(OBJECTIF_PAR_DEFAUT, date)

    with open(chemin, "r", encoding="utf-8") as fichier:
        sla = json.load(fichier)

    if sla.get("date") == date:
        return sla

    # Nouveau jour : on archive le résultat précédent et on remet les compteurs à zéro
    historique = sla.get("historique", [])
    if sla.get("date") and (sla["verifications_totales"] or sla["erreurs_api"]):
        historique.append({
            "date": sla["date"],
            "disponibilite": sla["disponibilite_actuelle"],
            "sla_respecte": sla["sla_respecte"],
            "erreurs_api": sla["erreurs_api"],
            "instances": {
                vm["nom"] + " (" + id_vm[:8] + ")": vm["disponibilite"]
                for id_vm, vm in sla["instances"].items()
            },
        })
    return nouveau_rapport(sla["objectif_disponibilite"], date, historique)


def lire_instances():
    """Retourne {id: (nom, statut)} pour les instances de tous les projets."""
    conn = openstack.connect()
    # Sans all_projects, Nova ne liste que les instances du projet courant
    return {s.id: (s.name, s.status) for s in conn.compute.servers(all_projects=True)}


def taux(reussies, totales):
    return round(reussies / totales * 100, 2) if totales else None


def mettre_a_jour(sla, instances):
    """Ajoute une vérification à chaque instance, puis recalcule les taux."""
    for id_vm, (nom, statut) in instances.items():
        vm = sla["instances"].setdefault(
            id_vm, {"verifications_totales": 0, "verifications_reussies": 0})
        vm["nom"] = nom
        vm["statut"] = statut

    objectif = sla["objectif_disponibilite"]
    for id_vm, vm in sla["instances"].items():
        # Une instance vue plus tôt dans la journée et disparue depuis est indisponible
        if id_vm not in instances:
            vm["statut"] = "ABSENTE"
        vm["verifications_totales"] += 1
        if vm["statut"] == "ACTIVE":
            vm["verifications_reussies"] += 1
        vm["disponibilite"] = taux(vm["verifications_reussies"], vm["verifications_totales"])
        vm["sla_respecte"] = vm["disponibilite"] >= objectif

    vms = sla["instances"].values()
    sla["verifications_totales"] = sum(vm["verifications_totales"] for vm in vms)
    sla["verifications_reussies"] = sum(vm["verifications_reussies"] for vm in vms)
    sla["disponibilite_actuelle"] = taux(
        sla["verifications_reussies"], sla["verifications_totales"])
    # Le SLA est respecté seulement si chaque instance atteint l'objectif :
    # une moyenne cacherait la panne d'une seule machine
    sla["sla_respecte"] = all(vm["sla_respecte"] for vm in vms) if vms else None


def enregistrer(sla, chemin):
    """Écrit dans un fichier temporaire, pour ne jamais laisser un JSON incomplet."""
    temporaire = chemin + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as fichier:
        json.dump(sla, fichier, indent=4, ensure_ascii=False)
    os.replace(temporaire, chemin)


def verifier_instances(chemin=CHEMIN_SLA, maintenant=None):
    maintenant = maintenant or datetime.datetime.now()
    sla = charger_rapport(chemin, maintenant.date().isoformat())
    reussi = True

    try:
        mettre_a_jour(sla, lire_instances())
    except Exception as erreur:
        # L'API ne répond pas : l'état des instances est inconnu, donc on
        # note l'erreur sans la compter comme une panne des machines
        sla["erreurs_api"] += 1
        reussi = False
        print(f"{maintenant} - Erreur API : {erreur}", file=sys.stderr)

    sla["derniere_mise_a_jour"] = str(maintenant)
    enregistrer(sla, chemin)
    return reussi


if __name__ == "__main__":
    sys.exit(0 if verifier_instances() else 1)
