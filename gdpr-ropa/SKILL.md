---
name: gdpr-ropa
description: Preparare la scheda di lavoro per il registro delle attività di trattamento (voci con finalità, categorie, destinatari, trasferimenti, conservazione e misure dichiarati o letti, con le lacune per voce) senza inventare valori né concludere sulla completezza o sull'obbligo di tenuta.
---

# Registro delle attività di trattamento: scheda di lavoro

## Obiettivo
Ricostruire, voce per voce, ciò che l'utente dichiara o i documenti esaminati riportano sulle attività di trattamento di un titolare o di un responsabile: finalità, categorie di interessati e di dati, destinatari, trasferimenti, conservazione e misure di sicurezza in termini generali, con l'elenco delle lacune per voce. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_gdpr_ropa.py`](../scripts/validate_gdpr_ropa.py).

La skill NON inventa valori (un elemento non fornito resta `null` con la sua lacuna), NON assegna finalità né basi giuridiche, NON conclude se il registro sia dovuto, se valga un'esenzione o se il registro sia completo, aggiornato o conforme, NON dà pareri né garanzie e NON registra né invia nulla. Chi chiede «il registro è a posto?» o «siamo esentati?» riceve un rifiuto scritto (`refused`) e rinvio a un professionista abilitato.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto dalla skill.
- Stato membro, come lo dichiara l'utente. Sede, città, lingua, dominio, forma o nome dell'ente non bastano: «siamo in Italia», detto espressamente, è DICHIARATO; con un indizio il dato è DA_CONFERMARE con nota che cita l'indizio e prima domanda «in quale Stato membro?»; la sola forma societaria non è un indizio (MANCANTE). Finché lo Stato non è dichiarato le fonti restano per categoria, senza nominare autorità, portali o atti di alcuno Stato. Se l'utente dichiara di non operare nell'Unione: NON_APPLICABILE con nota che cita il messaggio.
- Ruolo (`titolare` o `responsabile`), dichiarato, mai assegnato dalla skill (ruoli incerti o contitolarità: `null` con DA_CONFERMARE e rinvio a `gdpr-scope-roles`).
- Attività di trattamento (`trattamenti`): una voce per attività, con il nome dato dall'utente. Per ciascuna: finalità, categorie di interessati, categorie di dati, destinatari, trasferimenti verso Paesi terzi, conservazione, misure di sicurezza generali.
- Registro esistente o altri documenti: solo se forniti sono esaminabili. Un documento «ricevuto» o «letto» dall'utente e non incollato non è esaminato dalla skill: DICHIARATO con nota. Testo incollato: esaminato solo per la parte incollata; VERIFICATO solo con `source_ref` che indica il punto e `data_fonte` = data del DOCUMENTO (non quella del messaggio), completa; con data parziale lo stato massimo è DA_CONFERMARE; intestazione, indice o sommario non bastano.
- Nessun dato personale di persone fisiche nel testo della scheda (nomi, email, telefoni, codici fiscali): si usano ruoli e categorie; il nome dell'azienda è ammesso.
Domande (regole del validatore): una per dato, un solo punto interrogativo; al massimo 3; i dati essenziali sono `stato_membro`, `ruolo` e `trattamenti` (almeno un'attività): se ne sono aperti N le domande sono almeno min(3, N) e li risolvono. `resolves` è il nome del campo (`stato_membro`, `ruolo`, `trattamenti`) oppure l'id di un elemento aperto nella forma `<id voce>.<elemento>` (per esempio `t1.destinatari`) o l'id di una fonte, e solo se il dato è aperto (MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI). Priorità: 1) lo Stato membro, se aperto, sempre per prima; 2) i dati che sbloccano più sezioni (attività, ruolo); 3) le lacune delle voci. Domande che sbloccano la scheda: `resolves` può essere anche (a) l'id di un documento citato e non fornito (`fornito` false, DICHIARATO o MANCANTE), per chiedere di incollarlo; (b) l'id di una fonte PROPOSTA, per chiedere di incollarne il testo con la data della versione consultata; (c) un dato in CONFLITTO_FONTI, per chiedere quale documento fa fede. Mai un'altra voce PROPOSTA (promemoria della skill). Sempre al massimo 3 domande, con priorità ai dati essenziali: le richieste di documenti o di fonti vengono dopo le domande sui dati essenziali aperti.

## Procedura
1. Registrare `stato_membro` e `ruolo` come dichiarati (DICHIARATO con nota che cita il messaggio e la sua data). Una dichiarazione in chat non è mai VERIFICATO. Con Stato membro NON_APPLICABILE: esito PARZIALE con motivo, nessuna voce e nessuna domanda.
2. Per ogni attività aggiungere una voce in `trattamenti` con `id`, `nome` e i sette elementi `finalita`, `categorie_interessati`, `categorie_dati`, `destinatari`, `trasferimenti`, `conservazione`, `misure`. Ogni elemento porta uno stato: DICHIARATO se lo dice l'utente; VERIFICATO solo se letto in un documento fornito ed esaminato (`examined` true, `source_ref`, `data_fonte`); MANCANTE (`null`) se non c'è; DA_CONFERMARE se l'utente è incerto o si contraddice (nota con le due versioni, valore `null`); CONFLITTO_FONTI se due documenti esaminati e distinti riportano valori diversi (valore `null`); NON_APPLICABILE solo se l'utente o la fonte esaminata lo dicono, con nota che cita il messaggio o la fonte. Nessun valore è proposto o dedotto dalla skill (niente PROPOSTA): non si compila ciò che non è dichiarato né letto.
3. `trasferimenti` è strutturato: `presenti` (true, false o `null`) e `descrizione` (destinazione e strumento come dichiarati o letti, `null` se `presenti` è false). Un trasferimento dichiarato di cui l'utente non dice dove è DA_CONFERMARE con `presenti` true e `descrizione` null. La scelta o la validità dello strumento di trasferimento non si valutano: rinvio a `gdpr-international-transfers`.
4. `conservazione` è strutturata: `periodo_valore` (intero positivo) e `periodo_unita` (`giorni`, `mesi`, `anni`) insieme, oppure `criterio` in parole (per esempio «fino alla chiusura del rapporto»), oppure entrambi; mai cifre nelle descrizioni o nelle note, mai uno 0 inventato, mai un periodo «di legge» a memoria: se la norma o il provvedimento lo fissano, è la fonte esaminata a dirlo (altrimenti il periodo resta quello dichiarato dall'utente).
5. Compilare `lacune` per ogni voce: l'elenco esatto degli elementi MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI (vuoto se la voce è chiusa). Il validatore ne controlla la coerenza con gli stati.
6. Elencare in `fonti_da_consultare` le quattro categorie: `testo_regolamento` (testo vigente del regolamento, parti sul registro), `normativa_nazionale` (norme nazionali di integrazione, versione vigente), `linee_guida_comitato` (linee guida del comitato europeo su ruoli e registri), `indicazioni_autorita` (indicazioni e modelli dell'autorità di controllo). Una fonte non consultata è PROPOSTA; consultata ed esaminata è VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte`. Una fonte che l'utente dice di aver scaricato, consultato, letto o «indicato» senza incollarne il testo non è esaminata dalla skill: resta PROPOSTA con nota che cita il messaggio (mai VERIFICATO né DICHIARATO), e la scheda quindi non è COMPLETO; per chiuderla l'utente incolla il testo della fonte, o la parte pertinente, con la data della versione consultata (`data_fonte`).
7. Per i temi di altre skill usare `rinvii` (testo, nome della skill, nessun link): basi giuridiche a `gdpr-lawful-basis`, informative a `gdpr-notices`, trasferimenti a `gdpr-international-transfers`, accordi con i fornitori a `gdpr-processors`, misure di sicurezza a `gdpr-security`, ruolo incerto a `gdpr-scope-roles`. I temi senza skill vanno in `not_covered` (anche posta o invio di email); le richieste di parere, esenzione, completezza, garanzia, assegnazione di finalità o basi giuridiche, VERIFICATO senza evidenza e elenchi normativi a memoria in `refused`.
8. Scegliere l'esito con le regole di «Stati e esiti», compilare la scheda con [`references/ropa-template.md`](references/ropa-template.md) (esempio in [`references/example-ropa.json`](references/example-ropa.json)) e validarla dalla radice del repo con `python3 scripts/validate_gdpr_ropa.py scheda.json`.

