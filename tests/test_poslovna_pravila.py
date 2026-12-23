import shutil
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

# SQLAlchemy pravi engine pri uvozu aplikacije. Uvozimo kopiju aplikacije iz
# privremenog direktorijuma, pa njen podrazumevani SQLite fajl nikad nije
# projekat/instance/rentacar.db.
_KOREN_PROJEKTA = Path(__file__).resolve().parents[1]
_PRIVREMENI_PROJEKAT = tempfile.TemporaryDirectory(prefix="rs2026-test-")
_PUTANJA_PRIVREMENOG_PROJEKTA = Path(_PRIVREMENI_PROJEKAT.name).resolve()
for _ime in ("app.py", "prijava.py", "ugovor.py", "racun.py"):
    shutil.copy2(_KOREN_PROJEKTA / _ime, _PUTANJA_PRIVREMENOG_PROJEKTA / _ime)
for _direktorijum in ("templates", "static"):
    shutil.copytree(_KOREN_PROJEKTA / _direktorijum,
                    _PUTANJA_PRIVREMENOG_PROJEKTA / _direktorijum)
(_PUTANJA_PRIVREMENOG_PROJEKTA / "instance").mkdir()

_POSTOJECI_APP = sys.modules.get("app")
if _POSTOJECI_APP is not None:
    _POSTOJECI_APP_PUTANJA = Path(_POSTOJECI_APP.__file__).resolve()
    if not _POSTOJECI_APP_PUTANJA.is_relative_to(_PUTANJA_PRIVREMENOG_PROJEKTA):
        raise RuntimeError("Modul app je već učitan izvan privremenog test projekta.")
else:
    sys.path.insert(0, str(_PUTANJA_PRIVREMENOG_PROJEKTA))

import app as aplikacija
from app import Klijent, Naplata, Rezervacija, Vozilo, Iznajmljivanje, db


def proveri_test_bazu():
    """Vrati proverenu SQLite putanju ili zaustavi test pre izmene baze."""
    with aplikacija.app.app_context():
        url = db.engine.url
        if url.get_backend_name() != "sqlite" or not url.database:
            raise RuntimeError(f"Testovi zahtevaju privremenu SQLite bazu; engine je {url!s}.")
        putanja = Path(url.database).resolve()
        if (not putanja.is_relative_to(_PUTANJA_PRIVREMENOG_PROJEKTA)
                or putanja == (_KOREN_PROJEKTA / "instance" / "rentacar.db").resolve()):
            raise RuntimeError(f"Odbijen DB poziv: test engine nije privremen ({putanja}).")
        return putanja


def bezbedno_obrisi_test_tabele():
    """Brisanje je dozvoljeno tek nakon provere putanje aktivnog engine-a."""
    putanja = proveri_test_bazu()
    print(f"Proverena privremena SQLite baza pre db.drop_all(): {putanja}")
    db.drop_all()


class TestObracunNajma(unittest.TestCase):
    def setUp(self):
        self.rezervacija = SimpleNamespace(
            datum_od=date(2026, 12, 21), datum_do=date(2026, 12, 25),
            ugovorena_cena_po_danu=Decimal("4000.00"),
        )

    def test_obracun_po_planu_za_21_do_25_decembar(self):
        povratak = datetime(2026, 12, 25, 16)
        self.assertEqual(aplikacija.izracunaj_ukupan_iznos(self.rezervacija, povratak),
                         Decimal("20000.00"))

    def test_raniji_povratak_ne_smanjuje_cenu(self):
        povratak = datetime(2026, 12, 23, 12)
        self.assertEqual(aplikacija.izracunaj_ukupan_iznos(self.rezervacija, povratak),
                         Decimal("20000.00"))

    def test_kasniji_povratak_dodaje_zapoceti_dan(self):
        povratak = datetime(2026, 12, 26, 0, 1)
        self.assertEqual(aplikacija.izracunaj_ukupan_iznos(self.rezervacija, povratak),
                         Decimal("24000.00"))

    def test_otkazivanje_tacno_48_sati_ranije_je_bez_naknade(self):
        pocetak = aplikacija.pocetak_rezervacije(
            SimpleNamespace(datum_od=date(2026, 12, 21))
        ).astimezone(timezone.utc)
        _, naknada = aplikacija.izracunaj_naknadu_za_otkazivanje(
            self.rezervacija, pocetak - timedelta(hours=48)
        )
        self.assertEqual(naknada, Decimal("0.00"))

    def test_otkazivanje_manje_od_48_sati_ranije_naplacuje_dan(self):
        pocetak = aplikacija.pocetak_rezervacije(
            SimpleNamespace(datum_od=date(2026, 12, 21))
        ).astimezone(timezone.utc)
        _, naknada = aplikacija.izracunaj_naknadu_za_otkazivanje(
            self.rezervacija, pocetak - timedelta(hours=47, minutes=59)
        )
        self.assertEqual(naknada, Decimal("4000.00"))

