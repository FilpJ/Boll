# Boll / EpicLogger

En samling små kodprojekt. Huvudprojektet i detta repo är **EpicLogger** – ett enkelt tangentbordstestverktyg i Python.

## 1. Syfte
EpicLogger används för att kontrollera att alla tangenter på ett fysiskt tangentbord registreras. Programmet lyssnar på tangenttryck, visar dem i terminalen och sparar dem i en loggfil.

## 2. Funktioner
- Loggar tangenttryck i realtid (terminal + loggfil).
- Flaggar för hjälp/version och körningsinställningar:
  - `-h`, `--help` – visar hjälp.
  - `-v`, `--version` – visar version.
  - `-o`, `--outfile` – välj loggfil.
  - `-i`, `--interval` – hur ofta bufferten sparas till fil.
  - `-q`, `--quiet` – mindre terminaloutput.
- Miljö-/felkontroller med tydliga felmeddelanden och exit-koder.
- Fungerar via startscript på Linux och Windows.

## 3. Installation / krav
- Python 3.10+ (rekommenderat)
- `pip` och `venv`
- Python-paketet `pynput`

Snabbstart (installerar beroenden i lokal `venv`):

### Linux
```bash
bash EpicLogger/EPIC.sh
```

### Windows
```bat
EpicLogger\EPIC.cmd
```

För minimera-läge på Windows: `EpicLogger\STEALTH.bat`.

## 4. Användning (exempel)
```bash
# Visa hjälp
python3 EpicLogger/Epic.py --help

# Visa version
python3 EpicLogger/Epic.py --version

# Spara till egen fil var 2:a sekund
python3 EpicLogger/Epic.py --outfile ./min-logg.txt --interval 2

# Kör utan banner/per-key utskrift
python3 EpicLogger/Epic.py --quiet
```

Avsluta programmet med `Esc` (eller `Ctrl+C`).

### Exit-koder
- `0` – normal avslutning.
- `1` – körnings-/miljöfel (t.ex. saknad `pynput`, saknade rättigheter, kan inte skriva loggfil).
- `2` – felaktiga argument/användning (t.ex. `--interval 0`).

## 5. Flöde (flödesschema)
```mermaid
flowchart TD
    A[Start] --> B[Parsa argument]
    B -->|Ogiltiga argument| X[Exit 2]
    B -->|OK| C[Importera pynput / kontrollera miljö]
    C -->|Fel| Y[Felmeddelande + Exit 1]
    C -->|OK| D[Starta bakgrundstråd för sparning]
    D --> E[Lyssna på tangenttryck]
    E --> F[Visa tangent i terminal]
    F --> G[Lägg i buffert]
    G --> H{Esc eller Ctrl+C?}
    H -->|Nej| E
    H -->|Ja| I[Spara buffert till loggfil]
    I --> J{Skrivning OK?}
    J -->|Ja| K[Exit 0]
    J -->|Nej| Z[Felmeddelande + Exit 1]
```

## Skärmdump
![EpicLogger körning](EpicLogger/Screenshot.png)

## Projektstruktur
```text
Boll/
├── AGENTS.md
├── VISION.md
├── README.md
└── EpicLogger/
    ├── Epic.py
    ├── EPIC.sh
    ├── EPIC.cmd
    ├── STEALTH.bat
    ├── README.md
    └── Screenshot.png
```

## Vidare läsning
- Projekt-detaljer: [EpicLogger/README.md](./EpicLogger/README.md)
- Vision: [VISION.md](./VISION.md)
- Arbetsguide för bidragsgivare/agenter: [AGENTS.md](./AGENTS.md)
