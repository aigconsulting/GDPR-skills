# GDPR Skills

Catalogo di 15 skill per analisi documentale e normativa GDPR, con disciplina UE e italiana: 14 skill autonome e un orchestratore di instradamento.

**Stato:** prima versione operativa documentale, non validazione giuridica né certificazione di conformità. Ogni skill può essere invocata indipendentemente, anche senza l'orchestratore.

**Pilota:** 14 skill su 15 hanno già la scheda di lavoro con validatore, esempio, casi di prova e passo CI: `gdpr-garante-proceedings`, `gdpr-breach`, `gdpr-ropa`, `gdpr-dpia`, `gdpr-scope-roles`, `gdpr-lawful-basis`, `gdpr-notices`, `gdpr-processors`, `gdpr-data-subject-rights`, `gdpr-dpo`, `gdpr-international-transfers`, `gdpr-cookies-marketing`, `gdpr-italy`, `gdpr-security`. Sono tutte le 14 skill autonome: la quindicesima è l'orchestratore, che ha un proprio validatore del piano. I casi di prova delle 14 skill autonome sono stati eseguiti una prima volta con un agente isolato il 2026-12-12 (prima prova cieca): esiti, scostamenti e decisioni nel file `references/eval-results.md` di ciascuna skill.

## Skill disponibili

