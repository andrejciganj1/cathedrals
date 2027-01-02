# German church-architecture glossary (for translation)

Date: 2026-12-05

Purpose: find established German terms for the church-architecture and liturgical vocabulary used in `src/text/de.js`, each backed by a German source that was opened for this file.

This is a glossary for translation, not a fact file. It records how German reference works name things. It makes no claims about the history of any building and nothing here is cited from `src/text/*.js` as a fact. It has no `status:` line and is not part of the research approval workflow.

How sources were read: web pages were fetched as text (curl or a fetch tool) and searched for the term; the library texts were searched with a script. Quotes are at most 12 words and copied from the fetched text (old spellings such as "Masswerk" or "Gebälke" kept); where a line is only paraphrased this is said. Confidence: high = headword or definition in a reference work (RDK, Duden) or an official text; medium = academic or museum text, a non-headword use, or an RDK headword that exists only as a cross-reference page without text; low = Wikipedia or one loose use.

Copies of the opened web pages are saved as text under `library/de/` in this worktree (git-ignored): `rdk/`, `duden/`, `dewiki/`, `vatican/`, and the PDFs and text of the BABS guide sheets and Hauser 1880.

## Sources opened (short names used below)

- RDK: RDK Labor, the online Reallexikon zur Deutschen Kunstgeschichte (Zentralinstitut für Kunstgeschichte), https://www.rdklabor.de/wiki/<Headword>. Full articles give English, French and Italian equivalents in their first line, which is quoted below. Many headwords exist only as cross-reference pages ("Verweise") without text: these are marked "RDK headword, no text" and count as medium.
- Duden: Duden online, https://www.duden.de/rechtschreibung/<Wort> (umlauts written ae, oe, ue, ß as sz in the URL).
- DB1, DB2: Georg Dehio and Gustav von Bezold, *Die kirchliche Baukunst des Abendlandes*, vol. 1 (1892) and vol. 2 (1901), in the main library (`found/dehio-bezold-1892-kirchliche-baukunst-band1.txt`, `archive-org/dehio-bezold-1901-kirchliche-baukunst-2.txt`). OCR text.
- Braun: Joseph Braun, *Der christliche Altar in seiner geschichtlichen Entwicklung* (1924), main library `archive-org/braun-1924-der-christliche-altar.txt`. OCR text.
- Quast: Ferdinand von Quast, *Die romanischen Dome des Mittelrheins* (1853), main library `found/quast-1853-romanischen-dome-des-mittelrheins-speier.txt`.
- Wölfflin: Heinrich Wölfflin, *Renaissance und Barock* (1908), main library `found2/woelfflin-1908-renaissance-und-barock.txt`.
- Gurlitt: Cornelius Gurlitt, *Geschichte des Barockstiles in Italien* (1887), main library `found2/gurlitt-1887-geschichte-des-barockstiles-in-italien.txt`.
- Hauser 1880: Alois Hauser, *Styl-Lehre der architektonischen und kunstgewerblichen Formen*, Wien 1880, section "Säulenbasiliken mit flacher Decke" (on San Lorenzo, Florence), Paderborn University Library, https://digital.ub.uni-paderborn.de/download/pdf/8066644.pdf (urn:nbn:de:hbz:466:1-84577).
- BABS Altäre: Swiss Federal Office for Civil Protection (Bundesamt für Bevölkerungsschutz), Kulturgüterschutz guide sheet "Altäre I in der römisch-katholischen Kirche" (Patrik Birrer, 2003), https://www.babs.admin.ch/dam/de/sd-web/7Bev6KoDJy0B/altaere1_merkblatt-de.pdf (the German version of the French sheet already in the library).
- BABS Glasmalerei: same office, guide sheet "Glasmalerei und Kunstverglasung" (Stefan Trümpler, 2003), https://www.babs.admin.ch/dam/de/sd-web/5Em8U2-OvjME/glasmalerei_merkblatt-de.pdf
- SMB: Staatliche Museen zu Berlin, Museum für Byzantinische Kunst, object record "Polykandelon", inv. 6/73, https://smb.museum-digital.de/object/141124?lang=de
- Vatican: Pope Francis, motu proprio *Spiritus Domini* (2021), German page title, https://www.vatican.va/content/francesco/de/motu_proprio/documents/papa-francesco-motu-proprio-20210110_spiritus-domini.html (only the title and header text could be extracted).
- de.wikipedia (last resort, low): article intros via the API for Templon, Synthronon, Kreuzkuppelkirche, Transenna, Confessio, Obergaden, Miserikordie, Triumphbogen (Kirchenbau).

Not usable: DWDS (dwds.de) answered with a JavaScript "Bitte warten Sie einen Moment" page; this was not bypassed. The museum-digital PDF exports and the University of Vienna thesis server (utheses) refused direct download; the museum-digital object page was read instead. Heidelberg University journals and books were not tried (the main library notes an Anubis bot check there). The de.wikipedia API began refusing requests after about 15 calls (rate limit); no further Wikipedia pages were read. No German source was found for Proskynetarion.

## Summary table

