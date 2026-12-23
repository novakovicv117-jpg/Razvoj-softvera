# Rent-a-car aplikacija

[Upotreba aplikacije](README.md) · [Kontekst](#dijagram-konteksta) · [DFD nivo 1](#dfd-nivo-1) · [DFD nivo 2](#dfd-nivo-2) · [ER model](#er-model) · [Osnova baze](#osnova-baze-podataka)

## Dijagram konteksta

Klijent je jedini spoljni učesnik koji direktno koristi aplikaciju. U agenciji fizički preuzima i vraća vozilo, a u aplikaciji evidentira te događaje. Plaćanje i dogovor o kašnjenju odvijaju se u agenciji. Strelice prikazuju podatke koje klijent šalje i rezultate koje dobija.

```mermaid
flowchart LR
    K["Klijent"]
    S(["0. Rent-a-car aplikacija"])
    K -->|"Lični podaci, izbor vozila i termin"| S
    K -->|"Zahtevi za rezervaciju, najam i dokumente"| S
    S -->|"Ponuda, raspoloživost i status rezervacije"| K
    S -->|"Pregled najma, obračun, ugovor i računi"| K
```

## DFD nivo 1

Četiri procesa obrađuju zahteve klijenta. Oznake D1 do D6 predstavljaju tabele baze, a D7 direktorijum sa PDF dokumentima. Pravougaonik označava učesnika, zaobljeni okvir proces, a cilindar skladište podataka.

```mermaid
flowchart LR
    K["Klijent"]
    P1(["1. Identifikacija"])
    P2(["2. Ponuda i rezervacije"])
    P3(["3. Obrada najma"])
    P4(["4. Pregled dokumenata"])
    D1[("D1 Klijent")]
    D2[("D2 Vozilo")]
    D3[("D3 Rezervacija")]
    D4[("D4 Iznajmljivanje")]
    D5[("D5 Servis")]
    D6[("D6 Naplata")]
    D7[("D7 PDF dokumenti")]
    K -->|"Podaci za prijavu"| P1
    P1 -->|"Ishod prijave"| K
    P1 -->|"Novi ili ažurirani podaci"| D1
    D1 -->|"Identitet klijenta"| P1
    K -->|"Filteri, termin i zahtev za rezervaciju"| P2
    P2 -->|"Ponuda, status i naknada"| K
    D2 -->|"Vozila i cene"| P2
    D3 -->|"Rezervisani termini"| P2
    D4 -->|"Aktivni najmovi"| P2
    D5 -->|"Servisni periodi"| P2
    P2 -->|"Rezervacija i status"| D3
    P2 -->|"Naknada za kasno otkazivanje"| D6
    P2 -->|"Račun za otkazivanje"| D7
    K -->|"Preuzimanje, pregled i povratak"| P3
    P3 -->|"Status najma, iznos i upozorenje"| K
    D1 -->|"Podaci klijenta"| P3
    D2 -->|"Podaci i status vozila"| P3
    D3 -->|"Termini i ugovorena cena"| P3
    D4 -->|"Podaci najma"| P3
    D5 -->|"Servisni periodi"| P3
    P3 -->|"Status vozila"| D2
    P3 -->|"Realizovana rezervacija"| D3
    P3 -->|"Najam i konačan iznos"| D4
    P3 -->|"Obaveza za najam"| D6
    P3 -->|"Ugovor i račun"| D7
    K -->|"Zahtev za dokument"| P4
    D3 -->|"Vlasnik rezervacije"| P4
    D4 -->|"Broj ugovora"| P4
    D6 -->|"Broj računa"| P4
    D7 -->|"Sadržaj dokumenta"| P4
    P4 -->|"Dokumenti klijenta"| K
```

## DFD nivo 2

Proces 3 sa prvog nivoa obuhvata preuzimanje, pregled i povratak vozila. Pri preuzimanju aplikacija proverava vlasnika, termin i raspoloživost. Pri povratku računa iznos i proverava da li kašnjenje ugrožava narednu rezervaciju. Proces 4 sa prvog nivoa omogućava preuzimanje sačuvanih dokumenata.

```mermaid
flowchart LR
    K["Klijent"]
    P31(["3.1 Provera preuzimanja"])
    P32(["3.2 Otvaranje najma i izrada ugovora"])
    P33(["3.3 Pregled najma"])
    P34(["3.4 Povratak i obračun"])
    P35(["3.5 Evidencija obaveze i izrada računa"])
    D1[("D1 Klijent")]
    D2[("D2 Vozilo")]
    D3[("D3 Rezervacija")]
    D4[("D4 Iznajmljivanje")]
    D5[("D5 Servis")]
    D6[("D6 Naplata")]
    D7[("D7 PDF dokumenti")]
    K -->|"Zahtev za preuzimanje"| P31
    D2 -->|"Vozilo i status"| P31
    D3 -->|"Vlasnik, termini i cena"| P31
    D4 -->|"Aktivni najmovi"| P31
    D5 -->|"Servisni periodi"| P31
    P31 -->|"Razlog odbijanja"| K
    P31 -->|"Proverena rezervacija i vozilo"| P32
    D1 -->|"Podaci za ugovor"| P32
    P32 -->|"U vožnji"| D2
    P32 -->|"Realizovana"| D3
    P32 -->|"Vreme izdavanja i broj ugovora"| D4
    P32 -->|"PDF ugovor"| D7
    P32 -->|"Potvrda početka najma"| K
    K -->|"Zahtev za pregled"| P33
    D2 -->|"Opis vozila"| P33
    D3 -->|"Termin i cena"| P33
    D4 -->|"Aktivni i završeni najmovi"| P33
    P33 -->|"Pregled statusa i iznosa"| K
    K -->|"Prijava povratka"| P34
    D4 -->|"Aktivni najam"| P34
    D3 -->|"Ugovorena cena i termini"| P34
    P34 -->|"Datum povratka, status i iznos"| D4
    P34 -->|"Dostupno"| D2
    P34 -->|"Obračun i upozorenje o kašnjenju"| K
    P34 -->|"Najam i iznos obaveze"| P35
    D1 -->|"Podaci za račun"| P35
    D2 -->|"Podaci vozila"| P35
    P35 -->|"Obaveza za najam"| D6
    P35 -->|"PDF račun"| D7
```

## ER model

Model prikazuje šest tabela iz [SQLAlchemy modela](app.py). Oznaka PK predstavlja primarni ključ, FK strani ključ, a UK jedinstvenu vrednost. Oznaka `||` znači tačno jedan zapis, `o|` najviše jedan, a `o{` nula ili više zapisa.

```mermaid
erDiagram
    KLIJENT ||--o{ REZERVACIJA : pravi
    VOZILO ||--o{ REZERVACIJA : rezervisano_za
    REZERVACIJA ||--o| IZNAJMLJIVANJE : prelazi_u
    VOZILO ||--o{ IZNAJMLJIVANJE : koristi_se_u
    VOZILO ||--o{ SERVIS : ima
    REZERVACIJA ||--o| NAPLATA : evidentira
    IZNAJMLJIVANJE o|--o| NAPLATA : moze_imati
    KLIJENT {
      int klijent_id PK
      string ime
      string prezime
      string telefon
      string email
      string adresa
      string broj_vozacke_dozvole UK
    }
    VOZILO {
      int vozilo_id PK
      string marka
      string model
      string kategorija
      int godina_proizvodnje
      string registarski_broj UK
      decimal cena_po_danu
      string status_vozila
    }
    REZERVACIJA {
      int rezervacija_id PK
      int klijent_id FK
      int vozilo_id FK
      datetime datum_rezervacije
      date datum_od
      date datum_do
      decimal ugovorena_cena_po_danu
      string status_rezervacije
      datetime datum_otkazivanja
    }
    IZNAJMLJIVANJE {
      int iznajmljivanje_id PK
      int rezervacija_id FK, UK
      int vozilo_id FK
      datetime datum_izdavanja
      datetime datum_vracanja
      string broj_ugovora UK
      decimal ukupan_iznos
      string status_iznajmljivanja
    }
    SERVIS {
      int servis_id PK
      int vozilo_id FK
      date datum_prijave
      text opis_kvara
      date datum_zavrsetka
      decimal trosak_servisa
      string status_servisa
    }
    NAPLATA {
      int naplata_id PK
      int rezervacija_id FK, UK
      int iznajmljivanje_id FK, UK "opciono"
      string broj_racuna UK
      decimal iznos
      datetime datum_racuna
      string vrsta_naplate
    }
```

## Osnova baze podataka

Baza je zasnovana na poslovnom procesu od izbora vozila do vraćanja i obračuna. Klijent može rezervisati različita vozila, a isto vozilo tokom vremena koristi više klijenata. Tabela **Rezervacija** povezuje klijenta i vozilo za konkretan period. Tako svako ponovljeno iznajmljivanje ima sopstveni zapis i istoriju.

| Tabela | Uloga i pravilo |
| --- | --- |
| Klijent | Čuva identitet i kontakt podatke. Jedinstven broj vozačke dozvole sprečava dupliranje klijenta. |
| Vozilo | Čuva registarski broj, karakteristike, trenutnu dnevnu cenu i status. Registarski broj je jedinstven. |
| Rezervacija | Čuva planirani period i status. Nacrt ne blokira termin. Pri potvrdi se proverava raspoloživost i upisuje ugovorena dnevna cena, pa promena cenovnika ne menja postojeći ugovor. |
| Iznajmljivanje | Nastaje tek pri preuzimanju. Beleži stvarne datume, broj ugovora i konačan iznos. Jedinstveni strani ključ ka rezervaciji sprečava drugi najam za istu rezervaciju. |
| Servis | Jedno vozilo može imati više servisnih perioda. Njihova evidencija omogućava proveru raspoloživosti nezavisno od rezervacija. |
| Naplata | Beleži novčanu obavezu i jedinstveni broj računa. Svaka naplata pripada jednoj rezervaciji. Veza sa najmom je opciona jer pri kasnom otkazivanju nema preuzimanja vozila. |

### Zašto su rezervacija i najam odvojeni?

Klijent može obrisati nacrt, otkazati potvrđenu rezervaciju ili preuzeti vozilo. Brisanjem nacrta uklanja se red iz baze. Otkazivanjem se čuvaju red, status i vreme otkazivanja. Samo preuzimanje stvara najam. Aplikacija tada prepisuje identifikator vozila iz rezervacije u najam i menja statuse u istoj transakciji.

**Primer obračuna.** Za rezervaciju od 21. do 25. decembra po 4.000 RSD obračunava se pet kalendarskih dana, ukupno 20.000 RSD. Preuzimanje 22. decembra ne pomera početak obračuna. Povratak 26. decembra povećava iznos na 24.000 RSD.

**Primer otkazivanja.** Ako klijent otkaže najmanje 48 sati pre početka u 10.00 po vremenu Beograda, nema naknade. Za kasnije otkazivanje pre početka nastaje obaveza od 4.000 RSD. Tada naplata ima identifikator rezervacije, dok je `iznajmljivanje_id` prazan.

### Kako su podaci zaštićeni od nedoslednosti?

- SQLite koristi strane ključeve za veze između tabela. Ograničenja `UNIQUE` sprečavaju ponovljen broj ugovora ili računa, a `CHECK` ograničava statuse, redosled datuma i iznose.
- Planirani dani čuvaju se kao `Date`, a trenutak rezervisanja, otkazivanja, izdavanja i vraćanja kao `DateTime`. Novčani iznosi imaju dve decimale. Vreme povratka i konačan iznos ostaju prazni do završetka najma.
- Ugovor i račun čuvaju se kao PDF fajlovi. Brojevi dokumenata ostaju u tabelama Iznajmljivanje i Naplata. Prilikom preuzimanja aplikacija proverava vezu dokumenta sa klijentom iz sesije. Evidencija obaveze ne potvrđuje da je klijent platio.
