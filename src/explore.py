"""
explore.py - Analyse exploratoire du dataset Give Me Some Credit
Objectif : Comprendre les données avant tout traitement
"""

# === IMPORTS ===
import pandas as pd       # Manipulation de données (tableaux)
import numpy as np        # Calculs numériques
import matplotlib.pyplot as plt   # Graphiques de base
import seaborn as sns     # Graphiques avancés et plus jolis
import os

# === CONFIGURATION ===
PROJECT_ROOT = r"C:\Projets\PYTHON\bank-client-scoring-eda"
RAW_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "cs-training.csv")
FIGURES_PATH = os.path.join(PROJECT_ROOT, "reports", "figures")
os.makedirs(FIGURES_PATH, exist_ok=True)

# Style des graphiques
sns.set_theme(style="whitegrid")

# === CHARGEMENT ===
print("=" * 60)
print("ÉTAPE 1 : CHARGEMENT DES DONNÉES")
print("=" * 60)

df = pd.read_csv(RAW_PATH)

print(f"\nDimensions : {df.shape[0]} lignes x {df.shape[1]} colonnes")
print(f"\nLes 5 premières lignes :")
print(df.head())

# ============================================================
# ÉTAPE 2 : DIAGNOSTIC GÉNÉRAL
# ============================================================
print("\n" + "=" * 60)
print("ÉTAPE 2 : DIAGNOSTIC GÉNÉRAL")
print("=" * 60)

# --- 2a. Supprimer la colonne inutile ---
# "Unnamed: 0" c'est juste un ancien index, ça n'apporte rien
if "Unnamed: 0" in df.columns:
    df = df.drop(columns=["Unnamed: 0"])
    print("✅ Colonne 'Unnamed: 0' supprimée") #On supprime en fait ici, l'index du csv original !

# --- 2b. Les types de chaque colonne ---
print(f"\n--- Types de données ---")
print(df.dtypes)
# Pourquoi c'est important ?
# - Si "age" est en float au lieu de int → il y a des NaN
# - Si un nombre est stocké en "object" (texte) → problème de parsing

# --- 2c. Valeurs manquantes ---
print(f"\n--- Valeurs manquantes ---")
missing = df.isnull().sum()
missing_pct = (df.isnull().sum() / len(df) * 100).round(2)
missing_df = pd.DataFrame({
    "Manquantes": missing,
    "Pourcentage (%)": missing_pct
})
print(missing_df[missing_df["Manquantes"] > 0])
# On ne garde que les colonnes qui ONT des valeurs manquantes

# --- 2d. Statistiques descriptives ---
print(f"\n--- Statistiques descriptives ---")
print(df.describe().round(2))
# describe() te donne pour chaque colonne numérique :
#   count = nombre de valeurs non-nulles
#   mean  = moyenne
#   std   = écart-type (mesure de dispersion)
#   min   = valeur minimale
#   25%   = premier quartile (25% des valeurs sont en dessous)
#   50%   = médiane (la valeur du milieu)
#   75%   = troisième quartile
#   max   = valeur maximale

# --- 2e. La variable cible ---
print(f"\n--- Variable cible : SeriousDlqin2yrs ---")
target_counts = df["SeriousDlqin2yrs"].value_counts()
target_pct = df["SeriousDlqin2yrs"].value_counts(normalize=True) * 100
print(f"  0 (pas de défaut) : {target_counts[0]} ({target_pct[0]:.2f}%)")
print(f"  1 (défaut)        : {target_counts[1]} ({target_pct[1]:.2f}%)")
print(f"\n⚠️  Ratio de déséquilibre : 1 défaut pour {target_counts[0]//target_counts[1]} non-défauts")


# ============================================================
# ÉTAPE 3 : VISUALISATIONS EXPLORATOIRES
# ============================================================
print("\n" + "=" * 60)
print("ÉTAPE 3 : VISUALISATIONS")
print("=" * 60)