| # | English | Recommended German | Confidence |
|---|---|---|---|
| 1 | nave; aisle; nave and aisles of a church body | Mittelschiff; Seitenschiff; Langhaus | high |
| 2 | transept; transept arm; crossing | Querhaus (Querschiff); Querhausarm (Kreuzarm); Vierung | high |
| 3 | apse; half dome; conch | Apsis; Halbkuppel; Konche | high |
| 4 | clerestory | Obergaden (also Lichtgaden) | high |
| 5 | triforium; wall passage | Triforium; Laufgang | high; medium |
| 6 | gallery (over aisles) | Empore | high |
| 7 | westwork | Westwerk | high |
| 8 | barrel vault | Tonnengewölbe | high |
| 9 | groin vault | Kreuzgratgewölbe (Gratgewölbe) | high |
| 10 | rib vault; quadripartite rib vault | Rippengewölbe; Kreuzrippengewölbe | high (Kreuzrippengewölbe), medium (Rippengewölbe) |
| 11 | web panels of a vault; bay | Kappen; Joch | medium |
| 12 | round, pointed, horseshoe arch | Rundbogen, Spitzbogen, Hufeisenbogen | high; high; medium |
| 13 | flying buttress; buttress | Strebebogen; Strebepfeiler | high |
| 14 | compound pier; shafts | Bündelpfeiler; Dienste | high |
| 15 | drum column | Trommelsäule | not found |
| 16 | flutes; fluted | Kanneluren (sing. Kannelur); kanneliert | high |
| 17 | rose window | Fensterrose (also Rosette) | high |
| 18 | lancet window | Lanzettfenster | high |
| 19 | tracery; mullions | Maßwerk; Stäbe ("Stab- und Masswerk") | high; medium |
| 20 | stained glass; lead strips; iron support rods | Glasmalerei; Bleiruten; Windeisen | high |
| 21 | hall church | Hallenkirche | high |
| 22 | bands of small arches (Lombard bands) | Bogenfries (Rundbogenfries) | high |
| 23 | zigzag mouldings (Norman) | Zickzackornamente | medium |
| 24 | tie beam (across the nave); dome chain | Zugbalken (also Zuganker, Ankerbalken); Ringanker | high |
| 25 | atrium | Atrium | high |
| 26 | narthex | Narthex | high |
| 27 | cantharus | Cantharus | medium |
| 28 | ambo | Ambo (pl. Ambonen) | high |
| 29 | ciborium | Ciborium (Duden: Ziborium) | high |
| 30 | confessio | Confessio | high |
| 31 | synthronon; priests' bench | Synthronon; Priesterbank | low; medium |
| 32 | cathedra, bishop's throne | Kathedra, Bischofsstuhl, Bischofsthron | high |
| 33 | baptistery | Baptisterium | high |
| 34 | chancel barrier; its panels | Altarschranke; Schrankenplatten (not found) | high; not found |
| 35 | transenna | Transenna | medium |
| 36 | choir screen (pulpitum, jubé) | Lettner | high |
| 37 | rood; rood beam | Triumphkreuz; Triumphbalken | high; medium |
| 38 | Holy Cross altar | Kreuzaltar | high |
| 39 | side altar; high altar | Seitenaltar (Nebenaltar); Hochaltar | high |
| 40 | choir stalls; misericord | Chorgestühl; Miserikordie | high |
| 41 | sedilia | Sedilien (sing. Sedile); RDK: Levitensitz, Dreisitz | high |
| 42 | piscina | Piscina | high |
| 43 | baptismal font | Taufstein | high |
| 44 | pulpit; corbel, console | Kanzel; Konsole | high |
| 45 | reader; deacon; subdeacon | Lektor; Diakon; Subdiakon | medium; high; high |
| 46 | templon; iconostasis; naos; bema | Templon; Ikonostase; Naos; Bema | low; high; high; high |
| 47 | proskynetarion | Proskynetarion (pl. Proskynetarien) | not found |
| 48 | polycandelon | Polykandelon | medium |
| 49 | cross-in-square | Kreuzkuppelkirche | high |
| 50 | pendentive | Pendentif (also Hängezwickel) | high |
| 51 | drum (of a dome) | Tambour | high |
| 52 | lantern (of a dome) | Laterne | medium |
| 53 | entablature; entablature block | Gebälk; Gebälkstück | high; medium |
| 54 | pediment | Giebel, Dreiecksgiebel | high |
| 55 | volute | Volute | high |
| 56 | oculus | Okulus (pl. Okuli) | medium |
| 57 | sail vault | Hängekuppel | medium |
| 58 | cloister vault | Klostergewölbe | medium |
| 59 | coffered ceiling; coffered barrel vault | Kassettendecke; kassettiertes Tonnengewölbe | high; medium |
| 60 | pilaster | Pilaster | high |
| 61 | archivolt | Archivolte | high |
| 62 | triumphal arch (church; Roman) | Triumphbogen | high |
| 63 | spolia | Spolien | high |
| 64 | open timber roof; truss; king-post truss; scissor truss | offener Dachstuhl; Dachbinder; Hängewerk; Scherenbinder | medium; not found; medium; not found |
| 65 | ambulatory | Chorumgang, Umgang | high |
| 66 | crypt | Krypta | high |
| 67 | tabernacle; lavabo | Tabernakel; Lavabo | high |
| 68 | Mudéjar | Mudejar (Duden: Mudejarstil) | high |
| 69 | Lenten veil (rood veiled in Lent) | verhüllt; Fastentuch | high |
| 70 | collegiate church; canon; confraternity; guild | Stiftskirche; Kanoniker, Domherr; Bruderschaft; Zunft, Gilde | high |
| 71 | reliquary; Gospel book | Reliquiar; Evangeliar | high |
| 72 | tympanum; frieze | Tympanon; Fries | high |
| 73 | baluster | Baluster (not used in en.js) | high |

## Terms

### 1. Nave, aisle, Langhaus

- Recommended: **Mittelschiff**, **Seitenschiff**; **Langhaus** for the whole western body of nave and aisles. de.js uses "Mittelschiff" wherever en.js says "nave", also where the lay space is meant.
- Duden "Mittelschiff": "bei einer Kirche mittleres Schiff des Langhauses". High.
- Duden "Seitenschiff": "Raum in einer Kirche, der seitlich vom Hauptschiff liegt". High.
- Duden "Langhaus": "lang gestreckter Hauptteil einer Kirche" (definition continues). High.
- DB1, DB2, Quast use all three throughout (DB1: 223 hits for "Mittelschiff").

### 2. Transept, crossing

- Recommended: **Querhaus** (also **Querschiff**), **Querhausarm**, **Vierung**.
- Duden "Querhaus": "Raum einer Kirche, der das Langhaus rechtwinklig kreuzt". "Querschiff" is defined as "Querhaus". High.
- Duden "Kreuzarm": the part of the transept projecting on both sides beyond the Langhaus (paraphrase). High; de.js uses "Querhausarm", which is a transparent compound, not a headword.
- Duden "Vierung": "Teil des Kirchenraumes, in dem sich Lang- und Querhaus durchdringen". High.
- RDK: "Querhaus" and "Vierung" are headwords without text. DB1 uses "Querschiff" and "Querhaus" side by side.
- "Querarm" (de.js, early_christian.apse, for "cross arm"): plain description, no source.

### 3. Apse, half dome, conch