| Skill | Competenza |
| --- | --- |
| [`gdpr-scope-roles`](gdpr-scope-roles/SKILL.md) | Ambito e ruoli: scheda di lavoro (soggetto e trattamento, fatti sull'ambito dichiarati, attori con ruolo dichiarato o letto, rapporti, fonti da consultare) |
| [`gdpr-lawful-basis`](gdpr-lawful-basis/SKILL.md) | Basi giuridiche: scheda di lavoro (per trattamento finalità, base dichiarata dall'utente, condizioni e dati particolari dichiarati, documenti con copertura, lacune per voce) |
| [`gdpr-notices`](gdpr-notices/SKILL.md) | Informative: scheda di lavoro (elementi attesi, riscontro per elemento sul solo testo fornito con copertura del documento, lacune per elemento) |
| [`gdpr-data-subject-rights`](gdpr-data-subject-rights/SKILL.md) | Diritti degli interessati: registro di lavoro (richieste con cronologia, categoria di diritto, esito e comunicazioni dichiarati, termini letti dalle fonti, nessun dato dell'interessato) |
| [`gdpr-ropa`](gdpr-ropa/SKILL.md) | Registro delle attività di trattamento: scheda di lavoro (voci con finalità, categorie, destinatari, trasferimenti, conservazione e misure dichiarati, lacune per voce) |
| [`gdpr-dpia`](gdpr-dpia/SKILL.md) | Valutazione d'impatto DPIA: scheda di lavoro (trattamento descritto, rischi dichiarati o proposti senza valori, misure e consultazioni dichiarate, fonti da consultare) |
| [`gdpr-dpo`](gdpr-dpo/SKILL.md) | Responsabile protezione dati DPO: scheda di lavoro (designazione, comunicazione all'autorità, compiti, risorse e indipendenza come fatti dichiarati o letti, documenti con copertura, lacune per fatto; nessun giudizio su obbligo di nomina o indipendenza) |
| [`gdpr-processors`](gdpr-processors/SKILL.md) | Accordi e sub-responsabili: scheda di lavoro (fornitori e sub-responsabili dichiarati, atti di designazione con copertura, elementi contrattuali riscontrati per documento, lacune, trasferimenti come rinvio testuale) |
| [`gdpr-security`](gdpr-security/SKILL.md) | Sicurezza e privacy by design: scheda di lavoro per aree (stato per evidenza esaminata, dichiarata o mancante, lacune, documenti da raccogliere; nessun punteggio né giudizio di adeguatezza; rinvio testuale alle misure NIS2 e all'analisi dei rischi) |
| [`gdpr-breach`](gdpr-breach/SKILL.md) | Violazioni dati personali: scheda di lavoro (cronologia, categorie di dati e interessati dichiarate, misure adottate dichiarate, comunicazioni, termini letti dalle fonti, evidenze) |
| [`gdpr-international-transfers`](gdpr-international-transfers/SKILL.md) | Trasferimenti extra SEE: registro di lavoro (Paese di destinazione, soggetti, categorie di dati, finalità e strumento come dichiarati con etichette di lavoro, documenti con copertura, lacune per trasferimento; nessun giudizio su adeguatezza) |
| [`gdpr-cookies-marketing`](gdpr-cookies-marketing/SKILL.md) | Cookie e marketing digitale: inventario di lavoro (tecnologie e attività di marketing dichiarate, finalità e categoria solo come dichiarate, riscontri su informativa e consenso nei documenti forniti con copertura, lacune per voce; nessun giudizio di conformità né classificazione) |
| [`gdpr-italy`](gdpr-italy/SKILL.md) | Disciplina italiana sulla protezione dati: scheda di lavoro (Italia solo se dichiarata, ambiti con fatti dichiarati, fonti nazionali da consultare per categoria e collegate agli ambiti, nessun contenuto normativo a memoria) |
| [`gdpr-garante-proceedings`](gdpr-garante-proceedings/SKILL.md) | Reclami, richieste di informazioni e ispezioni dell'autorità di controllo: scheda di lavoro (atto, documenti, ruoli interni, scadenze lette dall'atto, canali) |
| [`gdpr-orchestrator`](gdpr-orchestrator/SKILL.md) | Orchestratore: instrada una richiesta verso le skill, con ordine, prerequisiti e piano di lavoro verificabile |

## Principi

1. Verificare sempre testo vigente, versione, data di applicazione, eventuali eccezioni e giurisdizione.
2. Citare fonti primarie, articoli, URL, data di consultazione e fatti probatori; non inventare citazioni.
3. Separare fatto verificato, dichiarazione del richiedente, ipotesi, lacuna, proposta e decisione autorizzata, usando gli stati e gli esiti del [vocabolario comune skills-core](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md) (sezione «Stati e esiti» di ogni skill; verificato in CI).
4. Non dichiarare conformità giuridica; richiedere valutazione professionale quando necessaria.
5. Nessun invio, notifica, accettazione, pubblicazione o modifica operativa senza esplicita autorizzazione.
6. La normativa italiana integra/specífica i regolamenti UE direttamente applicabili: non chiamarla trasposizione generalizzata.

## Fonti primarie

- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

## Utilizzo

Ogni cartella contiene `SKILL.md` in formato Agent Skills. Copiare la singola cartella nella directory skill del proprio client (es. `~/.claude/skills/`, `~/.config/opencode/skills/`, `.agents/skills/`). Le skill guidano la produzione di documenti: non eseguono azioni verso autorità o terzi.

## Orchestratore

[`gdpr-orchestrator`](gdpr-orchestrator/SKILL.md) è una skill di instradamento: dato il messaggio di un utente decide quali skill usare, in che ordine e con quali prerequisiti, e produce un piano di lavoro in JSON. Non svolge l'analisi di merito, non duplica le regole delle skill e non dà pareri legali né certificazioni. Le 14 skill restano autonome e invocabili da sole.

Il piano si valida dalla radice del repo con:

```
python3 scripts/validate_routing_plan.py piano.json
```

Il validatore controlla che le skill citate esistano, che l'ordine rispetti i prerequisiti della [mappa di instradamento](gdpr-orchestrator/references/routing-map.md), che stati ed esiti siano quelli del vocabolario comune, che un passo con prerequisito MANCANTE o DA_CONFERMARE non sia pronto e sia preceduto da una domanda (massimo 3), che non ci siano campi di conclusione e che i rinvii ad altri repo siano solo testo. Limiti: non verifica la correttezza giuridica delle scelte, né che la richiesta dell'utente sia stata compresa bene, né che le skill siano poi eseguite correttamente; i [casi di prova](gdpr-orchestrator/references/test-cases.md) non sono stati eseguiti con un agente isolato; una prima prova su otto scenari distinti è in [eval-results.md](gdpr-orchestrator/references/eval-results.md).

## Pilota: procedimenti dell'autorità di controllo

[`gdpr-garante-proceedings`](gdpr-garante-proceedings/SKILL.md) prepara una scheda di lavoro in JSON quando arriva un reclamo, una richiesta di informazioni o un'ispezione: atto ricevuto, documentazione da mettere a disposizione, ruoli interni, scadenze lette dall'atto (mai a memoria né calcolate) e canali. Richiede la giurisdizione dichiarata dall'utente (`giurisdizione_italiana`, come nell'orchestratore). Non valuta la conformità, non prevede l'esito né le sanzioni e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_garante_proceedings.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, DICHIARATO con riferimento (una dichiarazione in chat non è mai VERIFICATO), CONFLITTO_FONTI con almeno due fonti distinte, scadenze lette dall'atto esaminato, assenza di conclusioni, importi e norme citate a memoria, e la coerenza dell'esito. Limiti: non verifica che l'atto o i documenti esistano né che dicano quanto riportato, né la correttezza giuridica; i [casi di prova](gdpr-garante-proceedings/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: gestione di una violazione di dati personali

[`gdpr-breach`](gdpr-breach/SKILL.md) prepara una scheda di lavoro in JSON quando l'utente dichiara una violazione di dati personali: cronologia dei fatti (i giorni relativi non si convertono in date), categorie di dati e di interessati dichiarate (il numero solo in un campo numerico), misure adottate dichiarate, comunicazioni, termini letti da una fonte esaminata o dichiarati come letti in un documento (mai a memoria né calcolati) ed evidenze. Non qualifica la violazione (nessuna gravità né livello di rischio), non conclude sull'obbligo di notifica e rifiuta le richieste di parere o garanzia; per la sovrapposizione con la notifica NIS2 rinvia per nome a `cybersecurity-skills/nis2-incident-notification`.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_breach.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata (la data del documento, non quella del messaggio), DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, cronologia in ordine, assenza di qualificazioni, conclusioni, importi e norme citate a memoria, e la coerenza dell'esito. Limiti: non verifica che documenti, termini o fatti esistano né che dicano quanto riportato, né la correttezza giuridica; i [casi di prova](gdpr-breach/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: registro delle attività di trattamento

[`gdpr-ropa`](gdpr-ropa/SKILL.md) prepara una scheda di lavoro in JSON con le voci del registro: per ogni attività finalità, categorie di interessati e di dati, destinatari, trasferimenti, conservazione (periodo nei soli campi numerici) e misure, tutti dichiarati dall'utente o letti in un documento esaminato, con l'elenco delle lacune per voce. Nessun valore inventato né base giuridica; non conclude sulla completezza, sull'obbligo di tenuta o su esenzioni e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_ropa.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, lacune coerenti con gli stati, assenza di conclusioni, importi e norme citate a memoria, e la coerenza dell'esito. Limiti: non verifica che i documenti esistano né che dicano quanto riportato, né che le voci siano tutte le attività dell'organizzazione, né la correttezza giuridica; i [casi di prova](gdpr-ropa/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: valutazione d'impatto

[`gdpr-dpia`](gdpr-dpia/SKILL.md) prepara una scheda di lavoro in JSON per una valutazione d'impatto: trattamento descritto con fatti dichiarati o letti, rischi dichiarati (o promemoria neutri PROPOSTA a valori null), misure dichiarate, consultazioni, evidenze e fonti da consultare per categoria (compresi gli elenchi dell'autorità). Non conclude sull'obbligatorietà né sul rischio residuo, non esprime pareri e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_dpia.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, rischi PROPOSTA senza valori, assenza di conclusioni, importi e norme citate a memoria, e la coerenza dell'esito. Limiti: non verifica che documenti, rischi o consultazioni esistano né che dicano quanto riportato, né la correttezza giuridica; i [casi di prova](gdpr-dpia/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: ambito e ruoli

[`gdpr-scope-roles`](gdpr-scope-roles/SKILL.md) prepara una scheda di lavoro in JSON su ambito e ruoli: soggetto e trattamento, fatti dichiarati sull'ambito (dati personali, stabilimento e interessati nell'Unione), attori con ruolo solo dichiarato o letto e con i fatti su finalità e mezzi a parte, rapporti e accordi come documenti e fonti da consultare per categoria. Non qualifica titolare, contitolare o responsabile, non conclude sull'ambito del regolamento e rifiuta le richieste di parere o garanzia; segnala solo la divergenza fra ruolo dichiarato e fatti dichiarati. Rinvio testuale facoltativo a `cybersecurity-skills/nis2-scope-classifier`.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_scope_roles.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, CONFLITTO_FONTI con almeno due fonti distinte, divergenza fra ruolo e fatti dichiarati, assenza di qualificazioni e conclusioni sull'ambito, norme e importi a memoria, e la coerenza dell'esito. Limiti: non verifica che i documenti esistano né la correttezza giuridica; i [casi di prova](gdpr-scope-roles/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: basi giuridiche dichiarate

[`gdpr-lawful-basis`](gdpr-lawful-basis/SKILL.md) prepara una scheda di lavoro in JSON che documenta, per ciascun trattamento, la base giuridica dichiarata dall'utente (o letta in un documento esaminato), le condizioni dichiarate, i dati particolari dichiarati con la relativa condizione, i documenti con la loro copertura (integrale, estratto, solo indice) e le lacune per voce. Non sceglie, non propone e non qualifica la base, non giudica la validità del consenso né la prevalenza dell'interesse legittimo e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_lawful_basis.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata (documento con copertura integrale e data completa), DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, lacune coerenti con gli stati, assenza di basi proposte o scelte, di giudizi su consenso e interesse legittimo, di norme e importi a memoria, e la coerenza dell'esito. Limiti: non verifica che i documenti esistano né che dicano quanto riportato, né che la base dichiarata sia pertinente, né la correttezza giuridica; i [casi di prova](gdpr-lawful-basis/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: informative

[`gdpr-notices`](gdpr-notices/SKILL.md) prepara una scheda di lavoro in JSON sulle informative: elementi attesi (letti da una fonte esaminata, dichiarati o promemoria PROPOSTA), riscontro per elemento VERIFICATO solo contro il testo integrale dell'informativa fornito, con la data completa del documento e la copertura (integrale, estratto, solo indice), e lacune per elemento. Non giudica la conformità dell'informativa, non la riscrive e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_notices.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con testo integrale esaminato e data completa, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, riscontri e lacune coerenti con la copertura, assenza di giudizi di conformità, riscritture, norme e importi a memoria, e la coerenza dell'esito. Limiti: non legge il testo dell'informativa (non verifica che un elemento sia davvero presente o assente né che la copertura dichiarata sia vera), non verifica che l'elenco degli elementi attesi sia quello della fonte né la correttezza giuridica; i [casi di prova](gdpr-notices/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: rapporti con i responsabili

[`gdpr-processors`](gdpr-processors/SKILL.md) prepara una scheda di lavoro in JSON sui rapporti con i responsabili: fornitori e sub-responsabili con ruolo solo dichiarato, atti di designazione dichiarati o forniti con la copertura (integrale, estratto, solo indice), elementi contrattuali attesi riscontrati per atto con stato secondo la copertura, lacune per elemento e trasferimenti solo come rinvio testuale a `gdpr-international-transfers`. Non giudica l'adeguatezza del fornitore o dell'accordo, non sceglie il fornitore, non firma né accetta per conto delle parti e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_processors.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata (atto integrale, o estratto per gli elementi trovati, con data completa), DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, riscontri e lacune coerenti con la copertura, rinvii obbligatori per trasferimenti e ruoli diversi, assenza di giudizi, qualificazioni, scelte del fornitore, norme e importi a memoria, e la coerenza dell'esito. Limiti: non legge gli atti (non verifica che un elemento sia davvero presente o assente né che la copertura dichiarata sia vera), non verifica che l'elenco degli elementi attesi sia quello della fonte né la correttezza giuridica; i [casi di prova](gdpr-processors/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: richieste degli interessati

[`gdpr-data-subject-rights`](gdpr-data-subject-rights/SKILL.md) prepara un registro di lavoro in JSON delle richieste degli interessati: cronologia (con giorni relativi mai convertiti in data), categoria di diritto, verifica dell'identità ed esito come dichiarati, comunicazioni dichiarate, termini solo letti da una fonte esaminata o dichiarati come letti in un documento (mai calcolati né ricordati a memoria), documenti con copertura. Nessun dato dell'interessato nella scheda; non valuta la fondatezza né il ritardo e rifiuta le richieste di parere, garanzia, accoglimento o rifiuto.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_data_subject_rights.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata (documento con copertura integrale e data completa), DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, cronologia in ordine, termini solo letti o dichiarati, assenza di valutazioni di fondatezza o ritardo, di dati degli interessati riconoscibili, di norme e importi a memoria, e la coerenza dell'esito. Limiti: non verifica che richieste, documenti o termini esistano né che dicano quanto riportato, né che il termine sia quello applicabile, non riconosce i nomi di persona scritti in un testo libero né la correttezza giuridica; i [casi di prova](gdpr-data-subject-rights/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: designazione e posizione del DPO

[`gdpr-dpo`](gdpr-dpo/SKILL.md) prepara una scheda di lavoro in JSON sulla designazione e sulla posizione del responsabile della protezione dei dati: otto fatti dichiarati o letti in un documento esaminato (designazione e data, figura interna o esterna, comunicazione all'autorità e data, compiti, risorse, indipendenza dichiarata; le date possono essere parziali, mai testo libero), documenti con copertura (integrale, estratto, solo indice) collegati ai fatti, lacune per fatto e fonti da consultare per categoria. Non giudica se la nomina sia dovuta né se la posizione sia indipendente, non valuta conflitti d'interesse o risorse, non comunica nulla all'autorità e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_dpo.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata e coperto da un documento esaminato, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, date reali, copertura dei documenti, lacune coerenti con gli stati, assenza di giudizi su obbligo di nomina, indipendenza, conflitti e risorse, di norme e importi a memoria, e la coerenza dell'esito. Limiti: non verifica che i documenti esistano né che dicano quanto riportato, né la correttezza giuridica; i [casi di prova](gdpr-dpo/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: registro dei trasferimenti

[`gdpr-international-transfers`](gdpr-international-transfers/SKILL.md) prepara un registro di lavoro in JSON dei trasferimenti verso Paesi terzi: per ciascuno il Paese di destinazione (uno solo, come dichiarato o letto), i soggetti collegati, le categorie di dati, la finalità e lo strumento dichiarato dall'utente (etichette di lavoro dichiarate come tali, non l'elenco normativo), i documenti con copertura (integrale, estratto, solo indice) e le lacune per trasferimento; le fonti si indicano per categoria (compresi gli atti pubblicati dalle istituzioni dell'Unione). Non giudica l'adeguatezza del Paese o dello strumento, non dice se il trasferimento sia lecito, non elenca Paesi a memoria e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_international_transfers.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata e coperto da un documento esaminato, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, un solo Paese per trasferimento, soggetti collegati per id esistente, copertura dei documenti, lacune coerenti con gli stati, assenza di giudizi su adeguatezza e liceità, di elenchi di Paesi, di norme e importi a memoria, e la coerenza dell'esito. Limiti: non verifica che documenti, Paesi o strumenti esistano né che dicano quanto riportato, né che l'etichetta dello strumento corrisponda al documento, né la correttezza giuridica; i [casi di prova](gdpr-international-transfers/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: cookie, tracker e marketing

[`gdpr-cookies-marketing`](gdpr-cookies-marketing/SKILL.md) prepara un inventario di lavoro in JSON delle tecnologie di tracciamento (cookie, identificatori locali, pixel, SDK) e delle attività di marketing dichiarate: tipo o canale, finalità, categoria solo come la dichiara l'utente o la riporta un documento, e per informativa e consenso un riscontro sul solo testo dei documenti forniti secondo la loro copertura (integrale, estratto, solo indice), con le lacune per voce e le fonti da consultare per categoria (compresa la disciplina sulle comunicazioni elettroniche). Non giudica la conformità, non decide se un cookie sia tecnico o se serva il consenso, non valuta la validità del consenso, non indica prodotti e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_cookies_marketing.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata e coperto da un documento esaminato, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, riscontri coerenti con la copertura e la data dei documenti, lacune coerenti con gli stati, assenza di giudizi di conformità, di classificazioni e di giudizi sul consenso, di nomi di prodotto noti, di norme e importi a memoria, e la coerenza dell'esito. Limiti: non osserva il sito, non verifica che i documenti esistano né che dicano quanto riportato, né che finalità e categorie dichiarate siano quelle effettive, né riconosce tutti i nomi di prodotto, né la correttezza giuridica; i [casi di prova](gdpr-cookies-marketing/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: specificità nazionali italiane

[`gdpr-italy`](gdpr-italy/SKILL.md) prepara una scheda di lavoro in JSON sulle specificità nazionali: Stato membro Italia solo se dichiarato (un indizio come la sede o la lingua non basta; con un altro Stato la skill non si applica), ambiti di lavoro (pubblica amministrazione, sanità, lavoro, minori, altro) con il fatto dichiarato dall'utente e le fonti nazionali da consultare per categoria (atto nazionale, atti di settore, provvedimenti dell'autorità) collegate a ciascun ambito, con le lacune; rinvio testuale a `gdpr-garante-proceedings` se l'utente dichiara un procedimento in corso. Non riporta a memoria il contenuto della normativa italiana né dei provvedimenti, non giudica la conformità e rifiuta le richieste di parere o garanzia.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_italy.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con fonte esaminata e datata, DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, Italia solo se dichiarata, collegamenti per id esistente fra ambiti e fonti, lacune coerenti con gli stati e con le fonti esaminate, assenza di giudizi e di formule che riportano il contenuto della norma, di norme, importi e termini a memoria, e la coerenza dell'esito. Limiti: non legge le fonti né verifica che esistano o dicano quanto riportato, non riconosce ogni modo di riportare a memoria una norma, non verifica la pertinenza delle fonti collegate a un ambito né la correttezza giuridica; i [casi di prova](gdpr-italy/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Pilota: misure di sicurezza del trattamento

[`gdpr-security`](gdpr-security/SKILL.md) prepara una scheda di lavoro in JSON sulle misure di sicurezza del trattamento per dieci aree di lavoro (etichette dichiarate come tali, non l'elenco normativo né l'elenco delle aree NIS2): per ciascuna area lo stato secondo l'evidenza (esaminata con copertura integrale, estratto o solo indice; dichiarata dall'utente; mancante), le lacune, i documenti da raccogliere e le fonti da consultare per categoria. Non assegna punteggi, non giudica l'adeguatezza delle misure, non indica prodotti e rifiuta le richieste di parere o garanzia; la sovrapposizione con le misure NIS2 dichiarata dall'utente e l'analisi dei rischi sono rinvii testuali per nome a `cybersecurity-skills/nis2-security-measures` e a `risk-management-skills/risk-assessment`.

La scheda si valida dalla radice del repo con:

```
python3 scripts/validate_gdpr_security.py scheda.json
```

Il validatore controlla chiavi e null al posto dei segnaposto, stati ed esiti del vocabolario comune, VERIFICATO solo con evidenza esaminata e datata (data completa, copertura integrale o estratto), DICHIARATO con riferimento, CONFLITTO_FONTI con almeno due fonti distinte, le dieci aree anche con esito BLOCCATO, lacune per ogni area senza evidenza esaminata, riferimenti interni esistenti, rinvii testuali obbligatori, assenza di punteggi, giudizi di adeguatezza, prodotti noti, norme e importi a memoria, e la coerenza dell'esito. Limiti: non legge i documenti né verifica che esistano o dicano quanto riportato, né che siano pertinenti all'area, né che le misure funzionino, né riconosce tutti i nomi di prodotto, né la correttezza giuridica; i [casi di prova](gdpr-security/references/test-cases.md) non sono stati eseguiti con un agente isolato.

## Progetto e limiti

La [scheda obiettivo](https://github.com/aigconsulting/GDPR-skills/issues/1) documenta perimetro e criteri di accettazione. Sono ancora da implementare test automatici, un catalogo HTTP/versionato, casi di prova E2E, integrazioni applicative e review giuridica. La presenza del file SKILL.md non certifica il risultato prodotto da un agente.
