"""
app.py - Dashboard interactif de scoring client
Interface Streamlit pour visualiser l'analyse de risque
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
import os
from pathlib import Path

# === CONFIGURATION ===
st.set_page_config(
    page_title="Dashboard Scoring Client Bancaire",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Chemins
PROJECT_ROOT = Path(__file__).parent
DATA_PATH = PROJECT_ROOT / "data" / "cleaned" / "clients_clean.csv"
FIGURES_PATH = PROJECT_ROOT / "reports" / "figures"

# Style CSS personnalisé
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #2563EB;
        text-align: center;
        margin-bottom: 2rem;
        font-weight: bold;
    }
    .metric-card {
        background-color: #F8FAFC;
        border-radius: 10px;
        padding: 20px;
        border-left: 5px solid #2563EB;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .risk-critical { color: #DC2626; font-weight: bold; }
    .risk-high { color: #EA580C; font-weight: bold; }
    .risk-moderate { color: #D97706; font-weight: bold; }
    .risk-low { color: #059669; font-weight: bold; }
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #F1F5F9;
        border-radius: 5px 5px 0px 0px;
        padding: 10px 20px;
    }
</style>
""", unsafe_allow_html=True)


# === CHARGEMENT DES DONNÉES ===
@st.cache_data
def load_data():
    """Charge les données nettoyées avec cache pour performance."""
    if DATA_PATH.exists():
        df = pd.read_csv(DATA_PATH)
        # Convertir les colonnes catégorielles
        df["tranche_age"] = pd.Categorical(df["tranche_age"])
        df["categorie_risque"] = pd.Categorical(
            df["categorie_risque"],
            categories=["Faible", "Modéré", "Élevé", "Critique"],
            ordered=True
        )
        return df
    else:
        st.error("❌ Fichier de données introuvable. Exécutez d'abord clean.py")
        st.stop()


# === SIDEBAR - FILTRES ===
def sidebar_filters(df):
    """Crée la sidebar avec les filtres interactifs."""
    st.sidebar.markdown("## 🎛️ Filtres")

    # Filtre par catégorie de risque
    risk_categories = st.sidebar.multiselect(
        "Catégorie de risque",
        options=["Faible", "Modéré", "Élevé", "Critique"],
        default=["Faible", "Modéré", "Élevé", "Critique"]
    )

    # Filtre par tranche d'âge
    age_ranges = st.sidebar.multiselect(
        "Tranche d'âge",
        options=sorted(df["tranche_age"].dropna().unique()),
        default=sorted(df["tranche_age"].dropna().unique())
    )

    # Filtre par revenu
    min_income = float(df["MonthlyIncome"].min())
    max_income = float(df["MonthlyIncome"].quantile(0.95))  # Exclure les outliers
    income_range = st.sidebar.slider(
        "Revenu mensuel ($)",
        min_value=min_income,
        max_value=max_income,
        value=(min_income, max_income),
        step=500.0
    )

    # Filtre par retards
    max_delays = int(df["total_retards"].max())
    delay_threshold = st.sidebar.slider(
        "Retards maximum",
        min_value=0,
        max_value=max_delays,
        value=max_delays
    )

    # Appliquer les filtres
    filtered_df = df.copy()
    if risk_categories:
        filtered_df = filtered_df[filtered_df["categorie_risque"].isin(risk_categories)]
    if age_ranges:
        filtered_df = filtered_df[filtered_df["tranche_age"].isin(age_ranges)]
    filtered_df = filtered_df[
        (filtered_df["MonthlyIncome"] >= income_range[0]) &
        (filtered_df["MonthlyIncome"] <= income_range[1]) &
        (filtered_df["total_retards"] <= delay_threshold)
        ]

    return filtered_df


# === HEADER ===
def render_header():
    """Affiche l'en-tête de l'application."""
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<h1 class="main-header">🏦 Dashboard Scoring Client Bancaire</h1>', unsafe_allow_html=True)
        st.markdown("""
        **Analyse interactive des risques de crédit** - 
        Visualisez les profils clients, identifiez les signaux d'alerte et simulez des scénarios.
        """)