- Recommended: **Apsis**, **Halbkuppel**, **Konche** (for the mosaic half dome).
- RDK "Apsis, Apside" (Leopold Giese, 1935): "englisch: Apse ; französisch: Abside ; italienisch: Abside". High.
- Duden "Apsis": a room on a semicircular or polygonal plan, "mit einer Halbkuppel überwölbter Raum" (paraphrase plus quote). High.
- Duden "Konche": "halbkreisförmige Apsis; Halbkuppel einer Apsis". High.
- Duden "Halbkuppel": "halbe (längs oder quer durchschnittene) Kuppel". High.

### 4. Clerestory

- Recommended: **Obergaden**. Also attested: **Lichtgaden**.
- Duden "Obergaden": "Region der Fenster im Mittelschiff einer Basilika". High.
- Duden "Lichtgaden": defined as "Gaden". DB1 uses "Lichtgaden" (29 hits) more often than "Obergaden" (1 hit): "unter Preisgebung des basilikalen Lichtgadens". Medium.
- RDK: "Obergaden" and "Lichtgaden" are headwords without text, both pointing to "Basilika".
- de.wikipedia "Obergaden" (low): gives Lichtgaden and Fenstergaden as alternatives and English "clerestory".
- de.js uses "Obergaden" (the Duden headword, and shorter for a label).

### 5. Triforium; wall passage

- Recommended: **Triforium**; **Laufgang** for the passage.
- Duden "Triforium": "unter den Chorfenstern vorgeblendete Wandgliederung, die später zu einem Laufgang ausgebildet wurde" (part of the definition). High.
- RDK: "Triforium" headword without text, pointing to "Laufgang"; DB2: "eine als Laufgang benutzte Aushöhlung". Medium for Laufgang.

### 6. Gallery over the aisles

- Recommended: **Empore**.
- RDK "Empore" (von Erffa and Gall, 1960): "englisch: Gallery ; französisch: Tribune ; italienisch: Tribuna , matroneo". High.
- Duden "Empore": "zum Innenraum hin offenes, galerieartiges Obergeschoss, besonders in Kirchen" (part). High.

### 7. Westwork

- Recommended: **Westwerk**.
- Duden "Westwerk": "westlicher Vorbau an [mittelalterlichen] Kirchen". High.
- RDK: "Westwerk" and "Westbau" headwords without text. DB1 and Quast use "Westbau" for west ends in general.

### 8. Barrel vault

- Recommended: **Tonnengewölbe** (short form "Tonne"; de.js gloss: "Steintonne").
- Duden "Tonnengewölbe": "Gewölbe, dessen Querschnitt einen Halbkreis darstellt". High.

### 9. Groin vault

- Recommended: **Kreuzgratgewölbe**.
- Duden "Kreuzgratgewölbe": "aus zwei sich rechtwinklig überschneidenden Tonnengewölben bestehendes Gewölbe". High. Duden "Gratgewölbe" refers to it.
- DB2: "tragen in den Seitenschiffen Gratgewölbe".

### 10. Rib vault; quadripartite rib vault

