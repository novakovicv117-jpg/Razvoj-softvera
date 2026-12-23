from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal
from secrets import token_urlsafe

from prijava import registruj_prijavu
from ugovor import generisi_ugovor, iznos, putanja_ugovora
from racun import generisi_racun, putanja_racuna
from flask import send_file

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from sqlalchemy.exc import SQLAlchemyError
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, Engine, UniqueConstraint, and_, event, func, or_

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///rentacar.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


def inicijalizuj_bazu():
    """Kreira tabele i dodaje probnu ponudu ako nedostaje."""
    with app.app_context():
        db.create_all()

        probna_vozila = [
            {
                "marka": "Toyota",
                "model": "Yaris",
                "kategorija": "Mali gradski",
                "godina_proizvodnje": 2022,
                "registarski_broj": "BG-100-AA",
                "cena_po_danu": 3500,
                "status_vozila": "Dostupno",
            },
            {
                "marka": "Škoda",
                "model": "Octavia",
                "kategorija": "Porodični",
                "godina_proizvodnje": 2021,
                "registarski_broj": "BG-200-BB",
                "cena_po_danu": 4000,
                "status_vozila": "Dostupno",
            },
            {
                "marka": "Volkswagen",
                "model": "Tiguan",
                "kategorija": "SUV",
                "godina_proizvodnje": 2020,
                "registarski_broj": "BG-300-CC",
                "cena_po_danu": 4000,
                "status_vozila": "Dostupno",
            },
            {
                "marka": "Renault",
                "model": "Clio",
                "kategorija": "Mali gradski",
                "godina_proizvodnje": 2021,
                "registarski_broj": "BG-400-DD",
                "cena_po_danu": 3500,
                "status_vozila": "Dostupno",
            },
            {
                "marka": "Volkswagen",
                "model": "Polo",
                "kategorija": "Mali gradski",
                "godina_proizvodnje": 2023,
                "registarski_broj": "BG-500-EE",
                "cena_po_danu": 3500,
                "status_vozila": "Dostupno",
            },
        ]

        postojeca = {v.registarski_broj: v for v in Vozilo.query.all()}
        stari_probni_statusi = {"BG-200-BB": ("U vožnji", 5000),
                               "BG-300-CC": ("Na servisu", 6500)}
        for podaci in probna_vozila:
            broj = podaci["registarski_broj"]
            vozilo = postojeca.get(broj)
            if vozilo is None:
                db.session.add(Vozilo(**podaci))
                continue
            # Stari demonstracioni status bez povezanih zapisa nije stvarni najam/servis.
            if (stari_probni_statusi.get(broj) == (vozilo.status_vozila, vozilo.cena_po_danu)
                    and not vozilo.rezervacije and not vozilo.iznajmljivanja and not vozilo.servisi):
                vozilo.status_vozila = "Dostupno"
            # Menja se cenovnik, ne već ugovorena cena rezervacije.
            vozilo.cena_po_danu = podaci["cena_po_danu"]
        db.session.commit()


@event.listens_for(Engine, "connect")
def ukljuci_sqlite_strane_kljuceve(konekcija, _zapis):
    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite:"):
        kursor = konekcija.cursor()
        kursor.execute("PRAGMA foreign_keys=ON")
        kursor.close()


class Klijent(db.Model):
    __tablename__ = "klijent"

    klijent_id = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(80), nullable=False)
    prezime = db.Column(db.String(80), nullable=False)
    telefon = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    adresa = db.Column(db.String(255), nullable=False)
    broj_vozacke_dozvole = db.Column(db.String(50), nullable=False, unique=True)

    rezervacije = db.relationship("Rezervacija", back_populates="klijent")


class Vozilo(db.Model):
    __tablename__ = "vozilo"
    __table_args__ = (
        CheckConstraint(
            "status_vozila IN ('Dostupno', 'U vožnji', 'Na servisu')",
            name="ck_vozilo_status",
        ),
        CheckConstraint("cena_po_danu >= 0", name="ck_vozilo_cena_pozitivna"),
    )

    vozilo_id = db.Column(db.Integer, primary_key=True)
    marka = db.Column(db.String(80), nullable=False)
    model = db.Column(db.String(80), nullable=False)
    kategorija = db.Column(db.String(50), nullable=False)
    godina_proizvodnje = db.Column(db.Integer, nullable=False)
    registarski_broj = db.Column(db.String(20), nullable=False, unique=True)
    cena_po_danu = db.Column(db.Numeric(10, 2), nullable=False)
    status_vozila = db.Column(db.String(20), nullable=False, default="Dostupno")

    rezervacije = db.relationship("Rezervacija", back_populates="vozilo")
    iznajmljivanja = db.relationship("Iznajmljivanje", back_populates="vozilo")
    servisi = db.relationship("Servis", back_populates="vozilo")


