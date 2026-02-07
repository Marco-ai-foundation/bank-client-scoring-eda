"""
clean.py - Nettoyage et Feature Engineering du dataset bancaire
Transforme les données brutes en features exploitables pour le scoring
"""

import pandas as pd
import numpy as np
import os

# === CONFIGURATION ===
PROJECT_ROOT = r"C:\Projets\PYTHON\bank-client-scoring-eda"
RAW_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "cs-training.csv")
CLEANED_PATH = os.path.join(PROJECT_ROOT, "data", "cleaned", "clients_clean.csv")
os.makedirs(os.path.join(PROJECT_ROOT, "data", "cleaned"), exist_ok=True)


def charger_donnees():
    """Charge et prépare les données brutes."""
    df = pd.read_csv(RAW_PATH)

    # Supprimer la colonne index inutile
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])

    print(f"Données chargées : {df.shape[0]} lignes x {df.shape[1]} colonnes")
    return df


# ============================================================
# ÉTAPE 1 : NETTOYAGE
# ============================================================
def nettoyer(df):
    """Pipeline de nettoyage des données."""
    print("\n" + "=" * 60)
    print("NETTOYAGE DES DONNÉES")
    print("=" * 60)
    df = df.copy()

    # --- 1a. Valeurs manquantes : MonthlyIncome (19.82%) ---
    # Stratégie : imputer par la MÉDIANE par tranche d'âge
    # Pourquoi ? Un jeune de 25 ans n'a pas le même revenu qu'un senior de 55 ans
    # La médiane par groupe est plus précise que la médiane globale
    print("\n[1] Imputation de MonthlyIncome par médiane par tranche d'âge...")

    df["tranche_age_temp"] = pd.cut(df["age"],
                                     bins=[0, 30, 40, 50, 60, 100],
                                     labels=["<30", "30-40", "40-50", "50-60", "60+"])

    for tranche in df["tranche_age_temp"].unique():
        if pd.isna(tranche):
            continue
        mask = (df["tranche_age_temp"] == tranche) & (df["MonthlyIncome"].isnull())
        mediane = df.loc[df["tranche_age_temp"] == tranche, "MonthlyIncome"].median()
        df.loc[mask, "MonthlyIncome"] = mediane
        n_imputed = mask.sum()
        if n_imputed > 0:
            print(f"    {tranche} : {n_imputed} valeurs → médiane {mediane:,.0f}$")

    # Les quelques NaN restants (si l'âge est aussi bizarre)
    df["MonthlyIncome"] = df["MonthlyIncome"].fillna(df["MonthlyIncome"].median())
    df = df.drop(columns=["tranche_age_temp"])

    # --- 1b. Valeurs manquantes : NumberOfDependents (2.62%) ---
    # Stratégie : remplacer par 0 (hypothèse : si non renseigné, probablement 0)
    print("\n[2] Imputation de NumberOfDependents...")
    n_missing = df["NumberOfDependents"].isnull().sum()
    df["NumberOfDependents"] = df["NumberOfDependents"].fillna(0)
    print(f"    {n_missing} valeurs remplacées par 0")

    # --- 1c. Outliers extrêmes ---
    print("\n[3] Traitement des outliers...")

    # Âge : un âge de 0 n'a pas de sens
    avant = len(df)
    df = df[df["age"] > 18]
    print(f"    Âge < 18 supprimés : {avant - len(df)} lignes")

    # Retards aberrants : les valeurs 96 et 98 sont des codes spéciaux, pas de vrais retards
    # (c'est documenté dans le dataset Kaggle — 96/98 = données inconnues)
    colonnes_retard = [
        "NumberOfTime30-59DaysPastDueNotWorse",
        "NumberOfTimes90DaysLate",
        "NumberOfTime60-89DaysPastDueNotWorse"
    ]
    for col in colonnes_retard:
        n_aberrants = (df[col] >= 96).sum()
        if n_aberrants > 0:
            mediane = df.loc[df[col] < 96, col].median()
            df.loc[df[col] >= 96, col] = mediane
            print(f"    {col} : {n_aberrants} valeurs aberrantes (96/98) → médiane ({mediane})")

    # RevolvingUtilization : ne devrait pas dépasser 2 (200% d'utilisation)
    avant = len(df)
    df = df[df["RevolvingUtilizationOfUnsecuredLines"] <= 2]
    print(f"    RevolvingUtilization > 2 supprimés : {avant - len(df)} lignes")

    # DebtRatio : des ratios > 10 sont probablement des erreurs
    avant = len(df)
    df = df[df["DebtRatio"] <= 10]
    print(f"    DebtRatio > 10 supprimés : {avant - len(df)} lignes")

    print(f"\n    ✅ Après nettoyage : {df.shape[0]} lignes restantes")
    return df


