# Rent-a-car aplikacija

Studentski projekat iz predmeta Razvoj softvera.

## Autori
- Veljko Novaković
- Strahinja Mandić

## Opis projekta
Web aplikacija za demonstraciju rada klijenta rent-a-car agencije. Klijent se prijavljuje probnim podacima, bira vozilo, proverava termin, upravlja rezervacijom, započinje najam i evidentira povratak vozila. Aplikacija računa obavezu i pravi PDF ugovor i račune. Evidencija računa ne potvrđuje uplatu.

## Poslovna pravila
- Rezervacije u pripremi ne blokiraju termin; potvrda ponovo proverava raspoloživost.
- Početak rezervacije je u 10:00 po vremenu Beograda. Otkazivanje najmanje 48 sati ranije je bez naknade; kasnije se evidentira iznos jednog dana najma.
- Završetak najma se evidentira tek kada je vozilo stvarno vraćeno. Obračun počinje od rezervisanog početka; računa se svaki započeti kalendarski dan, najmanje do planiranog kraja.
- Ako kašnjenje zahvati početak naredne potvrđene rezervacije, aplikacija upozori korisnika. Dogovor sa narednim klijentom obavlja se van aplikacije.
- Prijava služi za demonstracionu identifikaciju, ne predstavlja bezbednu autentifikaciju. Koristiti samo izmišljene podatke.

## Dijagrami i osnova baze podataka
Rezervacija povezuje klijenta, vozilo i planirani termin. Pri preuzimanju vozila nastaje iznajmljivanje, a pri povratku ili kasnom otkazivanju evidentira se novčana obaveza.

- [Dijagram konteksta](DIJAGRAMI.md#dijagram-konteksta)
- [DFD nivo 1 – glavni procesi](DIJAGRAMI.md#dfd-nivo-1)
- [DFD nivo 2 – obrada najma](DIJAGRAMI.md#dfd-nivo-2)
- [ER model sa ključevima i vezama](DIJAGRAMI.md#er-model)
- [Osnova baze podataka i primeri obračuna](DIJAGRAMI.md#osnova-baze-podataka)

## Tehnologije
Python, Flask, HTML, CSS, SQLite, SQLAlchemy, Jinja2 i ReportLab.

## Lokalno pokretanje (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
Otvoriti http://127.0.0.1:5000. Zaustavljanje: Ctrl+C.

## Provera poslovnih pravila
```powershell
\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Ručna provera
1. Pokrenuti aplikaciju i prijaviti se izmišljenim podacima.
2. Izabrati slobodno vozilo i period, sačuvati rezervaciju, pa je potvrditi.
3. Na datum početka od 10:00 po vremenu Beograda započeti vožnju; u „Dokumentima“ proveriti PDF ugovor.
4. Kada se vozilo fizički vrati, u „Moja iznajmljivanja“ izabrati „Evidentiraj povratak i završi vožnju“.
5. Proveriti konačan iznos, status završenog najma i PDF računa u „Dokumentima“.
6. Za proveru kasnog otkazivanja otkazati potvrđenu rezervaciju manje od 48 sati pre početka; proveriti evidenciju naknade i PDF račun.

## Korišćenje AI
Zajednička izjava o upotrebi AI alata nalazi se u [AI_STATEMENT.md](AI_STATEMENT.md).
