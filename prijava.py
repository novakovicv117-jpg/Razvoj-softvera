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
    for kljuc, (naziv, _, duzina) in POLJA.items():
        if not podaci[kljuc] or len(podaci[kljuc]) > duzina:
            return f"Polje „{naziv}“ je obavezno i prima do {duzina} znakova."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", podaci["email"]):
        return "Unesite ispravnu email adresu."
    telefon = podaci["telefon"]
    if not re.fullmatch(r"\+?[0-9 ()/-]+", telefon) or sum(c.isdigit() for c in telefon) < 6:
        return "Unesite ispravan telefon sa najmanje šest cifara."
    for polje in ("ime", "prezime"):
        if not any(c.isalpha() for c in podaci[polje]):
            return "Ime i prezime moraju sadržati slova."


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

        poruka = proveri(podaci)
        if poruka:
            return greska(poruka)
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