class Rezervacija(db.Model):
    __tablename__ = "rezervacija"
    __table_args__ = (
        CheckConstraint(
            "status_rezervacije IN ('U pripremi', 'Potvrđena', 'Otkazana', 'Realizovana')",
            name="ck_rezervacija_status",
        ),
        CheckConstraint("datum_do >= datum_od", name="ck_rezervacija_datumi"),
        CheckConstraint(
            "ugovorena_cena_po_danu IS NULL OR ugovorena_cena_po_danu >= 0",
            name="ck_rezervacija_cena",
        ),
    )

    rezervacija_id = db.Column(db.Integer, primary_key=True)
    klijent_id = db.Column(db.Integer, db.ForeignKey("klijent.klijent_id"), nullable=False)
    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozilo.vozilo_id"), nullable=False)
    datum_rezervacije = db.Column(db.DateTime, nullable=False, default=datetime.now)
    datum_od = db.Column(db.Date, nullable=False)
    datum_do = db.Column(db.Date, nullable=False)
    ugovorena_cena_po_danu = db.Column(db.Numeric(10, 2), nullable=True)
    status_rezervacije = db.Column(db.String(20), nullable=False, default="U pripremi")
    datum_otkazivanja = db.Column(db.DateTime, nullable=True)

    klijent = db.relationship("Klijent", back_populates="rezervacije")
    vozilo = db.relationship("Vozilo", back_populates="rezervacije")
    iznajmljivanje = db.relationship("Iznajmljivanje", back_populates="rezervacija", uselist=False)
    naplata = db.relationship("Naplata", back_populates="rezervacija", uselist=False)


class Iznajmljivanje(db.Model):
    __tablename__ = "iznajmljivanje"

    @property
    def ugovor_postoji(self):
        return putanja_ugovora(app.instance_path, self.rezervacija_id).is_file()

    __table_args__ = (
        CheckConstraint(
            "status_iznajmljivanja IN ('Aktivno', 'Završeno')",
            name="ck_iznajmljivanje_status",
        ),
        CheckConstraint(
            "ukupan_iznos IS NULL OR ukupan_iznos >= 0",
            name="ck_iznajmljivanje_iznos",
        ),
    )

    iznajmljivanje_id = db.Column(db.Integer, primary_key=True)
    rezervacija_id = db.Column(
        db.Integer, db.ForeignKey("rezervacija.rezervacija_id"), nullable=False, unique=True
    )
    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozilo.vozilo_id"), nullable=False)
    datum_izdavanja = db.Column(db.DateTime, nullable=False, default=datetime.now)
    datum_vracanja = db.Column(db.DateTime, nullable=True)
    broj_ugovora = db.Column(db.String(50), nullable=False, unique=True)
    ukupan_iznos = db.Column(db.Numeric(10, 2), nullable=True)
    status_iznajmljivanja = db.Column(db.String(20), nullable=False, default="Aktivno")

    rezervacija = db.relationship("Rezervacija", back_populates="iznajmljivanje")
    vozilo = db.relationship("Vozilo", back_populates="iznajmljivanja")
    naplata = db.relationship("Naplata", back_populates="iznajmljivanje", uselist=False)


class Servis(db.Model):
    __tablename__ = "servis"
    __table_args__ = (
        CheckConstraint("status_servisa IN ('Aktivan', 'Završen')", name="ck_servis_status"),
        CheckConstraint(
            "trosak_servisa IS NULL OR trosak_servisa >= 0",
            name="ck_servis_trosak",
        ),
        CheckConstraint(
            "datum_zavrsetka IS NULL OR datum_zavrsetka >= datum_prijave",
            name="ck_servis_datumi",
        ),
    )

    servis_id = db.Column(db.Integer, primary_key=True)
    vozilo_id = db.Column(db.Integer, db.ForeignKey("vozilo.vozilo_id"), nullable=False)
    datum_prijave = db.Column(db.Date, nullable=False, default=date.today)
    opis_kvara = db.Column(db.Text, nullable=False)
    datum_zavrsetka = db.Column(db.Date, nullable=True)
    trosak_servisa = db.Column(db.Numeric(10, 2), nullable=True)
    status_servisa = db.Column(db.String(20), nullable=False, default="Aktivan")

    vozilo = db.relationship("Vozilo", back_populates="servisi")


