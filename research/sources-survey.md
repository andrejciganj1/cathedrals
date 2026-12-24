# Better sources for the cathedrals research files

Tested 2026-11-27 with WebFetch. 72 distinct URLs fetched; 38 returned relevant content (several only partly, flagged "partial"); 34 failed.
"Worked" means I fetched it and saw relevant content. WebFetch returns a model summary of the page, so quote exact wording only after re-fetching or opening the page. Sources I only saw in search results are marked "NOT FETCHED" and must not be cited until opened.

Tool notes
- Small PDFs fetched as binary are saved locally under the session tool-results folder; the Read tool can open them without pdftotext (tested on two PDFs; multi-page rendering with a `pages` argument fails because poppler is not installed).
- Intermittent blocks: Met (HTTP 429), Gutenberg and HAL (503, Retry-After 6 h). Retry later; they are not necessarily permanent.
- Heidelberg and HAL-hosted files sit behind the Anubis bot filter and are blocked.

## A. Sources that worked

### A1. Most useful for facts and open questions

| # | Source | URL fetched | Kind | Supports | Lang | Caveat |
|---|--------|-------------|------|----------|------|--------|
| 1 | "The Rib Vaults of Durham Cathedral" (header: "Adapted from Gesta, xxii 1983, 135-145"; the PDF does not name the author; hosted on John James's Creation of Gothic site) | https://creationofgothic.org/COGA/files/articles/Rib-vaults-of-Durham-cathedral.pdf | Scholarly article (adapted reprint), 10 pages, readable | Durham vault dates and sequence (choir aisles c. 1101-03, choir six-part c. 1108-13, nave vaults 1128-33), Bilson 1899, Thurlby disagreement (footnote 3), 1235 indulgence for replaced choir vaults (footnote 2), ribs as constructional not structural, links to Mark (footnotes 4, 6). Cites the primary texts (Simeon, continuator, William of Malmesbury) | EN | Author's own chronology, not consensus; "adapted", not the original Gesta page layout; check licence |
| 2 | Arnaud Ybert, "Les voûtes de la cathédrale de Chartres à la lumière des restaurations", in A. Timbert (ed.), Chartres. Construire et restaurer la cathédrale (XIe-XXIe s.), Presses universitaires du Septentrion, 2014, pp. 215-238 | https://books.openedition.org/septentrion/31439 | Peer-reviewed book chapter, OpenEdition Books (freemium open access, ePub/PDF offered) | Chartres: nave vaults c. 1200-05, ambulatory c. 1205-10, high choir c. 1215, glazing high choir c. 1216, stalls in use 1221, transepts c. 1230, consecration 1260; reports Lautier's later date (late 1250s) for choir vaults and disputes it | FR | Author's interpretation, contested in the text; last 16,000 characters not read; illustrations are all rights reserved |
| 3 | Suger, "On the Abbey Church of St.-Denis and its Art Treasures" (trans. David Burr), Fordham Internet Medieval Sourcebook | https://sourcebooks.fordham.edu/source/sugar.asp (old URL redirects) | Primary source in translation | 1144 consecration of the new choir; five archbishops and thirteen bishops; "year of the Word 1144"; upper part built in 3 years 3 months. Also Suger's own words for the Suger/light question | EN | Translation for educational use; the fetched summary did not give a day-of-month; read the consecration section to see whether Suger names a day |
| 4 | Durham Cathedral: Historical survey, A History of the County of Durham vol. 3, Victoria County History, 1928 | https://www.british-history.ac.uk/node/35694 | Scholarly survey, old (already S2 in the Durham file) | Eastern arm vault by 1104; north transept vault c. 1110; nave vault 1128-33; Nine Altars vaulting not before 1270 | EN | 1928; modern work refines |
| 5 | Larousse encyclopedia, "cathédrale Notre-Dame de Chartres" | https://www.larousse.fr/encyclopedie/divers/cath%C3%A9drale_Notre-Dame_de_Chartres/181638 | Reference encyclopedia | 1194-1225 build; fire 10 June 1194; south porch c. 1210; west rose and north porch by 1215; choir vaults 1220-23; 1260 consecration; glass 1200-35, 172 windows; south rose 1224-27 | FR | Page has an apparent typo (transept "1095"); gives different glass and vault dates from Ybert, so it adds a third value, not a resolution |
| 6 | Basilique cathédrale de Saint-Denis (Centre des monuments nationaux), "History of the monument" | https://www.saint-denis-basilique.fr/en/discover/history-of-the-monument | Official site | Calls it "the first Gothic abbey church"; Suger's ribbed-vault project; 639 Dagobert; 1793 exhumation; 1817 reburial; 1837 lightning; 1847 Viollet-le-Duc dismantles north tower; 1966 became a cathedral; 2024 spire reassembly | EN (FR available) | No choir, 1144 or Sens detail; the "first Gothic" wording is the site's own claim, so use as "described as", not as proof |
| 7 | John James, Creation of Gothic Architecture, "Saint-Denis-en-France, Saint-Denis" synopsis (narthex and choir) | https://www.creationofgothic.org/COGA/files/pdf/S-DEN-FR.pdf | Independent research site (Australian architect and historian John James); the PDF itself carries no author line | Narthex upper chapel consecrated 9 June 1140; choir foundation stone July 1140; consecration June 1144; argues Suger could not have built the high vaults by 1144; quotes Crosby; Chartres portals begun after Saint-Denis | EN | Author's minority view on the choir, not consensus; the file mentions "Crosby" and "Frankl" without full citations |
| 8 | Creation of Gothic Architecture home page | https://www.creationofgothic.org/ | Research database, 800+ churches in the Paris Basin, articles as PDFs | Documented-date buildings include Chartres, Paris, Saint-Denis, Sens, Senlis, Reims, Soissons; links to articles (1984 Art Bulletin survey, dating methods) | EN | Author's own chronology; not Durham; check the site for a licence statement |
| 9 | Durham World Heritage Site, "Architectural importance" (already cited as S16 and S5) | https://www.durhamworldheritagesite.com/architecture/cathedral/architectural-importance | Official visitor site | "most significant architectural element", "pointed arch used as a structural element for the first time"; "900 years" | EN | Promotional; the claim is contradicted by sources 1, 4 and Durham file Open questions |
| 10 | Durham World Heritage Site, cathedral page | https://www.durhamworldheritagesite.com/learn/architecture/cathedral | Official visitor site | Built 1093-1133; "oldest surviving large-scale building with a stone-vaulted ceiling" | EN | Promotional; no vault date |
| 11 | Durham Cathedral official site, "Pillars" | https://www.durhamcathedral.co.uk/explore/the-cathedral-building-and-grounds/the-nave/pillars | Official cathedral site | Nave pillars "built between 1093 - 1133" | EN | Short; no vault detail |
| 12 | British Listed Buildings, Durham Cathedral (reproduces the Historic England list entry 1161023) | https://britishlistedbuildings.co.uk/101161023-cathedral-church-of-christ-and-st-mary-the-virgin-city-of-durham | Mirror of official heritage record (Grade I, listed 6 May 1952) | Main body 1093-1130; Galilee 1189; chancel "aisle vaults being specially early examples"; Nine Altars 1242-c.1280 | EN | Mirror, not the official page (historicengland.org.uk returned 403); cite as "text reproduced from Historic England list entry 1161023" and recheck on the official site by hand |
| 13 | Columbia, Medieval Architecture project, "Durham Cathedral: description" (already S4) | https://projects.mcah.columbia.edu/medieval-architecture/htm/sr/ma_sr_discuss_dc_describe.htm | University teaching site | Choir vaults 13th century; aisle ribs original; nave quadripartite pairs; Galilee c. 1175-80 unvaulted | EN | Old; the plan graphic is missing |
| 14 | Mérimée via POP (Plateforme ouverte du patrimoine) | https://www.pop.culture.gouv.fr/notice/merimee/PA00099400 (loaded: Evreux cathedral) | National heritage database | Platform works by fetch. Official notices carry construction period, historical text and protection dates | FR | Chartres ID is unconfirmed: PA00099400 is Evreux, PA00096993 loaded only navigation text, and the Chartres file's "IA28000005" was not tested. Find the right ID with a search first. Notices are short |
| 15 | Mapping Gothic France (Columbia) | https://mcid.mcah.columbia.edu/mapping-gothic/ (old mappinggothic.org redirects here) | University project | Project home loaded; site and building lists need JavaScript. Search results list Chartres, Sens ("Sens, Cathédrale Saint-Étienne") and Saint-Denis records, but I could not read them | EN | PARTIAL. Chartres art-atlas page (https://mcid.mcah.columbia.edu/art-atlas/mapping-gothic/chartres-cathedrale-notre-dame) loads only placeholders; mcid.mcah.columbia.edu/node/64341 gave 404. Try the "work" and "media-record" URLs found in search |
| 16 | Pamela Z. Blum, Early Gothic Saint-Denis: Restorations and Survivals, University of California Press, 1992 (UC Press E-Books Collection) | https://publishing.cdlib.org/ucpressebooks/public/book/early-gothic-saint-denis-restorations-and-survivals.html | Scholarly book, full text online (416,000 characters; only the first 100,000 read) | West portals of Saint-Denis, 19th-century restoration | EN | Sculpture focus; archive not actively maintained |
| 17 | Planet Wissen (ARD and SWR educational site), "Speyer und sein Dom" | https://www.planet-wissen.de/geschichte/mittelalter/die_salier/pwiediebautendersalier100.html | Public-service educational site | Start "um das Jahr 1030"; consecration 1061; rebuilt cathedral 1106; hall crypt | DE | Popular; no vault date |
| 18 | Deutschlandmuseum, "Consecration of Speyer Cathedral" | https://www.deutschlandmuseum.de/en/?p=22373 | Museum calendar entry | Construction began 1025; finished 4 Oct 1061; rebuilt 1106; 134 m by 33 m | EN | Contains an apparent error (names "Gregory VIII"); popular; do not cite for anything else |
| 19 | Medievalists.net, "Speyer Cathedral" (2010) | https://www.medievalists.net/?p=7866 | Popular article | Start 1030 | EN | Superlatives unsourced; not a scholarly source |

### A2. Public-domain classics and platforms (good for description, weak for dating)

| # | Source | URL fetched | Notes |
|---|--------|-------------|-------|
| 20 | Viollet-le-Duc, Dictionnaire raisonné de l'architecture française, tome 5 (Paris, 1861), Internet Archive full text | https://archive.org/stream/dictionnairerais05viol/dictionnairerais05viol_djvu.txt | Loads; 919,000 characters of OCR; only the first 100,000 read (articles Dais to Fût). The advanced-search API works: https://archive.org/advancedsearch.php?q=title%3A%28dictionnaire+raisonn%C3%A9+de+l%27architecture%29+AND+creator%3Aviollet&fl%5B%5D=identifier&fl%5B%5D=title&rows=5&output=json (61 hits; identifiers include dictionnairerais10viol, dictionnairerai27violgoog). Old; the 19th-century "ribs carry the load" reading is his |
| 21 | Dehio and von Bezold, Die kirchliche Baukunst des Abendlandes, vol. 2 (Stuttgart, 1901), Internet Archive | https://archive.org/stream/diekirchlicheba00bezogoog/diekirchlicheba00bezogoog_djvu.txt | Loads; OCR with errors; Gothic volume. Other identifiers from the API: bub_gb_oSwBAAAAQAAJ (1884), bub_gb_7JxTAAAAMAAJ (1901). Old; German |
| 22 | Banister Fletcher, A History of Architecture on the Comparative Method, 5th ed., 1905 | https://archive.org/stream/historyofarchite00flet/historyofarchite00flet_djvu.txt | Loads; OCR; other editions found (historyofarchite0000bani_r7n7 is 1896). Old; English |
| 23 | Encyclopaedia Britannica 11th ed. (1911), "Architecture", Wikisource | https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Architecture | Loads (first 100,000 of 672,000 characters read; Gothic sections not reached). Public domain. The guessed "Gothic_Architecture" title returned 404 |
| 24 | OpenEdition Books and Journals | https://books.openedition.org/ ; https://journals.openedition.org/cem/ | Both load. More than half of 16,712 books open access; journal CEM/BUCEMA (Auxerre medievalists) is peer reviewed and in DOAJ. Use search for Chartres, Saint-Denis, Sens |
| 25 | Persée, Bulletin monumental collection page | https://www.persee.fr/collection/bulmo | Loads; issues 1885 to 2020, 17,109 documents. A guessed article URL gave 404, so find article IDs by search or the issue index. Search results also point to Bulletin monumental 2011 (Lautier, Chartres restorations) via isidore.science, NOT FETCHED |

### A3. Structural history (rib vault dispute)

| Source | URL fetched | Result |
|--------|-------------|--------|
| Heyman, "The Stone Skeleton" (Cambridge University Press, 2026 book; chapter 1 online 11 Dec 2025, DOI 10.1017/9781009682398.003) | https://www.cambridge.org/core/books/abs/stone-skeleton/introduction/136FD574AB45018850097B96B78FDCFA | PARTIAL: abstract and table of contents only; full text paywalled ("Get access") |
| Robert Mark profile, Society of Architectural Historians "Archived biographies" | https://arthistorians.info/markr/ | PARTIAL (page showed an error banner but the biography text came through): says Mark concluded vault ribs had no structural function and served as centering guides; cites Life 1969, Scientific American review 1983, Experiments in Gothic Structure (MIT Press, 1982). A secondary biography, not Mark's own text |
| Boothby and Coronelli, "The Stone Skeleton: A Reappraisal", Heritage 7(5) 2024, 2265-2276, DOI 10.3390/heritage7050107 (CC BY per search result) | https://www.mdpi.com/2571-9408/7/5/107 and a polimi PDF | FAILED (403 on both); content known only from a search summary, NOT FETCHED |
| John James Durham article (A1, row 1) | see above | Works as the best openly readable text arguing ribs were constructional, citing Mark and Taylor and Mark ("The Technology of Transition") and Alexander, Mark and Abel ("Medieval Ribbed Vaulting") in footnotes |

No open lecture or summary by Heyman or Mark was fetchable. For the file, state the dispute as "specialists disagree" and cite James (row 1) plus Mark's book as a bibliographic reference only if someone opens it.

## B. Sources that failed

| Source | URL | Result |
|--------|-----|--------|
| UNESCO WHC (Speyer) | https://whc.unesco.org/en/list/168/ and .../168/multiple=1&unique_number=1978 | 403 |
| Dom zu Speyer | https://www.dom-speyer.de/ , /en/ | SSL handshake error |
| Dom zu Speyer variant | https://www.domspeyer.de/ | certificate expired |
| City of Speyer tourism | https://speyer.de/en/tourism/experience-speyer/tourist-attractions/the-speyer-cathedral | 404 on fetch (it did appear in search results; the content was not seen) |
| Met Heilbrunn Timeline and essays | https://www.metmuseum.org/toah/hd/gotc/hd_gotc.htm ; /essays/gothic-art ; /essays/romanesque-art | 429 on every try (search snippets say the Gothic essay is by Julien Chapuis, 2002, and dates the Saint-Denis ambulatory 1140-1144; NOT FETCHED) |
| Historic England list | https://historicengland.org.uk/listing/the-list/list-entry/1121254 ; .../1000089 ; .../1161023 | 403 |
| Smarthistory | https://smarthistory.org/?p=5699 | 403 |
| MDPI Heritage article | https://www.mdpi.com/2571-9408/7/5/107 | 403 |
| Polimi repository PDF | https://re.public.polimi.it/retrieve/fea942ef-bec3-4919-ab3e-39056d3d797d/heritage-07-00107-v2.pdf | 403 |
| CORE PDF | https://core.ac.uk/download/224190586.pdf | 403 |
| Gutenberg (4 URLs: ebooks search x2, author page, cache search) | https://www.gutenberg.org/ebooks/search/?query=viollet-le-duc etc. | 503, Retry-After 6 hours |
| Gallica SRU | https://gallica.bnf.fr/services/engine/search/sru?... | 403 |
| HAL search | https://hal.science/search/index?... | 503 |
| HAL-SHS Boulanger note (Chartres glass border) | https://halshs.archives-ouvertes.fr/halshs-04452687v1/file/... | Anubis "Access Denied" |
| Heidelberg artdok and journals (Speyer articles) | https://archiv.ub.uni-heidelberg.de/artdok/7690 ; https://ahnp.ub.uni-heidelberg.de/journals/kchronik/article/view/101647/96468 | Anubis "Access Denied" |
| Corpus Vitrearum | https://www.corpusvitrearum.org/ ; https://cvi.cvma-freiburg.de | Only a frameset shell with no catalogue content; unusable |
| Myles Zhang thesis | https://www.myleszhang.org/files/2019/05/Myles-Zhang-Senior-Thesis.pdf | Returned "Multisite support not enabled" |
| Persée guessed article | https://www.persee.fr/doc/bulmo_0007-473x_1985_num_143_2_2423 | 404 (the ID was a guess) |
| Wikisource guessed title | .../1911_Encyclopædia_Britannica/Gothic_Architecture | 404 |
| Centre Vitrail Deremble Chartres PDF | https://www.ressources-centre-vitrail.org/wp-content/uploads/2015/02/DEREMBLE-VITRAUX-CHARTRES-A4-BD.pdf | Fetched as a 1.8 MB binary; I did not open it. Could be tried with the Read tool (saved locally by WebFetch) |
| Archcalc Murray et al. PDF | https://www.archcalc.cnr.it/indice/Suppl_10/09_Murray_et_al.pdf | Single image, no text |
| POP PA00096993 | https://www.pop.culture.gouv.fr/notice/merimee/PA00096993 | Returned only navigation text; not usable |
| POP spot checks | PA00105715 (Sammarcolles), PA00097453 (Estrees), PA00106115 (Nancy) | These loaded but are the wrong buildings, so they only prove the platform works |

## C. Ranked: the 10 best sources to use next

1. John James, "The Rib Vaults of Durham Cathedral" (creationofgothic.org PDF). Settles most Durham vault questions and the rib-function debate. Readable and open.
2. Ybert chapter on Chartres vaults (OpenEdition, Septentrion 2014). Best open scholarly source for Chartres completion, glass and consecration.
3. Suger text (Fordham Sourcebook, Burr). Primary source for the Saint-Denis choir consecration.
4. British History Online, Durham Historical survey (1928). Already used; good for vault dates, old.
5. Larousse, Chartres. Quick French reference with a full date set; use as cross-check only.
6. CMN official site, Saint-Denis "History of the monument". Official, good for post-medieval history and the "first Gothic abbey church" wording as the site's claim.
7. COGA Saint-Denis synopsis (S-DEN-FR.pdf) and COGA home page. Dating method and minority view; cite as one researcher's argument.
8. British Listed Buildings mirror of Historic England entry 1161023 (Durham). Official heritage text via a mirror; recheck on the official site.
9. Internet Archive classics (Viollet-le-Duc vol. 5, Dehio and von Bezold 1901, Fletcher 1905) via full-text URLs. Description and historiography (the "skeleton" view), not dating.
10. OpenEdition and Persée Bulletin monumental indexes. Fetchable gateways to scholarly French articles on Saint-Denis, Chartres and Sens; article IDs must be found by search first. POP (Mérimée) is a close eleventh once the correct IDs are found.

## D. Best source for each open question

- Speyer start 1025 versus 1030: nothing fetchable settles it. Planet Wissen says c. 1030, Deutschlandmuseum 1025. A search summary (NOT FETCHED) says no founding document survives, and German sources cite 1025 as most common. Keep both values. To settle it: a Speyer cathedral monograph or the Heidelberg-hosted articles (blocked here), or the UNESCO text if someone opens it by hand.
- Saint-Denis dedication date: Year 1144 is confirmed by Suger's text (Fordham) and by James. Day of month is not settled: 11 June comes from Wikipedia and search snippets (herodote.net, Universalis; NOT FETCHED), 14 June from historyofinformation (fetched, but it copies Wikipedia and cites nothing). Best next step: open Suger's consecration passage on the Fordham page and check for a day, then Crosby's 1987 monograph (not open).
- Saint-Denis west front start: Blum's book (UC Press, full text) is the open place to check; only the first 100,000 characters were read and I did not search it for 1135.
- Chartres completion and glass dates: Ybert (OpenEdition) for vaults, glazing and consecration; Larousse for a second value; Lautier 2011 and Boulanger 2014 in the Bulletin monumental (through Persée or isidore.science, NOT FETCHED) for the glass debate.
- Chartres, UNESCO inscription year: not reachable. The cathedral's own site loaded but gave no dates on the pages read; its "Les grandes dates" PDF is linked on https://www.cathedrale-chartres.org/en/cathedrale/monument/history/ and is worth fetching.
- Durham vault dates: James PDF (1128-33 nave, choir c. 1108-13, aisles c. 1101-03) plus Victoria County History; the 1235 replacement date appears in James footnote 2 (indulgence of Hugh of Northwold). The Heilbrunn and Historic England entries add nothing here.
- First Gothic, Saint-Denis versus Sens: CMN calls Saint-Denis "the first Gothic abbey church"; James argues the Saint-Denis chevet date is tighter than usually assumed. For Sens there is no open scholarly source: the search turned up Severens, JSAH 1975, and Stoddard (both NOT FETCHED, likely paywalled), and the Columbia Sens record failed. Keep "contested" wording.
- Rib vault as skeleton versus shell: James (rib as a constructional device, ribs not structural at Durham) plus the SAH biography of Mark (secondary). Heyman is behind a paywall except the abstract. Keep the "disputed" wording.
