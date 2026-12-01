TF Atlas 0.5.3 – Advanced Optimization
Indítás: bash start.sh (Python, PySide6; szükség esetén virtuális környezet).
Bal oldalon Terep és Objektumok fülek. A kategóriák lenyithatók, az egyedi objektumok pipálhatók. A keresés ékezetfüggetlen, pontos ID: #123, több kifejezés pontosvesszővel. Dupla kattintás a találatra: ugrás. A találati lista első 2000 előfordulást mutatja, a térkép az összeset. A szűrők megmaradnak. A földrajzi név a rekord utolsó mezőjének feltételezett megfeleltetése alapján jelenik meg, csak ismert névazonosítónál. A grafika programozott, saját 128 px csempék és 64 px objektumikonok. A grafikus futtatás nem volt tesztelhető a fejlesztői környezetben (PySide6 hiányzik). A klasszikus térkép nincs a csomagban. Teleportáció és útvonaltervezés később.

0.3.1: alapértelmezett rács, visszanyitható oldalpanelek (eszköztár), objektumikonok, városcsempe, kezdőmező beszámítása, eltérő szabad végpontú alternatívák.

0.4 – Flight Planner: opcionális egyszeri repülés / jokonbia ág, külön gyalogos keret és maximális repülési távolság. A köztes mezők nem számítanak találatnak; a 15-ös terepkód átrepülése tiltott. A leszállásra a gyalogos járhatósági és szigorú elkerülési szabályok vonatkoznak. Kék szaggatott vonal jelzi a repülést. A korábbi JSON útvonalak betölthetők. A keresés heurisztikus, rögzített célnál a minimális gyalogos távolság egzakt. Új beállításoknál 14 gyalogos lépés és 8 repülési mező az alapérték, repülés kikapcsolva.

0.5: két független teleportkeret (0–2), euklideszi hatótáv, területváltás.
A teleportos keresés heurisztikus, nem garantál optimális útvonalat vagy minden létező út megtalálását. A területi téglalapok teleport.py ZONES listájában vannak; az utolsó téglalap becsült, a besorolatlan mezők között területváltás nélkül nincs teleport.
0.5.1: közvetlen objektumcélpontok előnyben részesítése, méretezhető útvonallisták, kontrasztos, ütközéskerülő sorszámok. Zsúfolt nézetben a nem elhelyezhető sorszámok rejtve maradnak; nagyítással láthatóvá válhatnak.

0.5.2: szabad végpontú keresésnél elsődleges a kívánt objektumok száma, majd az elkerülés és a mozgástakarékosság. A megmaradt mozgási keret külön útvonalbővítő keresést kap. Gyors, alapos (alapértelmezett) és maximális keresési mód, mentett beállítással. A keresés heurisztikus, nem garantál globális optimumot. A rögzített végpontú keresés változatlan.

0.5.3 – Advanced Optimization: objektumközpontú, időkorlátos, többfolyamatos keresés a szabad végpontú, kívánt objektumokat tartalmazó feladatokhoz. Gyors: 2 mp / 1 folyamat; alapos: 10 mp / legfeljebb 3; maximális: 30 mp / legfeljebb 5. Indítás és leállítás további időt igényelhet. A folyamatok száma a rendelkezésre álló CPU-khoz igazodik. A korábbi algoritmus is részt vesz a keresésben; a megtalált eredmények megmaradnak, a fokozatos teleportkeret-bővítés közvetlen célpontokat vizsgál. A megszakítás a már beérkezett eredményeket megtartja. Heurisztikus: nincs globális optimumgarancia, külön futások között sincs garantált monotonitás. A területi határok változatlanok. Rögzített végpontnál és kívánt objektum nélküli keresésnél a korábbi algoritmus marad. GUI nem futtatva (PySide6 hiányzik).

0.6: CSV (UTF-8 BOM, pontosvessző), XLSX és TXT export, kiválasztott vagy összes útvonal. Online térképfrissítés a Beholder ZIP-jéből, háttérszálon, helyi gyorsítótár és előző ZIP mentése. A manuális betöltés megmaradt. Útvonal képernyőre igazítása, elkülönített vörös Bezárás gomb. Az útvonaltervező algoritmus változatlan.

0.7 – Terrain & Visual Update
Tereppreferenciák: az útvonaltervező gombjával állítható; semleges beállításokkal a korábbi algoritmus fut. Aktív preferenciákkal külön, párhuzamos heurisztikus keresés működik. A kedvező és kerülendő mezők pontszáma egyedi érkezési mezőket számol, a kezdőmező nélkül. A részletes terepstatisztika minden érkezést számol. A tiltás a célmezőre vonatkozik, nem az átrepült mezőkre. A síkelválasztó továbbra is tiltott célpont.
Klasszikus / Fantasy: az eszköztárban váltható, mentett beállítás. A 22 új csempe procedurális, domborzati textúra, nem kézzel festett illusztráció. A generátor csak újrageneráláskor igényel Pillow és NumPy csomagot.
A keresés heurisztikus, nem garantál globális optimumot. Aktív preferenciáknál megszakításkor csak a már visszaérkezett munkafolyamatok eredményei maradnak meg. GUI teszt szükséges.

0.7.1 – Fantasy Graphics Update: a 22 Fantasy PNG a jóváhagyott AI-illusztrációkból kivágva, 256×256 méretre igazítva. A hat próbacsempe a külön próbalapról származik. A 20-as Daxx romok grafikája a látványterv 20-as képe (kristályos táj). Simított csemperajzolás, a minimap színei stílusváltáskor újraépülnek. 5 pixel alatt továbbra is színnézet. Útvonaltervezés változatlan. GUI nem futtatva.

0.7.2 – Personal Locations Update
Horgonypontok: külön aranyszínű gomb, jobb kattintásos hozzáadás,
név és koordináták szerinti rendezés, módosítás, törlés, ugrás,
kezdő/célmező kijelölése. A mentés a TF/Atlas QSettings tárolóban történik.
Fantasy: 00, 15, 16, 17, 18 csempe cseréje, illesztett szélekkel.