class Naplata(db.Model):
    __tablename__ = "naplata"

    @property
    def racun_postoji(self):
        return putanja_racuna(app.instance_path, self.broj_racuna).is_file()
    __table_args__ = (
        CheckConstraint(
            "vrsta_naplate IN ('Iznajmljivanje', 'Kasno otkazivanje')",
            name="ck_naplata_vrsta",
        ),
        CheckConstraint("iznos >= 0", name="ck_naplata_iznos"),
        UniqueConstraint("iznajmljivanje_id", name="uq_naplata_iznajmljivanje"),
    )

    naplata_id = db.Column(db.Integer, primary_key=True)
    rezervacija_id = db.Column(
        db.Integer, db.ForeignKey("rezervacija.rezervacija_id"), nullable=False, unique=True
    )
    iznajmljivanje_id = db.Column(
        db.Integer, db.ForeignKey("iznajmljivanje.iznajmljivanje_id"), nullable=True
    )
    broj_racuna = db.Column(db.String(50), nullable=False, unique=True)
    iznos = db.Column(db.Numeric(10, 2), nullable=False)
    datum_racuna = db.Column(db.DateTime, nullable=False, default=datetime.now)
    vrsta_naplate = db.Column(db.String(30), nullable=False)

    rezervacija = db.relationship("Rezervacija", back_populates="naplata")
    iznajmljivanje = db.relationship("Iznajmljivanje", back_populates="naplata")


def uslov_raspolozivosti_vozila(period_od, period_do):
    """SQL uslov za vozila koja su slobodna tokom celog izabranog perioda."""
    preklopljena_rezervacija = and_(
        Rezervacija.status_rezervacije == "Potvrđena",
        Rezervacija.datum_od <= period_do,
        Rezervacija.datum_do >= period_od,
    )
    preklopljen_najam = and_(
        Iznajmljivanje.status_iznajmljivanja == "Aktivno",
        func.date(Iznajmljivanje.datum_izdavanja) <= period_do,
        or_(
            Iznajmljivanje.rezervacija.has(Rezervacija.datum_do >= period_od),
            Iznajmljivanje.rezervacija.has(Rezervacija.datum_do < date.today()),
        ),
    )
    preklopljen_servis = and_(
        Servis.status_servisa == "Aktivan",
        Servis.datum_prijave <= period_do,
        or_(Servis.datum_zavrsetka.is_(None), Servis.datum_zavrsetka >= period_od),
    )
    return and_(
        Vozilo.status_vozila != "Na servisu",
        # Bez aktivnog najma ne postoji pouzdan plan povratka vozila u vožnji.
        or_(Vozilo.status_vozila != "U vožnji",
            Vozilo.iznajmljivanja.any(Iznajmljivanje.status_iznajmljivanja == "Aktivno")),
        ~Vozilo.rezervacije.any(preklopljena_rezervacija),
        ~Vozilo.iznajmljivanja.any(preklopljen_najam),
        ~Vozilo.servisi.any(preklopljen_servis),
    )


def vozilo_je_raspolozivo(vozilo_id, period_od, period_do):
    return (
        db.session.query(Vozilo.vozilo_id)
        .filter(
            Vozilo.vozilo_id == vozilo_id,
            uslov_raspolozivosti_vozila(period_od, period_do),
        )
        .first()
        is not None
    )


stranice = {
    "vozila": ("Vozila", "Ponuda vozila još nije dostupna."),
    "rezervacije": ("Moje rezervacije", "Ovde ćete moći da pregledate i menjate rezervacije."),
    "iznajmljivanja": ("Moja iznajmljivanja", "Ovde ćete videti aktivna i završena iznajmljivanja."),
    "dokumenti": ("Dokumenti", "Ovde ćete moći da preuzmete ugovore i račune."),
}


registruj_prijavu(app, db, Klijent, stranice)


@app.context_processor
def navigacija():
    return {"stranice": stranice}


@app.route("/")
def pocetna():
    return render_template("pocetna.html")


@app.route("/vozila/<int:vozilo_id>/raspolozivost")
def proveri_raspolozivost(vozilo_id):
    vozilo = db.session.get(Vozilo, vozilo_id)
    if vozilo is None:
        abort(404)

    datum_od = request.args.get("datum_od", "").strip()
    datum_do = request.args.get("datum_do", "").strip()
    greska = None
    raspolozivo = None

    if bool(datum_od) != bool(datum_do):
        greska = "Unesite početni i završni datum perioda."
    elif datum_od and datum_do:
        try:
            pocetak = date.fromisoformat(datum_od)
            kraj = date.fromisoformat(datum_do)
            if pocetak < date.today() or pocetak > kraj:
                greska = "Izaberite početak od danas i kraj koji nije pre početka."
            else:
                raspolozivo = vozilo_je_raspolozivo(vozilo_id, pocetak, kraj)
        except ValueError:
            greska = "Unesite ispravne datume perioda."

    return render_template(
        "raspolozivost.html",
        oznaka="vozila",
        vozilo=vozilo,
        datum_od=datum_od,
        datum_do=datum_do,
        danas=date.today(),
        greska=greska,
        raspolozivo=raspolozivo,
    )


