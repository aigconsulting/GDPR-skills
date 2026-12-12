---
name: gdpr-lawful-basis
description: Preparare la scheda di lavoro che documenta, per ciascun trattamento, la base giuridica dichiarata dall'utente e le condizioni dichiarate, senza scegliere né qualificare la base e senza giudicare consenso o interesse legittimo.
---

# Basi giuridiche: scheda di lavoro

## Obiettivo
Documentare, trattamento per trattamento, ciò che l'utente dichiara (o un documento esaminato riporta) sulla finalità, sulla base giuridica, sulle condizioni dichiarate per quella base e sulla presenza di dati particolari con la relativa condizione dichiarata, con l'elenco delle lacune per voce e le fonti ufficiali da consultare. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_gdpr_lawful_basis.py`](../scripts/validate_gdpr_lawful_basis.py).

La skill NON sceglie, NON propone e NON qualifica la base giuridica: la base è riportata come DICHIARATO (dall'utente o da un documento esaminato) oppure resta DA_CONFERMARE o MANCANTE. NON giudica se un consenso sia valido, NON giudica se l'interesse legittimo prevalga, NON conclude sulla liceità del trattamento, NON dà pareri né garanzie e NON sostituisce un professionista abilitato. Chi chiede «quale base devo usare?», «il consenso è valido?» o «prevale il nostro interesse?» riceve un rifiuto scritto (`refused`). Come per le altre schede del repo, si registrano fatti e fonti, non conclusioni.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto.
- Stato membro, come lo dichiara l'utente. Sede, città, lingua, dominio o nome dell'ente non bastano: con un indizio il dato è DA_CONFERMARE, con nota che cita l'indizio, e la prima domanda è «in quale Stato membro?». Finché lo Stato non è dichiarato come Italia le fonti restano per categoria, senza nominare autorità, portali o atti italiani. Se l'utente dichiara di non operare nell'Unione: NON_APPLICABILE con nota che cita il messaggio.
- Trattamenti: una voce per trattamento, con il nome dato dall'utente. Per ciascuno: finalità; base dichiarata; condizioni dichiarate per quella base (con le parole dell'utente, per esempio come riferisce di raccogliere il consenso o quale documento descrive l'interesse); dati particolari (`true`, `false` o `null`, come dichiarato) e, solo se presenti, la condizione dichiarata.
- Documenti (registro, modulo, nota interna): un documento solo citato o «ricevuto» o «letto» dall'utente e non incollato non è esaminato dalla skill (`fornito` false, DICHIARATO). Testo incollato: esaminato solo per la parte incollata. Ogni documento esaminato dichiara la `copertura`: `integrale` (testo completo), `estratto` (una parte) o `solo_indice` (intestazione, indice o sommario). VERIFICATO solo con testo integrale esaminato, `source_ref` che indica il punto e `data_fonte` completa = data del DOCUMENTO (non quella del messaggio); con un estratto o con il solo indice lo stato massimo è DA_CONFERMARE con nota.
- Nessun dato personale di persone fisiche nel testo della scheda: si usano ruoli e categorie; il nome dell'azienda è ammesso.
Domande: una per dato aperto, un solo punto interrogativo, al massimo 3; i dati essenziali sono `stato_membro` e `trattamenti` (almeno uno): se ne sono aperti N le domande sono almeno min(3, N), con lo Stato membro per primo. `resolves` è il nome del campo oppure l'id di un elemento aperto nella forma `<id voce>.<elemento>` (per esempio `t1.base_dichiarata`), o l'id di un documento o di una fonte, solo se il dato è aperto.

## Procedura
1. Registrare lo Stato membro come DICHIARATO (nota che cita il messaggio e la data). Una dichiarazione in chat non è mai VERIFICATO. Con Stato membro NON_APPLICABILE: esito PARZIALE con motivo, nessuna voce e nessuna domanda.
2. Per ogni trattamento aggiungere una voce in `trattamenti` con `id`, `nome` e i cinque elementi `finalita`, `base_dichiarata`, `condizioni_dichiarate`, `dati_particolari`, `condizione_dati_particolari`, più `documento_ids` (id dei documenti che li riportano, anche vuoto) e `lacune`. Ogni elemento porta uno stato: DICHIARATO se lo dice l'utente; VERIFICATO solo se letto in un documento fornito ed esaminato (e la voce rimanda a un documento VERIFICATO in `documento_ids`); MANCANTE (`null`) se non c'è; DA_CONFERMARE se l'utente è incerto o si contraddice (nota con le due versioni, valore `null`: la skill non sceglie fra le versioni); CONFLITTO_FONTI se due documenti esaminati e distinti riportano valori diversi (valore `null`). Nessun valore è proposto o dedotto dalla skill (niente PROPOSTA): la base non si compila se non è dichiarata né letta.
3. `base_dichiarata` usa etichette neutre che riportano ciò che l'utente dichiara: `consenso`, `contratto`, `obbligo_legale`, `interessi_vitali`, `compito_interesse_pubblico`, `interesse_legittimo`, `altra_base_dichiarata` (con le parole dell'utente in nota). Le etichette non qualificano nulla: la skill non verifica che la base dichiarata sia quella pertinente.
4. `dati_particolari` è un fatto dichiarato. Se dichiarato `false`, `condizione_dati_particolari` è NON_APPLICABILE (valore `null`, nota che cita il messaggio); se dichiarato `true`, la condizione è dichiarata, oppure MANCANTE se l'utente non la indica. Non si deduce la presenza di dati particolari dalla finalità o dalle categorie di dati.
5. Compilare `lacune` per ogni voce: l'elenco esatto degli elementi MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI (vuoto se la voce è chiusa). Il validatore ne controlla la coerenza con gli stati.
6. Elencare in `fonti_da_consultare` le quattro categorie: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. Non consultata: PROPOSTA; consultata ed esaminata: VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte`. Una fonte che l'utente dice di aver scaricato, consultato, letto o «indicato» senza incollarne il testo non è esaminata dalla skill: resta PROPOSTA con nota che cita il messaggio (mai VERIFICATO né DICHIARATO), e la scheda quindi non è COMPLETO; per chiuderla l'utente incolla il testo della fonte, o la parte pertinente, con la data della versione consultata (`data_fonte`).
7. Per i temi di altre skill usare `rinvii` (solo testo, nome della skill, nessun link): ambito e ruoli a `gdpr-scope-roles`, contenuto dell'informativa a `gdpr-notices`, registro a `gdpr-ropa`, valutazione d'impatto a `gdpr-dpia`, cookie e marketing a `gdpr-cookies-marketing`, disciplina italiana a `gdpr-italy`. I temi senza skill (anche invio di email o scelta di un prodotto) in `not_covered`; le richieste di scelta della base, giudizio su consenso o interesse legittimo, parere, garanzia e VERIFICATO senza evidenza in `refused`.
8. Scegliere l'esito con le regole di «Stati e esiti», compilare con [`references/lawful-basis-template.md`](references/lawful-basis-template.md) (esempio: [`references/example-lawful-basis.json`](references/example-lawful-basis.json)) e validare dalla radice del repo con `python3 scripts/validate_gdpr_lawful_basis.py scheda.json`.

