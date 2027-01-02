# Italian church-architecture glossary (for translation)

Date: 2026-12-05

Purpose: find established Italian terms for the church-architecture and liturgical vocabulary used in `src/text/it.js`, each backed by an Italian reference source that was opened for this file.

This is a glossary for translation, not a fact file. It records how Italian reference works name things. It makes no claims about the history of any building and nothing here is cited from `src/text/*.js` as a fact. It has no `status:` line and is not part of the research approval workflow.

How sources were read: pages were fetched as HTML, reduced to text and searched for the term. Quotes are at most 12 words and copied from the fetched text; where the text is only paraphrased this is said. Confidence: high = headword or definition in a reference work (Treccani Vocabolario or an encyclopedia headword) or official terminology (Vatican Italian texts); medium = academic or encyclopedia running text that uses the term without defining it; low = one loose use. No Wikipedia was needed.

## Sources opened (short names used below)

- TV: Treccani, Vocabolario on line, https://www.treccani.it/vocabolario/<slug>/ (homographs carry a number, e.g. `volta2`, `stallo1`, `crociera1`, `transetto1`, `abside1`, `coro1`, `pala1`, `tramezzo2`, `lacunare2`)
- TE: Treccani, Enciclopedia on line (unsigned short entries), https://www.treccani.it/enciclopedia/<slug> : jube, iconostasi, nartece, pennacchio, pluteo, mudejar, cripta, lacunare, cassettone, battistero, pulvino, capitello, ordine, filippo-brunelleschi, sacrario, croazia, portogallo
- EI: Enciclopedia Italiana (1929 to 1937) on treccani.it, https://www.treccani.it/enciclopedia/<slug>_(Enciclopedia-Italiana) : atrio, matroneo, subsellio, bema, pergula, crociera, archivolto, pulpito, colonna (res-644ccd22-...), navata, fiorone, moschea, chiesa, arte-gotica, cupola, leon-battista-alberti
- EAM: Enciclopedia dell'Arte Medievale on treccani.it, https://www.treccani.it/enciclopedia/<slug>_(Enciclopedia-dell'-Arte-Medievale) : abside (G. Binding), architettura-secoli-11-12, cattedrale, chartres, amiens, peterborough, ely, londra, costantinopoli, candelabro, icona, abbazia-di-corvey, nesebar, marburgo, liegi, abbazia-di-fontenay
- EAA: Enciclopedia dell'Arte Antica on treccani.it: ravenna, cupola, kantharos
- Eco: Storia della civiltà europea a cura di Umberto Eco, on treccani.it, https://www.treccani.it/enciclopedia/<slug>_(Storia-della-civiltà-europea-a-cura-di-Umberto-Eco) : gli-spazi-architettonici-genesi-e-sviluppo-dei-nuovi-spazi-sacri-dell-europa-cristiana ("Spazi sacri"), la-francia-delle-cattedrali-sens-laon-parigi, l-inghilterra, l-architettura-gotica-in-italia, la-germania-hildesheim-colonia-spira, lo-spazio-sacro-dell-ortodossia, mosaici-affreschi-vetrate
- DBI: Dizionario Biografico degli Italiani, "Niccolò di Giovanni Fiorentino" (2013), https://www.treccani.it/enciclopedia/niccolo-di-giovanni-fiorentino_(Dizionario-Biografico)
- OGMR: Ordinamento generale del Messale Romano (Italian, Vatican), https://www.vatican.va/roman_curia/congregations/ccdds/documents/rc_con_ccdds_doc_20030317_ordinamento-messale_it.html
- MQ: Paul VI, Ministeria quaedam (1972), Italian, https://www.vatican.va/content/paul-vi/it/motu_proprio/documents/hf_p-vi_motu-proprio_19720815_ministeria-quaedam.html

- RDK: Reallexikon zur Deutschen Kunstgeschichte, "Empore" (German; local copy `library/de/rdk/Empore.txt`), used for row 100 only

Local library: `library/INDEX.md`, `FOUND.md` and `FOUND2.md` list no Italian-language reference work (the Italian items are English or German studies of Italian buildings), so nothing was taken from it for this glossary.

Not usable or not found: TV has no headword page for rosone, synthronon, templon, westwerk, zigzag, spolia, semicupola, sedilia or "piscina" in the liturgical sense (the URLs return the portal home page, or the entry has other senses only). The ICCD thesauri were not opened. Two web searches (liturgical piscina, "capriata a forbice") returned no Italian reference source. No site showed a bot check.

## Summary table

