# ============================================================
# ANALYSE STATISTIQUE APRÈS DÉTOURAGE – VERSION FINALE AMÉLIORÉE
# ============================================================

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from math import pi
import tempfile
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
import io
import os

# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(page_title="Analyse statistique après détourage", layout="wide")
st.title("📊 Analyse statistique après détourage")

# ============================================================
# POINTS FIXES
# ============================================================

POINTS = [
    "TRL08XDG7","TRL08XDG6","TRL08XDG5","TRL08XDG26","TRL08XDG4",
    "TRL08XDG25","TRL08XDG24","TRL08XDG3","TRL08XDG2","TRL08XDG1",
    "TRL08XDG23","TRL08XDG22","TRL08XDG35","TRL08XDG34","TRL08XDG21",
    "TRL08XDG20","TRL08XDG33","TRL08XDG19","TRL08XDG18","TRL08XDG17",
    "TRL08XDG32","TRL08XDG31","TRL08XDG30","TRL08XDG15","TRL08XDG14",
    "TRL08XDG13","TRL08XDG12","TRL08XDG29","TRL08XDG28","TRL08XDG10",
    "TRL08XDG27","TRL08XDG9","TRL08XDG8"
]

NB_COLS = 20

# ============================================================
# SPÉCIFICATIONS
# ============================================================

st.sidebar.header("🔧 Spécifications")
Ti_spec = st.sidebar.number_input("Min (Ti)", value=0.0)
Ts_spec = st.sidebar.number_input("Max (Ts)", value=1.0)
Nominal = st.sidebar.number_input("Nominale", value=0.5)

sigma_spec = Ts_spec - Ti_spec

# ============================================================
# MODE D’ENTRÉE
# ============================================================

st.subheader("📥 Mode d’entrée des données")
mode = st.radio("Choisir le mode :", ["Importer un fichier Excel", "Saisie manuelle"])

df_measures = None

# ============================================================
# MODE 1 : IMPORT EXCEL
# ============================================================

if mode == "Importer un fichier Excel":

    uploaded_file = st.file_uploader("Importer le fichier Excel", type=["xlsx"])

    if uploaded_file is not None:

        df_excel = pd.read_excel(uploaded_file)

        df_excel.columns = (
            df_excel.columns
            .astype(str)
            .str.strip()
            .str.replace("\n", "")
            .str.lower()
        )

        if "point" not in df_excel.columns:
            st.error("❌ Le fichier Excel doit contenir une colonne 'Point'")
            st.write("Colonnes détectées :", df_excel.columns.tolist())
            st.stop()

        df_excel.set_index("point", inplace=True)
        df_excel.index = df_excel.index.astype(str).str.strip()
        df_excel = df_excel.reindex(POINTS)
        df_excel = df_excel.apply(pd.to_numeric, errors="coerce")
        df_excel = df_excel.dropna(axis=1, how="all")

        df_measures = df_excel.copy()
        st.success("✅ Fichier Excel importé correctement")
        st.dataframe(df_measures, use_container_width=True)

# ============================================================
# MODE 2 : SAISIE MANUELLE
# ============================================================

if mode == "Saisie manuelle":

    df_input = pd.DataFrame(
        np.nan,
        index=POINTS,
        columns=[f"M{i+1}" for i in range(NB_COLS)]
    )
    df_input.index.name = "Point"
    df_measures = st.data_editor(df_input, use_container_width=True)

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    df_measures.to_excel(tmp.name)
    st.download_button(
        "📥 Télécharger modèle Excel",
        open(tmp.name, "rb"),
        file_name="Modele_mesures.xlsx"
    )

# ============================================================
# ANALYSE
# ============================================================