class TestZavrsetakNajma(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prethodna_konfiguracija = aplikacija.app.config.copy()
        cls.prethodna_putanja_instance = aplikacija.app.instance_path
        aplikacija.app.config["TESTING"] = True
        cls.putanja_baze = proveri_test_bazu()
        print(f"Test engine verified: {cls.putanja_baze}")

    @classmethod
    def tearDownClass(cls):
        try:
            with aplikacija.app.app_context():
                db.session.remove()
                bezbedno_obrisi_test_tabele()
                db.session.remove()
                db.engine.dispose()
        finally:
            aplikacija.app.config.clear()
            aplikacija.app.config.update(cls.prethodna_konfiguracija)
            aplikacija.app.instance_path = cls.prethodna_putanja_instance
            if str(_PUTANJA_PRIVREMENOG_PROJEKTA) in sys.path:
                sys.path.remove(str(_PUTANJA_PRIVREMENOG_PROJEKTA))
            if sys.modules.get("app") is aplikacija:
                sys.modules.pop("app")
            _PRIVREMENI_PROJEKAT.cleanup()

    def setUp(self):
        self.privremeni_direktorijum = tempfile.TemporaryDirectory()
        self.prethodna_putanja = aplikacija.app.instance_path
        aplikacija.app.instance_path = self.privremeni_direktorijum.name
        try:
            with aplikacija.app.app_context():
                db.session.remove()
                bezbedno_obrisi_test_tabele()
                db.create_all()
                self.klijent = Klijent(
                    ime="Test", prezime="Klijent", telefon="0601234567",
                    email="test@example.invalid", adresa="Test adresa",
                    broj_vozacke_dozvole="123456789",
                )
                vozilo = Vozilo(marka="Toyota", model="Yaris", kategorija="Mali",
                                godina_proizvodnje=2022, registarski_broj="TEST-001",
                                cena_po_danu=Decimal("4000.00"), status_vozila="U vožnji")
                db.session.add_all([self.klijent, vozilo])
                db.session.flush()
                r = Rezervacija(
                    klijent_id=self.klijent.klijent_id, vozilo_id=vozilo.vozilo_id,
                    datum_od=date(2026, 12, 21), datum_do=date(2026, 12, 25),
                    ugovorena_cena_po_danu=Decimal("4000.00"), status_rezervacije="Realizovana",
                )
                sledeca = Rezervacija(
                    klijent_id=self.klijent.klijent_id, vozilo_id=vozilo.vozilo_id,
                    datum_od=date(2026, 12, 26), datum_do=date(2026, 12, 27),
                    ugovorena_cena_po_danu=Decimal("4000.00"), status_rezervacije="Potvrđena",
                )
                db.session.add_all([r, sledeca])
                db.session.flush()
                self.najam = Iznajmljivanje(
                    rezervacija_id=r.rezervacija_id, vozilo_id=vozilo.vozilo_id,
                    datum_izdavanja=datetime(2026, 12, 21, 10), broj_ugovora="UG-1",
                    status_iznajmljivanja="Aktivno",
                )
                db.session.add(self.najam)
                db.session.commit()
                self.najam_id = self.najam.iznajmljivanje_id
                self.klijent_id = self.klijent.klijent_id
        except Exception:
            aplikacija.app.instance_path = self.prethodna_putanja
            self.privremeni_direktorijum.cleanup()
            raise
        self.client = aplikacija.app.test_client()
        with self.client.session_transaction() as session:
            session["klijent_id"] = self.klijent_id
            session["token_zavrsetka"] = "test-token"

    def tearDown(self):
        with aplikacija.app.app_context():
            db.session.remove()
        aplikacija.app.instance_path = self.prethodna_putanja
        self.privremeni_direktorijum.cleanup()

    def test_zavrsetak_upisuje_najam_naplatu_i_pdf_i_upozorenje(self):
        with patch.object(aplikacija, "sada_utc",
                          return_value=datetime(2026, 12, 26, 10, tzinfo=timezone.utc)):
            odgovor = self.client.post(
                f"/iznajmljivanja/{self.najam_id}/zavrsi",
                data={"token": "test-token"},
                follow_redirects=True,
            )
        self.assertEqual(odgovor.status_code, 200)
        with aplikacija.app.app_context():
            najam = db.session.get(Iznajmljivanje, self.najam_id)
            self.assertEqual(najam.status_iznajmljivanja, "Završeno")
            self.assertEqual(najam.ukupan_iznos, Decimal("24000.00"))
            self.assertEqual(najam.vozilo.status_vozila, "Dostupno")
            self.assertEqual(najam.naplata.vrsta_naplate, "Iznajmljivanje")
            self.assertTrue(najam.naplata.racun_postoji)
            putanja = Path(aplikacija.app.instance_path) / "dokumenti" / "R-1.pdf"
            self.assertTrue(putanja.read_bytes().startswith(b"%PDF"))
        self.assertIn("ugrozi sledeću potvrđenu rezervaciju", odgovor.get_data(as_text=True))
        preuzimanje = self.client.get("/racuni/1/preuzmi")
        self.assertEqual(preuzimanje.status_code, 200)
        self.assertEqual(preuzimanje.mimetype, "application/pdf")
        preuzimanje.close()
        dokumenti = self.client.get("/dokumenti")
        self.assertEqual(dokumenti.status_code, 200)
        self.assertIn("R-1", dokumenti.get_data(as_text=True))

    def test_isti_najam_ne_moze_da_se_zavrsi_dva_puta(self):
        with patch.object(aplikacija, "sada_utc",
                          return_value=datetime(2026, 12, 26, 10, tzinfo=timezone.utc)):
            self.client.post(f"/iznajmljivanja/{self.najam_id}/zavrsi",
                             data={"token": "test-token"})
            odgovor = self.client.post(f"/iznajmljivanja/{self.najam_id}/zavrsi",
                                      data={"token": "test-token"})
        self.assertEqual(odgovor.status_code, 409)
        with aplikacija.app.app_context():
            self.assertEqual(Naplata.query.count(), 1)

    def test_naredna_potvrdjena_rezervacija_zauzima_isti_datum(self):
        with aplikacija.app.app_context():
            vozilo = Vozilo.query.filter_by(registarski_broj="TEST-001").one()
            self.assertFalse(aplikacija.vozilo_je_raspolozivo(
                vozilo.vozilo_id, date(2026, 12, 26), date(2026, 12, 26)
            ))

    def test_aktivni_najam_prikazuje_upozorenje_posle_planiranog_povratka(self):
        with patch.object(aplikacija, "sada_utc",
                          return_value=datetime(2026, 12, 26, 10, tzinfo=timezone.utc)):
            odgovor = self.client.get("/iznajmljivanja")
        self.assertEqual(odgovor.status_code, 200)
        self.assertIn("planirani povratak je prošao", odgovor.get_data(as_text=True))

    def test_kasno_otkazivanje_pravi_racun_i_pdf(self):
        with aplikacija.app.app_context():
            vozilo = Vozilo.query.filter_by(registarski_broj="TEST-001").one()
            r = Rezervacija(
                klijent_id=self.klijent_id, vozilo_id=vozilo.vozilo_id,
                datum_od=date(2026, 12, 21), datum_do=date(2026, 12, 21),
                ugovorena_cena_po_danu=Decimal("4000.00"),
                status_rezervacije="Potvrđena",
            )
            db.session.add(r)
            db.session.commit()
            rezervacija_id = r.rezervacija_id
        vreme = datetime(2026, 12, 21, 8, tzinfo=timezone.utc)
        with patch.object(aplikacija, "sada_utc", return_value=vreme):
            prikaz = self.client.get(f"/rezervacije/{rezervacija_id}/otkazi")
        self.assertEqual(prikaz.status_code, 200)
        with self.client.session_transaction() as session:
            token = session["otkazivanje"][0]
        with patch.object(aplikacija, "sada_utc", return_value=vreme):
            odgovor = self.client.post(
                f"/rezervacije/{rezervacija_id}/otkazi", data={"token": token}
            )
        self.assertEqual(odgovor.status_code, 303)
        with aplikacija.app.app_context():
            naplata = Naplata.query.filter_by(rezervacija_id=rezervacija_id).one()
            self.assertEqual(naplata.vrsta_naplate, "Kasno otkazivanje")
            self.assertEqual(naplata.iznos, Decimal("4000.00"))
            self.assertTrue(naplata.racun_postoji)


if __name__ == "__main__":
    unittest.main()
