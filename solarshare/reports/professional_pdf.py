from __future__ import annotations
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


def export_professional_pdf(path, results, consultant=None, financial=None):
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=10))
    doc = SimpleDocTemplate(path, pagesize=landscape(A4), rightMargin=1.2*cm, leftMargin=1.2*cm,
                            topMargin=1.2*cm, bottomMargin=1.2*cm)
    story = [Paragraph("SolarShare — Relatório de Engenharia da CER", styles["Title"]), Spacer(1, 12),
             Paragraph("Resumo executivo", styles["Heading2"])]
    kpi_data = [["Indicador", "Valor"]] + [[k, f"{v:,.2f}" if isinstance(v, (int, float)) else str(v)] for k, v in results.kpis.items()]
    t = Table(kpi_data, colWidths=[9*cm, 6*cm]); t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#F47C20")), ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("GRID", (0,0), (-1,-1), .25, colors.grey), ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F5F7FA")])]))
    story += [t, Spacer(1, 16), Paragraph("Resultados por membro", styles["Heading2"])]
    member = results.members.copy().round(3)
    data = [list(member.columns)] + member.astype(str).values.tolist()
    mt = Table(data, repeatRows=1, style=TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#15232E")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), .2, colors.grey),
        ("FONTSIZE", (0,0), (-1,-1), 6)]))
    story += [mt, PageBreak(), Paragraph("Diagnóstico e recomendações", styles["Heading2"])]
    if consultant is not None and not consultant.empty:
        cdata = [list(consultant.columns)] + consultant.astype(str).values.tolist()
        ct = Table(cdata, repeatRows=1, colWidths=[2.2*cm, 7*cm, 10*cm, 4*cm])
        ct.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#F47C20")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), .2, colors.grey),
            ("FONTSIZE", (0,0), (-1,-1), 7), ("VALIGN", (0,0), (-1,-1), "TOP")]))
        story.append(ct)
    if financial:
        story += [Spacer(1, 14), Paragraph("Análise financeira", styles["Heading2"]),
                  Table([[k, "—" if v is None else (f"{v:,.2f}" if isinstance(v,(int,float)) else str(v))] for k,v in financial.items()])]
    doc.build(story)
