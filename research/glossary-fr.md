# French church-architecture glossary (for translation)

Date: 2026-12-05

Purpose: find established French terms for the church-architecture and liturgical vocabulary used in `src/text/en.js`, each backed by a French source opened for this file, so that `src/text/fr.js` uses them consistently.

This is a glossary for translation, not a fact file. It records how French reference works name things. It makes no claims about the history of any building, and nothing here is cited from `src/text/*.js` as a fact. It has no `status:` line and is not part of the research approval workflow.

How sources were read: dictionary pages were fetched as text and searched for the term; the library texts (OCR of 19th-century books, so spelling of the scan is sometimes damaged) were searched with regular expressions. Quotes are at most 12 words and copied from the fetched text (OCR errors silently corrected only where obvious, such as a broken hyphen); where the text is only paraphrased this is said. Confidence: high = headword or definition in a reference work or official terminology (TLFi, Larousse, the Ministry of Culture thesaurus, a headword in Viollet-le-Duc's dictionary); medium = academic text or a non-headword use (Enlart's manual, Persée articles, running text in Viollet-le-Duc); low = Wikipedia or one loose use.

## Sources opened (short names used below)

- TLFi: Trésor de la langue française informatisé, on the CNRTL portal, https://www.cnrtl.fr/definition/<word> (one page per word; the TLFi section of each page was read).
- Thésaurus objets: Ministère de la Culture, Inventaire général, *Thésaurus de la désignation des objets mobiliers*, Documents & Méthodes 8, 2014, CC BY-SA, https://culture.gouv.fr/content/download/100231/file/thesaurus_objets_mobiliers_2014%281%29.pdf (PDF read as text; "EM" = use the preferred term, "EP" = used for, "TG" = broader term).
- Thésaurus architecture: Ministère de la Culture, *Thésaurus de la désignation des œuvres architecturales et des espaces aménagés*, 2013, https://www.culture.gouv.fr/mc/content/download/100232/file/thesaurus_architecture_2013.pdf (read; it names building types and spaces, not structural members, so it served only for a few spaces).
- Larousse: Dictionnaire de français Larousse en ligne, https://www.larousse.fr/dictionnaires/francais/halle/39010 (entry "église-halle" listed there), https://www.larousse.fr/dictionnaires/francais/voûte/82575 .
- VLD: Eugène Viollet-le-Duc, *Dictionnaire raisonné de l'architecture française du XIe au XVIe siècle*, 10 vols (1875 printing), Internet Archive OCR in `library/archive-org/viollet-le-duc-dictionnaire-tome-01.txt` to `-10.txt` (ids raisonnedelarchi01viol to raisonnedelarchi10viol). Public domain.
- Enlart: Camille Enlart, *Manuel d'archéologie française*, part 1, *Architecture religieuse*, Picard, 1902, `library/found/enlart-1902-manuel-darcheologie-francaise-1-architecture-religieuse.txt` (https://archive.org/details/p1manueldarcho01enla). Public domain.
- Lassus and VLD 1853: J.-B.-A. Lassus and E. Viollet-le-Duc, *Monographie de Notre-Dame de Paris*, 1853, `library/found2/lassus-viollet-le-duc-1853-monographie-notre-dame-de-paris.txt` (https://archive.org/details/monographie-nd-de-paris).
- Persée articles in `library/pages/` (saved by the owner): Moulin 2020, "Notes sur le massif occidental de Saint-Denis", Bulletin monumental 178, https://www.persee.fr/doc/bulmo_0007-473x_2020_num_178_3_13866 ; Henriet 1978, "Recherches sur les premiers arcs-boutants", Bulletin monumental 136, https://www.persee.fr/doc/bulmo_0007-473x_1978_num_136_4_5732 ; Erlande-Brandenburg 1977 on the Amiens west front, Bulletin monumental 135, https://www.persee.fr/doc/bulmo_0007-473x_1977_num_135_4_5630 ; Erlande-Brandenburg 2015 on Suger's works, Bulletin de la SNAF, https://www.persee.fr/doc/bsnaf_0081-1181_2015_num_2010_1_12053 .
- Brounoff 1927: N. Brounoff, "L'église à croix inscrite à cinq nefs dans l'architecture byzantine", Revue des études byzantines 26 (1927), https://www.persee.fr/doc/rebyz_1146-9447_1927_num_26_147_4623 (article page text fetched).
- Louvre: Louvre collections database, object record "polycandelon", https://collections.louvre.fr/ark:/53355/cl010048174 (French interface).
- fr.wikipedia (last resort, low): raw text of https://fr.wikipedia.org/wiki/Templon , /Transenne , /Massif_occidental , /Bande_lombarde , /Sedilia , /Église-halle .
- For the form of address only: the official site of the Saint-Denis basilica (Centre des monuments nationaux), https://www.saint-denis-basilique.fr/ (addresses visitors as "vous").

- PGMR (opened in the review, 2026-12-05): *Présentation générale du Missel romain*, French text on the Vatican site, https://www.vatican.va/roman_curia/congregations/ccdds/documents/rc_con_ccdds_doc_20030317_ordinamento-messale_fr.html (first 100,000 characters read, to no. 147).

Not usable:
- HAL (hal.science, where the Inventaire's *Système descriptif de l'architecture* is deposited, hal-02147060) answered with an Anubis "Making sure you're not a bot!" page. Not bypassed.
- OpenEdition Journals and Books (journals.openedition.org/cem/19994 on templon and proskynetaria; books.openedition.org/editionscnrs/931) answered with a bot-check page. Not bypassed; a search-engine summary of the first was seen but is not used as a source.
- The Québec Grand dictionnaire terminologique record tried (vitrinelinguistique.oqlf.gouv.qc.ca, "voûte en berceau") returned 404.
- No Vatican French liturgical text was opened by the translator: the TLFi entries for lecteur, diacre and sous-diacre were sufficient (high). The review opened it: see "Review" below and PGMR in section 53.

## Summary table

| # | English | Recommended French | Confidence |
|---|---|---|---|
| 1 | nave | nef | high |
| 2 | aisle | bas-côté (also collatéral) | high |
| 3 | apse; half dome | abside; cul-de-four (demi-coupole) | high |
| 4 | transept; crossing | transept; croisée du transept | high |
| 5 | clerestory | fenêtres hautes (claire-voie as a gloss) | medium-high |
| 6 | triforium | triforium | high |
| 7 | gallery over the aisles | tribune | high |
| 8 | westwork | massif occidental (Westwerk) | medium |
| 9 | barrel / groin / rib vault | voûte en berceau / voûte d'arêtes / voûte d'ogives | high |
| 10 | quadripartite | (voûte d'ogives) quadripartite | high |
| 11 | pointed / round / horseshoe arch | arc brisé / arc en plein cintre / arc outrepassé (en fer à cheval) | high / high / medium |
| 12 | flying buttress; its outer pier | arc-boutant; culée | high; medium |
| 13 | buttress | contrefort | high |
| 14 | compound pier; shafts | pilier composé (fasciculé); colonnettes (engagées) | medium |
| 15 | drum column | colonne en tambours (unsourced phrase; "tambours" medium) | low |
| 16 | flutes | cannelures | high |
| 17 | rose window | rose | high |
| 18 | lancet (window) | lancette, fenêtre en lancette | high |
| 19 | tracery; mullions | remplage; meneaux | high |
| 20 | stained glass | vitrail (pl. vitraux) | high |
| 21 | hall church | église-halle | high |
| 22 | Lombard bands | bandes lombardes | medium |
| 23 | zigzag / chevron (Norman) | bâtons rompus, zigzags | high |
| 24 | tie beam | tirant (entrait in a roof truss) | high |
| 25 | open timber roof; trusses | charpente apparente; fermes | medium; high |
| 26 | king-post / scissor truss | ferme à poinçon / ferme en ciseaux | not found (poinçon: high) |
| 27 | coffered ceiling / vault | plafond à caissons / voûte à caissons | high |
| 28 | atrium | atrium | high (Roman house) / medium (church) |
| 29 | narthex | narthex | high |
| 30 | cantharus | cantharus (fontaine d'ablutions) | medium |
| 31 | ambo | ambon | high |
| 32 | ciborium | ciborium (baldaquin d'autel) | high |
| 33 | confessio | confession | high |
| 34 | synthronon; priests' bench | synthronon; banc presbytéral | high; medium |
| 35 | cathedra; bishop's throne | cathèdre; trône épiscopal, siège épiscopal | high |
| 36 | baptistery | baptistère | high |
| 37 | chancel barrier | chancel; clôture de chœur | high |
| 38 | transenna | transenne (also claustra, dalle ajourée) | low |
| 39 | triumphal arch | arc triomphal | high |
| 40 | choir; sanctuary | chœur; sanctuaire | high |
| 41 | choir screen (pulpitum, jubé) | jubé; clôture de chœur | high |
| 42 | rood; rood beam | grand crucifix; poutre de gloire (tref) | high |
| 43 | choir stalls; misericord | stalles; miséricorde | high |
| 44 | sedilia | sièges des célébrants (siège de célébrant), "(sedilia)" as the Latin name | high for the thesaurus term; "sedilia" low |
| 45 | piscina | piscine (thesaurus: lavabo d'église, lavabo en niche) | high |
| 46 | baptismal font | fonts baptismaux; cuve baptismale | high |
| 47 | high altar; side altar | maître-autel; autel secondaire | high |
| 48 | Holy Cross altar | autel de la Sainte-Croix | not found |
| 49 | altar frontal | devant d'autel; antependium (textile) | high |
| 50 | retable | retable | high |
| 51 | pulpit | chaire (à prêcher) | high |
| 52 | lectern | lutrin; pupitre | high |
| 53 | reader; deacon; subdeacon | lecteur; diacre; sous-diacre | high |
| 54 | Lenten veil | voile de carême (voile du temps de la Passion) | high |
| 55 | Mass vessels; Gospel book | vases sacrés; évangéliaire | high / not checked |
| 56 | templon | templon | low |
| 57 | iconostasis | iconostase | high |
| 58 | naos; bema | naos; bêma | high; low |
| 59 | proskynetaria | proskynétaria | low (unsourced form) |
| 60 | polycandelon | polycandelon | medium |
| 61 | cross-in-square; quincunx | croix inscrite; quinconce | medium; not found |
| 62 | Greek cross; Latin cross | croix grecque; croix latine | high (TLFi quote) / not checked |
| 63 | ambulatory | déambulatoire | high |
| 64 | pendentive | pendentif | high |
| 65 | drum | tambour | high |
| 66 | lantern | lanterne | high |
| 67 | dome; inner and outer shells; ribs | coupole; calottes; nervures | high; low; high |
| 68 | cloister vault | voûte en arc de cloître | high |
| 69 | sail vault | voûte en voile (alternative: voûte en pendentifs) | not found |
| 70 | centering | cintre | medium |
| 71 | chains (in a dome) | chaînages | high (general sense) |
| 72 | entablature; entablature block | entablement; bloc d'entablement | high; not found |
| 73 | pediment; tympanum | fronton; tympan | high |
| 74 | scroll volutes (façade) | volutes; ailerons | high |
| 75 | oculus | oculus | high |
| 76 | pilaster | pilastre | high |
| 77 | archivolt | archivolte | high |
| 78 | corbel / console | console (corbeau) | high |
| 79 | balusters | balustres | high |
| 80 | tabernacle | tabernacle | high |
| 81 | lavabo | lavabo (d'église, de sacristie) | high |
| 82 | Mudéjar | mudéjar | high |
| 83 | spolia | remplois; spolia | medium |
| 84 | Early Christian; Romanesque; Gothic; Byzantine | paléochrétien; roman; gothique; byzantin | high; medium; (common) |
| 85 | bay | travée | high |

## Terms

### 1. Nave

- Recommended: **nef**.
- TLFi "nef", sense II: "Partie d'une église comprise entre le portail et le transept". High.

### 2. Aisle

- Recommended: **bas-côté**; **collatéral** as a synonym (used in Byzantine and Renaissance contexts where "aisle" means a surrounding passage, for example at Saint-Vital).
- TLFi "bas-côté": "Nef latérale d'une église, plus étroite et ordinairement moins élevée" (quoting Noël 1968). High.
- TLFi "collatéral": "Nef latérale d'une église moins élevée que la nef principale. Synon. bas-côté." High.
- Enlart uses both: galleries "appelées collatéraux ou bas-côtés". Medium.

### 3. Apse and half dome

- Recommended: **abside**; **cul-de-four** for the half dome (also "demi-coupole").
- TLFi "abside": construction "qui termine le chœur d'une église, soit par un hémicycle". High.
- TLFi "cul-de-four": "Voûte en quart de sphère". High.
- Enlart: "La demi-coupole se nomme cul de four". Medium.

### 4. Transept and crossing

- Recommended: **transept**, **bras du transept**, **croisée du transept** (or "la croisée").
- TLFi "transept": "Vaisseau transversal d'une église séparant la nef principale du chœur". High.
- TLFi "croisée", sense b: "Intersection de la nef et du transept dans une église." High.

### 5. Clerestory

- Recommended: **fenêtres hautes** (the windows and their level); "claire-voie" only as a gloss.
- Lassus and VLD 1853: "CLERESTORY. Ce mot, que nous devons ... aux archéologues anglais", which "l'on peut traduire par claire-voie". Medium (a gloss, not a definition in a dictionary).
- TLFi "claire-voie", ARCHIT. sense: "Rangées de fenêtres placées aux étages supérieurs de la nef" (quoting Adeline 1884), adding "On dit aussi clair-étage". High for the word, but TLFi's first sense of claire-voie is an open-work fence, and Enlart and VLD also use claire-voie for an openwork stone screen, so the word is ambiguous.
- "fenêtres hautes" is the usual term in the scholarly texts read: Enlart, the triforium fills the space "entre les fenêtres hautes et les arcades"; VLD (over 100 uses), Erlande-Brandenburg 1977, Mortet 1903. Medium (running text, many sources).
- Choice for fr.js: "fenêtres hautes" for the label and running text; the definition in gothic.clerestory adds "(ou claire-voie)".

### 6. Triforium

- Recommended: **triforium** (pl. triforiums).
- TLFi "triforium": the openings through which the gallery "donne sur la nef principale; p. méton., cette galerie". High.
- VLD headword "TRIFORIUM, s. m." (vol. 9). High.

### 7. Gallery over the aisles

- Recommended: **tribune**.
- TLFi "tribune": "Galerie haute située au-dessus des bas-côtés et ouvrant sur la nef". High.
- Note: TLFi gives an older sense of tribune as the apse of a Roman basilica; avoid that sense.

### 8. Westwork

- Recommended: **massif occidental**, with the German **Westwerk** in brackets on first use.
- Moulin 2020 (title): "Notes sur le massif occidental de Saint-Denis"; the article's German summary renders it "des Westwerks der Abteikirche von Saint Denis". Medium.
- fr.wikipedia "Massif occidental": "en allemand Westwerk". Low.

### 9. Barrel, groin and rib vaults

- Recommended: **voûte en berceau**, **voûte d'arêtes**, **voûte d'ogives** (also "voûte sur croisée d'ogives").
- Enlart: four kinds of vault, "la voûte en berceau, la voûte d'arêtes, la voûte d'ogives" (the fourth is the coupole). Enlart also: the groin vault "est formée de la pénétration de deux berceaux". Medium.
- Larousse "voûte" lists "Voûte d'arêtes", "Voûte en berceau ou berceau", "Voûte sur croisée d'ogives". High.
- TLFi "voûte": "Voûte en berceau ... voûte sur croisée d'ogives; voûte à caissons". High.
- TLFi "ogive": "Arc diagonal lancé d'un point d'appui à un autre sous une voûte". High.
- Warning (Enlart): "ogive" is not "arc brisé"; Enlart says 19th-century usage took "le mot ogive ... à contre-sens, pour arc brisé". fr.js uses "ogive" only for ribs.
- Web panels: "voûtain" for the thin panels between ribs (common term; not separately checked).

### 10. Quadripartite

- TLFi "quadripartite": of a rib vault, "Qui forme quatre compartiments en quartiers". High.

### 11. Pointed, round and horseshoe arch

- **arc brisé**: TLFi "brisé": "Arc brisé, arc aigu (par opposition à l'arc en plein cintre)". High.
- **arc en plein cintre**: TLFi "cintre": "Plein cintre. Courbure qui décrit un demi-cercle sans brisure". High.
- **arc outrepassé**: Enlart: "l'arc outrepassé pousse donc plus que l'arc brisé", and gives "arc surhaussé ou en fer à cheval" for the form. Medium.

### 12. Flying buttress and its outer pier

- Recommended: **arc-boutant**; **culée** for the heavy outer pier.
- TLFi "arc-boutant": "Construction en arc ... dont l'extrémité s'appuie sur un contrefort" (paraphrase of a longer definition: an arch that supports a building from outside and stops the walls spreading). High.
- Enlart: "la culée est une grosse pile remplissant la même fonction" (as a buttress). Medium.
- Henriet 1978, figure caption: "CULÉE DE L'ARC-BOUTANT DU CHŒUR". Medium.

### 13. Buttress

- Recommended: **contrefort**.
- TLFi "contrefort": "Pilier de maçonnerie servant à consolider un mur." High.
- VLD headword "CONTRE-FORT, s. m.": "un renfort de maçonnerie élevé au droit d'une charge". High.

### 14. Compound pier and shafts

- Recommended: **pilier composé**; describe it as "fasciculé" (bundled); the shafts are **colonnettes** (engagées).
- Enlart: "des colonnettes sont engagées dans les angles rentrants du pilier composé". Medium.
- VLD: "pilier cantonné de quatre colonnes" (a pier with four attached columns, a special case). High for "pilier cantonné" as a VLD term, but narrower than the English.
- VLD and Enlart: "faisceau de colonnettes" (six uses). Medium.
- TLFi "ogive", quotation: supports composed "en faisceaux de colonnes engagées autour d'un noyau central". Medium.
- "pilier fasciculé" was not found in any source opened; fr.js uses "fasciculé" only as a descriptive adjective.

### 15. Drum column

- Enlart: a shaft is sometimes "formé d'assises ... dites tambours". Medium for "tambours".
- TLFi "tambour", sense α: "Élément de pierre cylindrique qui sert à former le fût d'une colonne". High for the word.
- The phrase **colonne en tambours** (used only as a quiz distractor) was not found as a set term. Low.

### 16. Flutes

- Recommended: **cannelures**.
- TLFi "cannelure": "Sillon ... creusé longitudinalement ... autour d'une colonne". High.

### 17. Rose window

- Recommended: **rose** (also "rosace").
- VLD headword "ROSE, s. f.": the name given "aux baies circulaires qui s'ouvrent sur les parois des églises". High.
- TLFi "rose", sense β: "Grand vitrail, ensemble de vitraux". High.

### 18. Lancet window

- Recommended: **lancette**, **fenêtre en lancette**.
- TLFi "lancette", sense B: "Arc en tiers-point (surhaussé d'un vitrail)"; example "Fenêtre à lancette". High.
- Enlart: "On nomme lancette l'arc en tiers-point surhaussé." Medium. Moulin 2020: "fenêtres en lancettes". Medium.

### 19. Tracery and mullions

- **remplage**: TLFi "Armature de pierre qui, dans le style gothique, encadre ... les vitraux". High.
- **meneaux**: VLD headword "MENEAU, s. m.": "montants et compartiments de pierre qui divisent la surface d'une fenêtre". High. Enlart: the narrow uprights "se nomment dans les fenêtres meneaux". Medium.

### 20. Stained glass

- Recommended: **vitrail** (pl. vitraux).
- TLFi "vitrail": "morceaux de verre découpés et le plus souvent colorés, assemblés". High.

### 21. Hall church

- Recommended: **église-halle**.
- Larousse: "église-halle n.f. Église à plusieurs vaisseaux de même hauteur (trois ou cinq)". High.
- Not in TLFi (the "halle" entry has no church sense) and not in Enlart or VLD.

### 22. Lombard bands

- Recommended: **bandes lombardes** (with "petits arcs" or "arcatures" for the arched frieze).
- Enlart: "plates-bandes dites bandes lombardes reliées à des frises d'arcatures". Medium.
- fr.wikipedia "Bande lombarde": pilasters "reliés à leur sommet par une frise d'arcatures". Low.

### 23. Zigzag / chevron (Norman ornament)

- Recommended: **bâtons rompus** (zigzags).
- VLD headword "BATONS ROMPUS [zigzags]": a moulding "brisée que l'on rencontre fréquemment dans les arcs". VLD vol. 9: "ZIGZAG, s. m. Voyez Bâtons rompus." High.
- TLFi "zigzag", quotation: ornaments "à zig-zags" in medieval buildings. Medium.
- Enlart: archivoltes "à zigzags", which he calls a feature of Romanesque art in France. Medium.
- fr.js: "moulures en zigzag (bâtons rompus)" for Norman work; "zigzags" for the incised Durham patterns.

### 24. Tie beam

- Recommended: **tirant** (an iron or timber tie across a space); **entrait** for the tie beam of a roof truss.
- TLFi "tirant": "servant à empêcher l'écartement de pièces de charpente"; quotation on "tirants en fer" at Saint-Savin. High.
- TLFi "entrait": "Poutre horizontale d'une charpente qui forme la base de la ferme". High.
- Enlart: "les entraits ou tirants, pièces horizontales de bois ou de fer" placed under arcades and vaults (and he mentions Italy). Medium.

### 25. Open timber roof, trusses

- Recommended: **charpente apparente**; trusses **fermes** (de comble).
- VLD: "Tout le reste de l'édifice est couvert par une charpente apparente". Medium (running text, about 40 uses in VLD).
- TLFi "entrait" (above) uses "ferme de comble". High.

### 26. King-post truss, scissor truss

- TLFi "poinçon": "Pièce de charpente verticale qui reçoit les extrémités supérieures des arbalétriers" (quoting Viollet 1875). High for "poinçon".
- **ferme à poinçon** and **ferme en ciseaux** were not found as phrases in any source opened. Not found; fr.js uses them for the gloss of the open roof and a quiz distractor.

### 27. Coffered ceiling and vault

- TLFi "caisson", sense B: "Compartiment creux d'un plafond"; example "Plafond à caissons". High.
- TLFi "voûte": "voûte à caissons". High. fr.js: "voûte en berceau à caissons".
- Enlart: panels of the ceiling "qui s'appellent caissons". Medium.

### 28. Atrium

- Recommended: **atrium**.
- TLFi "atrium": defined for the Roman house (a square room "entourée de portiques"). High for the word, not the church sense.
- Enlart: a basilica "précédée d'un atrium et d'un narthex". Medium.

### 29. Narthex

- TLFi "narthex": "Portique élevé en avant de la nef, dans les anciennes basiliques". High.

### 30. Cantharus

- Recommended: **cantharus**, glossed "fontaine".
- Enlart: "une fontaine d'ablutions, dite cantharus, labrum, nympheum ou phiala", placed in the atrium. Medium.
- TLFi "canthare" is only the Greek drinking vessel ("Vase à boire"), so the French form "canthare" is avoided for the fountain.
- Thésaurus objets: "fontaine d'ablutions" (EP fontaine rituelle) exists as a heading. High for the descriptive term.

### 31. Ambo

- TLFi "ambon": "Sorte de chaire ou tribune ... placée à l'entrée du chœur des basiliques". High.
- Thésaurus objets "ambon": "Tribune fixe comportant un garde-corps et située à l'entrée du chœur". High.

### 32. Ciborium

- Recommended: **ciborium** (the thesaurus prefers "baldaquin d'autel": "ciborium EM baldaquin d'autel").
- VLD headword "CYBORIUM, s. m. (ciborium ...)": "Ce mot latin est employé en français pour désigner l'édicule". High.
- Enlart: the altar "était abrité sous un baldaquin porté sur quatre colonnes et appelé ciborium". Medium.
- Not in TLFi.

### 33. Confessio

- Recommended: **confession**.
- TLFi "confession": "Lieu où se trouvent les reliques d'un saint, la tombe d'un martyr." High.
- Enlart, chapter title: "Confession et crypte". Medium.

### 34. Synthronon and priests' bench

- **synthronon**: TLFi (under the entry SY-, quoting GDEL): "Banc circulaire à plusieurs gradins, généralement placé dans l'abside". High. Its example names Sainte-Irène at Istanbul.
- **banc presbytéral**: Enlart: "La disposition du banc presbytéral et de la chaire pontificale". Medium.

### 35. Cathedra, bishop's throne

- **cathèdre**: TLFi "Siège réservé à un évêque dans un lieu de culte". High. Thésaurus objets: "cathèdre EM trône épiscopal"; "trône épiscopal EP siège épiscopal". High.
- VLD: "le siège épiscopal était posée au fond du chœur, derrière l'autel" (OCR); VLD also "trône épiscopal". Medium.

### 36. Baptistery

- TLFi "baptistère": "Petit édifice élevé près d'une basilique ... pour l'administration du baptême". High.

### 37. Chancel barrier

- Recommended: **chancel** (the low barrier); **clôture de chœur** as the general term.
- TLFi "chancel": "Grille, balustrade à jour ... placée dans une église autour du chœur". High.
- Thésaurus objets "clôture de chœur" (EP chancel, pergula, clôture de sanctuaire). High.
- Enlart: "une clôture en forme de parapet, appelée chancel (cancellus)". Medium.
- en.js's "plutei"-type panels have no French term in the sources opened; fr.js says "panneaux" and "dalles".

### 38. Transenna

- Recommended: **transenne**, glossed "dalle de pierre ajourée".
- Not in TLFi or Larousse. fr.wikipedia "Transenne": "une plaque de pierre ajourée, parfois sculptée"; also called "claustra". Low.
- VLD and Enlart use "dalle(s) ajourée(s)" (for example windows "fermées par une armature de dalles ajourées", Enlart). Medium for the descriptive phrase.

### 39. Triumphal arch

- TLFi "triomphal": "Arc triomphal ... Grande arcade à l'entrée du chœur des basiliques chrétiennes." High.
- Enlart: a beam "jetée d'une imposte à l'autre de l'arc triomphal". Medium.
- en.js also says "the arch of triumph" once; fr.js renders it "l'arc de triomphe" there and "arc triomphal" for the name.

### 40. Choir and sanctuary

- TLFi "chœur", sense B: "Partie de l'église située en tête de la nef", where the clergy stands (paraphrase of the rest). High.
- "sanctuaire" is used throughout VLD and Enlart (over 400 hits) for the altar area. Medium.

### 41. Choir screen (pulpitum, jubé, Lettner)

- Recommended: **jubé**; **clôture de chœur** for the general class. pulpitum, Lettner and tramezzo kept as foreign names.
- TLFi "jubé": "Tribune élevée formant une sorte de galerie séparant le chœur". High.
- Thésaurus objets "jubé" (TG clôture de chœur): "Clôture monumentale séparant le chœur liturgique de la nef". High.

### 42. Rood and rood beam

- **poutre de gloire**: Thésaurus objets: "Poutre portant une croix ou un calvaire, placée transversalement et en hauteur", usually at the entrance of the choir. High.
- **tref**: Enlart: "une poutre appelée tref, ou poutre triomphale". Medium.
- "rood" itself has no single French term; fr.js says "grand crucifix" and once keeps "(roods)" for the English ones. Thésaurus objets links "crucifix" to "poutre de gloire" and "jubé" (TA). High for crucifix.

### 43. Choir stalls and misericord

- **stalles**: TLFi "sièges fixes en bois sculpté, à dossier élevé et à fond mobile". High. Thésaurus objets "stalle": a seat in the liturgical choir reserved for the clergy. High.
- **miséricorde**: VLD headword "MISÉRICORDE, s. f. Petite console disposée sous la tablette mobile des stalles". High. Thésaurus objets "stalle": a mobile seat "sous laquelle est fixée une miséricorde". High.

### 44. Sedilia

- Recommended: **sièges des célébrants** (thesaurus heading "siège de célébrant"), with "(sedilia)" once as the Latin name (review: it is Latin, not English, so fr.js no longer says "en anglais"; one quiz distractor says "Des sedilia").
- Thésaurus objets "siège de célébrant": "Placés du côté de l'Epître, ces sièges sont souvent au nombre de trois." High.
- "sedilia" occurs in no French dictionary or library text searched (not in TLFi, Larousse, VLD, Enlart). fr.wikipedia "Sedilia" uses it as a loanword. Low.

### 45. Piscina

- Recommended: **piscine**.
- TLFi "piscine", sense 4 (ARCHIT. RELIG.): "Petite cuve aménagée près de l'autel dans l'épaisseur des murs". High.
- VLD headword "PISCINE, s. f. Cuvettes pratiquées ordinairement à la gauche de l'autel". High.
- Clash: the Thésaurus objets has no "piscine" for this object; it calls the medieval wall basin "lavabo d'église" ("Vasque située près d'un autel ... purification des vases sacrés") and "lavabo en niche". Its "piscine baptismale" is the baptismal pool. fr.js keeps "piscine" (TLFi, VLD) with a short description.

### 46. Baptismal font

- **fonts baptismaux**: Thésaurus objets: "Cuve posée au-dessus du sol et servant à recevoir l'eau", for baptism. High.
- **cuve baptismale**: VLD (headword in the index) and Enlart. Medium. fr.js uses "cuve" for the tub itself.

### 47. High altar, side altar

- Thésaurus objets "autel", scope note: characterised by place "(maître-autel, autel secondaire, etc.)". High.
- VLD: "les autels secondaires de l'église abbatiale de Saint-Denis". Medium.

### 48. Holy Cross altar

- **autel de la Sainte-Croix**: not found in any source opened (no hits for "autel de la (Sainte-)Croix" in VLD, Enlart or the thesaurus). Not found; used in fr.js as a plain rendering of the dedication.

### 49. Altar frontal

- Thésaurus objets: "devant d'autel" (hard materials) and "antependium" (the name given "au devant d'autel lorsque ce dernier est dans un matériau souple"), both under "parement d'autel". High. Not used in the current en.js.

### 50. Retable

- TLFi "retable": "Panneau ou ensemble de panneaux ... placé verticalement derrière l'autel". High. Thésaurus objets "retable". High. Not used in the current en.js.

### 51. Pulpit

- Thésaurus objets "chaire à prêcher": "Tribune enclose par un garde-corps et destinée aux clercs pour la prédication." High. VLD headword "CHAIRE A PRÊCHER". High.
- Note: VLD's headword "CHAIRE, s. f." is "Siège épiscopal (cathedra)" (translator's reading; not confirmed in the review: the OCR search found no such headword line, so treat as unconfirmed). Enlart has "la chaire pontificale" for the bishop's seat (confirmed). fr.js uses "chaire" for the pulpit only where the context is preaching.

### 52. Lectern

- TLFi "lutrin": "Pupitre élevé ... servant dans les églises à supporter les livres de chant". High.
- Thésaurus objets "lutrin" (EP pupitre liturgique). High. en.js's "a desk in front" of choir stalls: "pupitre" (TLFi "pupitre"). High.

### 53. Reader, deacon, subdeacon

- TLFi "lecteur", LITURG. ROMAINE: "Clerc ayant reçu le lectorat, qui a pour fonction de lire". High.
- TLFi "diacre". High.
- TLFi "sous-diacre": "Avant le Concile Vatican II, clerc ayant reçu l'ordre du sous-diaconat." High.
- PGMR (review): no. 99 "Le lecteur est institué pour proclamer les lectures"; no. 94 "le diacre, en vertu de l'ordination sacrée, occupe la première place"; no. 58 the readings "sont toujours proclamées de l'ambon". High. "sous-diacre" does not occur in the part read (the order no longer exists in the current rite), so it rests on TLFi alone.

### 54. Lenten veil

- Thésaurus objets: "voile de carême EM voile du temps de la Passion", which covers "les croix, les statues et les tableaux" during Passiontide. High. fr.js says "voilé ... pendant le carême".

### 55. Mass vessels, Gospel book

- "vases sacrés": Thésaurus objets, "lavabo d'église": "purification des vases sacrés". High.
- "évangéliaire": TLFi page fetched; not checked further. PGMR (review) no. 120: the reader "peut porter l'Evangéliaire"; no. 98 "préparer l'autel et les vases sacrés". High.

### 56. Templon

- Recommended: **templon**.
- fr.wikipedia "Templon": "une cloison de pierre ou de bois séparant le bêma" from the naos. Low.
- Not in TLFi or the thesaurus; the OpenEdition article that uses it could not be opened (bot check).

### 57. Iconostasis

- TLFi "iconostase": "Cloison à trois portes décorée d'icônes fermant le chœur". High. Thésaurus objets "iconostase". High.

### 58. Naos, bema

- TLFi "naos", sense B: "Partie centrale d'une église byzantine, où se tiennent les fidèles". High. Brounoff 1927 also uses "naos". Medium.
- **bêma**: only in fr.wikipedia "Templon" (above). Low; not in TLFi.

### 59. Proskynetaria

- The form "proskynetarion" occurs only once in fr.wikipedia "Templon". No dictionary or scholarly French text opened. fr.js uses the Greek plural "proskynétaria". Low (form unsourced).

### 60. Polycandelon

- Louvre, object record: "Dénomination : polycandelon" (Département des Arts de Byzance). Medium (official museum designation, one record).

### 61. Cross-in-square

- Recommended: **croix inscrite** ("plan en croix inscrite").
- Brounoff 1927, title: "L'église à croix inscrite à cinq nefs dans l'architecture byzantine". Medium.
- "quinconce" for "quincunx" was not checked in a source. Not found.

### 62. Greek cross

- TLFi "narthex", quotation (Mérimée): the architects gave their plan "la forme d'une croix grecque". Medium. "croix latine" was not checked.

### 63. Ambulatory

- TLFi "déambulatoire", ARCHIT. RELIG.: "Nef latérale qui tourne autour du chœur". High.

### 64. Pendentive

- TLFi "pendentif": "Construction en triangle sphérique concave, entre les grands arcs soutenant une coupole". High.
- Enlart: "le pendentif ou section triangulaire de coupole". Medium.

### 65. Drum

- TLFi "tambour", sense β: "étage sur lequel repose une coupole ou un dôme". High.

### 66. Lantern

- TLFi "lanterne": "Construction généralement circulaire, munie d'ouvertures, qui surmonte un bâtiment". High.

### 67. Dome, shells, ribs

- "coupole": Enlart's fourth kind of vault (above); VLD passim. Medium-high.
- Shells: TLFi "calotte", ARCHIT.: "Partie supérieure d'une voûte sphérique peu cintrée". High for the word, but "calotte intérieure / extérieure" for a double-shell dome was not found as a phrase. Low; fr.js uses it.
- Ribs: TLFi "nervure": "Moulure saillante ... servant de charpente ou de carcasse" for a vault. High.

### 68. Cloister vault (Florence dome)

- TLFi "cloître": "Voûte en arc de cloître" (quoting Chesnel 1857). High. Larousse "voûte" lists "Voûte en arc-de-cloître". High. VLD: "voûte à base carrée (voûte en arc de cloître)". Medium.

### 69. Sail vault

- **voûte en voile**: not found in TLFi, Larousse "voûte", VLD or Enlart, and a web search gave no French source. Not found; fr.js uses it for now (renaissance.sail-vault and the San Lorenzo example).
- Review note: a web search summary showed "voûtes en voile" in a French translation of an encyclopedia article on Brunelleschi (worldhistory.org); the page itself was not opened, so this is not a source. The reviewer recalls "voûte en pendentifs" / "coupole en pendentifs" as the term of French architectural vocabulary for a vault whose pendentives and cap belong to one sphere, but could not open a source for it either. Still not found; for an art historian.

### 70. Centering

- TLFi "cintre", quotation (Viollet-le-Duc): "des cintres en charpente pour porter les arcs doubleaux". Medium. fr.js: "construite sans cintre".

### 71. Chains in a dome

- TLFi "chaînage": "Consolidation d'un mur au moyen de longrines ou de fer" (paraphrase of the rest: set in the thickness of the wall). High for the general sense; "chaînage de grès / de bois" for Brunelleschi's dome is the translator's phrase.

### 72. Entablature and entablature block

- TLFi "entablement", sense B (paraphrase of the fetched text): the part above a column or pilaster "qui comprend l'architrave, la frise et la corniche". High.
- "bloc d'entablement" (Italian pulvino or dado above the capital) was not found. Not found.

### 73. Pediment, tympanum

- TLFi "fronton": "Ornement d'architecture, de forme triangulaire ou en segment de cercle". High.
- TLFi "tympan" fetched; used for the quiz distractor. High (not quoted).

### 74. Scroll volutes on a façade

- Recommended: **volutes**, with **ailerons** as the façade term.
- TLFi "volute": "Motif d'ornementation formé d'un enroulement en spirale". High.
- TLFi "aileron" (quoting Chabat 1875): "Ailerons de portail, consoles avec enroulements qui servent à raccorder" the two superposed orders of some church portals (paraphrase of the end). High. fr.js label: "Volutes (ailerons)".

### 75. Oculus

- TLFi "oculus": "Petite ouverture de forme circulaire ménagée dans un mur" or at the top of a dome. High. Plural used in fr.js: "oculi".

### 76. Pilaster

- TLFi "pilastre": "Membre vertical formé par une saillie rectangulaire d'un mur". High.

### 77. Archivolt

- TLFi "archivolte": "Bandeau formé de moulures ... qui suit le cintre d'une arcade". High.

### 78. Corbel, console

- TLFi "console": "Partie saillante de pierre, de métal ou de bois ... qui soutient". High. TLFi "corbeau" also fetched (a projecting stone that supports a beam). High. fr.js uses "consoles" (en.js says both "corbels" and "consoles").

### 79. Balusters

- TLFi "balustre": "Colonnette de forme renflée". High. Not used in the current en.js.

### 80. Tabernacle

- TLFi "tabernacle": a locked cupboard "généralement fixé au centre de l'autel ... où sont conservées les hosties". High. Thésaurus objets "tabernacle": "Armoire ... fermant à clef ... servant à conserver la réserve eucharistique". High.

### 81. Lavabo

- Thésaurus objets: "lavabo d'église" (basin near an altar) and "lavabo de sacristie" ("Vasque placée dans la sacristie réservée aux ablutions du célébrant"). High. TLFi "lavabo" sense A is the prayer and the towel. fr.js: "lavabos".

### 82. Mudéjar

- TLFi "mudéjar", sense II (HIST. DE L'ART): the style that developed in Spain after the Reconquest, marked by Islamic art (paraphrase). High. "gothique mudéjar" as a phrase: not checked.

### 83. Spolia

- Enlart, chapter heading: "Remplois de matériaux et d'ornements". Medium. Moulin 2020 uses "spolia" in French. Medium. TLFi "remploi" has only the legal and financial senses. fr.js: label "Colonne de remploi", and "(spolia)" in the explanation as in en.js.

### 84. Period names

- "paléochrétien": TLFi: "Relatif à l'art des premiers chrétiens." High.
- "roman": "l'art roman" in VLD and Enlart (about 40 uses). Medium. (The TLFi page fetched for "roman" showed the noun "novel".)
- "gothique", "byzantin": "architecture byzantine" in VLD and Enlart. Medium. Standard.

### 85. Bay

- VLD headword "TRAVÉE, s. f.": a word for "toute ordonnance entre les points d'appui principaux". High.

## Choices and clashes for the reviewer

- "ogive" means the diagonal rib in French art history (TLFi, Enlart), not the pointed arch. fr.js never uses "ogive" for an arch.
- "claire-voie" is ambiguous (fence, openwork screen, clerestory); fr.js prefers "fenêtres hautes".
- "chaire" is both the bishop's seat (VLD; the review could not find the headword "CHAIRE, s. f." in the OCR, only "CHAIRE A PRÊCHER", so the seat sense rests on Enlart's "chaire pontificale") and the pulpit (thesaurus); fr.js uses "cathèdre" or "siège de l'évêque" for the seat.
- "piscine": TLFi and VLD name the wall basin so; the Ministry thesaurus calls the same object "lavabo d'église / lavabo en niche" and reserves "piscine baptismale" for the baptismal pool.
- "tribune" also once meant the apse of a basilica (TLFi); fr.js uses it only for galleries and the loft of the jubé.
- Sources for Byzantine terms (templon, bêma, proskynétaria) are thin in what could be opened; a French Byzantinist should check them.

## Review (2026-12-05, Claude Fable 5.2)

Independent check of this glossary against its sources. Opened again and found as quoted:

- TLFi (cnrtl.fr): "piscine" sense 4 ("Petite cuve aménagée près de l'autel dans l'épaisseur des murs"), "synthronon" (definition and the Sainte-Irène example, GDEL), "aileron" ("Ailerons de portail, consoles avec enroulements", Chabat 1875), "chancel" (definition; etymology "Du lat. chrét. cancellus"), "triomphal" ("Arc triomphal ... Grande arcade à l'entrée du chœur des basiliques chrétiennes").
- Larousse: "église-halle", "Église à plusieurs vaisseaux de même hauteur (trois ou cinq)".
- Louvre record: "Dénomination : polycandelon", Département des Arts de Byzance et des chrétientés en Orient.
- Enlart (library text): bandes lombardes, cul de four, chancel (cancellus), cantharus, banc presbytéral, tref, pilier composé, tambours, lancette, remplois (chapter heading), culée, pénétration de deux berceaux, fenêtres hautes et les arcades, arc outrepassé, meneaux, "collatéraux ou bas-côtés", ogive "à contre-sens".
- VLD (library text): headwords MISÉRICORDE, PISCINE, ROSE, CHAIRE A PRÊCHER; "voûte en arc de cloître"; "charpente apparente"; "autels secondaires"; "pilier cantonné de quatre colonnes"; "Voyez Bâtons rompus".
- Lassus and VLD 1853: "CLERESTORY ... traduire par claire-voie".
- PGMR (new, see section 53 and 55): ambon, lecteur, diacre, vases sacrés, Évangéliaire, siège, assemblée.

Not confirmed, entries corrected above: the VLD headword "CHAIRE, s. f." (sections 51 and "Choices"). Not re-read: the Thésaurus objets PDF (downloaded, but no PDF text tool was available to the reviewer), so its entries (siège de célébrant, poutre de gloire, jubé, fonts baptismaux, lavabo d'église, voile de carême) stand on the translator's reading. TLFi "dédicacer" was opened for the review: it has only the book-signing senses, so fr.js now says "consacrée" for a church.

Name choices changed in fr.js by the review: "église Sainte-Marie de Gdańsk" (the usual French name in the pages a web search returned; "Notre-Dame de Gdańsk" was not found as a main name) and "Ancienne Sacristie" for the Sagrestia Vecchia (found in a French page; "Vieille Sacristie" also exists; "Sacristie Vieille" was not found).

## Review (2026-12-07, Claude Fable 5.2): terms of the text added after the first pass

Second-model review of the Pre-Romanesque, Baroque, Rus' and Muscovy, cleric and Gothic portal text in `src/text/fr.js`. The terms the fr.js header listed as unsourced were searched in the French texts in `library/` (regular expressions on the OCR; quotes at most 12 words). Further sources opened for this:

- Durand 1901: Georges Durand, *Monographie de l'église Notre-Dame, cathédrale d'Amiens*, vol. 2, `library/found2/durand-1901-monographie-cathedrale-amiens-vol2.txt`.
- Lasteyrie 1929: Robert de Lasteyrie, *L'architecture religieuse en France à l'époque romane*, `library/found/lasteyrie-1929-architecture-religieuse-epoque-romane-en-france.txt`.
- VLD 1877: Eugène Viollet-le-Duc, *L'art russe*, 1877, `library/russian/ia-viollet-le-duc-1877-lart-russe.txt`.

Confirmed:

- Stair turret: **tourelle d'escalier**. Enlart, on Aachen: "deux tourelles cylindriques contenant les escaliers en vis"; also "tourelles d'escalier". High.
- Palatine Chapel, Aachen: **Chapelle palatine, Aix-la-Chapelle**. Lasteyrie 1929: "Chapelle palatine fondée par Charlemagne". High.
- San Vitale: **Saint-Vital de Ravenne**. Lasteyrie 1929: "Saint-Vital de Ravenne est un des plus curieux dérivés"; Enlart also. High. fr.js now uses this name throughout (the Pre-Romanesque text said "San Vitale").
- Interlace: **entrelacs**; vine scrolls: **rinceaux**. Lasteyrie 1929, on Carolingian fragments: "couverts d'entrelacs, de rinceaux et d'animaux". High. The qualifier "à trois brins" (three-strand) was not found.
- Lamp ring: **couronne de lumière**. Durand 1901: "couronne de lumière aussi en cuivre doré"; "couronnes de lumières pendues à la voûte". Medium (a 19th-century fitting, the same kind of object).
- Segmental (curved) pediment: **fronton cintré**. Durand 1901: "corniche qui se relève en fronton cintré". Medium ("fronton segmentaire" was not found in the library).
- Twisted columns: **colonnes torses**. Durand 1901: "ornés de pilastres et de colonnes torses". High.
- Gargoyle and gutter: **gargouille**, **chéneau**. VLD, headword GARGOUILLE: "l'on plaça des chéneaux et, par suite, des gargouilles". High. "dégorgeoir" (fr.js's word for the spout) was not found in the library texts.
- Corbelled arches (kokoshniki in Viollet-le-Duc's account): **arcs en encorbellement**. VLD 1877: "les arcs en encorbellement". High.
- Onion dome: **coupole en bulbe**. VLD 1877 has the adjective: "La forme bulbeuse fut donc adoptée"; "couronnement bulbeux". Medium ("en bulbe" itself not found).
- Iconostasis: VLD 1877 also has "les iconostases garnies d'orfèvrerie" (section 57 stays high).

Not confirmed (still open for a French-speaking art historian):

- **toit en pavillon** for the Russian tent roof (shatyor): not in the library. VLD 1877 describes the form as "pyramides à huit pans" and "pyramide octogonale"; "toit en tente" is the other candidate.
- **église-salle** for the single-nave "hall church" of St Catherine's in Zagreb (Croatian "dvoranska crkva", German Saalkirche): no French source opened. The review changed fr.js from "église-halle", which Larousse defines as a church of several vessels of equal height (section 21) and so means something else.
- plutei, entrelacs à trois brins, dégorgeoir, statues d'ébrasement, piliers muraux, table de communion, construction arrière, gradins à chandeliers, colonnes engagées aux trois quarts, dais (of a pulpit), chasuble violon, épitrachilion (also spelt épitrachélion), phélonion, sticharion, Déisis, zakomary, kokochniki, "oreilles" (openings in a tent roof); the names Daniil Tcherny (changed from "Tchorny"), Kolomenskoïe, Iaroslav le Sage, Porte dorée (Freiberg), Portail des Princes (Bamberg).

### Transept, crypt and ambulatory labels (2026-12-28)
Used in `fr.js`, from general usage; except where an entry is named, no source was opened for them, so confidence is medium: tour de croisée (crossing tower), chœur surélevé (raised choir), chapelle rayonnante (radiating chapel), crypte-halle (hall crypt).