if df_measures is not None and st.button("🚀 Lancer l’analyse"):

    results = []

    for point in POINTS:

        row = df_measures.loc[point]
        row = pd.to_numeric(row, errors="coerce")
        values = row.dropna().values

        if len(values) < 2:
            continue

        mean = round(values.mean(), 2)
        std = round(values.std(ddof=1), 2)
        vmin = round(values.min(), 2)
        vmax = round(values.max(), 2)
        etendue = round(vmax - vmin, 2)
        cv = round((std / mean) * 100 if mean != 0 else 0, 2)

        Cp = round(etendue / (6 * sigma_spec) if sigma_spec != 0 else 0, 2)
        Cpk = round(min(
            (vmax - mean) / (3 * sigma_spec),
            (mean - vmin) / (3 * sigma_spec)
        ) if sigma_spec != 0 else 0, 2)

        results.append([
            point, len(values), mean, std, etendue, cv, Cp, Cpk
        ])

    if len(results) == 0:
        st.error("Aucun point exploitable (minimum 2 mesures).")
        st.stop()

    df_results = pd.DataFrame(results, columns=[
        "Point","Nb mesures","Moyenne","Ecart-type",
        "Etendue","CV (%)","Cp","Cpk"
    ])

    st.subheader("📋 Résultats par point")
    st.dataframe(df_results, use_container_width=True)

    # ============================================================
    # BARPLOT ECART-TYPE
    # ============================================================

    fig1, ax1 = plt.subplots(figsize=(18,6))
    ax1.bar(df_results["Point"], df_results["Ecart-type"], color="#2E86C1")
    ax1.set_xticks(range(len(df_results["Point"])))
    ax1.set_xticklabels(df_results["Point"], rotation=90, fontsize=8)
    ax1.set_ylabel("Écart-type")
    ax1.set_title("Dispersion par point")
    plt.tight_layout()
    st.pyplot(fig1)
    plt.close(fig1)

    # ============================================================
    # RADAR CV
    # ============================================================

    cv_mean = df_results["CV (%)"].mean()
    cv_std = df_results["CV (%)"].std()
    cv_ref = cv_mean + cv_std
    angles = np.linspace(0, 2*pi, len(df_results), endpoint=False)
    values = df_results["CV (%)"].values
    colors_pts = ["red" if v > cv_ref else "green" for v in values]

    fig2 = plt.figure(figsize=(8,8))
    ax2 = plt.subplot(111, polar=True)
    ax2.set_theta_offset(pi/2)
    ax2.set_theta_direction(-1)
    ax2.scatter(angles, values, c=colors_pts, s=60)
    ax2.plot(np.append(angles, angles[0]), np.append(values, values[0]))
    ax2.plot(np.append(angles, angles[0]), np.append([cv_ref]*len(angles), cv_ref),
             linestyle="--", color="black")
    ax2.set_thetagrids(angles * 180/pi, df_results["Point"], fontsize=7)
    ax2.set_title("Radar CV (Seuil = Moyenne + Écart-type)")
    plt.tight_layout()
    st.pyplot(fig2)
    plt.close(fig2)

    # ============================================================
    # TABLEAU DÉCISIONNEL
    # ============================================================

    decision_1 = []
    decision_2 = []

    for i, row in df_results.iterrows():
        cp = row["Cp"]
        cpk = row["Cpk"]
        cv_point = row["CV (%)"]

        if abs(cp - cpk) <= 0.1:
            decision_1.append("OK")
        else:
            decision_1.append("Problème de centrage")

        if cv_point < cv_ref and cpk > 1.33:
            decision_2.append("Stable")
        elif cv_point == cv_ref and 1 <= cpk <= 1.33:
            decision_2.append("Moyenne")
        else:
            decision_2.append("Critique")

    df_decision = pd.DataFrame({
        "Point": df_results["Point"],
        "Décision 1": decision_1,
        "Décision 2": decision_2
    })

    # ============================================================
    # PDF FINAL AVEC ARRONDI ET TABLEAU UNIQUE
    # ============================================================

    save_dir = r"C:\Users\Lenovo\Documents\SPC_PRO_APP"
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    pdf_path = os.path.join(save_dir, "Analyse_SPC.pdf")
    pdf_buffer = io.BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("📊 Analyse statistique après détourage", styles['Title']))
    elements.append(Spacer(1,12))

    # --- Tableau unique avec calculs + décision ---
    df_pdf = df_results.copy()
    df_pdf["Décision 1"] = df_decision["Décision 1"]
    df_pdf["Décision 2"] = df_decision["Décision 2"]

    elements.append(Paragraph("📋 Résultats et décisions par point", styles['Heading2']))
    data_pdf = [df_pdf.columns.tolist()] + df_pdf.values.tolist()
    table_pdf = Table(data_pdf, hAlign='CENTER')
    table_pdf.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.grey),
        ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
        ('ALIGN',(0,0),(-1,-1),'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black)
    ]))
    elements.append(table_pdf)
    elements.append(Spacer(1,12))

    # --- Ajouter Figures ---
    barplot_path = os.path.join(save_dir, "barplot.png")
    radar_path = os.path.join(save_dir, "radar.png")
    fig1.savefig(barplot_path, bbox_inches='tight')
    fig2.savefig(radar_path, bbox_inches='tight')

    elements.append(Paragraph("📊 Barplot Écart-type", styles['Heading2']))
    elements.append(Image(barplot_path, width=500, height=200))
    elements.append(Spacer(1,12))

    elements.append(Paragraph("📊 Radar CV", styles['Heading2']))
    elements.append(Image(radar_path, width=400, height=400))
    elements.append(Spacer(1,12))

    doc.build(elements)

    with open(pdf_path, "wb") as f:
        f.write(pdf_buffer.getvalue())

    st.success(f"✅ PDF généré et sauvegardé : {pdf_path}")

    pdf_buffer.seek(0)
    st.download_button(
        "📥 Télécharger le PDF complet",
        pdf_buffer,
        file_name="Analyse_SPC.pdf",
        mime="application/pdf"
    )