# === METRICS OVERVIEW ===
def render_metrics(df):
    """Affiche les métriques clés."""
    st.markdown("## 📊 Vue d'ensemble")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Clients analysés", f"{len(df):,}")
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        default_rate = df["SeriousDlqin2yrs"].mean() * 100
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Taux de défaut", f"{default_rate:.2f}%")
        st.markdown('</div>', unsafe_allow_html=True)

    with col3:
        critical_ratio = (df["categorie_risque"] == "Critique").mean() * 100
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Clients critiques", f"{critical_ratio:.1f}%")
        st.markdown('</div>', unsafe_allow_html=True)

    with col4:
        median_income = df["MonthlyIncome"].median()
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Revenu médian", f"{median_income:,.0f}$")
        st.markdown('</div>', unsafe_allow_html=True)

    with col5:
        avg_delays = df["total_retards"].mean()
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Retards moyens", f"{avg_delays:.1f}")
        st.markdown('</div>', unsafe_allow_html=True)


# === TAB 1: DISTRIBUTIONS ===
def tab_distributions(df):
    """Onglet des distributions et profils."""
    st.markdown("## 📈 Distributions et Profils")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Âge vs Défaut")
        fig, ax = plt.subplots(figsize=(10, 6))

        # Distribution par classe
        for target_value, color, label in [(0, "#2563EB", "Bon payeur"), (1, "#EF4444", "Défaut")]:
            subset = df[df["SeriousDlqin2yrs"] == target_value]
            if len(subset) > 0:
                sns.kdeplot(data=subset, x="age", label=label, color=color, fill=True, alpha=0.5, ax=ax)

        ax.set_xlabel("Âge")
        ax.set_ylabel("Densité")
        ax.legend()
        ax.set_title("Distribution de l'âge selon le statut de paiement")
        st.pyplot(fig)

    with col2:
        st.markdown("### Taux de défaut par tranche d'âge")

        # Calculer les taux par tranche
        taux_par_age = df.groupby("tranche_age", observed=True)["SeriousDlqin2yrs"].mean() * 100

        # Créer un graphique interactif avec Plotly
        fig = px.bar(
            x=taux_par_age.index.astype(str),
            y=taux_par_age.values,
            labels={"x": "Tranche d'âge", "y": "Taux de défaut (%)"},
            color=taux_par_age.values,
            color_continuous_scale=["#10B981", "#F59E0B", "#EF4444"],
            text=[f"{v:.1f}%" for v in taux_par_age.values]
        )

        fig.update_traces(textposition="outside")
        fig.update_layout(
            title="Taux de défaut par tranche d'âge",
            showlegend=False,
            coloraxis_showscale=False
        )
        st.plotly_chart(fig, use_container_width=True)

    # Deuxième ligne
    col3, col4 = st.columns(2)

    with col3:
        st.markdown("### Utilisation du crédit")

        # Créer des tranches d'utilisation
        df["tranche_utilisation"] = pd.cut(
            df["RevolvingUtilizationOfUnsecuredLines"],
            bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0, 2.0],
            labels=["0-20%", "20-40%", "40-60%", "60-80%", "80-100%", "100%+"]
        )

        taux_util = df.groupby("tranche_utilisation", observed=True)["SeriousDlqin2yrs"].mean() * 100

        fig = px.bar(
            x=taux_util.index.astype(str),
            y=taux_util.values,
            labels={"x": "Utilisation du crédit", "y": "Taux de défaut (%)"},
            color=taux_util.values,
            color_continuous_scale=["#10B981", "#F59E0B", "#EF4444"],
            text=[f"{v:.1f}%" for v in taux_util.values]
        )

        fig.update_traces(textposition="outside")
        fig.update_layout(
            title="Impact de l'utilisation du crédit sur le défaut",
            showlegend=False,
            coloraxis_showscale=False
        )
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        st.markdown("### Distribution des catégories de risque")

        risk_counts = df["categorie_risque"].value_counts().sort_index()

        # Palette de couleurs selon le risque
        colors = ["#10B981", "#F59E0B", "#EF4444", "#7C1D1D"]

        fig = px.pie(
            values=risk_counts.values,
            names=risk_counts.index,
            color=risk_counts.index,
            color_discrete_map={
                "Faible": "#10B981",
                "Modéré": "#F59E0B",
                "Élevé": "#EF4444",
                "Critique": "#7C1D1D"
            },
            hole=0.4
        )

        fig.update_traces(textposition="inside", textinfo="percent+label")
        fig.update_layout(
            title="Répartition des clients par catégorie de risque",
            showlegend=True
        )
        st.plotly_chart(fig, use_container_width=True)