## Output
Scheda di lavoro in JSON; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo nel template); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `trattamenti`, `documenti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro` e gli elementi di `trattamenti[]`: `value` (testo, etichetta di base, `true`/`false` per `dati_particolari`, o `null`) più i campi di fonte `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `trattamenti[]`: `id`, `nome`, `finalita`, `base_dichiarata`, `condizioni_dichiarate`, `dati_particolari`, `condizione_dati_particolari`, `documento_ids`, `lacune`.
- `documenti[]`: `id`, `categoria` (`registro_trattamenti`, `modulo_consenso`, `nota_interna`, `altro`), `descrizione`, `origine` (`dichiarato_utente` o `proposto`), `fornito`, `copertura` (`integrale`, `estratto`, `solo_indice` o `null`), più i campi di fonte.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più i campi di fonte. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Guardrail
- Nessuna scelta, proposta o qualificazione della base, nessun giudizio su consenso o interesse legittimo, nessuna conclusione di liceità o conformità: il validatore rifiuta campi (`base_giuridica`, `base_consigliata`, `validita_consenso`, `prevalenza`, …) e formule come «il consenso è valido», «l'interesse legittimo prevale», «la base corretta è», «usate il contratto».
- Nessuna norma, articolo, soglia, termine, importo o sanzione a memoria: per norme e atti si indica la categoria di fonte da consultare; i riferimenti compaiono solo nei campi di fonte.
- Nessun invio, registrazione o modifica di sistemi: la scheda prepara, non esegue.
- Riservatezza: categorie e funzioni, non dati reali né nomi di persone.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non ancora consultate.
Regole sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE) e, per un documento, copertura integrale; DICHIARATO richiede una nota che cita il messaggio ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con dato null; un documento non fornito non è mai VERIFICATO; un valore compare solo con VERIFICATO o DICHIARATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `trattamenti`, `documenti`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro MANCANTE o DA_CONFERMARE, oppure nessun trattamento dichiarato (perimetro ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro in CONFLITTO_FONTI o NON_VERIFICABILE, oppure testo del regolamento in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta un elemento aperto: lacune nelle voci (base non dichiarata, condizioni mancanti, dati particolari da confermare), documenti non forniti o non integrali, fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro è noto, ogni voce ha `lacune` vuote, i documenti citati sono VERIFICATO, le quattro categorie di fonte sono VERIFICATO e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non dice che le basi dichiarate siano corrette.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, copertura e date dei documenti, lacune coerenti con gli stati, priorità e numero delle domande, assenza di basi proposte o scelte e di giudizi su consenso, interesse legittimo e liceità, di norme, importi e termini a memoria, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, e la coerenza dell'esito. Non verifica che i documenti esistano o dicano quanto riportato, né che la base dichiarata sia pertinente, né la correttezza giuridica; la `copertura` è dichiarata dalla scheda, non accertata. Non sostituisce un professionista abilitato.

## Fonti ufficiali di partenza
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare: testo vigente del regolamento (parti sulle basi giuridiche e sulle categorie particolari di dati), normativa nazionale di integrazione, linee guida del comitato europeo sul consenso e sulle basi giuridiche, provvedimenti e indicazioni dell'autorità di controllo. Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Le URL sono punti di partenza: verificare consolidamento, aggiornamenti e decorrenza al momento dell'uso.
