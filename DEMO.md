# Scénario de démonstration orale (≈ 7 minutes)

Préparation : `python -m streamlit run app.py`, actif SPY.

1. **Cadrage (1 min)** — Rappeler l'objectif éducatif et l'univers (5 ETF en USD). Montrer l'onglet « Hypothèses » : chaque paramètre est une hypothèse saisie, aucune n'est une donnée de marché.
2. **Mise à jour des données (1 min)** — Cliquer sur « Mettre à jour les données ». Montrer le bandeau vert « à jour » et distinguer : dernière barre (jour de bourse), récupération UTC, dernière cotation (ou « non disponible »). Ouvrir l'onglet « Traçabilité » : la ligne vient d'être ajoutée.
3. **Robustesse (1 min)** — Couper le réseau, recliquer : le bandeau passe en orange « données issues du CACHE » avec l'erreur ; les graphiques restent affichés. *(Si le réseau ne peut pas être coupé : montrer le test `test_echec_conserve_le_cache_et_le_signale`.)*
4. **Lecture des signaux (1 min)** — Onglets Prix puis Z-score : expliquer le franchissement de −2 et la sortie à −0,5 ; montrer qu'un signal en `t` agit en `t+1` (onglet Positions).
5. **Changer une hypothèse (2 min)** — Porter les frais de 5 à 20 bps : le capital net baisse, le brut ne change pas. Passer la fenêtre de 20 à 40 jours : le nombre de transactions chute (36 → 17 en Test pour SPY) et le rendement baisse. Revenir à 20 jours. Option : décalage à 2 barres.
6. **Réglage vs Test (1 min)** — Onglet « Réglage vs Test » : dates de séparation, comparaison à l'achat-conservation, avertissement sur le faible nombre de transactions. Sélectionner TLT pour montrer un cas où le retour à la moyenne échoue.
7. **Lecture critique (conclusion)** — Peu de transactions, forte sensibilité aux paramètres, régime 2020-2026 particulier, exécution à la clôture optimiste, pas de coût d'emprunt : aucune garantie de performance future.

Questions probables : *Pourquoi le Test ne sert-il pas à choisir les paramètres ?* (risque de surajustement). *Pourquoi un décalage ?* (éviter d'utiliser l'information de `t` pour gagner le rendement de `t`). *Les données sont-elles en temps réel ?* (non : barres quotidiennes, possible retard).
