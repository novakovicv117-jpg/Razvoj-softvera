# Dijagrami aplikacije

Dijagrami opisuju dogovoreni obim klijentske rent-a-car aplikacije. Fizičko preuzimanje, povratak i rešavanje kašnjenja sledeće rezervacije obavljaju se u agenciji, van sistema.

## Dijagram konteksta

```mermaid
flowchart LR
    K[Klijent] <-->|Podaci klijenta, izbor vozila, rezervacije, zahtevi za dokumenta| S((Rent-a-car aplikacija))
    A[Agencija] <-->|Vozilo, ugovor, povratak i dogovor oko termina| S
```

## DFD nivo 1

```mermaid
flowchart LR
    K[Klijent]
    A[Agencija]
    P1((1. Identifikacija klijenta))
    P2((2. Pretraga i rezervacija vozila))
    P3((3. Obrada najma i povratka))
    P4((4. Pregled dokumenata))
    D1[(Klijent)]
    D2[(Vozilo)]
    D3[(Rezervacija)]
    D4[(Iznajmljivanje)]
    D5[(Servis)]
    D6[(Naplata)]
    K -->|Podaci za prijavu| P1
    P1 <-->|Podaci klijenta| D1
    P1 -->|Sesija| K
    K -->|Filteri, period, zahtev za rezervaciju| P2
    P2 <-->|Ponuda i status vozila| D2
    P2 <-->|Zauzeti termini| D3
    P2 <-->|Aktivni najam| D4
    P2 <-->|Servisni periodi| D5
    P2 -->|Rezervacija i status| D3
    K -->|Potvrda, otkazivanje, početak i povratak| P3
    A <-->|Fizičko izdavanje/povratak i dogovor oko kašnjenja| P3
    P3 <-->|Rezervacija i ugovorena cena| D3
    P3 <-->|Status i datumi najma| D4
    P3 <-->|Status vozila| D2
    P3 -->|Evidencija obaveze| D6
    P3 -->|Ugovor i račun| K
    K -->|Zahtev za preuzimanje| P4
    P4 <-->|Najam i rezervacija| D4
    P4 <-->|Računi| D6
    P4 -->|PDF dokumenti| K
```

## DFD nivo 2: obrada najma

```mermaid
flowchart LR
    K[Klijent]
    A[Agencija]
    P31((3.1 Provera rezervacije))
    P32((3.2 Evidentiranje preuzimanja))
    P33((3.3 Generisanje ugovora))
    P34((3.4 Evidentiranje stvarnog povratka))
    P35((3.5 Obračun i generisanje računa))
    D2[(Vozilo)]
    D3[(Rezervacija)]
    D4[(Iznajmljivanje)]
    D6[(Naplata)]
    K -->|Zahtev za početak| P31
    P31 <-->|Status, vozilo i termin| D3
    P31 -->|Potvrda za preuzimanje| P32
    A -->|Potvrda fizičkog preuzimanja| P32
    P32 -->|Najam i status vozila| D4
    P32 -->|Realizovana rezervacija| D3
    P32 -->|U vožnji| D2
    P32 -->|Podaci ugovora| P33
    P33 -->|PDF ugovor| K
    A -->|Stvarni datum povratka| P34
    K -->|Zahtev za završetak| P34
    P34 -->|Datum povratka| D4
    P34 -->|Datum, cena i planirani kraj| P35
    P35 -->|Konačan iznos i završni status| D4
    P35 -->|Dostupno| D2
    P35 -->|Evidencija obaveze| D6
    P35 -->|PDF račun| K
    P35 -->|Upozorenje za narednu rezervaciju| A
```

## ER model

```mermaid
erDiagram
    KLIJENT ||--o{ REZERVACIJA : pravi
    VOZILO ||--o{ REZERVACIJA : bira
    REZERVACIJA ||--o| IZNAJMLJIVANJE : pokrece
    VOZILO ||--o{ IZNAJMLJIVANJE : koristi_se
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
      date datum_rezervacije
      date datum_od
      date datum_do
      decimal ugovorena_cena_po_danu
      string status_rezervacije
      datetime datum_otkazivanja
    }
    IZNAJMLJIVANJE {
      int iznajmljivanje_id PK
      int rezervacija_id FK_UK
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
      string opis_kvara
      date datum_zavrsetka
      decimal trosak_servisa
      string status_servisa
    }
    NAPLATA {
      int naplata_id PK
      int rezervacija_id FK_UK
      int iznajmljivanje_id FK_NULL_UK
      string broj_racuna UK
      decimal iznos
      datetime datum_racuna
      string vrsta_naplate
    }
```