| # | English | Recommended Italian | Confidence |
|---|---|---|---|
| 1 | nave | navata centrale | high |
| 2 | aisle | navata laterale | high |
| 3 | apse | abside | high |
| 4 | half dome (of apse), conch | semicupola; catino (absidale) | high |
| 5 | transept | transetto | high |
| 6 | crossing | crociera | high |
| 7 | clerestory | cleristorio (also claristorio) | high |
| 8 | triforium | triforio | high |
| 9 | gallery over the aisles | matroneo | high |
| 10 | westwork | Westwerk | medium |
| 11 | barrel vault | volta a botte | high |
| 12 | groin vault | volta a crociera | high |
| 13 | rib vault, quadripartite | volta a crociera costolonata, volta costolonata (a costoloni); quadripartita | high / medium |
| 14 | ribs | costoloni | high |
| 15 | sail vault | volta a vela | high |
| 16 | cloister vault (Florence dome) | volta a padiglione | high |
| 17 | round arch | arco a tutto sesto | high |
| 18 | pointed arch | arco acuto (a sesto acuto) | high |
| 19 | horseshoe arch | arco a ferro di cavallo | medium |
| 20 | flying buttress | arco rampante | high |
| 21 | buttress | contrafforte | high |
| 22 | compound pier | pilastro polistilo (pilastro a fascio) | high |
| 23 | shafts (of a compound pier) | semicolonne addossate, colonnine | high / medium |
| 24 | drum column | colonna a rocchi (rocchio, tamburo) | high |
| 25 | flutes | scanalature | high |
| 26 | rose window | rosone | medium |
| 27 | lancet window | finestra a lancetta (lancette); monofora ogivale | medium |
| 28 | tracery | trafori, a traforo | medium |
| 29 | mullion | colonnine (of a window) | not found |
| 30 | stained glass | vetrata | high |
| 31 | lead strips | listelli di piombo | medium |
| 32 | iron support rods | armature in ferro | not found |
| 33 | hall church | chiesa a sala (Hallenkirche) | medium |
| 34 | Lombard bands, bands of small arches | archetti pensili | medium |
| 35 | zigzag / chevron moulding | modanature a zig-zag (a chevron) | medium / low |
| 36 | tie beam | catena | high |
| 37 | truss, king post | capriata, monaco | high |
| 38 | scissor truss | capriata a forbice | not found |
| 39 | gabled roof | tetto a due spioventi | high |
| 40 | atrium | atrio; quadriportico | high |
| 41 | narthex | nartece | high |
| 42 | cantharus | cantharus | medium |
| 43 | ambo | ambone | high |
| 44 | ciborium | ciborio | high |
| 45 | confessio | confessione | high |
| 46 | synthronon, priests' bench | synthronon; sedili (subselli) dei presbiteri | medium |
| 47 | cathedra | cattedra | high |
| 48 | baptistery | battistero | high |
| 49 | font | fonte battesimale | high |
| 50 | chancel barrier | recinzione presbiteriale; cancelli | medium |
| 51 | plutei (screen slabs) | plutei | high |
| 52 | transenna | transenna | high |
| 53 | singers' area | spazio dei cantori (schola cantorum) | medium |
| 54 | sanctuary | presbiterio (Byzantine: bema) | high |
| 55 | choir | coro | high |
| 56 | crypt | cripta | high |
| 57 | ambulatory | deambulatorio | high |
| 58 | jubé / rood screen / pulpitum / Lettner | tramezzo; jubé; pontile | high |
| 59 | rood | croce trionfale | medium |
| 60 | choir stalls | stalli del coro | high |
| 61 | misericord | misericordia | high |
| 62 | sedilia | sedilia | medium |
| 63 | piscina | piscina | not found |
| 64 | pulpit | pulpito | high |
| 65 | corbel / console | mensola | high |
| 66 | lectern (not used in it.js) | leggio | high |
| 67 | retable (not used in it.js) | pala d'altare; retablo (Spain) | high |
| 68 | frontal (not used in it.js) | paliotto | high |
| 69 | reader / lector | lettore | high |
| 70 | deacon | diacono | high |
| 71 | subdeacon | suddiacono | high |
| 72 | Gospel book | evangeliario | high |
| 73 | templon | templon | medium |
| 74 | iconostasis | iconostasi | high |
| 75 | bema | bema | high |
| 76 | naos | naos | medium |
| 77 | cross-in-square | croce greca inscritta | medium |
| 78 | proskynetaria | proskynetaria | low (meaning differs) |
| 79 | polycandelon | polykandelon (pl. polykándela) | medium |
| 80 | pendentive | pennacchio | high |
| 81 | drum (of a dome) | tamburo | high |
| 82 | lantern | lanterna | high |
| 83 | entablature | trabeazione | high |
| 84 | entablature block (Brunelleschi) | pulvino | medium |
| 85 | pediment | frontone | high |
| 86 | tympanum | timpano | high |
| 87 | volute | voluta | high |
| 88 | oculus | oculo | high |
| 89 | pilaster | parasta (lesena) | high |
| 90 | coffers, coffered ceiling / vault | cassettoni (lacunari); soffitto a cassettoni; volta a cassettoni | high |
| 91 | triumphal arch | arco trionfale | medium |
| 92 | spolia | colonne (materiali) di spoglio; reimpiego | medium |
| 93 | centering | centina | high |
| 94 | archivolt | archivolto | high |
| 95 | balusters (not used in it.js) | balaustri | high |
| 96 | tabernacle | tabernacolo | high |
| 97 | lavabo | lavabo | high |
| 98 | Mudéjar | mudéjar | high |
| 99 | Mass / communion vessels | vasi sacri | high |
| 100 | small box-like galleries over chapel arches (Il Gesù) | coretto, coretti | medium |

