import openstack
import json
import datetime

# Définition des chemins absolus (obligatoire pour l'automatisation avec Cron)
CHEMIN_SLA = "/opt/stack/sla.json"

def verifier_instances():
    # 1. Authentification : Connexion à l'API d'OpenStack (Nova, Keystone, etc.)
    conn = openstack.connect()

    # 2. Lecture du contrat SLA actuel
    with open(CHEMIN_SLA, 'r') as fichier:
        sla = json.load(fichier)

    # 3. Récupération de l'état des instances via le service de calcul (Nova)
    # On suppose que l'instance est hors ligne, sauf preuve du contraire
    instance_active = False
    for serveur in conn.compute.servers():
        if serveur.status == 'ACTIVE':
            instance_active = True
            break # Dès qu'on trouve une instance active, on valide le test

    # 4. Mise à jour des compteurs mathématiques
    sla["verifications_totales"] += 1
    if instance_active:
        sla["verifications_reussies"] += 1

    # 5. Calcul du taux de disponibilité
    taux = (sla["verifications_reussies"] / sla["verifications_totales"]) * 100
    sla["disponibilite_actuelle"] = round(taux, 2)

    # 6. Évaluation du contrat (Respecté ou Non)
    sla["sla_respecte"] = sla["disponibilite_actuelle"] >= sla["objectif_disponibilite"]
    sla["derniere_mise_a_jour"] = str(datetime.datetime.now())

    # 7. Écriture du rapport généré dans le fichier JSON
    with open(CHEMIN_SLA, 'w') as fichier:
        json.dump(sla, fichier, indent=4)

if __name__ == "__main__":
    verifier_instances()
