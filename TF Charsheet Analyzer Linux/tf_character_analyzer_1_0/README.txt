TF Character Analyzer 1.0 — Obsidian
Linux / EndeavourOS

Indítás: ./start.sh (szükség esetén chmod +x start.sh).
Az indító a rendszer Python-csomagjait használja, ha rendelkezésre állnak;
egyébként helyi .venv környezetet hoz létre és pip-pel telepíti a függőségeket.
Az első telepítés internetet igényelhet, a működés utána helyi.

Első használat: Fordulók > Fordulófájlok importálása. Karakterkezelőben
állítsd be a mappát és a profilképet, majd Profil mentése. Indításkor
az automatikus import bekapcsolt profilok mappáit rekurzívan ellenőrzi.
A fájlok SHA256 lenyomata alapján hagyja ki a változatlan fájlokat.
MHTML elsőbbséget élvez azonos karakter és forduló esetén.

Régi adatbázis: Beállítások > Régi SQLite-adatbázis átvétele.
A forrás változatlan marad, a jelenlegi adatbázisról mentés készül.
Az átvétel csere, nem összefésülés. A dátumok pótlásához importáld
újra az eredeti fordulókat. Adatkönyvtár: ~/.local/share/tf-character-analyzer/
Nexus: a start.sh teljes elérési útját add meg.

A grafikonok görgetéssel nagyíthatók, egérrel mozgathatók. A szakértelem-
grafikon legfeljebb öt kiválasztott szakértelmet mutat. A rangsor az egész
szintek különbségén alapul. A hiányzó adatot — jelzi, nem nullát.
A CSV-export több CSV-t tartalmazó ZIP. A HTML-export a korábbi interaktív
jelentésmotorra épül, az aktuális fordulóhalmazzal. A natív export dátumokat
is tartalmaz; a régi HTML-jelentés fordulószám-alapú.

Ellenőrzés: Python szintaxis, öt valódi forduló importja, dátumok,
karakterek elkülönítése, rekordok és exportadatok előállítása tesztelve.
A Qt felület futtatása ebben a fejlesztői környezetben nem volt lehetséges
(PySide6 hiányzik), ezért az első helyi indítás egyben GUI-próba is.