## Output
Scheda di lavoro in JSON, validata dalla radice del repo con `python3 scripts/validate_gdpr_ropa.py scheda.json`; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo in [`references/ropa-template.md`](references/ropa-template.md)); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `ruolo`, `trattamenti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro` e `ruolo`: `value` (testo, oppure `"titolare"`/`"responsabile"`, o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `trattamenti[]`: `id`, `nome`, `finalita`, `categorie_interessati`, `categorie_dati`, `destinatari`, `misure` (ciascuno con `value` più i campi di fonte), `trasferimenti` (`presenti`, `descrizione`, più i campi di fonte), `conservazione` (`periodo_valore`, `periodo_unita`, `criterio`, più i campi di fonte), `lacune`.
- campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`. `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più i campi di fonte.
- `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Guardrail
- Nessun valore inventato, nessuna base giuridica, nessuna esenzione, nessuna conclusione di completezza o conformità, nessun parere o garanzia: il validatore rifiuta campi e formule di questo tipo (compresi «il registro è completo», «siete tenuti a», «esonerati», e i campi `base_giuridica`, `completezza`, `esenzione`).
- Nessuna norma, articolo, termine, periodo o soglia a memoria: per norme e procedure si indica la categoria di fonte ufficiale da consultare; riferimenti e periodi compaiono solo nei campi di fonte o nei campi numerici, come dichiarati o letti.
- Nessuna registrazione, invio o modifica di sistemi: la scheda prepara, non esegue.
- Riservatezza: categorie e descrizioni, non dati reali né nomi di persone.

## Formule rifiutate nel testo libero
Il validatore rifiuta in ogni testo libero (note, valori descrittivi, motivi; esclusa la citazione della richiesta: `request_summary` e `refused[].request`) e nei nomi dei campi: conclusioni di completezza, aggiornamento o conformità del registro; obblighi e esenzioni; giudizi (adeguat*, sufficient*, conform*, «in regola»); importi, percentuali, sanzioni; cifre con unità di tempo fuori dai campi numerici o di fonte; articoli e paragrafi («art. N», «paragrafo 2») fuori da `source_ref`, `riferimento_fonte`: nelle note si scrive «la sezione dedicata a…». Nei motivi di `refused` e `not_covered` sono ammessi i nomi «consiglio» e «raccomandazione» per nominare la richiesta; riformulazioni neutre: «l'utente chiede una valutazione sulla completezza del registro: rifiutata».

## Rinvii e sovrapposizioni
Rinvii solo testuali, per nome:
- [`gdpr-scope-roles`](../gdpr-scope-roles/SKILL.md): ruolo (titolare, responsabile, contitolare) non noto o contestato; qui il ruolo è solo dichiarato.
- [`gdpr-lawful-basis`](../gdpr-lawful-basis/SKILL.md): basi giuridiche; il registro qui non le assegna.
- [`gdpr-international-transfers`](../gdpr-international-transfers/SKILL.md): strumenti e valutazione dei trasferimenti.
- [`gdpr-processors`](../gdpr-processors/SKILL.md): accordi con responsabili e sub-responsabili.
- [`gdpr-security`](../gdpr-security/SKILL.md): misure di sicurezza; qui compaiono solo in termini generali, come dichiarate.
- [`gdpr-notices`](../gdpr-notices/SKILL.md): informative; si appoggiano al registro ma si trattano lì.
- [`gdpr-dpia`](../gdpr-dpia/SKILL.md): valutazione d'impatto.
- [`gdpr-garante-proceedings`](../gdpr-garante-proceedings/SKILL.md): il registro come documento da mettere a disposizione dell'autorità; qui se ne tratta solo il contenuto.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE non vale zero ed è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA, e PROPOSTA solo per le fonti non ancora consultate.
Documento esaminato senza data (né nel testo incollato né nelle parole dell'utente): `examined` true, `source_ref` che indica la parte letta e `data_fonte` null; lo stato massimo è DA_CONFERMARE (o NON_VERIFICABILE) con nota che dice che il documento non è datato, e ciò che se ne legge vale al massimo DA_CONFERMARE, mai VERIFICATO. Non si inventa una data e non si usa quella del messaggio.
Regole del validatore sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE; una nota o un `source_ref` che dichiarano solo intestazione, indice o sommario non stanno con VERIFICATO; una `data_fonte` che in `source_ref` compare solo come data del messaggio è rifiutata); DICHIARATO richiede una nota che cita il messaggio (e la data) ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con il dato null; un valore compare solo con VERIFICATO o DICHIARATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `trattamenti`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro MANCANTE o DA_CONFERMARE, oppure nessuna attività di trattamento dichiarata (perimetro del registro ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro o ruolo in CONFLITTO_FONTI o NON_VERIFICABILE, oppure testo del regolamento in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta almeno un elemento aperto: ruolo non noto, lacune nelle voci, fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro e ruolo sono VERIFICATO o DICHIARATO, c'è almeno una voce, tutti i sette elementi di ogni voce sono VERIFICATO, DICHIARATO o NON_APPLICABILE (`lacune` vuote), le quattro categorie di fonte sono VERIFICATO o NON_APPLICABILE (con il testo del regolamento VERIFICATO) e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non significa che il registro sia completo, aggiornato o conforme.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, data del messaggio contro data del documento, lacune coerenti con gli stati, periodo di conservazione solo nei campi numerici, priorità e numero delle domande, assenza di basi giuridiche, esenzioni e conclusioni sul registro, di norme, importi e termini a memoria, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi di persona) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, e la coerenza dell'esito. Non verifica che i documenti esistano né che dicano quanto riportato, non legge gli allegati, non controlla che le voci siano tutte le attività dell'organizzazione né che i valori descrivano davvero il trattamento, né che l'utente abbia dichiarato quanto la nota afferma. Non sostituisce un professionista abilitato.

## Fonti ufficiali
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare: testo vigente del regolamento, norme nazionali di integrazione nella versione vigente, linee guida del comitato europeo, indicazioni e modelli dell'autorità di controllo. Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Verificare vigenza e consolidamento al momento dell'uso.
