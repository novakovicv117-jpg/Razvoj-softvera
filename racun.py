from io import BytesIO
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

from ugovor import iznos


FONTOVI = Path(os.environ["WINDIR"]) / "Fonts" if os.name == "nt" else Path("/usr/share/fonts/truetype/dejavu")
OBICAN = FONTOVI / ("arial.ttf" if os.name == "nt" else "DejaVuSans.ttf")
PODEBLJAN = FONTOVI / ("arialbd.ttf" if os.name == "nt" else "DejaVuSans-Bold.ttf")
pdfmetrics.registerFont(TTFont("Racun", str(OBICAN)))
pdfmetrics.registerFont(TTFont("RacunBold", str(PODEBLJAN)))


def putanja_racuna(instance_path, broj_racuna):
    if not re.fullmatch(r"(?:R|OTK)-[0-9]+", broj_racuna):
        raise ValueError("Neispravan broj računa.")
    return Path(instance_path) / "dokumenti" / f"{broj_racuna}.pdf"


def generisi_racun(naplata):
    rezervacija = naplata.rezervacija
    klijent = rezervacija.klijent
    vozilo = rezervacija.vozilo
    izlaz = BytesIO()
    stil_naslov = ParagraphStyle("naslov_racuna", fontName="RacunBold", fontSize=20,
                                 leading=25, textColor=colors.HexColor("#162c43"))
    stil = ParagraphStyle("tekst_racuna", fontName="Racun", fontSize=10, leading=15,
                          textColor=colors.HexColor("#162c43"))
    podebljan = ParagraphStyle("podebljan_racuna", parent=stil, fontName="RacunBold")
    redovi = [
        [Paragraph("Podatak", podebljan), Paragraph("Vrednost", podebljan)],
        [Paragraph("Broj računa", stil), Paragraph(escape(naplata.broj_racuna), stil)],
        [Paragraph("Datum izdavanja", stil), Paragraph(naplata.datum_racuna.strftime("%d.%m.%Y. u %H:%M"), stil)],
        [Paragraph("Vrsta naplate", stil), Paragraph(escape(naplata.vrsta_naplate), stil)],
        [Paragraph("Klijent", stil), Paragraph(escape(f"{klijent.ime} {klijent.prezime}"), stil)],
        [Paragraph("Vozilo", stil), Paragraph(escape(f"{vozilo.marka} {vozilo.model} ({vozilo.registarski_broj})"), stil)],
        [Paragraph("Rezervisani period", stil), Paragraph(
            f"{rezervacija.datum_od:%d.%m.%Y.} – {rezervacija.datum_do:%d.%m.%Y.}", stil)],
        [Paragraph("Iznos obaveze", podebljan), Paragraph(iznos(naplata.iznos), podebljan)],
    ]
    tabela = Table(redovi, colWidths=[150, 340], repeatRows=1, style=[
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#def4ef")),
        ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#dce4ec")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ])
    pdf = SimpleDocTemplate(izlaz, pagesize=A4, title=f"Račun {naplata.broj_racuna}",
                            leftMargin=48, rightMargin=48, topMargin=52, bottomMargin=48)
    pdf.build([
        Paragraph("Rent-a-car agencija", podebljan),
        Spacer(1, 24),
        Paragraph("Račun / evidencija obaveze", stil_naslov),
        Spacer(1, 18),
        tabela,
        Spacer(1, 18),
        Paragraph("Ovaj dokument evidentira obavezu. Ne potvrđuje da je uplata izvršena.", stil),
    ])
    return izlaz.getvalue()
