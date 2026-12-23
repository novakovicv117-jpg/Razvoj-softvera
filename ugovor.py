from io import BytesIO
import os
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table


if os.name == "nt":
    fontovi = Path(os.environ["WINDIR"]) / "Fonts"
    obican, podebljan = fontovi / "arial.ttf", fontovi / "arialbd.ttf"
elif Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists():
    fontovi = Path("/usr/share/fonts/truetype/dejavu")
    obican, podebljan = fontovi / "DejaVuSans.ttf", fontovi / "DejaVuSans-Bold.ttf"
else:
    obican, podebljan = "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"
pdfmetrics.registerFont(TTFont("Ugovor", str(obican)))
pdfmetrics.registerFont(TTFont("UgovorBold", str(podebljan)))
PLAVA = colors.HexColor("#162c43")
ZELENA = colors.HexColor("#00665d")


def putanja_ugovora(instance_path, rezervacija_id):
    return Path(instance_path) / "dokumenti" / f"UG-{rezervacija_id}.pdf"


def iznos(cena):
    return f"{cena:,.2f}".translate(str.maketrans(",.", ".,")) + " RSD"


def tekst(s, velicina=10, bold=False, boja=PLAVA):
    stil = ParagraphStyle("tekst", fontName="UgovorBold" if bold else "Ugovor",
                          fontSize=velicina, leading=velicina + 4, textColor=boja)
    return Paragraph(escape(str(s)), stil)


def tabela(redovi):
    return Table([[tekst(k, 9, True, ZELENA), tekst(v)] for k, v in redovi],
                 colWidths=[152, 347], style=[
                     ("VALIGN", (0, 0), (-1, -1), "TOP"),
                     ("ROWBACKGROUNDS", (0, 0), (-1, -1),
                      [colors.HexColor("#eff6f5"), colors.white]),
                     ("TOPPADDING", (0, 0), (-1, -1), 6),
                     ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                 ])


def generisi_ugovor(r, najam):
    klijent, vozilo = r.klijent, r.vozilo
    dani = (r.datum_do - r.datum_od).days + 1
    cena = r.ugovorena_cena_po_danu
    izlaz = BytesIO()
    pdf = SimpleDocTemplate(
        izlaz, pagesize=A4, title=f"Ugovor {najam.broj_ugovora}",
        leftMargin=42, rightMargin=42, topMargin=78, bottomMargin=58,
    )

    def okvir(c, dokument):
        c.setFillColor(ZELENA)
        c.setFont("UgovorBold", 12)
        c.drawString(48, 790, "Rent-a-car agencija")
        c.drawRightString(547, 790, najam.broj_ugovora)
        c.setStrokeColor(ZELENA)
        c.line(48, 779, 547, 779)
        c.setFont("Ugovor", 9)
        c.drawString(48, 34, "RS2026   /   Demonstracioni ugovor")
        c.drawRightString(547, 34, f"Strana {dokument.page}")

    potpisi = Table([[tekst("Klijent", 9), "", tekst("Predstavnik agencije", 9)]],
                    colWidths=[205, 89, 205], style=[
                        ("LINEABOVE", (0, 0), (0, 0), 0.6, PLAVA),
                        ("LINEABOVE", (2, 0), (2, 0), 0.6, PLAVA),
                    ])
    sadrzaj = [
        tekst("Ugovor o iznajmljivanju vozila", 21, True),
        Spacer(1, 18),
        tabela([
            ("Klijent", f"{klijent.ime} {klijent.prezime}"),
            ("Adresa", klijent.adresa or "Nije navedena"),
            ("Vozačka dozvola", klijent.broj_vozacke_dozvole),
            ("Vozilo", f"{vozilo.marka} {vozilo.model}"),
            ("Registarski broj", vozilo.registarski_broj),
        ]),
        Spacer(1, 14),
        tabela([
            ("Rezervisani početak", r.datum_od.strftime("%d.%m.%Y. u 10:00")),
            ("Stvarno preuzimanje", najam.datum_izdavanja.strftime("%d.%m.%Y. u %H:%M")),
            ("Planirani povratak", r.datum_do.strftime("%d.%m.%Y.")),
            ("Ugovorena cena po danu", iznos(cena)),
            ("Broj dana", dani),
        ]),
        Spacer(1, 16),
        tekst(f"Procenjena cena najma: {iznos(cena * dani)}", 14, True, ZELENA),
        Spacer(1, 20),
        KeepTogether([
            tekst("Uslovi iznajmljivanja", 12, True),
            Spacer(1, 6),
            tekst("Svaki započeti kalendarski dan računa se kao ceo dan. Obračun počinje "
                  "od rezervisanog datuma i kada klijent kasnije preuzme vozilo. Raniji "
                  "povratak ne umanjuje cenu. Za svaki dodatni dan naplaćuje se ugovorena dnevna cena."),
            Spacer(1, 6),
            tekst("Kilometraža je neograničena. Gorivo plaća klijent. Plaćanje se obavlja "
                  "u agenciji gotovinom ili karticom."),
            Spacer(1, 48), potpisi,
        ]),
    ]
    pdf.build(sadrzaj, onFirstPage=okvir, onLaterPages=okvir)
    return izlaz.getvalue()
