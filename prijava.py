import os
import re
import secrets

from flask import g, redirect, render_template, request, session, url_for
from sqlalchemy.exc import SQLAlchemyError


POLJA = {
    "ime": ("Ime", "text", 80),
    "prezime": ("Prezime", "text", 80),
    "telefon": ("Telefon", "tel", 30),
    "email": ("Email", "email", 254),
    "adresa": ("Adresa", "text", 255),
    "broj_vozacke_dozvole": ("Broj vozačke dozvole", "text", 50),
}


def proveri(podaci):
    greske = {}
    for kljuc, (naziv, _, duzina) in POLJA.items():
        vrednost = podaci.get(kljuc, "").strip()
        if not vrednost:
            if kljuc != "adresa":
                greske[kljuc] = f"Polje „{naziv}“ je obavezno."
        elif len(vrednost) > duzina:
            greske[kljuc] = f"Polje „{naziv}“ može imati najviše {duzina} znakova."
        elif kljuc in ("ime", "prezime"):
            if not any(c.isalpha() for c in vrednost) or not all(
                c.isalpha() or c in " -'’." for c in vrednost
            ):
                greske[kljuc] = f"Polje „{naziv}“ ne sme sadržati brojeve ili nedozvoljene znakove."
        elif kljuc == "email" and "@" not in vrednost:
            greske[kljuc] = "Znak @ je obavezan."
        elif kljuc == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", vrednost):
            greske[kljuc] = "Unesite ispravnu email adresu."
        elif kljuc == "telefon":
            if not re.fullmatch(r"\+?[0-9 ()/-]+", vrednost) or sum(c in "0123456789" for c in vrednost) < 6:
                greske[kljuc] = "Broj telefona mora sadržati najmanje 6 cifara, bez slova."
        elif kljuc == "broj_vozacke_dozvole" and not re.fullmatch(r"[0-9]{9,50}", vrednost):
            greske[kljuc] = "Broj vozačke dozvole mora sadržati najmanje 9 cifara, bez slova i drugih znakova."
    return greske


def registruj_prijavu(app, db, Klijent, stranice):
    app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    @app.before_request
    def ucitaj_klijenta():
        if request.endpoint in (None, "static", "prijava", "odjava"):
            return
        if request.endpoint == "stranica" and request.view_args["oznaka"] not in stranice:
            return
        broj = session.get("klijent_id")
        g.klijent = db.session.get(Klijent, broj) if broj else None
        if g.klijent is None:
            session.clear()
            return redirect(url_for("prijava"))

    @app.route("/prijava", methods=["GET", "POST"])
    def prijava():
        if request.method == "GET":
            return render_template("prijava.html", polja=POLJA, podaci={})

        session.clear()
        podaci = {k: request.form.get(k, "").strip() for k in POLJA}

        def greska(poruka, status=400):
            return render_template("prijava.html", polja=POLJA, podaci=podaci,
                                   greska=poruka), status

        greske = proveri(podaci)
        if greske:
            return render_template("prijava.html", polja=POLJA, podaci=podaci,
                                   greske=greske), 400
        try:
            klijent = Klijent.query.filter_by(
                broj_vozacke_dozvole=podaci["broj_vozacke_dozvole"]
            ).one_or_none()
            if klijent is None:
                klijent = Klijent(**podaci)
                db.session.add(klijent)
            else:
                if (klijent.ime.casefold() != podaci["ime"].casefold()
                        or klijent.prezime.casefold() != podaci["prezime"].casefold()):
                    return greska("Podaci se ne poklapaju sa vozačkom dozvolom.")
                klijent.telefon = podaci["telefon"]
                klijent.email = podaci["email"]
                klijent.adresa = podaci["adresa"]
            db.session.flush()
            broj = klijent.klijent_id
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return greska("Prijava trenutno nije dostupna. Proverite bazu podataka.", 503)
        session["klijent_id"] = broj
        return redirect(url_for("pocetna"))

    @app.post("/odjava")
    def odjava():
        session.clear()
        return redirect(url_for("prijava"))
