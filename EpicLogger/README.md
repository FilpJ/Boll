# EpicLogger

> Endast för utbildningssyfte / tangentbordstestning. EpicLogger sparar tangenttryck **lokalt** i en loggfil för att verifiera att ett tangentbord fungerar.

## Syfte
EpicLogger är ett enkelt Python-verktyg som lyssnar på tangenttryck globalt, skriver ut dem i terminalen och sparar dem periodiskt till en loggfil. Det är användbart för att kontrollera att alla tangenter på ett fysiskt tangentbord registreras.

## Funktioner
- Realtidsvisning av tangenttryck i terminalen.
- Periodisk sparning till loggfil (buffrad skrivning).
- CLI-flaggor:
  - `-h, --help` visa hjälp
  - `-v, --version` visa version
  - `-o, --outfile` ange loggfil
  - `-i, --interval` ange sparintervall i sekunder
  - `-q, --quiet` kör utan banner/per-tangent utskrift
- Miljö-/felkontroller med tydliga felmeddelanden och exit-koder.
- Startscript för Linux och Windows.

## Installation / krav
- Python 3.10+ rekommenderas
- `pynput` (installeras automatiskt av startscriptet)

### Linux
```bash
bash EPIC.sh
```

### Windows
```bat
EPIC.cmd
```

`STEALTH.bat` startar `EPIC.cmd` minimerat (Windows).

## Användning
Kör via startscript (rekommenderat), eller direkt med Python:

```bash
# Hjälp och version
python3 Epic.py --help
python3 Epic.py --version

# Egen loggfil och sparintervall
python3 Epic.py --outfile ./my-log.txt --interval 2

# Tyst läge (fortfarande loggning till fil)
python3 Epic.py --quiet --outfile ./my-log.txt
```

Avsluta med `Esc` (normal avslutning) eller `Ctrl+C` (avbryter och sparar bufferten).

### Exit-koder
- `0` = normal avslutning
- `1` = körnings-/miljöfel (t.ex. saknad dependency, behörighetsproblem, filskrivningsfel)
- `2` = felaktig användning/argument (t.ex. ogiltigt `--interval`)

## Flödesschema
```mermaid
flowchart TD
    A[Starta EpicLogger] --> B[Parsa CLI-argument]
    B -->|Fel argument| B1[Visa argparse-fel\nExit 2]
    B -->|OK| C[Importera pynput]
    C -->|Saknas/fel| C1[Visa felmeddelande\nExit 1]
    C -->|OK| D[Kontrollera loggfil/miljö]
    D -->|Kan inte skriva| D1[Visa felmeddelande\nExit 1]
    D -->|OK| E[Starta saver-tråd]
    E --> F[Lyssna på tangenttryck]
    F --> G[Tryck registreras]
    G --> H[Skriv till terminal (om ej quiet)]
    H --> I[Lägg i buffert]
    I --> J{Esc / Ctrl+C?}
    J -->|Nej| F
    J -->|Ja| K[Stoppa tråd + spara buffert]
    K --> L{Sparning OK?}
    L -->|Ja| M[Exit 0]
    L -->|Nej| N[Visa felmeddelande\nExit 1]
```

## Exempel / skärmdump
![EpicLogger screenshot](Screenshot.png)

## Felsökning
- **`Could not import 'pynput'`**: kör `EPIC.sh`/`EPIC.cmd` så dependencies installeras, eller installera manuellt med `pip install pynput`.
- **Kan inte skriva loggfil**: kontrollera att sökvägen finns och att du har skrivrättigheter.
- **Linux-behörighet/Wayland**: global tangentavläsning kan krävas extra behörigheter beroende på miljö. Kör i en vanlig X11-session eller ge nödvändiga rättigheter.