## Terms

### 1-2. Nave, aisle

- Recommended: **navata centrale**, **navata laterale** (plural navate laterali).
- TV, `navata`: "n. laterali , n. destra , n. sinistra ; n. centrale". Same entry: "chiesa a una n., a tre n.". Confidence: high.

### 3-4. Apse, half dome, conch

- Recommended: **abside**; for the half dome **semicupola** or **catino (absidale)**.
- TV, `abside1`: "coperta da una calotta semisferica ( catino )". Confidence: high.
- EAM, abside: "spazio semicircolare, coperto da semicupola". Medium.
- EAA, ravenna: "nel catino dell'abside, Cristo in trono". Medium.
- it.js uses "semicupola" in running text and "catino" in the Byzantine label "Mosaico absidale (catino)" for "Conch".

### 5-6. Transept, crossing

- Recommended: **transetto**; the crossing **crociera**.
- TV, `transetto1`: "La navata trasversale che, nelle chiese a croce latina". The same entry calls the central space "chiamato crociera". High.
- TV, `crociera1`, sense 2a: "l'incrocio fra i due bracci della croce". High.

### 7. Clerestory

- Recommended: **cleristorio** (variant claristorio).
- TV, `cleristorio`: "termine che tende a sostituire la tradizionale espressione parete finestrata". High.
- EAM, peterborough: "alzato a tre piani costituito da arcate, gallerie e cleristorio". Medium.

### 8. Triforium

- Recommended: **triforio**.
- TV, `triforio`: "Galleria posta al disopra delle navate laterali (corrispondenti all'antico matroneo)". High.

### 9. Gallery over the aisles

- Recommended: **matroneo**.
- TV, `matroneo`: "Loggiato interno, tipico delle basiliche paleocristiane". High.
- EAM, architettura secoli 11-12: "le semibotti dei matronei" (used in it.js for Conques). Medium.

### 10. Westwork

- Recommended: **Westwerk** (German word, capitalised, plural Westwerke).
- Eco, Spazi sacri: "I Westwerke sono imponenti corpi di fabbrica su più livelli". Medium (running text).
- EAM, abbazia di Corvey: "prima dell'edificazione del Westwerk, iniziato nell'873". Medium.

### 11-14. Barrel, groin and rib vault; ribs

- Recommended: **volta a botte**, **volta a crociera**, **volta a crociera costolonata** (short: volta costolonata), **quadripartita**; ribs **costoloni**.
- TV, `volta2`: "volta a botte , derivata direttamente dall'arco". High.
- TV, `volta2`: "v. a crociera , costituita dalla intersezione di due volte a botte". High.
- TV, `volta2`: "si distinguono le v. a costoloni , a nervature , a cassettoni". High.
- EAM, cattedrale: "dell'arco acuto, della volta a crociera costolonata, dell'arco rampante". Medium.
- EAM, cattedrale: "le volte quadripartite ricadono su brevi tratti di membrature". Medium.
- TE, filippo-brunelleschi: "rafforzata da 24 costoloni in pietra". Medium.

### 15. Sail vault

- Recommended: **volta a vela**.
- TV, `volta2`: "v. a vela , porzione di superficie sferica". High.

### 16. Cloister vault (octagonal, Florence dome)