@app.route("/vozila/<int:vozilo_id>/rezervacija", methods=["GET", "POST"])
def nova_rezervacija(vozilo_id):
    vozilo = db.get_or_404(Vozilo, vozilo_id)
    danas = date.today()
    cuvanje = request.method == "POST"
    podaci = request.form if cuvanje else request.args
    od = podaci.get("datum_od", "")
    do = podaci.get("datum_do", "")

    def forma(greska=None, status=200, **pregled):
        return render_template(
            "rezervacija.html", oznaka="vozila", vozilo=vozilo, danas=danas,
            datum_od=od, datum_do=do, greska=greska, **pregled
        ), status

    if vozilo.status_vozila == "Na servisu":
        return forma("Vozilo je na servisu.", 409)
    if not cuvanje and not od and not do:
        return forma()
    try:
        pocetak = date.fromisoformat(od)
        kraj = date.fromisoformat(do)
    except ValueError:
        return forma("Unesite oba datuma u ispravnom formatu.", 400)
    if pocetak < danas or kraj < pocetak:
        return forma("Početak mora biti danas ili kasnije, a kraj najranije na dan početka.", 400)
    if not vozilo_je_raspolozivo(vozilo_id, pocetak, kraj):
        return forma("Vozilo nije dostupno za ovaj period. Izaberite drugi termin.", 409)

    dani = (kraj - pocetak).days + 1
    procena = vozilo.cena_po_danu * dani
    izbor = [vozilo_id, od, do, str(procena)]
    if not cuvanje:
        token = token_urlsafe()
        session["pregled"] = [token, *izbor]
        return forma(dani=dani, procena=procena, token=token)

    if session.get("pregled") != [podaci.get("token"), *izbor]:
        return forma("Pregled je istekao ili se cena promenila. Proverite termin ponovo.", 409)
    rezervacija = Rezervacija(
        klijent_id=g.klijent.klijent_id, vozilo_id=vozilo_id,
        datum_od=pocetak, datum_do=kraj, status_rezervacije="U pripremi",
    )
    try:
        db.session.add(rezervacija)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return forma("Čuvanje nije uspelo. Pokušajte ponovo.", 503)
    session.pop("pregled", None)
    flash(f"Rezervacija za {vozilo.marka} {vozilo.model} je sačuvana. "
          "Status je „U pripremi“. Termin još nije potvrđen.")
    return redirect(url_for("stranica", oznaka="vozila"), code=303)


def moj_nacrt(rezervacija_id):
    rezervacija = Rezervacija.query.filter_by(
        rezervacija_id=rezervacija_id, klijent_id=g.klijent.klijent_id
    ).first_or_404()
    if rezervacija.status_rezervacije != "U pripremi":
        abort(409)
    return rezervacija


@app.route("/rezervacije/<int:rezervacija_id>/izmeni", methods=["GET", "POST"])
def izmeni_rezervaciju(rezervacija_id):
    r = moj_nacrt(rezervacija_id)
    danas = date.today()
    if "token_izmene" not in session:
        session["token_izmene"] = token_urlsafe()

    def forma(greska=None, status=200):
        return render_template(
            "izmena.html", oznaka="rezervacije", rezervacija=r, danas=danas,
            vozila=Vozilo.query.order_by(Vozilo.marka, Vozilo.model).all(),
            greska=greska,
        ), status

    if request.method == "GET":
        return forma()
    if request.form.get("token") != session["token_izmene"]:
        abort(400)
    vozilo_id = request.form.get("vozilo_id", type=int)
    try:
        od = date.fromisoformat(request.form.get("datum_od", ""))
        do = date.fromisoformat(request.form.get("datum_do", ""))
    except ValueError:
        return forma("Unesite oba datuma.", 400)
    if od < danas or do < od:
        return forma("Izaberite početak od danas i kraj koji nije pre početka.", 400)
    if not vozilo_id or not vozilo_je_raspolozivo(vozilo_id, od, do):
        return forma("Vozilo nije dostupno za izabrani termin.", 409)
    try:
        broj = Rezervacija.query.filter_by(
            rezervacija_id=r.rezervacija_id, klijent_id=g.klijent.klijent_id,
            status_rezervacije="U pripremi",
        ).update({"vozilo_id": vozilo_id, "datum_od": od, "datum_do": do})
        if not broj:
            db.session.rollback()
            abort(409)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return forma("Izmene nisu sačuvane. Pokušajte ponovo.", 503)
    flash("Izmene su sačuvane. Rezervacija je i dalje u pripremi.")
    return redirect(url_for("stranica", oznaka="rezervacije"), code=303)


