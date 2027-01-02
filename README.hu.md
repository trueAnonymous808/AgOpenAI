# AgOpenAI

[English](README.md) · **Magyar** · [Русский](README.ru.md)

<img src="docs/sign.svg" width="72" align="right" alt="Agronika jele">

Segítő a gazdának az [AgOpenOS](https://github.com/trueAnonymous808/AgOpenOS) terminálján: érints meg egy kész kérdést, írd be a sajátodat a saját nyelveden,
vagy mondd ki. Elmagyaráz, megmutat, és megteszi, amit kérsz: „kapcsold be a kormányzást”, „öt centit jobbra”. Magától soha nem csinál semmit, és a kormányzás beállítását csak akkor változtatja meg, ha megérinted a gombját.

**Az AgOpenOS-ben a [26.12.27.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.27.1) óta benne van, bal oldalon, Agronika saját jele mögött, ezt látod a képen.** A 26.12.31-ig „?” volt a helyén. Internet nélkül működik. A szabad kérdések és a kormányzás hibáinak keresése a [26.12.28.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.28.1) óta, a beszéd és a hallgatás a [26.12.29](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.29) óta, a program kezelése pedig a [26.12.31.1](https://github.com/trueAnonymous808/AgOpenOS/releases/tag/v26.12.31.1) óta van benne. Hogy mi lesz belőle: [PLAN-ASSISTANT.md](docs/PLAN-ASSISTANT.md). A hivatkozott leírások angolul vannak.

| Rész | Hol tart |
|---|---|
| Kész kérdések | 765, az AgOpenOS mind a 33 nyelvén; ebből a 26.12.31.1-ben 126 van benne. Magáról a programról szólnak (mindkét program forrásával összevetve; a gombok neve is onnan jön), és ami új: a felszerelésről, a dobozról és a csatlakozójáról, az RTK-ról, az ISOBUS-ról, a traktorról, a talajról, a növényekről, az időjárásról, a biztonságról és az elsősegélyről, a gazdaság állatairól, a kertről, a gyümölcsösről és a szőlőről, a háztartásról, az egészségről, a műhelyről, és arról, hogy mi miért van úgy a természetben. Ezek ellenőrzött oldalakról származnak, mindegyik meg van nevezve: [SOURCES.md](docs/SOURCES.md) |
| Felszerelés a te traktorodra | Megírva, még nincs kiadásban: megmondod, mi van a traktoron, és megmondja, hova kerüljön a kormányszög-érzékelő, a doboz, az antenna és a motor vagy a szelep, és miért, mi van a doboz csatlakozójának egyes lábain, és mit jelez most a doboz. A lábakat kézzel írtuk le a rajzokról: [HARDWARE.md](docs/HARDWARE.md) |
| „Mennyi van még hátra?” | Megírva, még nincs kiadásban: mennyi van kész a táblából, mennyi maradt, és meddig tart még, a vezetőprogram pillanatnyi számaival, mind a 33 nyelven. Az igazi programmal és a szimulátorával kipróbálva, traktoron még nem |
| Számolás | Megírva, még nincs kiadásban: vetőmag, permetlé, hígtrágya, bála, üzemanyag, terület és mértékegységek, összesen 22 féle. A számokat a saját szavaidból érti meg, megmutatja, mivel számol, és mindegyiket megérintheted és átírhatod |
| Válasz keresése internet nélkül | Ahol az alább leírt hálózat nem fut, ott a szavakat keresi. 126 témánál tíz kérdésből kilencnél a jó válasz a három felkínált között volt ([TRIAL.md](docs/TRIAL.md)); a maiakkal 100-ból 84–90-szer van a négy között |
| Szabad szavak megértése | Az AgOpenOS-ben a 26.12.28.1 óta: saját tanítású hálózat a lapon. 100 soha nem látott kérdésből 97-re az első válasza jó, egyik nyelven sem kevesebb 93-nál; követi a beszélgetést (100 második kérdésből 93), és megmondja, ha valamit nem tud (100-ból 97). Ez 126 témával volt így. Megírva, még nincs kiadásban: ugyanez mind a 765 témára tanítva; az első válasz a régi kérdéseknél 100-ból 96-szor, az új témáknál 100-ból 92-szer jó, ott egyik nyelven sem kevesebb 82-nél; amire nincs válasza, annál 100-ból 92-szer ezt is mondja: [PLAN-MIND.md](docs/PLAN-MIND.md) |
| „Miért kígyózik a traktor?” | Az AgOpenOS-ben a 26.12.28.1 óta: abból, ahogy a traktor ment, megmondja, hogy 20 ok közül melyik a legvalószínűbb (60 kitalált hibából 55-öt talált meg, és 60 hibátlan traktorból 59-et hagyott békén; ami a 26.12.28.1-ben van, az gyengébb, főleg az Automatikus kormányzási módnál), és jobb beállítást javasol (59 kitalált traktorból 56 közelebb ment vele a vonalhoz). Csak szimulátorban: [steer/README.md](steer/README.md) |
| Mit mond a mérőszalag a csatlakozásokról | Az AgOpenOS-ben a 26.12.31.1 óta: a vezető megméri három menet csatlakozását, beírja vagy bemondja a számokat, ő pedig kiszámolja, mennyivel megy oldalt a munkagép, egy érintésre beállítja az eltolást, és megmondja, mennyivel vannak túl messze egymástól a menetek. Szimulátorban, a mérőszalag hibájával együtt, 82 kitalált traktorból 76-nál egyenletesebb lett a csatlakozás a javasolt értékkel, a másik hatnál legfeljebb 1,3 cm-rel egyenetlenebb (középen előtte kb. 10 cm volt az eltérés, utána 1,6). Igazi táblán még nem próbáltuk: [steer/README.md](steer/README.md) |
| Nevén szólítva: „Agronika” | Az AgOpenOS-ben a 26.12.29 óta, kikapcsolva, amíg a vezető be nem kapcsolja: mesterséges fülkezajban magyarul és angolul 100 hívásból 95-re válaszol, németül 89-re, lengyelül 100-ra, ukránul 90-re; mások beszéde óránként egynél kevesebbszer ébreszti fel. Csak gépi hangokkal mérve: [PLAN-NAME.md](docs/PLAN-NAME.md) |
| „Miért nem kormányoz?” | Azt nézi, mit mond a program abban a pillanatban. Kitalált állapotokkal és virtuális gépben kipróbálva |
| Mit talált a traktorellenőrzés és az öntanulás | Az AgOpenOS-ben a 26.12.28.1 óta: három kérdésre elmondja a vezető nyelvén, és egy néma pont a gombon jelzi, ha van valami új. Nem állít be semmit. Csak kitalált eredményekkel kipróbálva |
| Kérdezés szóban | Az AgOpenOS-ben a 26.12.29 óta: érints meg egy gombot, és beszélj. Magán a gépen, internet nélkül, 5 nyelven. Laptopon próbáltuk gépi hangokkal és önkéntesek felvételeivel; táblagéppel, igazi mikrofonnal és igazi fülkében még nem. Megírva, még nincs kiadásban: olyan felismerő, amelyet további 20 000 ember hangjával (közülük 1200 magyar), zajjal, távolsággal és rossz mikrofonokkal is tanítottunk, visszakérdez, ha egy döntő szót alig hallott, és szól, ha rosszul hallott: [hear/README.md](hear/README.md), [TRIAL.md](docs/TRIAL.md), [AGOPENOS.md](docs/AGOPENOS.md) |
| Figura, amely mutatja az utat | Megírva, még nincs kiadásban: madár, maga a gomb vagy egy búzakalász, ahogy a vezető választja, vagy semmi. Odamegy a gombhoz, amelyet a válasz említ, rámutat, aztán továbbmegy a következőhöz. Magán a programon, angolul és magyarul, 129 válaszból 85-nek az első gombját találta meg; a többi zöme egy ablak mélyén lévő beállítást magyaráz. Nem ad hangot, és csak akkor sétálgat, ha áll a traktor |
| A gomb és a lapja | Működik böngészőben egy kitalált géppel, és az AgOpenOS-ben |
| A gép kezelése | Az AgOpenOS-ben a 26.12.31.1 óta: 20 dolog, például a kormányzás, a szakaszok, a forduló, a vonal és a zászló, szóra, beírva vagy érintésre, mind a 33 nyelven. Ha nem hallotta jól, előbb visszakérdez, és csak akkor mondja, hogy kész, ha maga a program is azt jelzi. Megírva, még nincs kiadásban 17 további: a szimulátor be és ki, a traktora indul és megáll, egy szakasz a száma szerint, a fordulónál kihagyott sorok, a művelőút, mindig a legközelebbi vonal, a vonal vissza a helyére, és a térkép közelebb, távolabb, felülről és megdöntve. Magában az AgOpenWebben próbáltuk, a szimulátorával, traktoron nem: [PLAN-DEEDS.md](docs/PLAN-DEEDS.md) |
| Felolvasás | Az AgOpenOS-ben a 26.12.29 óta: a szóban feltett kérdésre hangosan válaszol, minden másra érintésre, mind a 33 nyelven, csak a gépen. 22 nyelvnek van olyan hangja, amelyet anyanyelvűek tanítottak. Egy felismerő a gépi hangokat nagyjából olyan jól érti, mint az embereket; emberek közül csak egy magyar hallgatta meg őket, fülkében senki: [PLAN-VOICE.md](docs/PLAN-VOICE.md) |
| Beszélgetés | Megírva, még nincs kiadásban: 25 dolog, például köszönés, köszönet, vicc, egy hosszú nap egyedül, mindegyikre többféle válasz van |
| Szabad válaszok | Még nincs. Most próbáljuk, melyik kis nyelvi modell futhatna el magán a gépen, a kormányzás mellett: [PLAN-ASSISTANT.md](docs/PLAN-ASSISTANT.md) |
| Beépítve az AgOpenOS-be | A 26.12.27.1 óta. Virtuális gépben minden próbája jó; igazi terminálon még nem próbáltuk. Így épül be: [AGOPENOS.md](docs/AGOPENOS.md) |

A szövegeket anyanyelvű még nem ellenőrizte. Igazi fülkében még semmit nem próbáltunk ki.

## Próbáld ki

`python demo/demo.py`, majd a böngészőben http://localhost:5190/?lang=hu: egy kitalált gép, amelyet kézzel állíthatsz, és bal oldalon Agronika jele. Csak erről a számítógépről érhető el.
Az AgOpenOS-nek és az AgOpenWebnek a mappa mellett kell lennie: a gombok neve onnan jön.

A hangokhoz: `python trial/voices.py get voices hu`, és egy `speech.json` nevű fájl ezzel: `{"voices": "voices"}`; utána `python demo/demo.py 5190 speech.json`. ONNX Runtime és eSpeak NG kell hozzá,
Debianon a `libonnxruntime1.21` és a `libespeak-ng1` csomag; máshol ugyanebben a fájlban a `"runtime"`, az `"espeak"` és a `"data"` mondja meg, hol van a két könyvtár és az eSpeak NG adatai.

## Szövegek

Egy nyelv egyetlen szövegfájl, amíg dolgozol rajta: `python tools/translate.py out hu hu.txt`, írd át, majd `python tools/translate.py in hu hu.txt`. Megmondja, mi a hiba, mielőtt
bármit beírna. A `show hu` minden választ kiír a gombok igazi nevével.

## Próbák

`python tests/parts.py` (Python 3, más nem kell hozzá; egyszerre több rész fut; a mesterséges zaj próbáihoz `numpy`), `node --test tests/cloud.test.mjs tests/listen.test.mjs tests/drive.test.mjs tests/mind.test.mjs tests/deeds.test.mjs` és `node tests/panel.mjs` (Node 24, Chrome). Az utasítások magában az AgOpenWebben, hálózat nélkül (.NET 10): `bash real/take.sh && dotnet build real/real.csproj -c Release && node real/deeds.mjs`. Ha az AgOpenOS és az AgOpenWeb a mappa mellett van,
a gombok nevét és a program üzeneteit is összeveti velük.

Licenc: Apache 2.0.
