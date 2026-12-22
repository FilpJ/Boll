# VISION — EpicLogger

## Syfte
EpicLogger är ett litet, tydligt och plattformsoberoende verktyg för att testa att alla tangenter på ett fysiskt tangentbord registreras korrekt. Projektet ska vara enkelt nog att förstå för nybörjare, men ändå tillräckligt robust för att användas i praktiken vid felsökning av tangentbord.

## Mål
- **Pålitlig tangenttestning:** visa varje tangenttryck direkt i terminalen och spara dem i en loggfil.
- **Låg tröskel att köra:** kunna startas med ett kommando på Linux och Windows.
- **Tydlig felsökning:** ge begripliga felmeddelanden och tydliga exit-koder när något går fel (t.ex. saknad dependency, saknade rättigheter, ogiltig sökväg).
- **Utbyggbart:** vara enkel att vidareutveckla med fler flaggor/funktioner utan att göra koden svår att läsa.

## Målgrupp
- Studenter som behöver ett enkelt verktyg för att verifiera hårdvara.
- Utvecklare/användare som snabbt vill felsöka ett tangentbord.
- Bidragsgivare som vill öva på Git/GitHub-arbetsflöde i ett litet Python-projekt.

## Avgränsningar
- EpicLogger är ett **tangenttestningsverktyg**, inte en dold keylogger.
- Projektet samlar bara tangenttryck lokalt under en körning och sparar till en lokal loggfil som användaren själv kontrollerar.
- Ingen nätverkskommunikation, ingen fjärröverföring och ingen bakgrundsinstallation.

## Framtida riktning
- Tydligare sessionssammanfattning (antal tangenter, start/slut, filväg).
- Möjlighet att filtrera/markera specialtangenter.
- Enkel testning (enhetstester för argumentvalidering och loggformatering).
- Förbättrad dokumentation med fler exempel och felsökningsfall.