@app.route("/rezervacije/<int:rezervacija_id>/obrisi", methods=["GET", "POST"])
def obrisi_rezervaciju(rezervacija_id):
    r = moj_nacrt(rezervacija_id)
    if request.method == "GET":
        token = token_urlsafe()
        session["brisanje"] = [rezervacija_id, token]
        return render_template("brisanje.html", oznaka="rezervacije", r=r, token=token)

    if session.get("brisanje") != [rezervacija_id, request.form.get("token")]:
        abort(400)
    try:
        broj = Rezervacija.query.filter_by(
            rezervacija_id=rezervacija_id, klijent_id=g.klijent.klijent_id,
            status_rezervacije="U pripremi",
        ).delete(synchronize_session=False)
        if not broj:
            db.session.rollback()
            abort(409)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Brisanje nije uspelo. Pokušajte ponovo.")
    else:
        flash("Rezervacija je obrisana.")
    session.pop("brisanje", None)
    return redirect(url_for("stranica", oznaka="rezervacije"), code=303)


@app.route("/rezervacije/<int:rezervacija_id>/potvrdi", methods=["POST"])
def potvrdi_rezervaciju(rezervacija_id):
    r = moj_nacrt(rezervacija_id)
    if request.form.get("token") != session.get("token_potvrde"):
        abort(400)
    if not vozilo_je_raspolozivo(r.vozilo_id, r.datum_od, r.datum_do):
        flash("Vozilo više nije raspoloživo za ovaj period. Rezervacija je ostala u pripremi.")
        return redirect(url_for("stranica", oznaka="rezervacije"), code=303)

    try:
        broj = Rezervacija.query.filter_by(
            rezervacija_id=rezervacija_id,
            klijent_id=g.klijent.klijent_id,
            status_rezervacije="U pripremi",
        ).update({
            "status_rezervacije": "Potvrđena",
            "ugovorena_cena_po_danu": r.vozilo.cena_po_danu,
        })
        if not broj:
            db.session.rollback()
            abort(409)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        app.logger.exception("Potvrđivanje rezervacije %s nije uspelo", rezervacija_id)
        flash("Potvrđivanje nije uspelo. Pokušajte ponovo.")
    else:
        flash("Rezervacija je potvrđena.")
    return redirect(url_for("stranica", oznaka="rezervacije"), code=303)


ZONA_AGENCIJE = ZoneInfo("Europe/Belgrade")


def pocetak_rezervacije(r):
    return datetime.combine(r.datum_od, time(10), tzinfo=ZONA_AGENCIJE)


def izracunaj_naknadu_za_otkazivanje(r, sada):
    """Vraća preostalo vreme i naknadu; None označava da je termin već počeo."""
    preostalo = pocetak_rezervacije(r).astimezone(timezone.utc) - sada
    if preostalo <= timedelta(0):
        return None, None
    kasno = preostalo < timedelta(hours=48)
    if kasno and r.ugovorena_cena_po_danu is None:
        raise ValueError("Potvrđena rezervacija nema ugovorenu cenu.")
    return preostalo, r.ugovorena_cena_po_danu if kasno else Decimal("0.00")


def sada_utc():
    return datetime.now(timezone.utc)


@app.route("/rezervacije/<int:rezervacija_id>/otkazi", methods=["GET", "POST"])
def otkazi_rezervaciju(rezervacija_id):
    upit = Rezervacija.query.filter_by(
        rezervacija_id=rezervacija_id, klijent_id=g.klijent.klijent_id
    )
    r = upit.first_or_404()
    povratak = url_for("stranica", oznaka="rezervacije")
    sada = sada_utc()
    pocetak = pocetak_rezervacije(r)
    try:
        preostalo, naknada = izracunaj_naknadu_za_otkazivanje(r, sada)
    except ValueError:
        abort(409)
    if r.status_rezervacije != "Potvrđena" or preostalo is None:
        flash("Otkazivanje je moguće samo za potvrđenu rezervaciju pre početka termina.")
        return redirect(povratak, code=303)

    kasno = preostalo < timedelta(hours=48)
    pregled = [rezervacija_id, str(naknada), kasno]
    if request.method == "GET":
        token = token_urlsafe()
        session["otkazivanje"] = [token, *pregled]
        return render_template("otkazivanje.html", oznaka="rezervacije", r=r,
                               pocetak=pocetak, naknada=naknada, kasno=kasno, token=token)

    if session.get("otkazivanje") != [request.form.get("token"), *pregled]:
        flash("Proverite iznos naknade i ponovo potvrdite otkazivanje.")
        return redirect(request.path, code=303)

    lokalno = sada.astimezone(ZONA_AGENCIJE).replace(tzinfo=None)
    putanja = None
    kreiran = False
    try:
        broj = upit.filter_by(status_rezervacije="Potvrđena").update({
            "status_rezervacije": "Otkazana", "datum_otkazivanja": lokalno,
        })
        if not broj:
            db.session.rollback()
            abort(409)
        if kasno:
            racun = Naplata(
                rezervacija_id=rezervacija_id, iznos=naknada,
                broj_racuna=f"OTK-{rezervacija_id}", datum_racuna=lokalno,
                vrsta_naplate="Kasno otkazivanje",
            )
            db.session.add(racun)
            db.session.flush()
            putanja = putanja_racuna(app.instance_path, racun.broj_racuna)
            putanja.parent.mkdir(parents=True, exist_ok=True)
            with putanja.open("xb") as fajl:
                kreiran = True
                fajl.write(generisi_racun(racun))
        db.session.commit()
    except Exception:
        db.session.rollback()
        if kreiran and putanja:
            putanja.unlink(missing_ok=True)
        flash("Otkazivanje nije uspelo. Pokušajte ponovo.")
    else:
        flash(f"Rezervacija je otkazana. Naknada: {naknada} RSD.")
    session.pop("otkazivanje", None)
    return redirect(povratak, code=303)