# === TAB 2: CORRELATIONS ===
def tab_correlations(df):
    """Onglet des corrélations et relations."""
    st.markdown("## 🔗 Matrice de corrélations")

    # Sélection des colonnes à inclure
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # Créer la heatmap avec Plotly
    corr_matrix = df[numeric_cols].corr()

    fig = px.imshow(
        corr_matrix,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        range_color=[-1, 1]
    )

    fig.update_layout(
        title="Corrélations entre variables",
        height=700
    )

    st.plotly_chart(fig, use_container_width=True)

    # Top corrélations avec la target
    st.markdown("### Top 5 des variables liées au défaut")

    target_corr = corr_matrix["SeriousDlqin2yrs"].abs().sort_values(ascending=False)
    top_5 = target_corr[1:6]  # Exclure la corrélation avec elle-même

    fig = px.bar(
        x=top_5.values,
        y=top_5.index,
        orientation='h',
        labels={"x": "Corrélation absolue", "y": "Variable"},
        color=top_5.values,
        color_continuous_scale=["#10B981", "#EF4444"]
    )

    fig.update_layout(
        title="Variables les plus prédictives du défaut",
        showlegend=False,
        coloraxis_showscale=False
    )

    st.plotly_chart(fig, use_container_width=True)


# === TAB 3: SIMULATEUR RISQUE ===
def tab_risk_simulator():
    """Onglet simulateur de risque."""
    st.markdown("## 🎮 Simulateur de risque client")

    st.info("""
    **Simulez un profil client** pour estimer son risque de défaut.
    Les poids sont basés sur l'analyse de corrélation réalisée.
    """)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Caractéristiques du client")

        age = st.slider("Âge", 18, 100, 35)
        income = st.slider("Revenu mensuel ($)", 0, 20000, 5000)
        dependents = st.slider("Personnes à charge", 0, 10, 1)
        credit_utilization = st.slider("Utilisation du crédit (%)", 0.0, 200.0, 30.0) / 100
        debt_ratio = st.slider("Ratio d'endettement", 0.0, 5.0, 0.5)

    with col2:
        st.markdown("### Historique de paiement")

        delays_30_59 = st.slider("Retards 30-59 jours", 0, 10, 0)
        delays_60_89 = st.slider("Retards 60-89 jours", 0, 10, 0)
        delays_90_plus = st.slider("Retards 90+ jours", 0, 10, 0)
        open_loans = st.slider("Crédits ouverts", 0, 20, 3)
        real_estate_loans = st.slider("Prêts immobiliers", 0, 10, 1)

    # Calcul du score de risque
    if st.button("📊 Calculer le risque", type="primary"):
        # Poids basés sur l'analyse de corrélation
        total_delays = delays_30_59 + delays_60_89 + delays_90_plus

        # Score simplifié (version démo)
        risk_score = (
                total_delays * 30 +
                delays_90_plus * 50 +
                (credit_utilization > 0.8) * 20 +
                (debt_ratio > 1) * 25 +
                (income < 3000) * 15 +
                (age < 30) * 10
        )

        # Déterminer la catégorie
        if risk_score < 20:
            category = "Faible"
            color = "#10B981"
            proba = "5-10%"
        elif risk_score < 50:
            category = "Modéré"
            color = "#F59E0B"
            proba = "15-25%"
        elif risk_score < 100:
            category = "Élevé"
            color = "#EF4444"
            proba = "30-40%"
        else:
            category = "Critique"
            color = "#7C1D1D"
            proba = "50%+"

        # Afficher les résultats
        st.markdown("---")
        col_result1, col_result2, col_result3 = st.columns(3)

        with col_result1:
            st.markdown(f"""
            <div class="metric-card">
                <h3 style="color: {color}; text-align: center;">{category}</h3>
                <p style="text-align: center;">Catégorie de risque</p>
            </div>
            """, unsafe_allow_html=True)

        with col_result2:
            st.markdown(f"""
            <div class="metric-card">
                <h3 style="text-align: center;">{risk_score} pts</h3>
                <p style="text-align: center;">Score de risque</p>
            </div>
            """, unsafe_allow_html=True)

        with col_result3:
            st.markdown(f"""
            <div class="metric-card">
                <h3 style="text-align: center;">{proba}</h3>
                <p style="text-align: center;">Probabilité estimée de défaut</p>
            </div>
            """, unsafe_allow_html=True)

        # Recommandations
        st.markdown("### 💡 Recommandations")

        if category == "Critique":
            st.error("""
            **Action immédiate requise**:
            - Vérification manuelle obligatoire
            - Limitation du crédit
            - Demande de garanties supplémentaires
            - Surveillance renforcée
            """)
        elif category == "Élevé":
            st.warning("""
            **Surveillance renforcée**:
            - Analyse approfondie requise
            - Limiter les nouvelles lignes de crédit
            - Vérifier les références bancaires
            """)
        elif category == "Modéré":
            st.info("""
            **Surveillance standard**:
            - Suivi mensuel recommandé
            - Limites de crédit normales
            - Aucune action immédiate
            """)
        else:
            st.success("""
            **Profil sain**:
            - Traitement standard
            - Pas de restrictions
            - Renouvellement automatique possible
            """)


