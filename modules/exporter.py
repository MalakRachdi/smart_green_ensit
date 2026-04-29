"""
exporter.py
Smart Green ENSIT — PDF & Excel Report Generator

Usage:
    from modules.exporter import generate_pdf_report, generate_excel_report
"""

from __future__ import annotations

import io
from datetime import datetime
from dataclasses import dataclass
from typing import Optional

# ReportLab
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics import renderPDF

# ─────────────────────────────────────────────────────────────
# Colour palette
# ─────────────────────────────────────────────────────────────
GREEN_DARK   = colors.HexColor("#0d2818")
GREEN_MID    = colors.HexColor("#1a4731")
GREEN_ACCENT = colors.HexColor("#2dce6c")
GREEN_LIGHT  = colors.HexColor("#a8f0c0")
AMBER        = colors.HexColor("#f5a623")
RED_SOFT     = colors.HexColor("#ef5350")
BLUE_SOFT    = colors.HexColor("#42a5f5")
TEXT_MAIN    = colors.HexColor("#1a2e22")
TEXT_DIM     = colors.HexColor("#4a7a5a")
WHITE        = colors.white
PAGE_W, PAGE_H = A4

# ─────────────────────────────────────────────────────────────
# Custom page template with header/footer
# ─────────────────────────────────────────────────────────────

def _draw_header_footer(c: rl_canvas.Canvas, doc):
    c.saveState()

    # Header bar
    c.setFillColor(GREEN_DARK)
    c.rect(0, PAGE_H - 22*mm, PAGE_W, 22*mm, fill=1, stroke=0)

    # Logo text
    c.setFont("Helvetica-Bold", 13)
    c.setFillColor(GREEN_ACCENT)
    c.drawString(15*mm, PAGE_H - 13*mm, "SMART GREEN ENSIT")

    c.setFont("Helvetica", 8)
    c.setFillColor(GREEN_LIGHT)
    c.drawRightString(PAGE_W - 15*mm, PAGE_H - 10*mm, "Bilan Carbone — Rapport Officiel")
    c.drawRightString(PAGE_W - 15*mm, PAGE_H - 15*mm,
                      datetime.now().strftime("%d %B %Y"))

    # Footer bar
    c.setFillColor(GREEN_MID)
    c.rect(0, 0, PAGE_W, 12*mm, fill=1, stroke=0)

    c.setFont("Helvetica", 7)
    c.setFillColor(GREEN_LIGHT)
    c.drawString(15*mm, 4*mm,
                 "Méthodologie: GHG Protocol · ADEME Base Carbone · "
                 "Facteur réseau STEG 0.493 kgCO\u2082e/kWh")
    c.drawRightString(PAGE_W - 15*mm, 4*mm, f"Page {doc.page}")

    c.restoreState()


# ─────────────────────────────────────────────────────────────
# Style helpers
# ─────────────────────────────────────────────────────────────

def _styles():
    base = getSampleStyleSheet()
    s = {}

    s["h1"] = ParagraphStyle("h1", parent=base["Heading1"],
        fontName="Helvetica-Bold", fontSize=18, textColor=GREEN_DARK,
        spaceAfter=6, spaceBefore=12)

    s["h2"] = ParagraphStyle("h2", parent=base["Heading2"],
        fontName="Helvetica-Bold", fontSize=12, textColor=GREEN_MID,
        spaceAfter=4, spaceBefore=10,
        borderPad=4, leftIndent=0)

    s["body"] = ParagraphStyle("body", parent=base["Normal"],
        fontName="Helvetica", fontSize=9, textColor=TEXT_MAIN,
        leading=14, spaceAfter=4)

    s["caption"] = ParagraphStyle("caption", parent=base["Normal"],
        fontName="Helvetica-Oblique", fontSize=8, textColor=TEXT_DIM,
        leading=12, spaceAfter=2)

    s["kpi_label"] = ParagraphStyle("kpi_label",
        fontName="Helvetica", fontSize=7, textColor=TEXT_DIM,
        alignment=TA_CENTER, spaceAfter=2)

    s["kpi_value"] = ParagraphStyle("kpi_value",
        fontName="Helvetica-Bold", fontSize=20, textColor=GREEN_ACCENT,
        alignment=TA_CENTER)

    s["kpi_unit"] = ParagraphStyle("kpi_unit",
        fontName="Helvetica", fontSize=7, textColor=TEXT_DIM,
        alignment=TA_CENTER)

    s["mono"] = ParagraphStyle("mono",
        fontName="Courier", fontSize=8, textColor=TEXT_MAIN,
        leading=12, spaceAfter=2)

    s["center"] = ParagraphStyle("center", parent=base["Normal"],
        fontName="Helvetica", fontSize=9, textColor=TEXT_MAIN,
        alignment=TA_CENTER)

    return s


