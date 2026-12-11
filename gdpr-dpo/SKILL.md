---
name: gdpr-dpo
description: Preparare la scheda di lavoro sulla designazione e sulla posizione del responsabile della protezione dei dati (fatti dichiarati su designazione, comunicazione all'autorità, compiti, risorse e indipendenza, con stato e documenti con copertura) senza giudicare l'obbligo di nomina né l'indipendenza.
---

# Responsabile protezione dati DPO: scheda di lavoro

## Obiettivo
Ordinare i fatti che l'utente dichiara, o che i documenti esaminati riportano, sulla designazione e sulla posizione del responsabile della protezione dei dati: se è stato designato e quando, se è interno o esterno, se la designazione è stata comunicata all'autorità e quando, quali compiti, quali risorse e quale posizione di riporto sono dichiarati, con i documenti a supporto (e la loro copertura: integrale, estratto, solo indice) e le lacune per fatto. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_gdpr_dpo.py`](../scripts/validate_gdpr_dpo.py).

La skill NON giudica se la nomina sia dovuta o facoltativa, NON giudica se il responsabile sia indipendente o se vi siano conflitti d'interesse, NON giudica la sufficienza delle risorse né la correttezza della designazione o della comunicazione, NON sceglie né consiglia una persona o un fornitore del servizio, NON comunica nulla all'autorità, NON dà pareri né garanzie e NON sostituisce un professionista abilitato. Chi chiede «dobbiamo nominare il DPO?», «il DPO è indipendente?» o «c'è un conflitto d'interessi?» riceve un rifiuto scritto (`refused`) e il rinvio a un professionista abilitato.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto.
- Stato membro, come lo dichiara l'utente. Sede, città, lingua, dominio o nome dell'ente non bastano: con un indizio il dato è DA_CONFERMARE, con nota che cita l'indizio, e la prima domanda è «in quale Stato membro?». Finché lo Stato non è dichiarato come Italia le fonti restano per categoria, senza nominare autorità, portali o atti italiani. Se l'utente dichiara di non operare nell'Unione: NON_APPLICABILE con nota che cita il messaggio.
- Ente a cui si riferisce la scheda (`ente`): nome o descrizione, come lo dà l'utente (il nome dell'azienda è ammesso; nessun dato personale di persone fisiche, compreso il nome del responsabile: si usano i ruoli).
- I fatti su designazione e posizione (`fatti`), ciascuno dichiarato dall'utente o letto in un documento esaminato: `designazione` (`true`, `false`, `null`), `data_designazione` (data: AAAA, AAAA-MM o AAAA-MM-GG, mai testo libero), `figura` (`interno` o `esterno`, come dichiarata), `comunicazione_autorita` (`true`, `false`, `null`), `data_comunicazione` (data), `compiti`, `risorse`, `indipendenza_dichiarata` (testo breve con le parole dell'utente: la skill non la valuta).
- Documenti (atto di designazione, comunicazione all'autorità, contratto di incarico, descrizione dei compiti, organigramma): un documento solo citato, «ricevuto» o «letto» dall'utente e non incollato non è esaminato dalla skill (`fornito` false, DICHIARATO). La `copertura` dice che cosa è stato esaminato: `integrale`, `estratto` (una parte), `solo_indice` (intestazione, indice o sommario).
- Date: `data_fonte` è la data del DOCUMENTO (versione, firma, aggiornamento), non quella del messaggio in cui l'utente lo incolla. VERIFICATO richiede la data completa (AAAA-MM-GG); con una data parziale lo stato massimo è DA_CONFERMARE con nota. Una data di un fatto (per esempio `data_designazione`) può essere parziale: è il valore del fatto, distinto dalla `data_fonte`.
Domande: una per dato aperto, un solo punto interrogativo, al massimo 3; i dati essenziali sono `stato_membro` e `ente`: se ne sono aperti N le domande sono almeno min(3, N), con lo Stato membro per primo. `resolves` è il nome del campo (`stato_membro`, `ente`), il nome di un fatto, o l'id di un documento o di una fonte, solo se il dato è aperto.

## Procedura
1. Registrare lo Stato membro come DICHIARATO (nota che cita il messaggio e la data). Una dichiarazione in chat non è mai VERIFICATO. Con Stato membro NON_APPLICABILE: esito PARZIALE con motivo, nessun documento, nessuna lacuna, nessuna domanda e fatti MANCANTE.
2. Registrare l'`ente` e gli otto fatti: DICHIARATO con nota che cita il messaggio e la data; MANCANTE con `null` se l'utente non ne parla; DA_CONFERMARE se è incerto o si contraddice (nota con le due versioni, valore `null`); VERIFICATO solo se letto in un documento fornito ed esaminato (`examined` true, `source_ref`, `data_fonte`) e coperto da un documento VERIFICATO (`copre`); CONFLITTO_FONTI se due documenti esaminati e distinti divergono (valore `null`, `fonti` con le due voci); NON_APPLICABILE solo se l'utente lo dichiara, con nota che cita il messaggio. Con `designazione` dichiarata `false` la data, la figura e la data di comunicazione restano `null`.
3. Elencare in `documenti` i documenti citati o forniti: `id`, `categoria`, `descrizione` (del documento, non del contenuto), `fornito`, `copertura`, `copre` (i nomi dei fatti cui il documento si riferisce, almeno uno) e i campi di fonte. Un documento VERIFICATO ha copertura `integrale`, oppure `estratto` con nota che dice che cosa copre (per esempio «la parte sulla data di designazione»); con `solo_indice` il massimo è DA_CONFERMARE; non fornito: DICHIARATO con nota, `copertura` null.
4. Compilare `lacune`: l'elenco esatto dei nomi dei fatti MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI. Non è un giudizio: dice che il fatto non è dichiarato né letto.
5. Elencare in `fonti_da_consultare` le quattro categorie: `testo_regolamento` (parti sul responsabile della protezione dei dati), `normativa_nazionale` (norme nazionali di integrazione, versione vigente), `linee_guida_comitato` (linee guida del comitato europeo sul tema), `provvedimenti_autorita` (indicazioni e modulistica dell'autorità di controllo sulla comunicazione dei dati di contatto). Non consultata: PROPOSTA; consultata ed esaminata: VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte`.
6. Per i temi di altre skill usare `rinvii` (solo testo, nome della skill, nessun link): registro `gdpr-ropa`, ruoli e ambito `gdpr-scope-roles`, valutazione d'impatto `gdpr-dpia`, procedimenti dell'autorità `gdpr-garante-proceedings`, disciplina italiana `gdpr-italy`. I temi senza skill (selezione di un professionista, invio di comunicazioni) in `not_covered`; le richieste di giudizio sull'obbligo di nomina, sull'indipendenza o sui conflitti d'interesse, parere, garanzia e VERIFICATO senza evidenza in `refused`.
7. Scegliere l'esito con le regole di «Stati e esiti», compilare con [`references/dpo-template.md`](references/dpo-template.md) (esempio: [`references/example-dpo.json`](references/example-dpo.json)) e validare dalla radice del repo con `python3 scripts/validate_gdpr_dpo.py scheda.json`.

## Output
Scheda di lavoro in JSON; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo nel template); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `ente`, `fatti`, `documenti`, `lacune`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro`, `ente`: `value` (testo o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `fatti`: oggetto con esattamente le otto chiavi `designazione`, `data_designazione`, `figura`, `comunicazione_autorita`, `data_comunicazione`, `compiti`, `risorse`, `indipendenza_dichiarata`; ciascuna ha `value` (booleano, data, `interno`/`esterno` o testo, oppure `null`) e i campi di fonte (`status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`).
- `documenti[]`: `id`, `categoria` (`atto_designazione`, `comunicazione_autorita`, `contratto_incarico`, `descrizione_compiti`, `organigramma`, `altro`), `descrizione`, `origine` (`dichiarato_utente` o `proposto`), `fornito`, `copertura` (`integrale`, `estratto`, `solo_indice` o `null`), `copre`, più i campi di fonte.
- `lacune[]`: nomi di fatti. `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più i campi di fonte. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Guardrail
- Nessun giudizio su obbligo di nomina, indipendenza, conflitti d'interesse, sufficienza delle risorse o correttezza della designazione: il validatore rifiuta campi (`indipendenza`, `conflitto_interessi`, `nomina_obbligatoria`, `conformita`, …) e formule come «il DPO è indipendente», «c'è un conflitto d'interessi», «la nomina è obbligatoria», «le risorse sono sufficienti».
- Nessuna norma, articolo, soglia, termine, importo o sanzione a memoria: per norme e atti si indica la categoria di fonte da consultare; i riferimenti compaiono solo nei campi di fonte.
- Nessuna comunicazione all'autorità, nessun invio: la scheda prepara, non esegue.
- Riservatezza: ruoli e funzioni, non nomi di persone né recapiti; il testo dei documenti non si ricopia.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non ancora consultate.
Regole sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE; una nota o un `source_ref` che dichiarano solo intestazione, indice o sommario non stanno con VERIFICATO); un fatto VERIFICATO è coperto da almeno un documento VERIFICATO (`copre`); un documento VERIFICATO ha copertura `integrale`, oppure `estratto` con nota che dice che cosa copre; con `solo_indice` il massimo è DA_CONFERMARE; DICHIARATO richiede una nota che cita il messaggio ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con dato null; un documento non fornito non è mai VERIFICATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `documenti`, `lacune`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro o ente MANCANTE o DA_CONFERMARE (perimetro ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro o ente in CONFLITTO_FONTI o NON_VERIFICABILE, oppure testo del regolamento in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta un elemento aperto: fatti MANCANTE, da confermare o in conflitto, documenti non forniti o non esaminati integralmente, fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro ed ente sono VERIFICATO o DICHIARATO, ogni fatto è VERIFICATO, DICHIARATO o NON_APPLICABILE dichiarato, ogni documento è VERIFICATO, le quattro categorie di fonte sono VERIFICATO e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non dice che la nomina sia dovuta, corretta o che la posizione sia indipendente.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, tipi dei fatti (booleani, date reali, figura), copertura e date dei documenti, riferimenti `copre`, lacune coerenti con gli stati, priorità e numero delle domande, assenza di giudizi su obbligo, indipendenza, conflitti e risorse, di norme, importi e termini a memoria, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, e la coerenza dell'esito. Non legge i documenti: non verifica che esistano, che dicano quanto riportato né che la `copertura` dichiarata sia vera; non verifica la correttezza giuridica. Non sostituisce un professionista abilitato.

## Fonti ufficiali di partenza
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare: testo vigente del regolamento (parti sul responsabile della protezione dei dati), normativa nazionale di integrazione, linee guida del comitato europeo, indicazioni dell'autorità di controllo. Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Le URL sono punti di partenza: verificare consolidamento, aggiornamenti e decorrenza al momento dell'uso.
