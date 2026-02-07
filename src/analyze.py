"""
analyze.py - Analyse de risque approfondie
Produit les visualisations et statistiques pour le Risk Manager
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

# === CONFIGURATION ===
PROJECT_ROOT = r"C:\Projets\PYTHON\bank-client-scoring-eda"
CLEANED_PATH = os.path.join(PROJECT_ROOT, "data", "cleaned", "clients_clean.csv")
FIGURES_PATH = os.path.join(PROJECT_ROOT, "reports", "figures")
os.makedirs(FIGURES_PATH, exist_ok=True)

sns.set_theme(style="whitegrid")
BLEU = "#2563EB"
ROUGE = "#EF4444"
ORANGE = "#F59E0B"
VERT = "#10B981"


def sauvegarder(fig, nom):
    chemin = os.path.join(FIGURES_PATH, nom)
    fig.savefig(chemin, dpi=300, bbox_inches="tight", facecolor="white")
    print(f"  ✅ {nom}")
    plt.close(fig)


# === CHARGEMENT ===
print("=" * 60)
print("ANALYSE DE RISQUE APPROFONDIE")
print("=" * 60)

df = pd.read_csv(CLEANED_PATH)
print(f"Données chargées : {df.shape[0]} lignes x {df.shape[1]} colonnes")


# ============================================================
# GRAPHIQUE 1 : Taux de défaut par catégorie de risque
# Question : Notre scoring maison fonctionne-t-il ?
# ============================================================
print("\n[1/5] Validation du scoring...")

fig, axes = plt.subplots(1, 2, figsize=(16, 7))

# Gauche : nombre de clients par catégorie
ordre = ["Faible", "Modéré", "Élevé", "Critique"]
couleurs_risque = [VERT, ORANGE, ROUGE, "#7C1D1D"]

cat_counts = df["categorie_risque"].value_counts().reindex(ordre)
axes[0].bar(ordre, cat_counts.values, color=couleurs_risque, edgecolor="white")
for i, v in enumerate(cat_counts.values):
    axes[0].text(i, v + 500, f"{v:,}", ha="center", fontweight="bold")
axes[0].set_title("Nombre de clients par catégorie de risque")
axes[0].set_ylabel("Nombre de clients")

# Droite : taux de défaut réel par catégorie
taux_par_cat = df.groupby("categorie_risque", observed=True)["SeriousDlqin2yrs"].mean() * 100
taux_par_cat = taux_par_cat.reindex(ordre)

bars = axes[1].bar(ordre, taux_par_cat.values, color=couleurs_risque, edgecolor="white")
for i, v in enumerate(taux_par_cat.values):
    axes[1].text(i, v + 0.5, f"{v:.1f}%", ha="center", fontweight="bold", fontsize=12)
axes[1].set_title("Taux de défaut RÉEL par catégorie")
axes[1].set_ylabel("Taux de défaut (%)")

fig.suptitle("Validation du scoring : notre catégorisation prédit-elle bien le défaut ?",
             fontsize=14, fontweight="bold", y=1.02)
sauvegarder(fig, "06_validation_scoring.png")


# ============================================================
# GRAPHIQUE 2 : Profil type du client à risque
# Question : À quoi ressemble un client qui fait défaut ?
# ============================================================
print("[2/5] Profil comparatif bon payeur vs défaut...")

fig, axes = plt.subplots(2, 2, figsize=(16, 12))

# Les 4 variables les plus discriminantes
variables = [
    ("age", "Âge", axes[0, 0]),
    ("MonthlyIncome", "Revenu mensuel ($)", axes[0, 1]),
    ("revenu_par_personne", "Revenu par personne ($)", axes[1, 0]),
    ("total_retards", "Total des retards", axes[1, 1]),
]

for col, titre, ax in variables:
    data_bon = df[df["SeriousDlqin2yrs"] == 0][col].dropna()
    data_defaut = df[df["SeriousDlqin2yrs"] == 1][col].dropna()

    # Pour les revenus, on filtre les valeurs extrêmes pour la lisibilité
    if col in ["MonthlyIncome", "revenu_par_personne"]:
        seuil = data_bon.quantile(0.95)
        data_bon = data_bon[data_bon <= seuil]
        data_defaut = data_defaut[data_defaut <= seuil]

    ax.hist(data_bon, bins=40, alpha=0.6, color=BLEU, label="Bon payeur", density=True)
    ax.hist(data_defaut, bins=40, alpha=0.6, color=ROUGE, label="Défaut", density=True)
    ax.set_title(titre, fontsize=13, fontweight="bold")
    ax.legend()
    ax.set_ylabel("Densité")

fig.suptitle("Profil comparatif : Bon payeur vs Client en défaut",
             fontsize=16, fontweight="bold", y=1.02)
plt.tight_layout()
sauvegarder(fig, "07_profil_comparatif.png")


# ============================================================
# GRAPHIQUE 3 : Impact des retards sur le défaut
# Question : Combien de retards avant que ça devienne critique ?
# ============================================================
print("[3/5] Impact des retards...")

fig, ax = plt.subplots(figsize=(12, 7))

# Taux de défaut par nombre total de retards
retards_defaut = df.groupby("total_retards")["SeriousDlqin2yrs"].agg(["mean", "count"])
retards_defaut.columns = ["taux_defaut", "nb_clients"]
retards_defaut["taux_defaut"] *= 100

# On ne garde que les retards avec assez de clients (> 50) pour être fiable
retards_defaut = retards_defaut[retards_defaut["nb_clients"] >= 50]

ax.bar(retards_defaut.index, retards_defaut["taux_defaut"],
       color=[ROUGE if t > 20 else ORANGE if t > 10 else BLEU
              for t in retards_defaut["taux_defaut"]],
       edgecolor="white")

for i, (idx, row) in enumerate(retards_defaut.iterrows()):
    ax.text(idx, row["taux_defaut"] + 1,
            f"{row['taux_defaut']:.0f}%\n({row['nb_clients']:,})",
            ha="center", fontsize=9, fontweight="bold")

ax.set_title("Taux de défaut selon le nombre total de retards passés\n"
             "Chaque barre indique le taux de défaut et le nombre de clients",
             fontsize=14, fontweight="bold")
ax.set_xlabel("Nombre total de retards (30j + 60j + 90j)")
ax.set_ylabel("Taux de défaut (%)")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
sauvegarder(fig, "08_impact_retards.png")


# ============================================================
# GRAPHIQUE 4 : Utilisation du crédit vs défaut
# Question : À partir de quel seuil d'utilisation le risque explose ?
# ============================================================
print("[4/5] Utilisation du crédit...")

fig, ax = plt.subplots(figsize=(12, 7))

# Découper l'utilisation du crédit en tranches
df["tranche_utilisation"] = pd.cut(
    df["RevolvingUtilizationOfUnsecuredLines"],
    bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0, 2.0],
    labels=["0-20%", "20-40%", "40-60%", "60-80%", "80-100%", "100%+"]
)

taux_util = df.groupby("tranche_utilisation", observed=True)["SeriousDlqin2yrs"].mean() * 100

colors = [VERT if t < 5 else ORANGE if t < 15 else ROUGE for t in taux_util.values]
bars = ax.bar(taux_util.index.astype(str), taux_util.values, color=colors, edgecolor="white")

for bar, val in zip(bars, taux_util.values):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
            f"{val:.1f}%", ha="center", fontweight="bold", fontsize=11)

ax.axhline(y=df["SeriousDlqin2yrs"].mean() * 100, color=BLEU, linestyle="--",
           label=f"Moyenne : {df['SeriousDlqin2yrs'].mean()*100:.1f}%")
ax.legend(fontsize=12)
ax.set_title("Taux de défaut selon l'utilisation des lignes de crédit\n"
             "Le risque explose au-delà de 80%",
             fontsize=14, fontweight="bold")
ax.set_xlabel("Taux d'utilisation du crédit")
ax.set_ylabel("Taux de défaut (%)")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
sauvegarder(fig, "09_utilisation_credit.png")


# ============================================================
# GRAPHIQUE 5 : Résumé exécutif — les chiffres clés
# ============================================================
print("[5/5] Résumé exécutif...")

fig, ax = plt.subplots(figsize=(14, 8))
ax.axis("off")

# Calculer les métriques clés
taux_defaut_global = df["SeriousDlqin2yrs"].mean() * 100
age_median_defaut = df[df["SeriousDlqin2yrs"] == 1]["age"].median()
revenu_median_defaut = df[df["SeriousDlqin2yrs"] == 1]["MonthlyIncome"].median()
pct_critique = (df["categorie_risque"] == "Critique").mean() * 100
taux_defaut_critique = df[df["categorie_risque"] == "Critique"]["SeriousDlqin2yrs"].mean() * 100

resume = f"""
╔══════════════════════════════════════════════════════════════╗
║                    RÉSUMÉ EXÉCUTIF                           ║
║              Analyse de Risque Client                        ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  📊 DONNÉES                                                  ║
║     • {df.shape[0]:,} clients analysés                            ║
║     • Taux de défaut global : {taux_defaut_global:.1f}%                    ║
║                                                              ║
║  👤 PROFIL TYPE DU CLIENT À RISQUE                           ║
║     • Âge médian : {age_median_defaut:.0f} ans                            ║
║     • Revenu médian : {revenu_median_defaut:,.0f}$                        ║
║     • A déjà eu des retards de paiement                      ║
║     • Utilisation du crédit > 80%                            ║
║                                                              ║
║  🎯 SCORING                                                  ║
║     • {pct_critique:.1f}% des clients classés "Critique"              ║
║     • Taux de défaut chez les Critiques : {taux_defaut_critique:.1f}%         ║
║                                                              ║
║  💡 RECOMMANDATIONS                                          ║
║     1. Surveillance renforcée des 18-30 ans                  ║
║     2. Alerte automatique si utilisation crédit > 80%        ║
║     3. Vérification manuelle pour les clients "Critique"     ║
║     4. Révision des limites de crédit pour les                ║
║        clients avec retards multiples                        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""

ax.text(0.05, 0.95, resume, transform=ax.transAxes,
        fontsize=11, verticalalignment="top", fontfamily="monospace",
        bbox=dict(boxstyle="round", facecolor="#F0F4FF", edgecolor="#2563EB", linewidth=2))

sauvegarder(fig, "10_resume_executif.png")


# === STATS FINALES ===
print(f"\n{'='*60}")
print("STATISTIQUES CLÉS")
print(f"{'='*60}")
print(f"Taux de défaut global : {taux_defaut_global:.2f}%")
print(f"Âge médian des clients en défaut : {age_median_defaut:.0f} ans")
print(f"Revenu médian des clients en défaut : {revenu_median_defaut:,.0f}$")
print(f"Clients à risque critique : {pct_critique:.1f}%")
print(f"Taux de défaut chez les critiques : {taux_defaut_critique:.1f}%")
print(f"\n✅ 5 graphiques d'analyse générés dans : {FIGURES_PATH}")