- Recommended: **Rippengewölbe** in general, **Kreuzrippengewölbe** for the quadripartite vault (the game's label "Quadripartite Rib Vault" and the option "A quadripartite rib vault" are rendered "Kreuzrippengewölbe", which is quadripartite by definition).
- Duden "Kreuzrippengewölbe": "Kreuzgewölbe, bei dem die Schnittstellen mit Rippen unterlegt sind". High.
- "Rippengewölbe": no Duden entry found; RDK headword without text; DB1: "Auch das Rippengewölbe wurde anfangs über quadratischem Grundriss ausgef[ührt]". Medium.

### 11. Web panels; bay

- Recommended: **Kappen** (thin panels between the ribs); **Joch** (bay).
- Duden "Kappe": one sense is labelled "Bauwesen, Architektur" (sense text not extracted). RDK "Kappe, Kappengewölbe" and "Joch": headwords without text. Medium.
- Duden "Gurtbogen" uses "Joche" for vault units: "die einzelnen Gewölbeeinheiten, die Joche voneinander trennt". High for Joch in this sense.

### 12. Round, pointed and horseshoe arch

- Recommended: **Rundbogen**, **Spitzbogen**, **Hufeisenbogen** (plural Bögen or Bogen; de.js uses "Bögen").
- Duden "Rundbogen": "halbkreisförmiger Bogen". "Spitzbogen": "nach oben spitz zulaufender Bogen". High.
- RDK "Bogen (in der Architektur)" (Hoeltje and Arens, 1942) labels its figures "Rundbogen", "Hufeisenbogen", "überspitz (Lanzettbogen)". High for the article; medium for Hufeisenbogen (figure caption only). DB1: "Der Hufeisenbogen ist arabischen Ursprungs".

### 13. Flying buttress, buttress

- Recommended: **Strebebogen** (pl. Strebebögen), **Strebepfeiler**; the system is **Strebewerk**.
- Duden "Strebebogen": "Bogen (2) im Strebewerk". "Strebepfeiler": "Pfeiler im Strebewerk". "Strebewerk": arches and piers that carry the vault's forces to the foundations (paraphrase). High.
- DB2: "So entstand der erste frei- liegende Strebebogen."

### 14. Compound pier, shafts

- Recommended: **Bündelpfeiler**; **Dienste** for the attached shafts.
- Duden "Bündelpfeiler": "Pfeiler, um dessen Kern Dienste (4) angeordnet sind" (definition continues: carried on into ribs and transverse arches). High.
- RDK "Dienst" (Ernst Gall, 1954): "Als D. werden gewöhnlich die Pfeiler- oder Wandvorlagen in m.a. Bauten bezeichnet". Equivalents "englisch: Respond". High.
- DB2: "In Sens wechseln Bündelpfeiler von derbster Konstitution mit Säulen". The game uses Bündelpfeiler also for Durham (Romanesque), following the English text.

### 15. Drum column

- **Not found / unsourced.** de.js uses "Trommelsäule" (a wrong quiz option). No source opened uses it; Gurlitt only speaks of rustication "mit wechselnden Würfeln und Trommeln".

### 16. Flutes

- Recommended: **Kanneluren** (sing. **Kannelur**), adjective **kanneliert**.
- Duden "Kannelur": "senkrechte Rille am Säulenschaft". High. RDK "Kannelur, Riefelung": headword without text. Gurlitt: "durch Pfeifen und Kanneluren"; Braun: "kannellierten antiken Saulenschaftes" (OCR).

### 17. Rose window

- Recommended: **Fensterrose** (also **Rosette**, **Rose**).
- RDK "Fensterrose" (Friedrich Kobler, 1982): "englisch: Rose window ; französisch: Rose , rosace". High.
- Duden "Fensterrose": "großes, rundes, mit Maßwerk ausgefülltes, oft buntes Kirchenfenster"; it names "Rosette" as a synonym. High.

### 18. Lancet window

- Recommended: **Lanzettfenster**.
- Duden "Lanzettfenster": "langes, schmales Fenster der englischen Frühgotik". High. RDK has no page.

### 19. Tracery; mullions

- Recommended: **Maßwerk**; for the mullions of a rose, **Stäbe** (de.js: "durch steinerne Stäbe und Maßwerk unterteilt").
- Duden "Maßwerk": "aus geometrischen Formen gebildetes Ornament an gotischen Bauwerken" (part). High.
- DB2: "fand der Stil des 13. Jahrhunderts das Stab- und Masswerk". Medium for "Stäbe".

### 20. Stained glass, lead strips, iron rods

- Recommended: **Glasmalerei** (pl. Glasmalereien) or **Glasfenster**; **Bleiruten**; **Windeisen**.
- Duden "Glasmalerei": the making of coloured pictures on glass, and such a picture (paraphrase). High.
- BABS Glasmalerei: "Um die Gläser werden Bleiruten mit H-Profilen gelegt"; glossary entry "Windeisen: Windstangen. Dünne, gerade oder gebogene Metallstäbe". High (official guide sheet).
- de.js: "eiserne Stützstangen (Windeisen)"; "Stützstangen" is plain description.

### 21. Hall church

- Recommended: **Hallenkirche**.
- Duden "Hallenkirche": "Kirche, bei der die Seitenschiffe die gleiche Höhe haben wie das Mittelschiff" (part). High.

### 22. Bands of small arches (Lombard bands)

- Recommended: **Bogenfries** (also **Rundbogenfries**).
- Duden "Bogenfries": "Ornament der romanischen Baukunst, das aus einer Folge von Rundbogen besteht" (part). High.
- RDK "Bogenfries" (Fritz Viktor Arens, 1942): "englisch: Corbel-table , arched corbel ; ... italienisch: Fregio ad archetti". High.
- en.js does not name Lombard bands or pilaster strips (Lisenen); "Bogenfriese" renders "bands of small arches".

### 23. Zigzag mouldings (Norman)

- Recommended: **Zickzackornamente** (changed in the 2026-12-05 review from "Zickzackverzierungen").
- DB2 names the ornament and calls it Norman: "mit Zickzackornamenten besetzt, eine besonders normannische Liebhaberei". DB1: "In Sicilien zuweilen, z. B. in Cefalù, normannischer Zickzack" (OCR corrected); DB2 also "Die englischen Falten- und Zickzackmuster". Medium (academic text, not a headword).
- Quast: "Altarbogens mit Zickzackverzierung" (one use). DB1 lists "Zickzacke" among ornaments; Braun "ein doppeltes Zickzackband". Duden "Zickzackfries" exists but is defined for brick edges ("besonders von Backsteinkanten"); RDK "Zickzackfries" is a headword without text.

### 24. Tie beam; ring chain of a dome

- Recommended: **Zugbalken** for the wooden tie beams across Italian Gothic naves (de.js: "hölzerne Zugbalken"; changed in the 2026-12-05 review from "hölzerne Zuganker", since Zuganker suggests iron to most readers); **Zuganker** is the general word; **Ringanker** for the chains of Brunelleschi's dome.
- RDK "Anker (B. In der Architektur)" gives the synonyms in its definition: "Der A. (Ankerbalken, Zugbalken, Ringanker, Maueranker) ist ein Konstruktionsteil". High.
- Duden "Zuganker": "der Stabilisierung von Bauwerken dienender, auf Zug (3) beanspruchter Anker". High.
- RDK "Anker (B. In der Architektur)" (Otto Gruber, 1935): "englisch: anchor tie beam"; material "in der Regel aus Holz oder Eisen"; "um den Fuß der Florentiner Domkuppel ein Ring von Kastanienholzbalken". High.

### 25. Atrium

- Recommended: **Atrium**.
- Duden "Atrium", sense 2: "Säulenvorhalle (Paradies) altchristlicher und romanischer Kirchen". High.
- RDK "Atrium, Paradies (Vorhof), Galilaea (Vorkirche), Vestibulum (Narthex, Vorhalle)" (Hans Reinhardt, 1937): "englisch: Atrium". High.

### 26. Narthex

- Recommended: **Narthex**.
- Duden "Narthex": "schmale Binnenvorhalle der altchristlichen und byzantinischen Basiliken". High.
- DB1: "Ein weiterer Anhang des Pronaos ist der Narthex".

### 27. Cantharus

- Recommended: **Cantharus**, the spelling of DB1.
- DB1: "Einen Cantharus in Gestalt einer Schale auf säulenartigem Fuss". Braun also uses "Cantharus". Medium.
- Duden has only "Kantharos", the Greek drinking cup ("altgriechischer weitbauchiger, doppelhenkliger Becher"); not used.

### 28. Ambo

- Recommended: **Ambo**, plural **Ambonen**.
- Duden "Ambo" (URL Ambo_Lesepult): "erhöhtes Pult in christlichen Kirchen für gottesdienstliche Lesungen". High.
- RDK "Ambo" (Leonie Reygers, 1934): "Plattform zum Verlesen der Epistel und des Evangeliums"; "englisch: Ambo , pulpit". High.
- DB2: "von zwei Ambonen".

### 29. Ciborium

- Recommended: **Ciborium** (the spelling of RDK, Braun and BABS); Duden spells **Ziborium**.
- BABS Altäre: "Ciborium: Steinerner Überbau aus vier Ecksäulen, auf denen ein Dach ruht." High.
- RDK "Altarciborium (A. In der katholischen Kirche)" (Joseph Braun, 1934): "englisch: Ciborium over altar (Roman Catholic) , altar-canopy". High.
- Duden "Ziborium", sense 2: an ornate canopy resting on columns (paraphrase; sense 1 is the vessel for hosts). High.

### 30. Confessio

- Recommended: **Confessio**.
- BABS Altäre: "Confessio: Vorraum zu dem unter dem Altar befindlichen Mätyrergrab" (sic). High.
- Duden "Confessio", sense 3: "Vorraum eines Märtyrergrabes" (part). High.
- DB1: "Grabkammer (confessio, Martyrium, memoria)". Braun: 384 hits.

### 31. Synthronon; priests' bench

- Recommended: **Synthronon** (label), **Priesterbänke** and **Klerusbank** in running text.
- de.wikipedia "Synthronon" (low): "die halbrunde Priesterbank, welche in die Apsis einer Kirche eingebaut wurde".
- DB1: "an den Wänden ringsum laufende Bänke für die Presbyter"; "die dort einfachen Priestersubsellien". Medium for "Priesterbank" as a description.
- No RDK or Duden entry. "Klerusbank" is plain description (unsourced).

### 32. Cathedra, bishop's throne

- Recommended: **Kathedra** (label), **Bischofsstuhl**, **Bischofsthron**.
- RDK "Bischofsstuhl" (Joseph Braun, 1941; "Kathedra" and "Cathedra" redirect to it): "Bischofsstuhl (Bischofsthron, Kathedra) ist ein thronartiger ... Sitz". "englisch: Bishop's throne". High.
- Duden "Cathedra" (marked veraltet): "Ehrensitz, besonders eines Bischofs oder des Papstes". Duden "Bischofsstuhl": "Stuhl eines Bischofs in der Kirche". High.

### 33. Baptistery

- Recommended: **Baptisterium**.
- Duden "Baptisterium": senses "Taufbecken" and "Taufkirche". High. DB1 and Braun use it.

### 34. Chancel barrier; its panels

- Recommended: **Altarschranke** for the low Early Christian barrier; "Schranke" in running text.
- RDK "Altarschranken (A. In der katholischen Kirche)" (Joseph Braun, 1934): "A. (cancelli) sind mit ein, zwei oder drei Türen ausgestattete Schranken"; usually "etwa 90 cm hohen" parapets. High.
- Clash: RDK "Chorschranken" (von Lorentz, 1953) are the walls round the medieval choir, "oft von doppelter Mannshöhe", distinct from Altarschranken; but DB1 calls the San Vitale panels "Chorschranken aus Marmor in durchbrochener Arbeit", and Duden "Chorschranke" is general ("den Chorraum einer Kirche abschließende Schranke"). de.js uses "Altarschranke" for the Early Christian barrier (it is low, as RDK's Altarschranke) and "Chorschranke" only as the generic word in gothic.choir-screen.
- Panels (plutei): **not found / unsourced.** de.js uses "Schrankenplatten" in the gloss. RDK "Chorschranken" names the Latin source terms (paraphrase: cancelli, transennae, plutei among them).

### 35. Transenna

- Recommended: **Transenna** (pl. Transennen).
- Braun: "von der Transenna erhalten hatte". DB1: "Ueberbleibsel solcher Verschlüsse (transennae)". Medium.
- de.wikipedia "Transenna" (low): "eine ornamental durchbrochene Stein-, Holz- oder Marmorplatte".

### 36. Choir screen (pulpitum, jubé)

- Recommended: **Lettner** (label).
- Duden "Lettner": "den Chor vom Langhaus trennende, plastisch ausgestaltete, hohe Schranke" with a kind of gallery for readings (part). High.
- RDK "Lettner": headword without text. RDK "Doxale" (von Erffa, 1955): "englisch: Organ loft , rood loft ; französisch: Jubé ; italienisch: Pontile , tramezzo". High for the equivalents.
- DB2: "Der Lettner in entwickelter Gestalt hat eine doppelte Wand"; "Letcnerempore" (OCR for Lettnerempore). The loft is rendered "Bühne" in de.js (plain word; "Lettnerempore" would clash with Empore, term 6).

### 37. Rood; rood beam

- Recommended: **Triumphkreuz**.
- Duden "Triumphkreuz": "unter dem Triumphbogen (2) angebrachtes, dem Langhaus zugewandtes monumentales Kruzifix" (part). High.
- Braun: "das ... namentlich in Deutschland, weit verbreitete Triumphkreuz". RDK: headword without text.
- Rood beam: **Triumphbalken** (added in the 2026-12-05 review; de.js option "Ein Triumphbalken"). RDK has the headword "Triumphbalken" without text, and two RDK articles use the word: "Eselsrücken": "über dem Triumphbalken das Triumphkreuz (15. Jh."; "Büste": "Halberstadt, Dom, Triumphbalken der Kreuzigungsgruppe, um 1220" (both read in the RDK Labor full-text search results, https://www.rdklabor.de/index.php?search=Triumphbalken&fulltext=1). Medium (non-headword use in a reference work).

### 38. Holy Cross altar

- Recommended: **Kreuzaltar**.
- Duden "Kreuzaltar": altar for the parish service, "vor dem Lettner; Laienaltar" (part). High.
- BABS Altäre: "Kreuzaltar: Altar, der westlich des Chors unter dem Triumphbogen steht." High.

### 39. Side altar; high altar

- Recommended: **Seitenaltar** (also **Nebenaltar**); **Hochaltar**.
- Duden "Seitenaltar": "Altar neben dem Hochaltar (meist im Seitenschiff)". "Nebenaltar": "Seitenaltar". "Hochaltar": "erhöhter Hauptaltar in oder vor der Apsis" (part). High.
- BABS Altäre: "Neben- oder Seitenaltäre in Kapellen, im Seitenschiff". High.

### 40. Choir stalls; misericord

- Recommended: **Chorgestühl**; **Miserikordie**.
- RDK "Chorgestühl" (Martin Urban, 1953): "englisch: Choir-stalls"; "Die Klappsitze haben meist Miserikordien zum Aufstützen des Körpers". High.
- Duden "Chorgestühl": "für die Geistlichkeit bestimmtes ... Gestühl an den beiden Längsseiten des Chors" (part). Duden "Miserikordie": "Vorsprung an den Klappsitzen des Chorgestühls als Stütze während des Stehens" (part). High.

### 41. Sedilia

- Recommended: **Sedilien** (plural of Sedile).
- Duden "Sedile": "lehnenloser Sitz für die amtierenden Priester beim Hochamt" (sense 1). High.
- RDK: "Levitensitz" and "Dreisitz" are headwords without text, in the categories Kirchenausstattung and Möbel. Medium.

### 42. Piscina

- Recommended: **Piscina**.
- Duden "Piscina", sense 2: "Ausgussbecken in mittelalterlichen Kirchen" for the water of liturgical washing (part). High.

### 43. Baptismal font

- Recommended: **Taufstein**.
- Duden "Taufstein": a basin "für das zum Taufen verwendete Wasser", "meist auf einem hohen Fuß" (parts). High. de.js: "Wannen ohne Fuß" for Bond's fonts without a stem.

### 44. Pulpit; corbel, console

- Recommended: **Kanzel**; **Konsole** (for both "corbels" and "consoles" in en.js).
- Duden "Kanzel": a small platform "erhöht an einem Pfeiler angebracht" from which the cleric preaches (paraphrase plus quote). High.
- Duden "Konsole": "Vorsprung (als Teil einer Wand, Mauer), der etwas trägt" (Architektur). High.

### 45. Reader (lector), deacon, subdeacon

- **Lektor**: Vatican, *Spiritus Domini*, German title: "über den Zugang von Frauen zum Dienst des Lektors". Medium (only the page title could be read). Duden's "Lektor" senses do not include the liturgical one in the part extracted.
- **Diakon**: Duden, sense 2: a Catholic, Orthodox or Anglican cleric (paraphrase). RDK "Diakon" (Herbert Paulus, 1954): "englisch: Deacon". High.
- **Subdiakon**: Duden: "Geistlicher, der unter einem Diakon steht". Braun: "Diakonen- und Subdiakonenweihe". High.

### 46. Templon, iconostasis, naos, bema

- **Templon**: de.wikipedia (low): "bezeichnet die Abschrankung des Naos vom Allerheiligsten". No RDK or Duden entry. Low.
- **Ikonostase**: Duden: "dreitürige Bilderwand zwischen Gemeinde- und Altarraum in orthodoxen Kirchen". RDK "Altarschranken" (Braun): "der ... Bilderwand (Ikonostase) des griechischen Ritus". High.
- **Naos**: Duden sense 2: "Hauptraum für die Gläubigen in der orthodoxen Kirche". High.
- **Bema**: Duden sense 2: "erhöhter Altarraum in orthodoxen Kirchen". High.

### 47. Proskynetarion

- **Not found / unsourced.** de.js uses "Proskynetarien" (plural), the Greek loan. No German source opened has it (de.wikipedia has no article; a web search found only English pages).

### 48. Polycandelon

- Recommended: **Polykandelon**.
- SMB, object title "Polykandelon": "Das runde Polykandelon mit dreisträngigem Gehänge ist am Rand beschädigt." Medium (museum record).

### 49. Cross-in-square

- Recommended: **Kreuzkuppelkirche**.
- Duden "Kreuzkuppelkirche": "Kirchenbau mit dem Grundriss eines griechischen Kreuzes und einer Kuppel über der Vierung" (part). High.
- de.wikipedia (low): a typical Byzantine church form "etwa seit dem 9. Jahrhundert".

### 50. Pendentive

- Recommended: **Pendentif** (pl. Pendentifs). Older German: **Hängezwickel**.
- Duden "Pendentif": "Konstruktion in Form eines sphärischen Dreiecks" for the transition to a dome (part). High.
- DB1: "von einer Kuppel auf kleinen Hängezwickeln überspannt". RDK "Pendentif": headword without text.

### 51. Drum

- Recommended: **Tambour**.
- Duden "Tambour", sense 2 (Architektur): "[mit Fenstern versehener] zylindrischer Bauteil, auf dem die Kuppel ... aufsitzt". High. Also DB1, Wölfflin, Gurlitt.

### 52. Lantern

- Recommended: **Laterne**.
- RDK "Laterne (Architektur)": headword without text (pointing to Kuppel, Opaion). Wölfflin on St Peter's: "Laterne mit Bekrönung"; Gurlitt: "von Tambour zu Kuppel und Laterne". Medium. The architectural Duden sense was not in the part of the page extracted.

### 53. Entablature; entablature block

- **Gebälk**: Duden, sense 2 (Architektur): "Gesamtheit von [Stein]balken und horizontalen Bauelementen über einer Säule". High. DB1 on basilicas: "unten gerades Gebälke, oben Bögen".
- **Gebälkstück**: Hauser 1880 on San Lorenzo: "Zwischen Bögen und Säulen jeweilig ein prismatisches Gebälkstück eingeschaltet." Medium.
- Not used: DB1's "Kämpferblock" refers to the Byzantine impost block at Ravenna, not to Brunelleschi.

### 54. Pediment

- Recommended: **Giebel**; **Dreiecksgiebel** for the label "Triangular Pediment".
- Duden "Giebel" (URL Giebel_Gebaeudeteil), sense 2: a usually triangular, decorative "Aufsatz als oberer Abschluss" of windows and the like (paraphrase plus quote). Duden "Dreiecksgiebel": "dreieckiger Giebel". High.
- RDK "Giebel": headword, article "in Bearbeitung".

### 55. Volute

- Recommended: **Volute** (pl. Voluten).
- Duden "Volute": "spiralförmige Einrollung ... oder als Ornament in der Renaissance" (shortened). High. Wölfflin: "Seitlich legen sich Voluten daran."

### 56. Oculus

- Recommended: **Okulus** (pl. **Okuli**).
- RDK "Okulus": headword without text (pointing to Fenster). DB2: "Anwendung der Okulusfenster". Medium.
- Not used: Duden "Ochsenauge" is an oval or round dormer, "besonders an Bauten der Barockzeit".

### 57. Sail vault

- Recommended: **Hängekuppel**.
- DB1: "Diese kleine Hängekuppel ist auf drei Seiten von je 2 Tonnengewölben". RDK "Hängekuppel": headword without text. Medium.
- Hauser 1880 on the aisles of San Lorenzo: "mit flachen Hängekappen über Bögen". Medium.
- Not "Böhmische Kappe" (no source opened equates it with the Florentine vault).

### 58. Cloister vault

- Recommended: **Klostergewölbe** ("achtseitiges Klostergewölbe" for Florence).
- DB1: "des Tholos, der Kuppel oder des Klostergewölbes". RDK: headword without text. Medium.

### 59. Coffered ceiling; coffered barrel vault

- **Kassettendecke**: Duden: "Decke (3) mit vertieften, meist verzierten Feldern". High. DB1: "nach Art der antiken Kassettendecken".
- **kassettiertes Tonnengewölbe**: Wölfflin: "Das kassettierte Tonnengewölbe musste stets mit einer Gurte abgeschl[ossen werden]". Medium.

### 60. Pilaster

- Recommended: **Pilaster**; **gekuppelte Pilaster** (coupled).
- Duden "Pilaster": "flach aus der Wand hervortretender, in Fuß, Schaft und Kapitell gegliederter Pfeiler". High.

### 61. Archivolt

- Recommended: **Archivolte**.
- RDK "Archivolte" (Dagobert Frey, 1936): "englisch: Archivolt". Duden: "bandartige Stirn- und Innenseite eines Rundbogens". High.

### 62. Triumphal arch

- Recommended: **Triumphbogen** for both the arch before the apse and the Roman monument.
- Duden "Triumphbogen": sense 1 the ancient monument (quoted part: "meist aus Anlass eines Sieges"); Duden "Triumphkreuz" refers to "Triumphbogen (2)", the church sense. High.
- DB1: "Terminus von anscheinend erst modernem Ursprunge, Triumphbogen zu nennen" (this supports en.js's "apparently modern"). RDK "Triumphbogen" is the Roman and later gate of honour ("englisch: Gate of honour").

### 63. Spolia

- Recommended: **Spolien**.
- Duden "Spolien", sense 3: "aus anderen Bauten stammende, wieder verwendet[e]" building parts (part). High. DB1: "aus Spolien zusammengestellt".

### 64. Open timber roof; trusses

- **offener Dachstuhl**: DB2: "hatte offenen Dachstuhl". Duden "Dachstuhl": "die Dachhaut tragende [Holz]konstruktion". Medium-high.
- **Dachbinder** (truss): not found as such; plain description.
- **Hängewerk** (king-post truss): RDK headword without text, under Tragwerk. Medium-low.
- **Scherenbinder** (scissor truss, a wrong quiz option): **not found / unsourced.**

### 65. Ambulatory

- Recommended: **Chorumgang**; **Umgang** round a central building.
- RDK "Chorumgang" (Ernst Gall, 1953): "englisch: Ambulatory". Duden "Chorumgang": "Umgang um den Chor" (part). High.
- DB1 on San Vitale: "zum ringsum geführten Umgang". de.js uses "Umgang" for the San Vitale aisle and the Byzantine option.

### 66. Crypt

- Recommended: **Krypta**. Duden: a vaulted room "meist unter dem Chor" (part). High.

### 67. Tabernacle; lavabo

- **Tabernakel**: Duden sense 1, the shrine for the consecrated hosts; sense 2 (Architektur) "Baldachin". RDK "Altartabernakel" (Braun, 1934): "englisch: Tabernacle". High.
- **Lavabo**: Duden sense 2: the wash basin with jug used at the Lavabo (paraphrase). RDK: headword without text, under "Wandbrunnen". High.

### 68. Mudéjar

- Recommended: **Mudejar** (de.js: "Mudejar-Gotik", following en.js's spelling without accent).
- Duden "Mudejarstil": "auf maurischem und gotischem Formengut basierender spanischer Kunststil". High. DB2: "im Mudejarstil ausgeführt".

### 69. Veiled in Lent

- Plain verb **verhüllt**; the term for a Lenten cloth is **Fastentuch** (Hungertuch).
- RDK "Fastentuch" (Emminghaus, 1979): "englisch: Lenten veil"; hung in Lent "um den Hochaltar ... zu verhüllen". Duden "Fastentuch" likewise. High. en.js speaks of a veiled rood, not of a Fastentuch, so de.js only says "verhüllt".

### 70. Collegiate church, canon, confraternity, guild

- Duden: "Stiftskirche: zu einem Stift (1a) gehörende Kirche"; "Kanoniker: Mitglied eines Stifts- oder Domkapitels"; "Bruderschaft: kirchliche Körperschaft von Geistlichen und Laien"; "Zunft" and "Gilde" both defined for medieval associations. High. de.js uses "Domherren" for the cathedral canons option and "Zünfte" for guilds.

### 71. Reliquary; Gospel book

- Duden "Reliquiar": "künstlerisch gestaltetes Behältnis für Reliquien". Duden "Evangeliar": "liturgisches Buch mit dem vollständigen Text der vier Evangelien" (part). RDK "Evangeliar": "englisch: Evangeliary , gospel-book". High.

### 72. Tympanum; frieze

- Duden "Tympanon": the gable field, and in medieval churches the arched field above a portal (paraphrase). RDK "Fries" (Kobler and Appuhn-Radtke): "englisch: Frieze". High.

### 73. Baluster

- Duden "Baluster": "kleine Säule als Stütze eines Geländers". High. Not used in en.js at present (the balustrade was removed on 2026-12-04).

## Clashes and choices for the reviewer

- Ciborium or Ziborium: Duden's spelling is Ziborium, but the altar canopy appears as "Ciborium" in RDK, Braun and the BABS sheet; de.js follows them.
- Altarschranke or Chorschranke: RDK separates them (low altar barrier against high choir walls); DB1 calls the Ravenna panels Chorschranken. de.js uses Altarschranke for the Early Christian barrier.
- Obergaden or Lichtgaden: both current; Duden and de.wikipedia lead with Obergaden, DB1 with Lichtgaden.
- Cantharus spelling follows DB1; "Kantharus" (German spelling) was not found in any source opened.
- Kreuzrippengewölbe stands for both "rib vault" in labels and "quadripartite rib vault"; running text uses "Rippengewölbe" where en.js speaks of rib vaults in general.
- Items for a German-speaking art historian to check: 15, 31, 34 (panels), 46 (Templon), 47, 64 (truss names).

## Review (2026-12-05, Claude Fable 5.2)

Independent spot-check of the citations. Confirmed in the live source (fetched again): RDK "Dienst", RDK "Altarschranken", RDK "Chorgestühl", Duden "Bündelpfeiler", SMB "Polykandelon", RDK "Anker". Confirmed in the main library texts (searched with hyphenation and line breaks removed): DB1 Cantharus, Hängekuppel, Triumphbogen ("anscheinend erst modernem Ursprunge"), Chorschranken at San Vitale, Hufeisenbogen, Klostergewölbe, Spolien, Lichtgaden, the presbyters' benches; DB2 Bündelpfeiler at Sens, Lettner, Okulusfenster, Stab- und Masswerk, Mudejarstil; Wölfflin (three quotes); Quast; Braun (Triumphkreuz). Confirmed in the saved copies under `library/de/`: RDK Apsis, Chorschranken, Doxale, Fastentuch, Bischofsstuhl, Ambo, Fensterrose; Duden Obergaden, Kreuzrippengewölbe, Lanzettfenster, Dreiecksgiebel, Atrium, Narthex, Kreuzaltar, Lettner, Piscina, Triumphkreuz, Mudejarstil, Zuganker, Miserikordie, Sedile, Kreuzkuppelkirche, Pendentif, Pilaster, Naos, Bogenfries, Confessio; BABS (Bleiruten, Windeisen, Ciborium, Kreuzaltar, Confessio); Hauser 1880 (Gebälkstück, Hängekappen); Vatican (Lektor); de.wikipedia Synthronon and Templon. No citation failed, so no entry was downgraded. Changed: 23 (Zickzackornamente, low to medium, new DB2 quote), 24 (Zugbalken for the wooden tie beam), 37 (Triumphbalken found, medium). Not found in RDK full-text search: Schrankenplatten, Proskynetarion, Trommelsäule, Kommuniongefäße (de.js now says "liturgische Gefäße", plain description). DWDS was not opened.

## Additions (2026-12-07, Claude Fable 5.2)

Terms of the periods added on 2026-12-06 (Pre-Romanesque, Baroque) and of the Gothic west portal, searched in the saved copies under `library/de/` and in the main library texts during the second-model review of `src/text/de.js`. Same rules as above: quotes of at most 12 words, copied from the text (OCR spellings kept).

- **Pfalzkapelle** (palace chapel, Aachen). RDK "Atrium": "der Pfalzkapelle zu Aachen (geweiht 805)". RDK "Arkade", caption: "Mittelraum der Pfalzkapelle Karls d. Gr.". High.
- **Treppenturm** (stair turret). RDK "Fenster": "Treppenturm des Aachener Münsters". DB2, plate list: "Grundriss eines Treppenturmes am Oktogon". High.
- **Plutei** (chancel panels). Braun: "Plutei aus dem 9. oder 10. Jahrhundert". Medium (Braun writes of panels reused in altars).
- **Flechtwerk**, **Flechtband** (interlace). Braun: "Flechtwerk iiberzogenen Pluteus des 9. oder 10. Jahrhunderts" (OCR for "überzogenen"). RDK "Bauornament": "frühgermanische Zierformen wie Flechtband und Kreisspirale". RDK "Ambo": "ornamentiertes Kreuz, Flechtband, Rosetten, stilisierte Weinranken". High for both nouns; de.js uses Flechtwerk. The adjective for three strands (de.js: "dreisträhnig") was not found in any source opened.
- **Retabel**. Duden "Retabel": "Altaraufsatz". Braun: "Hinterbau, der das Retabel oder doch die Leuchterbanke tragt" (OCR for "Leuchterbänke trägt"). High.
- **Leuchterbank**, **Hinterbau** (candle bench; the rear structure of a Baroque altar). Braun, the quote above, and "das Retabel bildenden Hinterbau". RDK "Altarretabel": "vor dem Hinterbau des Altars auf der Mensa". High.
- **Kommunionbank** (communion rail). RDK "Altarschranken": "seit alters als Kommunionbank zur Austeilung der Kommunion an die Laien". High.
- **Schalldeckel** (sounding board). Duden "Schalldeckel": "baldachinartiger Überbau einer Kanzel". High.
- **Lisene** (vertical wall strip). Duden "Lisene": "flach hervortretender, pfeilerartiger Mauerstreifen". High as a German word; its use for the strips of Rus' churches is not sourced.
- **Wasserspeier** (gargoyle). RDK "Dach": "Die Wasserabführung nach außen erfolgte durch Wasserspeier". DB2: "Figürchen die Wasserspeier tragen". High.
- **Goldene Pforte** (Freiberg). RDK "Archivolte", caption: "Freiberg i. S., Goldene Pforte, um 1235". High. (The caption's date differs from en.js's "about 1230"; a caption is not a dating source.)
- **Saalkirche**, **Wandpfeilerkirche**. RDK "Empore": "in Basiliken, Hallen- und Saalkirchen" and "die Wandpfeilerkirche mit E. über den Kapellen". Medium: the words are RDK's, but neither headword has text, so no definition was read; de.js uses Saalkirche for the "hall church" of Horvat-Levaj and Cvitanović.
- **Volutenkonsole**. RDK "Gesims": "liegenden Balken- oder Volutenkonsolen". Low for de.js's use: RDK means consoles under a cornice, de.js the large scrolls of the Il Gesù facade (Wölfflin: "Seitlich legen sich Voluten daran").

Not found in any source opened (still open in the de.js header): Lampenkranz (RDK headwords "Radleuchter" and "Lichterkrone" exist without text), Gewändefigur, Fürstenportal, Bassgeigenkasel (RDK "Fenster" has only "Baßgeigen-F." as a window shape), Chorrock, Birett, and all Rus' terms (Sakomara, Kokoschnik, Zwiebelkuppel, Königstür, Deesis-Reihe, Moskowien): the library holds no German text on Rus' architecture.

### Transept, crypt and ambulatory labels (2026-12-28)
Used in `de.js`, from general usage; except where an entry is named, no source was opened for them, so confidence is medium: Vierungsturm (crossing tower), erhöhter Chor (raised choir), Kranzkapelle (radiating chapel), Hallenkrypta (hall crypt).
