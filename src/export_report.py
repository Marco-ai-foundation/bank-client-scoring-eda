"""
export_report.py - Génération d'un rapport Excel professionnel
Destiné au Risk Manager et au comité de crédit
"""

import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
import os

# === CONFIGURATION ===
PROJECT_ROOT = r"C:\Projets\PYTHON\bank-client-scoring-eda"
CLEANED_PATH = os.path.join(PROJECT_ROOT, "data", "cleaned", "clients_clean.csv")
REPORT_PATH = os.path.join(PROJECT_ROOT, "reports", "rapport_risque_client.xlsx")

# === STYLES ===
# On définit les styles une fois — comme une charte graphique
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=12)
HEADER_FILL = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
TITLE_FONT = Font(name="Calibri", bold=True, size=14, color="2563EB")
SUBTITLE_FONT = Font(name="Calibri", bold=True, size=11, color="333333")
NORMAL_FONT = Font(name="Calibri", size=10)
DANGER_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
WARNING_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
SUCCESS_FILL = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def style_header_row(ws, row_num, max_col):
    """Applique le style d'en-tête à une ligne."""
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row_num, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER


def style_data_cells(ws, start_row, end_row, max_col):
    """Applique le style aux cellules de données."""
    for row in range(start_row, end_row + 1):
        for col in range(1, max_col + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = NORMAL_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = BORDER


def auto_adjust_columns(ws):
    """Ajuste automatiquement la largeur des colonnes."""
    for column_cells in ws.columns:
        max_length = 0
        column_letter = None
        for cell in column_cells:
            # Ignorer les cellules fusionnées
            if hasattr(cell, 'column_letter'):
                if column_letter is None:
                    column_letter = cell.column_letter
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
        if column_letter:
            ws.column_dimensions[column_letter].width = min(max_length + 4, 30)


# === CHARGEMENT ===
print("=" * 60)
print("GÉNÉRATION DU RAPPORT EXCEL")
print("=" * 60)

df = pd.read_csv(CLEANED_PATH)
print(f"Données chargées : {df.shape[0]} lignes")

# === CRÉATION DU WORKBOOK ===
wb = Workbook()


# ============================================================
# ONGLET 1 : Résumé exécutif
# ============================================================
print("\n[1/4] Onglet Résumé exécutif...")
ws1 = wb.active
ws1.title = "Résumé Exécutif"

# Titre
ws1.merge_cells("A1:F1")
ws1["A1"] = "RAPPORT D'ANALYSE DE RISQUE CLIENT"
ws1["A1"].font = Font(name="Calibri", bold=True, size=18, color="2563EB")
ws1["A1"].alignment = Alignment(horizontal="center")

ws1.merge_cells("A2:F2")
ws1["A2"] = f"Basé sur l'analyse de {df.shape[0]:,} clients"
ws1["A2"].font = SUBTITLE_FONT
ws1["A2"].alignment = Alignment(horizontal="center")

# Métriques clés
metriques = [
    ("Métrique", "Valeur"),
    ("Nombre total de clients", f"{df.shape[0]:,}"),
    ("Taux de défaut global", f"{df['SeriousDlqin2yrs'].mean()*100:.2f}%"),
    ("Âge médian (défaut)", f"{df[df['SeriousDlqin2yrs']==1]['age'].median():.0f} ans"),
    ("Revenu médian (défaut)", f"{df[df['SeriousDlqin2yrs']==1]['MonthlyIncome'].median():,.0f}$"),
    ("Clients à risque critique", f"{(df['categorie_risque']=='Critique').sum():,} ({(df['categorie_risque']=='Critique').mean()*100:.1f}%)"),
    ("Taux défaut chez les Critiques", f"{df[df['categorie_risque']=='Critique']['SeriousDlqin2yrs'].mean()*100:.1f}%"),
]

for i, (metrique, valeur) in enumerate(metriques):
    row = i + 4
    ws1.cell(row=row, column=1, value=metrique)
    ws1.cell(row=row, column=2, value=valeur)
    if i == 0:
        ws1.cell(row=row, column=1).font = HEADER_FONT
        ws1.cell(row=row, column=1).fill = HEADER_FILL
        ws1.cell(row=row, column=2).font = HEADER_FONT
        ws1.cell(row=row, column=2).fill = HEADER_FILL
    else:
        ws1.cell(row=row, column=1).font = Font(name="Calibri", bold=True, size=11)
        ws1.cell(row=row, column=2).font = NORMAL_FONT

# Recommandations
row_reco = len(metriques) + 6
ws1.cell(row=row_reco, column=1, value="RECOMMANDATIONS").font = TITLE_FONT

recommandations = [
    "1. Surveillance renforcée des clients 18-30 ans (taux de défaut le plus élevé)",
    "2. Alerte automatique lorsque l'utilisation du crédit dépasse 80%",
    "3. Vérification manuelle obligatoire pour les clients classés 'Critique'",
    "4. Révision des limites de crédit pour les clients avec 2+ retards",
    "5. Intégration du score de risque dans le processus d'octroi de crédit",
]

for i, reco in enumerate(recommandations):
    ws1.cell(row=row_reco + 1 + i, column=1, value=reco).font = NORMAL_FONT

auto_adjust_columns(ws1)


# ============================================================
# ONGLET 2 : Analyse par catégorie de risque
# ============================================================
print("[2/4] Onglet Analyse par catégorie...")
ws2 = wb.create_sheet("Analyse par Risque")

# Tableau croisé : catégorie de risque × métriques
categories = ["Faible", "Modéré", "Élevé", "Critique"]

# En-têtes
headers = ["Catégorie", "Nb clients", "% du total", "Taux de défaut",
           "Âge médian", "Revenu médian", "Retards moyens"]

for col, header in enumerate(headers, 1):
    ws2.cell(row=1, column=col, value=header)
style_header_row(ws2, 1, len(headers))

# Données
for i, cat in enumerate(categories):
    row = i + 2
    subset = df[df["categorie_risque"] == cat]

    ws2.cell(row=row, column=1, value=cat)
    ws2.cell(row=row, column=2, value=len(subset))
    ws2.cell(row=row, column=3, value=f"{len(subset)/len(df)*100:.1f}%")
    ws2.cell(row=row, column=4, value=f"{subset['SeriousDlqin2yrs'].mean()*100:.1f}%")
    ws2.cell(row=row, column=5, value=f"{subset['age'].median():.0f}")
    ws2.cell(row=row, column=6, value=f"{subset['MonthlyIncome'].median():,.0f}$")
    ws2.cell(row=row, column=7, value=f"{subset['total_retards'].mean():.1f}")

    # Colorer selon le risque
    if cat == "Critique":
        fill = DANGER_FILL
    elif cat == "Élevé":
        fill = WARNING_FILL
    elif cat == "Faible":
        fill = SUCCESS_FILL
    else:
        fill = None

    if fill:
        for col in range(1, len(headers) + 1):
            ws2.cell(row=row, column=col).fill = fill

style_data_cells(ws2, 2, len(categories) + 1, len(headers))
auto_adjust_columns(ws2)


# ============================================================
# ONGLET 3 : Analyse par tranche d'âge
# ============================================================
print("[3/4] Onglet Analyse par âge...")
ws3 = wb.create_sheet("Analyse par Âge")

headers_age = ["Tranche d'âge", "Nb clients", "Taux de défaut",
               "Revenu médian", "% avec retard grave"]

for col, header in enumerate(headers_age, 1):
    ws3.cell(row=1, column=col, value=header)
style_header_row(ws3, 1, len(headers_age))

tranches = df.groupby("tranche_age", observed=True)
moyenne_defaut = df["SeriousDlqin2yrs"].mean() * 100

for i, (tranche, group) in enumerate(tranches):
    row = i + 2
    taux = group["SeriousDlqin2yrs"].mean() * 100

    ws3.cell(row=row, column=1, value=str(tranche))
    ws3.cell(row=row, column=2, value=len(group))
    ws3.cell(row=row, column=3, value=f"{taux:.1f}%")
    ws3.cell(row=row, column=4, value=f"{group['MonthlyIncome'].median():,.0f}$")
    ws3.cell(row=row, column=5, value=f"{group['a_retard_grave'].mean()*100:.1f}%")

    # Colorer en rouge si au-dessus de la moyenne
    if taux > moyenne_defaut:
        for col in range(1, len(headers_age) + 1):
            ws3.cell(row=row, column=col).fill = DANGER_FILL

style_data_cells(ws3, 2, i + 2, len(headers_age))
auto_adjust_columns(ws3)


# ============================================================
# ONGLET 4 : Données détaillées (top clients à risque)
# ============================================================
print("[4/4] Onglet Top clients à risque...")
ws4 = wb.create_sheet("Top Clients Risque")

# Les 100 clients avec le score de risque le plus élevé
colonnes_export = ["age", "MonthlyIncome", "DebtRatio", "total_retards",
                   "a_retard_grave", "RevolvingUtilizationOfUnsecuredLines",
                   "score_risque", "categorie_risque", "SeriousDlqin2yrs"]

top_risque = df.nlargest(100, "score_risque")[colonnes_export]

# En-têtes
for col, header in enumerate(colonnes_export, 1):
    ws4.cell(row=1, column=col, value=header)
style_header_row(ws4, 1, len(colonnes_export))

# Données
for i, (_, client) in enumerate(top_risque.iterrows()):
    row = i + 2
    for col, colname in enumerate(colonnes_export, 1):
        val = client[colname]
        if isinstance(val, float):
            ws4.cell(row=row, column=col, value=round(val, 2))
        else:
            ws4.cell(row=row, column=col, value=val)

    # Colorer les clients qui ont VRAIMENT fait défaut
    if client["SeriousDlqin2yrs"] == 1:
        for col in range(1, len(colonnes_export) + 1):
            ws4.cell(row=row, column=col).fill = DANGER_FILL

style_data_cells(ws4, 2, min(101, len(top_risque) + 1), len(colonnes_export))
auto_adjust_columns(ws4)


# === SAUVEGARDE ===
wb.save(REPORT_PATH)
print(f"\n{'='*60}")
print(f"✅ Rapport Excel sauvegardé : {REPORT_PATH}")
print(f"   4 onglets : Résumé Exécutif | Analyse par Risque | Analyse par Âge | Top Clients")
print(f"{'='*60}")