# === TAB 4: DATA EXPLORER ===
def tab_data_explorer(df):
    """Onglet d'exploration des données."""
    st.markdown("## 🔍 Exploration des données")

    # Options d'affichage
    col1, col2 = st.columns(2)

    with col1:
        show_rows = st.slider("Nombre de lignes à afficher", 10, 1000, 100)

    with col2:
        selected_columns = st.multiselect(
            "Colonnes à afficher",
            options=df.columns.tolist(),
            default=["age", "MonthlyIncome", "categorie_risque", "SeriousDlqin2yrs", "total_retards"]
        )

    # Afficher le dataframe
    if selected_columns:
        st.dataframe(df[selected_columns].head(show_rows), use_container_width=True)

    # Statistiques descriptives
    st.markdown("### 📈 Statistiques descriptives")

    if st.checkbox("Afficher les statistiques"):
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            st.dataframe(df[numeric_cols].describe(), use_container_width=True)

    # Téléchargement des données filtrées
    st.markdown("### 💾 Export des données")

    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Télécharger les données filtrées (CSV)",
        data=csv,
        file_name="clients_filtres.csv",
        mime="text/csv",
    )


# === MAIN APP ===
def main():
    """Fonction principale de l'application."""

    # Charger les données
    df = load_data()

    # Afficher l'en-tête
    render_header()

    # Sidebar avec filtres
    filtered_df = sidebar_filters(df)

    # Afficher les métriques
    render_metrics(filtered_df)

    # Onglets principaux
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Distributions",
        "🔗 Corrélations",
        "🎮 Simulateur",
        "🔍 Data Explorer"
    ])

    with tab1:
        tab_distributions(filtered_df)

    with tab2:
        tab_correlations(filtered_df)

    with tab3:
        tab_risk_simulator()

    with tab4:
        tab_data_explorer(filtered_df)

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #64748B; font-size: 0.9rem;">
        <p>Dashboard développé avec Streamlit • Données : Kaggle "Give Me Some Credit"</p>
        <p>⚠️ Ceci est une démonstration pédagogique, ne pas utiliser pour des décisions réelles de crédit.</p>
        J'ai réalisé ce projet dans le cadre d'une solution test (donc pas encore à 100% fiable !)
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()