def termin_preuzimanja(r, sada):
    return (sada >= pocetak_rezervacije(r)
            and sada.astimezone(ZONA_AGENCIJE).date() <= r.datum_do)


def izracunaj_ukupan_iznos(rezervacija, datum_vracanja):
    """Obračun od rezervisanog početka do kasnijeg planiranog/stvarnog povratka."""
    kraj = max(rezervacija.datum_do, datum_vracanja.date())
    dani = (kraj - rezervacija.datum_od).days + 1
    return rezervacija.ugovorena_cena_po_danu * dani


def sledece_ugrozene_rezervacije(najam, danas):
    """Rezervacije koje su počele nakon plana, dok prethodni najam još traje."""
    r = najam.rezervacija
    if danas <= r.datum_do:
        return []
    return Rezervacija.query.filter(
        Rezervacija.vozilo_id == najam.vozilo_id,
        Rezervacija.rezervacija_id != r.rezervacija_id,
        Rezervacija.status_rezervacije == "Potvrđena",
        Rezervacija.datum_od > r.datum_do,
        Rezervacija.datum_od <= danas,
    ).order_by(Rezervacija.datum_od).all()


@app.post("/rezervacije/<int:rezervacija_id>/zapocni")
def zapocni_voznju(rezervacija_id):
    token = session.get("token_preuzimanja")
    if not token or request.form.get("token") != token:
        abort(400)
    upit = Rezervacija.query.filter_by(
        rezervacija_id=rezervacija_id, klijent_id=g.klijent.klijent_id
    )
    r = upit.first_or_404()
    sada = sada_utc()
    if r.status_rezervacije != "Potvrđena" or not termin_preuzimanja(r, sada):
        abort(409)

    povratak = url_for("stranica", oznaka="rezervacije")
    lokalno = sada.astimezone(ZONA_AGENCIJE).replace(tzinfo=None)
    broj_ugovora = f"UG-{rezervacija_id}"
    putanja = putanja_ugovora(app.instance_path, rezervacija_id)
    kreiran = False
    try:
        # Promena u istoj transakciji izuzima sopstvenu rezervaciju iz provere.
        promenjeno = upit.filter_by(status_rezervacije="Potvrđena").update(
            {"status_rezervacije": "Realizovana"}
        )
        if not promenjeno:
            db.session.rollback()
            abort(409)
        dostupno = Vozilo.query.filter(
            Vozilo.vozilo_id == r.vozilo_id,
            Vozilo.status_vozila == "Dostupno",
            uslov_raspolozivosti_vozila(lokalno.date(), r.datum_do),
        ).update({"status_vozila": "U vožnji"}, synchronize_session=False)
        if not dostupno:
            db.session.rollback()
            flash("Vozilo nije dostupno za preuzimanje. Rezervacija ostaje potvrđena.")
            return redirect(povratak, code=303)
        najam = Iznajmljivanje(
            rezervacija_id=rezervacija_id, vozilo_id=r.vozilo_id,
            datum_izdavanja=lokalno, broj_ugovora=broj_ugovora,
            status_iznajmljivanja="Aktivno",
        )
        db.session.add(najam)
        db.session.flush()
        pdf = generisi_ugovor(r, najam)
        putanja.parent.mkdir(parents=True, exist_ok=True)
        with putanja.open("xb") as fajl:
            kreiran = True
            fajl.write(pdf)
        db.session.commit()
    except Exception:
        db.session.rollback()
        app.logger.exception("Neuspešno izdavanje vozila za rezervaciju %s", rezervacija_id)
        if kreiran:
            putanja.unlink(missing_ok=True)
        flash("Vožnja nije započeta. Pokušajte ponovo.")
    else:
        flash(f"Vožnja je započeta. Broj ugovora: {broj_ugovora}.")
    return redirect(povratak, code=303)