- Recommended: **volta a padiglione** (it.js: "volta a padiglione a otto spicchi").
- TV, `volta2`: "v. a padiglione , formata da tanti fusi o spicchi". High.
- TV, `cupola`: "volta a padiglione su pianta poligonale regolare". High.

### 17-19. Round, pointed and horseshoe arch

- Recommended: **arco a tutto sesto**, **arco acuto** (a sesto acuto), **arco a ferro di cavallo**.
- TV, `arco`: "a . a tutto sesto (o a pieno centro ), quando il profilo è una semicirconferenza". High.
- TV, `arco`: "a . ( a sesto ) acuto (o, meno propriam., ogivale )". High.
- Horseshoe: not in TV `arco`. TE, portogallo: "caratterizzate dal tipico arco a ferro di cavallo". EI, moschea: "anche l'arco a ferro di cavallo introdotto in età ommayyade". Medium.

### 20-21. Flying buttress, buttress

- Recommended: **arco rampante**, **contrafforte**.
- TV, `rampante`: "arco r . (o arco a collo d'oca ), arco con le imposte ad altezza diversa". High.
- Eco, Francia delle cattedrali: "dell'arco acuto, della volta ogivale e dell'arco rampante". Medium.
- TV, `contrafforte`: "Elemento verticale sporgente in muratura, destinato a rafforzare una struttura". High.

### 22-23. Compound pier, shafts

- Recommended: **pilastro polistilo** (label), also **pilastro a fascio**; shafts **semicolonne addossate** (or colonnine).
- TV, `polistilo`: "nucleo centrale al quale si addossano semicolonne o lesene". High.
- Eco, L'Inghilterra: "i pilastri a fascio assumono articolazioni di grande complessità". Medium.
- EAM, chartres: "il pilastro a cui si appoggiano quattro colonnine". Medium.

### 24-25. Drum column, flutes

- Recommended: **colonna a rocchi** (a column built of drums); **scanalature**.
- TV, `tamburo`, sense 3a: "blocchi che costituiscono il fusto delle colonne non monolitiche" ... "detto anche rocchio". High.
- TV, `scanalatura`: "solco di sezione curvilinea ... che si sviluppa verticalmente" (shortened). High.

### 26. Rose window

- Recommended: **rosone**. No TV headword page could be opened.
- EAM, chartres: "con l'aggiunta di un grande rosone". EAM, amiens: "fino al livello del rosone". Medium.

### 27. Lancet window

- Recommended: **finestra a lancetta** (plural lancette); also **monofora ogivale**. TV `lancetta` has no architectural sense.
- EAM, cattedrale: "due lancette di uguale altezza, sormontate da un grande oculo". Medium.
- EAM, chartres: "formata da due monofore ogivali sormontate da un rosone". Medium.

### 28-29. Tracery, mullion

- Recommended: **trafori** (a traforo). For mullions no term was found; it.js uses **colonnine** for the stone bars of the rose window (unsourced).
- EAM, cattedrale: "il rosone inserito in cornice quadrata interamente a traforo". Medium.
- Note: EAM, amiens, uses the English "tracery" inside Italian text ("rosoni a tracery").

### 30-32. Stained glass, lead strips, iron rods

- Recommended: **vetrata** (plural vetrate), **listelli di piombo**; for the iron rods it.js uses **armature in ferro** (unsourced).
- TV, `vetrata`: "insieme di frammenti vitrei colorati, sagomati e commessi". High.
- Eco, Mosaici affreschi vetrate: "frammenti di vetro uniti da listelli di piombo". Medium.
- EI, arte gotica: "connessi per mezzo di strisce di piombo". Medium.

### 33. Hall church

- Recommended: **chiesa a sala**.
- EAM, cattedrale: "tipologia di chiesa 'a sala' o Hallenkirche, a tre navate di uguale altezza". Medium.

### 34. Bands of small arches (Lombard bands)

- Recommended: **archetti pensili** (it.js: "fasce di archetti").
- EAM, architettura secoli 11-12: "soluzioni di finitura come gli archetti pensili, in serie". Medium.
- Eco, architettura gotica in Italia: "archetti semplici di tradizione romanico-lombarda". Medium.

### 35. Zigzag / chevron moulding

- Recommended: **modanature a zig-zag**.
- EAM, peterborough: "uso sistematico di modanature a chevron riccamente scolpite". Medium (for "chevron").
- EI, colonna: "tappezzata da un disegno a zig-zag" (a Roman column, not Norman work). Low for the zigzag form.

### 36-39. Tie beam, truss, king post, scissor truss, gabled roof