def _section_rule(colour=GREEN_ACCENT):
    return HRFlowable(width="100%", thickness=1.5, color=colour, spaceAfter=6)


def _kpi_table(kpis: dict) -> Table:
    """4-column KPI card table."""
    S = _styles()
    rows = []
    labels, values, units = [], [], []
    for label, value, unit in kpis:
        labels.append(Paragraph(label, S["kpi_label"]))
        values.append(Paragraph(str(value), S["kpi_value"]))
        units.append(Paragraph(unit, S["kpi_unit"]))

    data = [labels, values, units]
    col_w = (PAGE_W - 30*mm) / len(kpis)
    t = Table(data, colWidths=[col_w] * len(kpis), rowHeights=[12, 24, 10])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0faf4")),
        ("BOX",        (0, 0), (-1, -1), 0.5, GREEN_MID),
        ("INNERGRID",  (0, 0), (-1, -1), 0.3, GREEN_LIGHT),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEABOVE",  (0, 0), (-1, 0), 3, GREEN_ACCENT),
    ]))
    return t


def _data_table(headers: list, rows: list, col_widths: list | None = None) -> Table:
    S = _styles()
    head_row = [Paragraph(f"<b>{h}</b>", S["body"]) for h in headers]
    body_rows = [
        [Paragraph(str(cell), S["body"]) for cell in row]
        for row in rows
    ]
    all_rows = [head_row] + body_rows

    if col_widths is None:
        n = len(headers)
        col_widths = [(PAGE_W - 30*mm) / n] * n

    t = Table(all_rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN_MID),
        ("TEXTCOLOR",  (0, 0), (-1, 0), WHITE),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.HexColor("#f7fdf9"), colors.HexColor("#eef8f2")]),
        ("GRID",       (0, 0), (-1, -1), 0.3, GREEN_LIGHT),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
    ]))
    return t


# ─────────────────────────────────────────────────────────────
# Main PDF generator
# ─────────────────────────────────────────────────────────────