@app.get("/rezervacije/<int:rezervacija_id>/ugovor")
def preuzmi_ugovor(rezervacija_id):
    r = Rezervacija.query.filter_by(
        rezervacija_id=rezervacija_id, klijent_id=g.klijent.klijent_id,
        status_rezervacije="Realizovana",
    ).first_or_404()
    putanja = putanja_ugovora(app.instance_path, rezervacija_id)
    if not r.iznajmljivanje or not putanja.is_file():
        abort(404)
    odgovor = send_file(putanja, as_attachment=True, mimetype="application/pdf")
    odgovor.cache_control.no_store = True
    return odgovor


@app.post("/iznajmljivanja/<int:iznajmljivanje_id>/zavrsi")
def zavrsi_iznajmljivanje(iznajmljivanje_id):
    token = session.get("token_zavrsetka")
    if not token or request.form.get("token") != token:
        abort(400)
    najam = (
        Iznajmljivanje.query.join(Iznajmljivanje.rezervacija)
        .filter(Iznajmljivanje.iznajmljivanje_id == iznajmljivanje_id,
                Rezervacija.klijent_id == g.klijent.klijent_id)
        .first_or_404()
    )
    if najam.status_iznajmljivanja != "Aktivno" or najam.rezervacija.ugovorena_cena_po_danu is None:
        abort(409)

    lokalno = sada_utc().astimezone(ZONA_AGENCIJE).replace(tzinfo=None)
    r = najam.rezervacija
    ukupno = izracunaj_ukupan_iznos(r, lokalno)
    racun = Naplata(
        rezervacija_id=r.rezervacija_id,
        iznajmljivanje_id=najam.iznajmljivanje_id,
        broj_racuna=f"R-{najam.iznajmljivanje_id}",
        iznos=ukupno,
        datum_racuna=lokalno,
        vrsta_naplate="Iznajmljivanje",
    )
    putanja = putanja_racuna(app.instance_path, racun.broj_racuna)
    kreiran = False
    try:
        # Uslov statusa sprečava da se isti najam završi i naplati dva puta.
        promenjeno = Iznajmljivanje.query.filter_by(
            iznajmljivanje_id=iznajmljivanje_id,
            status_iznajmljivanja="Aktivno",
        ).update({"status_iznajmljivanja": "Završeno",
                  "datum_vracanja": lokalno, "ukupan_iznos": ukupno})
        if not promenjeno:
            db.session.rollback()
            return "Najam je već završen.", 409
        najam.status_iznajmljivanja = "Završeno"
        najam.datum_vracanja = lokalno
        najam.ukupan_iznos = ukupno
        db.session.add(racun)
        db.session.flush()
        pdf = generisi_racun(racun)
        putanja.parent.mkdir(parents=True, exist_ok=True)
        with putanja.open("xb") as fajl:
            kreiran = True
            fajl.write(pdf)
        Vozilo.query.filter_by(vozilo_id=najam.vozilo_id).update(
            {"status_vozila": "Dostupno"}
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        app.logger.exception("Neuspešan završetak iznajmljivanja %s", iznajmljivanje_id)
        if kreiran:
            putanja.unlink(missing_ok=True)
        flash("Povratak nije evidentiran. Pokušajte ponovo.")
        return redirect(url_for("stranica", oznaka="iznajmljivanja"), code=303)

    sledece = Rezervacija.query.filter(
        Rezervacija.vozilo_id == najam.vozilo_id,
        Rezervacija.rezervacija_id != r.rezervacija_id,
        Rezervacija.status_rezervacije == "Potvrđena",
        Rezervacija.datum_od > r.datum_do,
        Rezervacija.datum_od <= lokalno.date(),
    ).order_by(Rezervacija.datum_od).all()
    flash(f"Povratak je evidentiran. Konačan iznos je {iznos(ukupno)}. Račun {racun.broj_racuna} je spreman.")
    if sledece:
        datumi = ", ".join(x.datum_od.strftime("%d.%m.%Y.") for x in sledece)
        flash(f"Upozorenje: kašnjenje može da ugrozi sledeću potvrđenu rezervaciju ({datumi}).")
    return redirect(url_for("stranica", oznaka="iznajmljivanja"), code=303)


@app.get("/racuni/<int:naplata_id>/preuzmi")
def preuzmi_racun(naplata_id):
    racun = (
        Naplata.query.join(Naplata.rezervacija)
        .filter(Naplata.naplata_id == naplata_id,
                Rezervacija.klijent_id == g.klijent.klijent_id)
        .first_or_404()
    )
    putanja = putanja_racuna(app.instance_path, racun.broj_racuna)
    if not putanja.is_file():
        abort(404)
    odgovor = send_file(putanja, as_attachment=True, mimetype="application/pdf")
    odgovor.cache_control.no_store = True
    return odgovor


@app.route("/<oznaka>")
def stranica(oznaka):
    if oznaka not in stranice:
        abort(404)
    if oznaka == "iznajmljivanja":
        najmovi = (
            Iznajmljivanje.query.join(Iznajmljivanje.rezervacija)
            .filter(Rezervacija.klijent_id == g.klijent.klijent_id)
            .options(db.joinedload(Iznajmljivanje.vozilo),
                     db.joinedload(Iznajmljivanje.rezervacija))
            .order_by(Iznajmljivanje.datum_izdavanja.desc())
            .all()
        )
        grupe = {"Aktivno": [], "Završeno": []}
        upozorenja = {}
        danas = sada_utc().astimezone(ZONA_AGENCIJE).date()
        for najam in najmovi:
            r = najam.rezervacija
            ukupno = najam.ukupan_iznos
            if najam.status_iznajmljivanja == "Aktivno":
                dani = (r.datum_do - r.datum_od).days + 1
                ukupno = r.ugovorena_cena_po_danu * dani if r.ugovorena_cena_po_danu is not None else None
            grupe[najam.status_iznajmljivanja].append((najam, ukupno))
            if najam.status_iznajmljivanja == "Aktivno":
                ugrozene = sledece_ugrozene_rezervacije(najam, danas)
                if ugrozene:
                    upozorenja[najam.iznajmljivanje_id] = ugrozene
        if "token_zavrsetka" not in session:
            session["token_zavrsetka"] = token_urlsafe()
        return render_template("iznajmljivanja.html", oznaka=oznaka, grupe=grupe,
                               iznos=iznos, token_zavrsetka=session["token_zavrsetka"],
                               upozorenja=upozorenja)
    if oznaka == "dokumenti":
        dokumenti = (
            Naplata.query.join(Naplata.rezervacija)
            .filter(Rezervacija.klijent_id == g.klijent.klijent_id)
            .order_by(Naplata.datum_racuna.desc()).all()
        )
        najmovi = (
            Iznajmljivanje.query.join(Iznajmljivanje.rezervacija)
            .filter(Rezervacija.klijent_id == g.klijent.klijent_id)
            .options(db.joinedload(Iznajmljivanje.vozilo),
                     db.joinedload(Iznajmljivanje.rezervacija))
            .order_by(Iznajmljivanje.datum_izdavanja.desc()).all()
        )
        racuni = [racun for racun in dokumenti if racun.racun_postoji]
        ugovori = [najam for najam in najmovi if najam.ugovor_postoji]
        return render_template("dokumenti.html", oznaka=oznaka,
                               najmovi=ugovori, dokumenti=racuni)
    if oznaka == "rezervacije":
        if "token_preuzimanja" not in session:
            session["token_preuzimanja"] = token_urlsafe()
        if "token_potvrde" not in session:
            session["token_potvrde"] = token_urlsafe()
        rezervacije = Rezervacija.query.filter_by(
            klijent_id=g.klijent.klijent_id
        ).order_by(Rezervacija.rezervacija_id.desc()).all()
        return render_template(
            "rezervacije.html", oznaka=oznaka, rezervacije=rezervacije,
            token_potvrde=session["token_potvrde"],
            sada=sada_utc(), pocetak_rezervacije=pocetak_rezervacije,
            termin_preuzimanja=termin_preuzimanja,
        )
    if oznaka == "vozila":
        datum_od = request.args.get("datum_od", "").strip()
        datum_do = request.args.get("datum_do", "").strip()
        danas = date.today()
        greska = None
        period_od = period_do = None
        filteri_aktivni = bool(datum_od or datum_do)
        if bool(datum_od) != bool(datum_do):
            greska = "Unesite početni i završni datum perioda."
        elif filteri_aktivni:
            try:
                period_od = date.fromisoformat(datum_od)
                period_do = date.fromisoformat(datum_do)
                if period_od < danas or period_do < period_od:
                    greska = "Izaberite početak od danas i kraj koji nije pre početka."
            except ValueError:
                greska = "Unesite ispravne datume perioda."

        upit = Vozilo.query
        if filteri_aktivni and not greska:
            upit = upit.filter(uslov_raspolozivosti_vozila(period_od, period_do))
        vozila = upit.order_by(Vozilo.marka, Vozilo.model).all() if not greska else []
        dostupna_danas = set()
        if not greska and not filteri_aktivni:
            dostupna_danas = {v_id for (v_id,) in db.session.query(Vozilo.vozilo_id)
                              .filter(uslov_raspolozivosti_vozila(danas, danas)).all()}
        return render_template(
            "vozila.html", oznaka=oznaka, vozila=vozila, danas=danas,
            datum_od=datum_od, datum_do=datum_do, greska=greska,
            filteri_aktivni=filteri_aktivni, dostupna_danas=dostupna_danas,
        )
    naslov, opis = stranice[oznaka]
    return render_template("stranica.html", oznaka=oznaka, naslov=naslov, opis=opis)


if __name__ == "__main__":
    inicijalizuj_bazu()
    app.run(debug=True)