- Recommended: **catena** (tie beam), **capriata**, **monaco** (king post), **tetto a due spioventi**. "capriata a forbice" (scissor truss) **not found**; it.js uses it in one wrong option.
- TV, `capriata`: "collegati orizzontalmente da un'altra trave ( catena )". The same entry names the vertical member "elemento verticale ( monaco )". High.
- TV, `catena`, sense 6: "particolare elemento, o tirante , di alcune strutture (capriate, archi, volte)". High.
- TV, `frontone`: "testata del tetto a due spioventi". High.

### 40-41. Atrium, narthex

- Recommended: **atrio** (the court with porticoes is also **quadriportico**); **nartece**.
- TV, `atrio`: "Nelle basiliche paleocristiane, il cortile a quadriportico antistante la facciata". High.
- TV, `quadriportico`: "quello del cortile che precede la basilica paleocristiana". High.
- TV, `nartece`: "parte della basilica paleocristiana e bizantina riservata ai catecumeni". High.

### 42. Cantharus

- Recommended: **cantharus** (Latin, as in EI). TV `kantharos` and `cantaro` are the Greek vessel, not the fountain.
- EI, atrio: "Una fontana ( cantharus ) collocata nel mezzo e destinata alle abluzioni". Medium.

### 43-45. Ambo, ciborium, confessio

- Recommended: **ambone**, **ciborio**, **confessione**.
- TV, `ambone`: "Tribuna, rialzata di alcuni gradini, con parapetto". High.
- OGMR 58: "le letture si proclamano sempre dall'ambone". High (official).
- TV, `ciborio`: "copertura di varia foggia sostenuta da quattro colonne". High.
- TV, `confessione`: paraphrase: the place of a martyr's relics within or under the altar, sometimes visible "attraverso una piccola apertura". High.
- TE, cripta: "un vano sotto l' altare (confessione". Medium.

### 46. Synthronon, priests' bench

- Recommended: **synthronon** (EAM: sýnthronon) for the stepped clergy bench; in running text "i sedili dei presbiteri".
- EAM, costantinopoli: "con l'inserzione di un sýnthronon in una delle nicchie". Medium.
- EAM, abside: "la cattedra episcopale e dei subselli per i presbiteri". Medium.
- TV, `bema`, sense 2b: "il banco che gira lungo la curva dell'abside". High for "bema" in that sense, not used in it.js to avoid confusion with the Byzantine sanctuary (2c).
- TV, `subsellio` gives only the Roman sense (a four-legged seat), so "subsellio" is not used as the label.

### 47-49. Cathedra, baptistery, font

- Recommended: **cattedra**, **battistero**, **fonte battesimale**.
- TV, `cattedra`, sense 3: "Seggio ... su cui siedono il pontefice o i vescovi". High.
- TV, `battistero`: "Edificio sacro annesso a una cattedrale ... contenente il fonte battesimale". High.

### 50-53. Chancel barrier, plutei, transenna, singers' area

- Recommended: **recinzione presbiteriale**; **plutei** (solid slabs); **transenna** (pierced slab or grille); **spazio dei cantori**.
- EAM, candelabro: "dell'ambone e della recinzione presbiteriale". Medium.
- EAM, abside: "i cancelli (recinzioni del coro)". Medium. (it.js keeps "in latino cancelli".)
- TV, `pluteo`: "facente parte delle recinzioni ... o delimitano il presbiterio" (shortened); it differs from the transenna "per essere massiccio e non ... traforato". High.
- TV, `transenna`: "chiusura o riparo, per lo più fissi e a forma di intreccio, per finestre". High.
- EAM, cattedrale: "il celebrante, attorniato dalla schola cantorum". Medium. it.js translates "the singers' area" literally as "lo spazio dei cantori".

### 54-57. Sanctuary, choir, crypt, ambulatory

- Recommended: **presbiterio** (for "sanctuary" in every period; the Byzantine bema is also a presbiterio), **coro**, **cripta**, **deambulatorio**.
- TV, `presbiterio`: "Parte della basilica cristiana riservata al vescovo e al clero". High.
- TV, `bema`, sense 2c: "Il presbiterio, con la relativa abside, della chiesa bizantina". High.
- TV, `coro1`, sense 5: "Parte delle chiese cristiane, situata nella zona terminale della navata centrale". High.
- TV, `cripta`: "complesso di vani che si sviluppa nella zona sotterranea di una chiesa". High.
- TV, `deambulatorio`: "il prolungamento delle navate laterali, che fiancheggia ... lo sviluppo del coro". High.
- Note: Italian "santuario" usually means a pilgrimage shrine, so it is avoided.

### 58. Jubé, rood screen, pulpitum, Lettner