def sauvegarder(fig, nom):
    """Sauvegarde un graphique."""
    chemin = os.path.join(FIGURES_PATH, nom)
    fig.savefig(chemin, dpi=300, bbox_inches="tight", facecolor="white")
    print(f"  ✅ {chemin}")
    plt.close(fig)


# --- 3a. Répartition de la variable cible ---
# Question : À quel point le dataset est-il déséquilibré ?
print("\n[1/5] Variable cible...")

fig, ax = plt.subplots(figsize=(8, 5))
colors = ["#2563EB", "#EF4444"]  # Bleu = bon, Rouge = défaut

bars = ax.bar(
    ["Bon payeur (0)", "Défaut (1)"],
    df["SeriousDlqin2yrs"].value_counts().values,
    color=colors,
    edgecolor="white",
    width=0.5,
)

# Ajouter les valeurs sur les barres
for bar, val in zip(bars, df["SeriousDlqin2yrs"].value_counts().values):
    pct = val / len(df) * 100
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 1000,
        f"{val:,}\n({pct:.1f}%)",
        ha="center", fontweight="bold", fontsize=12
    )

ax.set_title("Déséquilibre de la variable cible\n93% de bons payeurs vs 7% de défauts")
ax.set_ylabel("Nombre de clients")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
sauvegarder(fig, "01_variable_cible.png")


# --- 3b. Distribution de l'âge ---
# Question : Quel âge ont les clients ? Les jeunes font-ils plus défaut ?
print("[2/5] Distribution de l'âge...")

fig, axes = plt.subplots(1, 2, figsize=(16, 6))

# Gauche : distribution globale de l'âge
axes[0].hist(df["age"], bins=50, color="#2563EB", edgecolor="white", alpha=0.8)
axes[0].set_title("Distribution de l'âge des clients")
axes[0].set_xlabel("Âge")
axes[0].set_ylabel("Nombre de clients")
axes[0].axvline(df["age"].median(), color="#EF4444", linestyle="--",
                label=f"Médiane : {df['age'].median():.0f} ans")
axes[0].legend()

# Droite : âge selon défaut ou non
# C'est ici qu'on compare les deux groupes
ages_bon = df[df["SeriousDlqin2yrs"] == 0]["age"]
ages_defaut = df[df["SeriousDlqin2yrs"] == 1]["age"]

axes[1].hist(ages_bon, bins=50, alpha=0.6, color="#2563EB", label="Bon payeur", density=True)
axes[1].hist(ages_defaut, bins=50, alpha=0.6, color="#EF4444", label="Défaut", density=True)
axes[1].set_title("Âge : Bons payeurs vs Défauts")
axes[1].set_xlabel("Âge")
axes[1].set_ylabel("Densité")
axes[1].legend()

# density=True : au lieu de compter le nombre absolu, on normalise
# pour que les deux distributions soient comparables malgré le déséquilibre
# (sinon les bons payeurs écraseraient visuellement les défauts)

fig.suptitle("Analyse de l'âge des emprunteurs", fontsize=16, fontweight="bold", y=1.02)
sauvegarder(fig, "02_distribution_age.png")


# --- 3c. Distribution des revenus ---
# Question : Quel est le profil de revenu ? Y a-t-il des outliers extrêmes ?
print("[3/5] Distribution des revenus...")

# On filtre les revenus non-nuls et < 30000 pour voir la distribution principale
# (les revenus très élevés écraseraient le graphique sinon)
revenus = df["MonthlyIncome"].dropna()
revenus_filtre = revenus[revenus < 30000]

fig, axes = plt.subplots(1, 2, figsize=(16, 6))

axes[0].hist(revenus_filtre, bins=100, color="#2563EB", edgecolor="white", alpha=0.8)
axes[0].set_title(f"Distribution des revenus mensuels\n(filtrés < 30k, {len(revenus_filtre):,} clients)")
axes[0].set_xlabel("Revenu mensuel ($)")
axes[0].set_ylabel("Nombre de clients")
axes[0].axvline(revenus.median(), color="#EF4444", linestyle="--",
                label=f"Médiane : {revenus.median():,.0f}$")