# ============================================================
# ÉTAPE 2 : FEATURE ENGINEERING
# ============================================================
def creer_features(df):
    """
    Crée de nouvelles colonnes (features) à partir des existantes.

    Le Feature Engineering, c'est l'ART de la Data Science.
    Un bon feature engineering peut améliorer un modèle de 20-30%
    sans changer l'algorithme.

    L'idée : combiner ou transformer les variables existantes
    pour capturer des informations que le modèle ne verrait pas seul.
    """
    print("\n" + "=" * 60)
    print("FEATURE ENGINEERING")
    print("=" * 60)
    df = df.copy()

    # --- Feature 1 : Total des retards ---
    # Un client qui a eu des retards de 30j ET de 90j est plus risqué
    # qu'un client qui a eu un seul type de retard
    df["total_retards"] = (
        df["NumberOfTime30-59DaysPastDueNotWorse"]
        + df["NumberOfTime60-89DaysPastDueNotWorse"]
        + df["NumberOfTimes90DaysLate"]
    )
    print("[1] total_retards = somme de tous les retards")

    # --- Feature 2 : A déjà eu un retard grave (90j+) ---
    # Variable binaire : 1 si au moins un retard de 90j, 0 sinon
    # Plus simple à interpréter pour le Risk Manager
    df["a_retard_grave"] = (df["NumberOfTimes90DaysLate"] > 0).astype(int)
    print("[2] a_retard_grave = 1 si retard 90j+, 0 sinon")

    # --- Feature 3 : Tranche d'âge ---
    # On a vu que l'âge a un impact sur le défaut
    df["tranche_age"] = pd.cut(
        df["age"],
        bins=[18, 30, 40, 50, 60, 70, 100],
        labels=["18-30", "30-40", "40-50", "50-60", "60-70", "70+"]
    )
    print("[3] tranche_age = catégorisation de l'âge")

    # --- Feature 4 : Revenu par personne à charge ---
    # Un revenu de 5000$ avec 0 enfant ≠ 5000$ avec 5 enfants
    # On ajoute 1 pour éviter la division par zéro (le client lui-même)
    df["revenu_par_personne"] = df["MonthlyIncome"] / (df["NumberOfDependents"] + 1)
    print("[4] revenu_par_personne = revenu / (personnes à charge + 1)")

    # --- Feature 5 : Charge mensuelle estimée ---
    # DebtRatio = dettes mensuelles / revenu mensuel
    # Donc dettes mensuelles = DebtRatio * MonthlyIncome
    df["charge_mensuelle"] = df["DebtRatio"] * df["MonthlyIncome"]
    print("[5] charge_mensuelle = DebtRatio × MonthlyIncome")

    # --- Feature 6 : Score de risque simple ---
    # Combinaison de plusieurs signaux de risque
    # C'est un scoring basique — en vrai, le ML fera mieux,
    # mais ça donne une première indication
    df["score_risque"] = (
        df["total_retards"] * 3           # Les retards pèsent lourd
        + df["a_retard_grave"] * 5        # Un retard grave pèse encore plus
        + (df["RevolvingUtilizationOfUnsecuredLines"] > 0.8).astype(int) * 2  # Crédit presque saturé
        + (df["DebtRatio"] > 1).astype(int) * 2  # Plus de dettes que de revenus
    )
    print("[6] score_risque = scoring pondéré multi-critères")

    # --- Feature 7 : Catégorie de risque ---
    # Transformer le score numérique en catégorie lisible
    df["categorie_risque"] = pd.cut(
        df["score_risque"],
        bins=[-1, 0, 3, 7, 100],
        labels=["Faible", "Modéré", "Élevé", "Critique"]
    )
    print("[7] categorie_risque = Faible / Modéré / Élevé / Critique")

    print(f"\n✅ {7} nouvelles features créées")
    print(f"   Colonnes totales : {df.shape[1]}")
    return df


# ============================================================
# EXÉCUTION PRINCIPALE
# ============================================================
if __name__ == "__main__":
    # 1. Charger
    df = charger_donnees()

    # 2. Nettoyer
    df = nettoyer(df)

    # 3. Feature Engineering
    df = creer_features(df)

    # 4. Aperçu des nouvelles features
    print("\n" + "=" * 60)
    print("APERÇU DES NOUVELLES FEATURES")
    print("=" * 60)
    nouvelles_cols = ["total_retards", "a_retard_grave", "tranche_age",
                      "revenu_par_personne", "charge_mensuelle", "score_risque", "categorie_risque"]
    print(df[nouvelles_cols].head(15))

    print(f"\n--- Distribution des catégories de risque ---")
    print(df["categorie_risque"].value_counts().sort_index())

    # 5. Sauvegarder
    df.to_csv(CLEANED_PATH, index=False, encoding="utf-8")
    print(f"\n✅ Données sauvegardées : {CLEANED_PATH}")
    print(f"   {df.shape[0]} lignes x {df.shape[1]} colonnes")