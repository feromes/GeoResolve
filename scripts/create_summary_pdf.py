"""Generate the one-page PCC5978 delivery summary from measured results."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "evaluation.json"
OUTPUT = ROOT / "output" / "pdf" / "georesolve_pcc5978_resumo.pdf"


def percentage(value: float) -> str:
    return f"{100 * value:.1f}%".replace(".", ",")


def build_pdf() -> Path:
    report = json.loads(RESULTS.read_text(encoding="utf-8"))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    font_regular = "/System/Library/Fonts/Supplemental/Arial.ttf"
    font_bold = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    if Path(font_regular).exists() and Path(font_bold).exists():
        pdfmetrics.registerFont(TTFont("ArialLocal", font_regular))
        pdfmetrics.registerFont(TTFont("ArialLocalBold", font_bold))
        regular, bold = "ArialLocal", "ArialLocalBold"
    else:
        regular, bold = "Helvetica", "Helvetica-Bold"

    navy = colors.HexColor("#102A43")
    blue = colors.HexColor("#147D92")
    pale = colors.HexColor("#EAF5F7")
    gray = colors.HexColor("#52606D")

    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm,
        topMargin=15 * mm, bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("Title", parent=styles["Title"], fontName=bold,
                           fontSize=23, leading=26, textColor=navy, alignment=TA_LEFT,
                           spaceAfter=2 * mm)
    subtitle = ParagraphStyle("Subtitle", parent=styles["Normal"], fontName=regular,
                              fontSize=10.5, leading=14, textColor=gray, spaceAfter=5 * mm)
    heading = ParagraphStyle("Heading", parent=styles["Heading2"], fontName=bold,
                             fontSize=12, leading=14, textColor=blue, spaceBefore=3 * mm,
                             spaceAfter=1.5 * mm)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontName=regular,
                          fontSize=9.2, leading=12.2, textColor=navy, spaceAfter=1.4 * mm)
    note = ParagraphStyle("Note", parent=body, fontSize=8, leading=10.2, textColor=gray)

    story = [
        Paragraph("GeoResolve", title),
        Paragraph("Nova ferramenta de geocodificação para o agente da PCC5978", subtitle),
        Paragraph("Objetivo da atividade", heading),
        Paragraph(
            "Foi adicionada ao agente fornecido na disciplina uma nova ferramenta, "
            "<b>geocode_address</b>, capaz de recuperar coordenadas de endereços da cidade "
            "de São Paulo. O SYSTEM_PROMPT informa ao modelo quando usá-la e a ferramenta "
            "foi registrada na lista de tools, cumprindo os dois requisitos apresentados em aula.", body),
        Paragraph("Como foi implementado", heading),
        Paragraph(
            "O protótipo utiliza uma amostra deduplicada de 20 mil endereços do Cadastro Fiscal "
            "do IPTU 2021. A consulta é normalizada (acentos, caixa e tipos de logradouro), passa "
            "por uma pré-seleção lexical e recebe um ranking de similaridade. O resultado devolve "
            "até cinco candidatos com SQLC, endereço, CEP, latitude, longitude e escore.", body),
    ]

    overall = report["overall"]
    metrics = [
        ["Consultas", "Top-1", "Top-5", "Tempo médio"],
        [str(overall["queries"]), percentage(overall["top1_accuracy"]),
         percentage(overall["top5_accuracy"]), f'{overall["mean_ms"]:.1f} ms'.replace(".", ",")],
    ]
    table = Table(metrics, colWidths=[40 * mm, 40 * mm, 40 * mm, 40 * mm], rowHeights=[8 * mm, 11 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), blue), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, 1), pale), ("TEXTCOLOR", (0, 1), (-1, 1), navy),
        ("FONTNAME", (0, 0), (-1, 0), bold), ("FONTNAME", (0, 1), (-1, 1), bold),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5), ("FONTSIZE", (0, 1), (-1, 1), 14),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.white),
    ]))
    story.extend([
        Paragraph("Validação inicial", heading), table, Spacer(1, 2 * mm),
        Paragraph(
            f"Foram avaliados {report['addresses']} endereços, cada um em cinco formas: original, "
            "sem acentos, sem CEP, ordem invertida e com erro simples de digitação. Os resultados "
            "acima correspondem a recuperação dentro da amostra conhecida; portanto demonstram "
            "funcionamento e robustez básica, não desempenho sobre endereços inéditos.", note),
        Paragraph("Demonstração de ponta a ponta", heading),
        Paragraph(
            "Com o modelo local Qwen 3.5 (0.8B), a pergunta por latitude e longitude fez o agente "
            "selecionar autonomamente a nova ferramenta. Para Rua São Caetano, 27 - CEP 01104-001, "
            "o primeiro candidato retornou latitude -23,5343786 e longitude -46,6327215.", body),
        Paragraph("Entregáveis e reprodutibilidade", heading),
        Paragraph(
            "O repositório inclui o agente adaptado, o núcleo de busca, testes automatizados, "
            "o avaliador, um notebook para experimentos e instruções de execução. Ollama, Qwen e "
            "nomic-embed-text rodam localmente; bases integrais, certificados e credenciais não são versionados.", body),
        Spacer(1, 2 * mm),
        Paragraph(
            "Fonte dos endereços: geoinfo-smdu/cadastro-fiscal, arquivo "
            "sao-paulo-address-IPTU-2021.csv.zip. Disciplina PCC5978 - Sprint 0.", note),
    ])
    doc.build(story)
    return OUTPUT


if __name__ == "__main__":
    print(build_pdf())