axes[0].legend()

# Boxplot par classe (défaut vs non-défaut)
df_revenus = df[df["MonthlyIncome"].notnull() & (df["MonthlyIncome"] < 30000)]
sns.boxplot(
    data=df_revenus,
    x="SeriousDlqin2yrs",
    y="MonthlyIncome",
    palette=colors,
    ax=axes[1],
)
axes[1].set_xticklabels(["Bon payeur", "Défaut"])
axes[1].set_title("Revenu mensuel : Bons payeurs vs Défauts")
axes[1].set_xlabel("")
axes[1].set_ylabel("Revenu mensuel ($)")

fig.suptitle("Analyse des revenus des emprunteurs", fontsize=16, fontweight="bold", y=1.02)
sauvegarder(fig, "03_distribution_revenus.png")


# --- 3d. Matrice de corrélation ---
# Question : Quelles variables sont liées entre elles ?
print("[4/5] Matrice de corrélation...")

fig, ax = plt.subplots(figsize=(14, 10))

# corr() calcule le coefficient de corrélation de Pearson entre chaque paire
# Valeur entre -1 et +1 :
#   +1 = parfaitement corrélés (quand l'un monte, l'autre monte)
#   -1 = inversement corrélés (quand l'un monte, l'autre descend)
#    0 = aucune relation linéaire
correlation = df.corr(numeric_only=True)

sns.heatmap(
    correlation,
    annot=True,           # Afficher les valeurs dans chaque cellule
    fmt=".2f",            # 2 décimales
    cmap="RdBu_r",        # Rouge = corrélation positive, Bleu = négative
    center=0,             # Le blanc = 0 (pas de corrélation)
    square=True,
    linewidths=0.5,
    ax=ax,
)
ax.set_title("Matrice de corrélation\nQuelles variables sont liées entre elles ?",
             fontsize=14, fontweight="bold")
sauvegarder(fig, "04_matrice_correlation.png")


# --- 3e. Taux de défaut par tranche d'âge ---
# Question : Quelles tranches d'âge sont les plus à risque ?
print("[5/5] Taux de défaut par tranche d'âge...")

fig, ax = plt.subplots(figsize=(12, 6))

# pd.cut() découpe l'âge en tranches (bins)
# C'est comme créer des catégories : 20-30, 30-40, 40-50, etc.
df["tranche_age"] = pd.cut(df["age"], bins=[18, 30, 40, 50, 60, 70, 80, 100],
                           labels=["18-30", "30-40", "40-50", "50-60", "60-70", "70-80", "80+"])

taux_defaut = df.groupby("tranche_age", observed=True)["SeriousDlqin2yrs"].mean() * 100

bars = ax.bar(taux_defaut.index.astype(str), taux_defaut.values, color="#2563EB", edgecolor="white")

# Colorer en rouge les tranches à haut risque (> moyenne)
moyenne_defaut = df["SeriousDlqin2yrs"].mean() * 100
for bar, val in zip(bars, taux_defaut.values):
    if val > moyenne_defaut:
        bar.set_color("#EF4444")
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
            f"{val:.1f}%", ha="center", fontweight="bold", fontsize=11)

ax.axhline(y=moyenne_defaut, color="#F59E0B", linestyle="--", linewidth=2,
           label=f"Moyenne générale : {moyenne_defaut:.1f}%")
ax.legend(fontsize=12)
ax.set_title("Taux de défaut par tranche d'âge\nLes barres rouges dépassent la moyenne")
ax.set_xlabel("Tranche d'âge")
ax.set_ylabel("Taux de défaut (%)")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
sauvegarder(fig, "05_taux_defaut_age.png")

print(f"\n{'='*60}")
print(f"✅ 5 graphiques générés dans : {FIGURES_PATH}")
print(f"{'='*60}")