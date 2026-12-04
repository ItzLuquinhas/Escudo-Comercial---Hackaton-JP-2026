"""Gera o laudo em PDF. Sem dependência do Django: recebe dados já formatados."""
import io
from decimal import Decimal
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

GREEN = colors.HexColor("#0f5249")


def brl(value):
    text = f"{Decimal(value):,.2f}"
    return "R$ " + text.replace(",", "X").replace(".", ",").replace("X", ".")


def build_report(business, items, generated_at):
    """business: dict(name, sector, street, city, state, owner_name). items: lista de dicts com
    title, category, value, note, created_at (texto), lat, lon, sha256, thumb (bytes JPEG), thumb_w, thumb_h."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm,
                            bottomMargin=20 * mm, title="Laudo de registro preventivo", author="Escudo Comercial")
    base = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=base["Title"], textColor=GREEN, fontSize=20, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=base["Heading2"], textColor=GREEN, spaceBefore=10)
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=colors.HexColor("#475569"), leading=10)

    total = sum((Decimal(str(i["value"])) for i in items), Decimal("0"))
    story = [
        Paragraph("Laudo de registro preventivo", h1),
        Paragraph("Escudo Comercial: registro fotográfico do estado do estabelecimento antes de um evento climático.", body),
        Spacer(1, 6),
    ]

    info = [
        ["Estabelecimento", escape(business["name"])],
        ["Ramo", escape(business["sector"])],
        ["Endereço", escape(f'{business["street"]}, {business["city"]}/{business["state"]}')],
        ["Responsável", escape(business["owner_name"])],
        ["Gerado em", escape(generated_at)],
        ["Itens registrados", str(len(items))],
        ["Valor total estimado", brl(total)],
    ]
    table = Table([[Paragraph(f"<b>{k}</b>", body), Paragraph(v, body)] for k, v in info], colWidths=[45 * mm, 125 * mm])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                               ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f2faf8")),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [table, Paragraph("Itens registrados", h2)]

    if not items:
        story.append(Paragraph("Nenhum item registrado.", body))
    for n, item in enumerate(items, 1):
        details = [
            Paragraph(f"<b>{n}. {escape(item['title'])}</b>", body),
            Paragraph(f"Categoria: {escape(item['category'])}", body),
            Paragraph(f"Valor estimado: {brl(item['value'])}", body),
            Paragraph(f"Registrado em: {escape(item['created_at'])}", body),
        ]
        if item.get("lat") is not None and item.get("lon") is not None:
            details.append(Paragraph(f"Localização: {item['lat']}, {item['lon']}", body))
        if item.get("note"):
            details.append(Paragraph(f"Observação: {escape(item['note'])}", body))
        details.append(Paragraph(f"SHA-256 do arquivo: {item['sha256']}", small))

        width = 55 * mm
        height = width * item["thumb_h"] / max(item["thumb_w"], 1)
        picture = Image(io.BytesIO(item["thumb"]), width=width, height=min(height, 70 * mm))
        row = Table([[picture, details]], colWidths=[60 * mm, 110 * mm])
        row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                 ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        story.append(KeepTogether([row, Spacer(1, 4)]))

    story += [
        Spacer(1, 10),
        Paragraph("Sobre este documento", h2),
        Paragraph("O código SHA-256 identifica o arquivo da foto exatamente como foi guardado no Escudo Comercial; "
                  "qualquer alteração na imagem muda o código. Este laudo registra o que o responsável informou e "
                  "não substitui vistoria, perícia ou laudo técnico exigido por seguradoras ou instituições de crédito.",
                  small),
    ]

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawString(18 * mm, 10 * mm, f"Escudo Comercial | gerado em {generated_at}")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Página {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