- Recommended: **tramezzo** (the Italian word, and the label); jubé and Lettner kept as foreign names; **pontile** for the Italian screen-platform type.
- TV, `tramezzo2`: "Nell'architettura religiosa, termine equivalente del fr. jubé". High.
- TE, jube: "in Italia lo schema del j. può esser avvicinato al 'pontile'". High.
- EAM, cattedrale: "sulla fronte del pontile o del jubé". Medium.
- The loft of the screen: it.js says **tribuna** (unsourced in this sense, but TV `ambone` defines an ambo as a "Tribuna").

### 59. Rood

- Recommended: **croce trionfale** (with "grande crocifisso" as the gloss given by en.js).
- EAM, marburgo: "sosteneva la croce trionfale (mancante dal 1607) con le due figure dei dolenti". Medium.
- "Rood beam" (a wrong option in byzantine.templon): it.js "trave della croce trionfale", unsourced.

### 60-61. Choir stalls, misericord

- Recommended: **stalli del coro**, **misericordia**.
- TV, `stallo1`: "Ampio sedile di legno, per lo più dotato di braccioli e spalliera". High.
- TV, `misericordia`, sense 4: "Nei sedili degli stalli del coro di stile gotico ... piccola mensola". High.

### 62-63. Sedilia, piscina

- Recommended: **sedilia** (Latin plural, used in Italian art-historical text); **piscina** kept from the English and Latin.
- EAM, ely: "al di sopra dei sedilia, si conserva ancora il ciclo di rilievi". EAM, londra: "la pittura dei sedilia nel coro dell'abbazia". Medium.
- Piscina: **not found / unsourced**. TV `piscina` has only the ancient basin and the swimming-pool senses; TE `sacrario` has no such sense. it.js uses "piscina" with the gloss en.js already gives (a shallow basin for washing the vessels).

### 64-65. Pulpit, corbel

- Recommended: **pulpito**, **mensola** (plural mensole).
- TV, `pulpito`, sense 2: "elemento architettonico destinato ... alla predicazione, simile all'ambone". High.
- TV, `mensola`: "membro architettonico ... che serve di sostegno a strutture sovrastanti". High.

### 66-68. Lectern, retable, frontal (not used in it.js; listed because the brief names them)

- **leggio**: TV, `leggio`: "Mobile di legno o di metallo ... destinato a sostenere ... un libro aperto" (shortened). High.
- **pala d'altare**: TV, `pala1`, sense 5: "Pala d'altare (o assol. pala ), tavola o tela rettangolare". High. **retablo** is the Spanish form (TV headword, Spanish art). High.
- **paliotto**: TV, `paliotto`: "Rivestimento che copre la faccia anteriore dell'altare". High.

### 69-72. Reader, deacon, subdeacon, Gospel book

- Recommended: **lettore**, **diacono**, **suddiacono**, **evangeliario**.
- TV, `lettore`, sense 2: "il chierico che aveva ricevuto l'ordine del lettorato". High.
- TV, `diacono`: "ministro sacro che ha ricevuto il diaconato". High.
- TV, `suddiacono`: "aveva l'ufficio di coadiuvare il diacono o il sacerdote all'altare". High.
- MQ: "gli ordini minori e il suddiaconato nella Chiesa latina". High (official).
- TV, `evangeliario`: "Libro liturgico, contenente i brani del Vangelo". OGMR also uses "l'Evangeliario". High.

### 73-77. Templon, iconostasis, bema, naos, cross-in-square

- Recommended: **templon**, **iconostasi**, **bema**, **naos**, **croce greca inscritta** (quincunx kept in brackets as in en.js).
- Eco, Spazio sacro dell'ortodossia: "declamate alla porta del templon". Medium.
- TV, `iconostasi`: "costituita da un muro pieno, interamente dipinto con immagini sacre". High.
- TV, `bema`, sense 2c (see 54). High.
- Eco, Spazio sacro dell'ortodossia: "ai fedeli disposti nello spazio del naos". Medium.
- Eco, Spazio sacro dell'ortodossia: "il modello della chiesa a croce greca inscritta, detto anche a quattro colonne". Medium.
- EAM, costantinopoli: "con pianta a croce greca inscritta e tre absidi". Medium.

### 78. Proskynetaria

- Kept as **proskynetaria**. Low, and the meaning differs: EAM, icona, uses proskynetárion for a stand, "sostegno destinato all'esposizione della sola i. corrispondente alla festa". EAM, candelabro, has "grandi icone collocate ai lati del bema". No Italian source opened names the framed pier icons; it.js follows the en.js definition.