def generate_pdf_report(
    scope1: float,
    scope2: float,
    scope3: float,
    year: int = 2024,
    ensit_students: int = 1200,
    ensit_labs: int = 14,
    ensit_surface: int = 8500,
    scenario_results: list | None = None,
    forecast_years: list | None = None,
    forecast_values: list | None = None,
    institution_name: str = "ENSIT",
) -> bytes:
    """
    Generate a full PDF bilan carbone report.
    Returns raw PDF bytes — use st.download_button(data=...) directly.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15*mm, rightMargin=15*mm,
        topMargin=28*mm, bottomMargin=18*mm,
        title=f"Bilan Carbone {institution_name} {year}",
        author="Smart Green ENSIT Platform",
    )

    S = _styles()
    story = []

    total = scope1 + scope2 + scope3
    per_student = round(total / ensit_students, 4) if ensit_students else 0
    per_lab     = round(total / ensit_labs, 2)     if ensit_labs else 0
    per_m2      = round(total / ensit_surface, 4)  if ensit_surface else 0

    s1_pct = round(scope1 / total * 100, 1) if total else 0
    s2_pct = round(scope2 / total * 100, 1) if total else 0
    s3_pct = round(scope3 / total * 100, 1) if total else 0

    # ── Cover section ──────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(
        f"BILAN CARBONE {year}",
        ParagraphStyle("cover_sub", fontName="Helvetica", fontSize=10,
                       textColor=TEXT_DIM, spaceAfter=4)))
    story.append(Paragraph(
        f"{institution_name} — Rapport d'Émissions de Gaz à Effet de Serre",
        ParagraphStyle("cover_title", fontName="Helvetica-Bold", fontSize=22,
                       textColor=GREEN_DARK, spaceAfter=4, leading=26)))
    story.append(Paragraph(
        f"Généré le {datetime.now().strftime('%d %B %Y à %H:%M')} · "
        f"Plateforme Smart Green ENSIT · Méthodologie GHG Protocol",
        S["caption"]))
    story.append(_section_rule())
    story.append(Spacer(1, 4*mm))

    # ── Executive summary ──────────────────────────────────────
    story.append(Paragraph(
        f"{institution_name} génère <b>{total:,.1f} tCO<sub>2</sub>e par an</b>. "
        f"Les émissions de Scope 3 (mobilité des étudiants et du personnel) "
        f"représentent la part dominante avec {s3_pct}%, suivies du Scope 2 "
        f"(électricité, {s2_pct}%) et du Scope 1 (sources directes, {s1_pct}%). "
        f"Ce rapport présente une analyse complète par scope, les indicateurs "
        f"d'intensité normalisés, et les scénarios de réduction prioritaires.",
        S["body"]))
    story.append(Spacer(1, 6*mm))

    # ── KPI cards ─────────────────────────────────────────────
    story.append(Paragraph("1. Indicateurs Clés de Performance", S["h2"]))
    story.append(_section_rule(GREEN_LIGHT))

    kpis = [
        ("Total émissions", f"{total:,.1f}", "tCO\u2082e / an"),
        ("Par étudiant",    f"{per_student:.4f}", "tCO\u2082e / étudiant"),
        ("Par laboratoire", f"{per_lab:.1f}", "tCO\u2082e / labo"),
        ("Par m\u00b2",     f"{per_m2:.4f}", "tCO\u2082e / m\u00b2"),
    ]
    story.append(_kpi_table(kpis))
    story.append(Spacer(1, 6*mm))

    # ── Scope breakdown table ──────────────────────────────────
    story.append(Paragraph("2. Résultats par Scope GHG Protocol", S["h2"]))
    story.append(_section_rule(GREEN_LIGHT))

    story.append(_data_table(
        ["Scope", "Catégorie", "Émissions (tCO\u2082e)", "Part (%)", "Facteurs ADEME"],
        [
            ["Scope 1", "Émissions directes (gaz, carburant, frigorigènes)",
             f"{scope1:.2f}", f"{s1_pct}%",
             "Gaz naturel: 2.202 kgCO\u2082e/m\u00b3 · Diesel: 2.640 kgCO\u2082e/L"],
            ["Scope 2", "Électricité (réseau STEG)",
             f"{scope2:.2f}", f"{s2_pct}%",
             "Facteur réseau tunisien: 0.493 kgCO\u2082e/kWh"],
            ["Scope 3", "Transport domicile-travail/études",
             f"{scope3:.2f}", f"{s3_pct}%",
             "Voiture solo: 0.193 · Bus: 0.029 · Train: 0.009 kgCO\u2082e/km"],
            ["TOTAL", "Toutes sources confondues",
             f"{total:.2f}", "100%", "—"],
        ],
        col_widths=[18*mm, 58*mm, 32*mm, 18*mm, 54*mm],
    ))
    story.append(Spacer(1, 6*mm))

    # ── Methodology note ───────────────────────────────────────
    story.append(Paragraph("3. Note Méthodologique", S["h2"]))
    story.append(_section_rule(GREEN_LIGHT))

    methodology_text = """
    <b>Cadre de référence:</b> GHG Protocol Corporate Standard (version révisée 2015).<br/>
    <br/>
    <b>Périmètre organisationnel:</b> Contrôle opérationnel — tous les bâtiments, laboratoires
    et véhicules de flotte sous la responsabilité directe de l'établissement.<br/>
    <br/>
    <b>Périmètre opérationnel:</b><br/>
    &nbsp;&nbsp;• <b>Scope 1</b> — Combustion stationnaire (gaz naturel, fioul), combustion
    mobile (flotte de véhicules), émissions fugitives (frigorigènes CFC/HFC).<br/>
    &nbsp;&nbsp;• <b>Scope 2</b> — Consommation d'électricité achetée au réseau STEG.
    Méthode market-based avec facteur d'émission national.<br/>
    &nbsp;&nbsp;• <b>Scope 3 (catégorie 7)</b> — Déplacements domicile-travail et domicile-campus
    collectés par enquête de mobilité auprès des étudiants et du personnel.<br/>
    <br/>
    <b>Facteurs d'émission:</b> ADEME Base Carbone v23.0 (2023) pour les combustibles et
    le transport. Facteur réseau électrique tunisien: 0,493 kgCO<sub>2</sub>e/kWh (IEA 2022).<br/>
    <br/>
    <b>Potentiel de Réchauffement Global (PRG):</b> GIEC AR6 — CO<sub>2</sub>=1,
    CH<sub>4</sub>=27,9, N<sub>2</sub>O=273 (horizon 100 ans).<br/>
    <br/>
    <b>Incertitudes et hypothèses:</b> Les données de mobilité Scope 3 sont estimées
    à partir d'un échantillon d'enquête — incertitude estimée ±15%.
    Les facteurs d'émission des frigorigènes appliquent le GWP AR6.
    """
    story.append(Paragraph(methodology_text, S["body"]))
    story.append(Spacer(1, 4*mm))

    # ── Scenario results ───────────────────────────────────────
    if scenario_results:
        story.append(PageBreak())
        story.append(Paragraph("4. Scénarios de Réduction", S["h2"]))
        story.append(_section_rule(GREEN_LIGHT))
        story.append(Paragraph(
            "Les scénarios suivants ont été évalués via le module d'IA "
            "(ensemble ARIMA + LSTM). Les réductions sont calculées sur la base "
            "des émissions de l'année de référence.",
            S["body"]))
        story.append(Spacer(1, 3*mm))

        sc_rows = []
        for r in scenario_results:
            roi_map = {"excellent": "🟢 Excellent", "good": "🟡 Bon",
                       "moderate": "🟠 Modéré", "high_cost": "🔴 Coût élevé"}
            sc_rows.append([
                r.scenario.name.split(" ", 1)[1] if " " in r.scenario.name else r.scenario.name,
                f"Scope {r.scenario.affected_scope}",
                f"{r.avoided_tco2e:.1f}",
                f"{r.reduction_pct_on_total:.1f}%",
                f"{r.scenario.capex_estimate_kdt:.0f} kDT",
                f"{r.scenario.payback_years:.1f} ans",
                roi_map.get(r.roi_indicator, r.roi_indicator),
            ])

        story.append(_data_table(
            ["Action", "Scope", "Évité (tCO\u2082e/an)", "Réduction", "CAPEX", "Retour", "ROI"],
            sc_rows,
            col_widths=[50*mm, 16*mm, 28*mm, 20*mm, 18*mm, 18*mm, 20*mm],
        ))
        story.append(Spacer(1, 6*mm))

    # ── Forecast table ─────────────────────────────────────────
    if forecast_years and forecast_values:
        story.append(Paragraph("5. Prévisions IA (Ensemble ARIMA + LSTM)", S["h2"]))
        story.append(_section_rule(GREEN_LIGHT))
        story.append(Paragraph(
            "Prévisions d'émissions sur 5 ans sans mesures correctives "
            "(scénario de référence — business as usual).",
            S["body"]))
        story.append(Spacer(1, 3*mm))

        fc_rows = [[str(y), f"{v:,.1f}", f"+{v-total:,.1f}" if v > total else f"{v-total:,.1f}",
                    f"{(v-total)/total*100:+.1f}%"]
                   for y, v in zip(forecast_years, forecast_values)]
        story.append(_data_table(
            ["Année", "Émissions (tCO\u2082e)", "Delta vs base", "Variation"],
            fc_rows,
            col_widths=[30*mm, 50*mm, 50*mm, 40*mm],
        ))
        story.append(Spacer(1, 6*mm))

    # ── Recommendations ────────────────────────────────────────
    story.append(Paragraph("6. Recommandations Prioritaires", S["h2"]))
    story.append(_section_rule(GREEN_LIGHT))

    recs = [
        ("Court terme (< 1 an)", [
            "Mettre en place une politique de 2 jours de télétravail/semaine pour le personnel administratif — évite ~222 tCO\u2082e/an pour seulement 5 kDT d'investissement.",
            "Réaliser un audit complet des systèmes de climatisation pour identifier les frigorigènes à fort GWP (R-22, R-410A) et planifier leur remplacement.",
            "Installer des sous-compteurs électriques par bâtiment/laboratoire pour améliorer la précision des données Scope 2.",
        ]),
        ("Moyen terme (1–3 ans)", [
            "Déployer un programme de navettes campus desservant les zones résidentielles principales — impact Scope 3 estimé à -195 tCO\u2082e/an.",
            "Lancer la conversion LED complète de l'éclairage — ROI < 3 ans, réduction Scope 2 de 15%.",
            "Créer des infrastructures cyclables sécurisées (parking vélos couverts, vestiaires) pour encourager la mobilité douce.",
        ]),
        ("Long terme (3–8 ans)", [
            "Installer une centrale photovoltaïque en toiture (500 kWc) — couvre 40% des besoins électriques, réduit le Scope 2 de 122 tCO\u2082e/an.",
            "Optimiser les systèmes CVC avec thermostats intelligents et isolation renforcée — réduction Scope 2 supplémentaire de 12%.",
            "Viser la certification ISO 14001 et publier un rapport annuel de développement durable.",
        ]),
    ]

    for term, items in recs:
        story.append(KeepTogether([
            Paragraph(f"<b>{term}</b>", S["body"]),
            *[Paragraph(f"• {item}", S["body"]) for item in items],
            Spacer(1, 3*mm),
        ]))

    # ── Signature block ────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(_section_rule(GREEN_MID))
    story.append(Paragraph(
        f"Ce rapport a été généré automatiquement par la plateforme "
        f"<b>Smart Green ENSIT</b> le {datetime.now().strftime('%d/%m/%Y')}. "
        f"Les données sont issues de la saisie manuelle et/ou de l'import "
        f"de fichiers validés par l'équipe technique. "
        f"Pour toute question méthodologique, contacter le référent RSE de l'établissement.",
        S["caption"]))

    # Build
    doc.build(story, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
    return buf.getvalue()