### 79. Polycandelon

- Recommended: **polykandelon** (EAM transliteration, plural polykándela). Label: "Corona di lampade (polykandelon)"; "corona di lampade" is unsourced.
- EAM, candelabro: "candelieri d'oro massiccio in forma di corone (polykándela)". Medium.

### 80-82. Pendentive, drum, lantern

- Recommended: **pennacchio**, **tamburo**, **lanterna**.
- TV, `pennacchio`: "pennacchi a triangolo sferico, ottenuti con la stessa tecnica ... di una volta a vela" (shortened). High.
- TV, `tamburo`, sense 3b: "Nelle coperture a cupola, struttura verticale su cui si imposta la calotta". High.
- TV, `lanterna`, sense 4: "elemento terminale di molte cupole". High.

### 83-84. Entablature, entablature block

- Recommended: **trabeazione**; for Brunelleschi's block above the capital **pulvino** (it.js glosses it as "un breve tratto di trabeazione").
- TV, `trabeazione`: "architrave portante, fregio ornamentale, cornice di protezione". High.
- TE, pulvino: "Elemento architettonico sovrapposto al capitello" ... "come grosso spessore di cornici". High for the word.
- EI, chiesa, on Brunelleschi: "i pulvini rimessi in onore". Medium for Brunelleschi.
- Review note: TV, `pulvino`, calls it an "Elemento tipico dell'architettura bizantina", so the word needs the gloss it.js gives. Italian handbooks also call Brunelleschi's block "dado brunelleschiano"; that name was **not found** in a reference work opened (TV `dado` and TE filippo-brunelleschi do not have it), so it is not used. Open for an art historian.

### 85-86. Pediment, tympanum

- Recommended: **frontone** (pediment); **timpano** (tympanum).
- TV, `frontone`: "Coronamento architettonico a forma di triangolo". High.
- TV, `timpano`, sense 4: "la parete triangolare compresa tra le cornici inclinate" of the frontone, and also the part above the crowning cornice of facades. High.
- Ambiguity: in Italian "timpano" can name the triangular field of a pediment and, loosely, the pediment of a facade. In the quiz renaissance.pediment the wrong option "A tympanum" is rendered "Il timpano di un portale" (the field over a doorway, EAM chartres: "zona superiore del timpano dell'Infanzia"), so that only "Un frontone" fits the crowning gable.

### 87-88. Volute, oculus

- Recommended: **voluta**, **oculo**.
- TV, `voluta`: "motivo ornamentale (detto anche riccio ) costituito da una spirale". High.
- TV, `oculo`: "apertura o, più raram., finestra di forma circolare". High.

### 89. Pilaster

- Recommended: **parasta** (plural paraste) for classical pilasters with base and capital; **lesena** for the flat strips of Romanesque walls.
- TV, `parasta`: "usato soprattutto nello stile rinascimentale per riprodurre ... gli ordini architettonici classici". High.
- TV, `lesena`: "Risalto verticale di una parete muraria, ripetuto in genere ritmicamente". High.
- Coupled pilasters: **paraste binate** (the adjective is ordinary Italian; not separately sourced).

### 90. Coffers

- Recommended: **cassettoni** (also lacunari): **soffitto a cassettoni**, **volta a botte a cassettoni**.
- TV, `cassettone`, sense 2: "riquadri geometrici ricavati nei soffitti piani e nelle volte". High.
- TE, cassettone: "scomparti geometrici cavi (detti anche lacunari )". High.

### 91. Triumphal arch

- Recommended: **arco trionfale**.
- EAM, abside: "sia di arco trionfale, sia, in genere, di volta". Medium.
- EI, matroneo: "e un arco trionfale sostenuto da due colonne". Medium.

### 92. Spolia

- Recommended: **colonne di spoglio** (label "Colonna di spoglio"); Latin "spolia" kept once in brackets.
- EI, colonna: "accanto alle colonne di spoglio vengono". Medium.
- EAM, cattedrale: "realizzata con materiali classici di spoglio". Medium.

### 93-94. Centering, archivolt

- Recommended: **centina** (it.js: "senza centine"), **archivolto**.
- TV, `centina`: "Struttura provvisoria di legname ... che serve per sostenere gli archi e le volte". High.
- EI, cupola: "facilitata la costruzione senza centine". Medium.
- TV, `archivolto`: "fascia generalmente concentrica alla linea d'intradosso d'un arco". High.

### 95-98. Balusters (not used in it.js), tabernacle, lavabo, Mudéjar

- **balaustri**: TV, `balaustro`: "Elemento architettonico a forma di piccola colonna". High.
- **tabernacolo**: TV, `tabernacolo`, sense 1c: "l'edicola chiusa ... in cui si conserva l'Eucaristia". High.
- **lavabo** (plural lavabi): TV, `lavabo`, sense 2a: "Piccolo acquaio nelle sagrestie, dove i sacerdoti si lavano le mani". High.
- **mudéjar** (invariable adjective in it.js: "gotico mudéjar"): TV, `mudejar`: "relativo alle applicazioni, soprattutto architettoniche, di quest'arte: architettura m .". High.

### 99. Mass vessels, communion vessels (added in review)

- Recommended: **vasi sacri** (it.js: "i vasi sacri della messa", "i vasi sacri della comunione").
- OGMR 98: "preparare l'altare e i vasi sacri". OGMR, chapter VI, section III is headed "I vasi sacri". High (official).

### 100. Coretti (added in the 2026-12-07 review)

- Recommended: **coretto**, pl. **coretti** (it.js, baroque.gallery: "piccoli coretti a forma di palco").
- RDK, Empore: "das in Italien ausgebildete Motiv der „coretti“" (small galleries in Baroque churches, with Bologna, San Pietro, as the example). Medium: a German reference work quoting the Italian word, not an Italian headword.

## Other choices in it.js (names, not terms)

- Santa Sofia, Sant'Irene, l'antica San Pietro, San Paolo fuori le Mura, il Laterano: the usual Italian names (EAM, costantinopoli: "timpano nord della Santa Sofia").
- Spira for Speyer (TE `spira`; Eco: "la-germania-hildesheim-colonia-spira"), Bamberga, Danzica, Worms, Durham, Saint-Denis, Chartres kept.
- Abate Suger (EAM, cattedrale: "dall'abate Suger").
- Basilica Eufrasiana di Parenzo (EAM, abside: "basilica Eufrasiana di Parenzo"); it.js gives "Parenzo (Poreč)".
- Giorgio da Sebenico (TE, croazia: "nelle realizzazioni di Giorgio da Sebenico a Spalato") and Niccolò di Giovanni Fiorentino (DBI headword); it.js adds the Croatian names in brackets, as for Sebenico (Šibenik), Pola (Pula) and Traù (Trogir).
- Palladio's book under its Italian title, I quattro libri dell'architettura.

## Counts

Summary table rows (100), counted by the first confidence given in the row:

- High: 72.
- Medium: 23.
- Low: 1 (proskynetaria; the Italian source uses the word for something else).
- Not found / unsourced: 4 (rows 29 mullion, 32 iron support rods, 38 scissor truss, 63 piscina). Also unsourced, though inside sourced rows: "corona di lampade" (79), "trave della croce trionfale" (59), "tribuna" for the screen loft (58), "paraste binate" (89).

## Review log

- 2026-12-05, Claude Fable 5.2 (independent review of the translation): re-fetched 22 of the cited pages and found each quote or paraphrase in the page text: TV cleristorio, matroneo, polistilo, rampante, tramezzo2, misericordia, frontone, timpano, parasta, lesena, volta2 (a padiglione, a vela, a costoloni), presbiterio, confessione, deambulatorio, bema (2b, 2c); TE pulvino, filippo-brunelleschi (24 costoloni); EI atrio (cantharus), chiesa (pulvini, in the Brunelleschi passage); EAM marburgo (croce trionfale), ely (sedilia); OGMR 58 (ambone). No entry had to be downgraded. Added: row 99 (vasi sacri, OGMR) and the note on "dado brunelleschiano" under 84. TV `timpano` sense 4 confirms that the word also covers the part above the crowning cornice of Renaissance facades, so the wrong quiz option must stay qualified ("Il timpano di un portale"). No site showed a bot check.
- 2026-12-07, Claude Fable 5.2 (review of the text added to it.js on 2026-12-06 and 2026-12-07): the local library was searched for the terms the it.js header lists as unsourced (tornavoce, coretto, torrette scalari, intreccio a tre capi, corona di lampade, pianeta a violino, pilastri parietali, felonio, chiesa ad aula); only coretti was found (RDK, Empore), added as row 100. No web page was opened in this review, so the others stay open in the it.js header.

### Transept, crypt and ambulatory labels (2026-12-28)
Used in `it.js`, from general usage; except where an entry is named, no source was opened for them, so confidence is medium: torre della crociera (crossing tower), coro rialzato (raised choir), cappella radiale (radiating chapel), cripta a sala (hall crypt).
