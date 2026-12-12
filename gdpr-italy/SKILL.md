---
name: gdpr-italy
description: Preparare la scheda di lavoro sulle specificità nazionali italiane (fatti dichiarati per ambito di lavoro e fonti nazionali da consultare per categoria: atto nazionale, atti di settore, provvedimenti dell'autorità) senza citare a memoria il contenuto normativo e senza giudicare la conformità.
---

# Normativa italiana privacy: scheda di lavoro

## Obiettivo
Raccogliere, per gli ambiti in cui l'utente chiede le specificità italiane (pubblica amministrazione, sanità, lavoro, minori, altro), i fatti che l'utente dichiara sul trattamento e le fonti nazionali da consultare per categoria (atto nazionale di integrazione, atti di settore, provvedimenti e linee guida dell'autorità di controllo), collegando a ciascun ambito le fonti pertinenti e segnalando le lacune (fatto non noto, fonte non ancora esaminata). La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_gdpr_italy.py`](../scripts/validate_gdpr_italy.py).

La skill NON riporta a memoria che cosa prevedano la legge italiana, il Codice o i provvedimenti dell'autorità (età, soglie, termini, divieti, procedure, articoli): indica dove leggerlo. NON giudica la conformità, NON stabilisce se una norma si applichi al caso, NON dà pareri né garanzie e NON sostituisce un professionista abilitato. Chi chiede «cosa prevede la legge italiana per i dipendenti?», «siamo in regola?» o «da che età i minori possono acconsentire?» riceve un rifiuto scritto (`refused`) e il rinvio alla fonte ufficiale da consultare.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto.
- Stato membro, come lo dichiara l'utente. **L'Italia vale solo se l'utente la dichiara espressamente** («siamo in Italia»): sede, città, lingua, dominio, forma o nome dell'ente non bastano e non si usano per dedurla; con un indizio il dato è DA_CONFERMARE con nota che cita l'indizio e `value` null, e la prima domanda è «in quale Stato membro?». Se l'utente dichiara un altro Stato membro o di non operare nell'Unione, la skill non si applica (esito PARZIALE con motivo, nessuna voce). Finché lo Stato non è dichiarato come Italia le fonti restano per categoria, senza nominare autorità, portali o atti italiani.
- Procedimento dell'autorità (`procedimento_autorita_dichiarato`): `true`, `false` o `null`, come dichiarato. Se `true`, serve il rinvio testuale a `gdpr-garante-proceedings`.
- Ambiti (`ambiti`): una voce per settore o trattamento su cui l'utente chiede le specificità. `etichetta` è una **etichetta di lavoro** (`pubblica_amministrazione`, `sanita`, `lavoro`, `minori`, `altro_dichiarato`), non una classificazione normativa; `fatto` è ciò che l'utente dichiara sul trattamento (testo breve, senza cifre né norme); `fonti_ids` sono gli id delle voci di `fonti_da_consultare` pertinenti all'ambito.
- Fonti nazionali: la skill non ricorda il loro contenuto. Un testo letto dall'utente e non incollato non è esaminato; solo un testo incollato ed esaminato (con data della fonte completa) porta una fonte a VERIFICATO.
Domande: una per dato aperto, un solo punto interrogativo, al massimo 3; i dati essenziali sono `stato_membro` e `ambiti` (almeno uno): se ne sono aperti N le domande sono almeno min(3, N), con lo Stato membro per primo. `resolves` è il nome del campo (`stato_membro`, `ambiti`, `procedimento_autorita_dichiarato`), `<id ambito>.fatto`, o l'id di una fonte, solo se il dato è aperto.

## Procedura
1. Registrare lo Stato membro come DICHIARATO (nota che cita il messaggio e la data). Una dichiarazione in chat non è mai VERIFICATO. Con Stato membro diverso dall'Italia o NON_APPLICABILE: esito PARZIALE con motivo; `ambiti`, `fonti_da_consultare` e `questions` vuoti.
2. Registrare `procedimento_autorita_dichiarato` come dichiarato (DICHIARATO; MANCANTE con `null` se l'utente non ne parla).
3. Per ogni ambito aggiungere una voce con `id`, `etichetta`, `fatto` e `fonti_ids`. Il fatto porta uno stato: DICHIARATO con nota che cita il messaggio e la data; MANCANTE con `null`; DA_CONFERMARE se l'utente è incerto o si contraddice (nota con le due versioni, valore `null`); VERIFICATO solo se letto in un documento fornito ed esaminato (`examined` true, `source_ref`, `data_fonte`); CONFLITTO_FONTI se due documenti esaminati e distinti divergono (valore `null`, `fonti` con le due voci); NON_APPLICABILE solo se l'utente lo dichiara.
4. Elencare in `fonti_da_consultare` le quattro categorie, anche con più voci per categoria (per esempio una per ambito): `testo_regolamento`, `atto_nazionale` (norme nazionali di integrazione, versione vigente), `atti_settoriali` (norme nazionali di settore pertinenti agli ambiti), `provvedimenti_autorita` (provvedimenti, linee guida e indicazioni dell'autorità di controllo). Non consultata: PROPOSTA; consultata ed esaminata: VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte` (dove, nel testo esaminato, si legge ciò che si riporta). La descrizione dice quale categoria o documento consultare, mai che cosa dica. Una fonte che l'utente dice di aver scaricato, consultato, letto o «indicato» senza incollarne il testo non è esaminata dalla skill: resta PROPOSTA con nota che cita il messaggio (mai VERIFICATO né DICHIARATO), e la scheda quindi non è COMPLETO; per chiuderla l'utente incolla il testo della fonte, o la parte pertinente, con la data della versione consultata (`data_fonte`).
5. Compilare `lacune` per ambito: `fatto` se il fatto è MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; `fonte_nazionale` se nessuna fonte collegata è VERIFICATO. Elenco esatto: non è un giudizio, dice solo che il fatto non è noto o la fonte non è ancora esaminata.
6. Per i temi di altre skill usare `rinvii` (solo testo, nome della skill, nessun link): procedimenti dell'autorità `gdpr-garante-proceedings` (obbligatorio con procedimento dichiarato), ruoli e ambito `gdpr-scope-roles`, basi giuridiche `gdpr-lawful-basis`, informative `gdpr-notices`, diritti degli interessati `gdpr-data-subject-rights`, violazioni `gdpr-breach`, responsabile della protezione dei dati `gdpr-dpo`. I temi senza skill in `not_covered`; le richieste del contenuto di una norma a memoria, di giudizio di conformità, di parere, di garanzia e VERIFICATO senza evidenza in `refused`.
7. Scegliere l'esito con le regole di «Stati e esiti», compilare con [`references/italy-template.md`](references/italy-template.md) (esempio: [`references/example-italy.json`](references/example-italy.json)) e validare dalla radice del repo con `python3 scripts/validate_gdpr_italy.py scheda.json`.

## Output
Scheda di lavoro in JSON; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo nel template); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `procedimento_autorita_dichiarato`, `ambiti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro`, `procedimento_autorita_dichiarato`: `value` (testo, `true`/`false` o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `ambiti[]`: `id`, `etichetta`, `fatto` (`value` più i campi di fonte), `fonti_ids`, `lacune`.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più i campi di fonte. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Guardrail
- Nessun contenuto normativo italiano a memoria: il validatore rifiuta campi (`contenuto_normativo`, `sintesi_normativa`, `requisiti`, `obbligo`, …) e formule come «la normativa italiana prevede», «il Garante impone», «in Italia è obbligatorio», un'età espressa in anni, articoli, termini e soglie fuori dai campi di fonte.
- Nessun giudizio di conformità o di applicabilità della norma al caso: la skill ordina fatti e fonti, non conclude.
- Nessuna norma, articolo, soglia, termine, importo o sanzione a memoria: i riferimenti compaiono solo nei campi di fonte (`riferimento_fonte`, `source_ref`).
- Riservatezza: categorie e funzioni, non dati reali né nomi di persone; il testo delle fonti non si ricopia.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non ancora consultate.
Regole sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE; una nota o un `source_ref` che dichiarano solo intestazione, indice o sommario non stanno con VERIFICATO); una fonte VERIFICATO ha anche `riferimento_fonte`; DICHIARATO richiede una nota che cita il messaggio ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con dato null; un documento non fornito non è mai VERIFICATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato diverso dall'Italia, o fuori dall'Unione): esito PARZIALE con motivo; `ambiti`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro MANCANTE o DA_CONFERMARE (Italia non dichiarata), oppure nessun ambito dichiarato (perimetro ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro in CONFLITTO_FONTI o NON_VERIFICABILE, oppure atto nazionale o provvedimenti dell'autorità in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta un elemento aperto: procedimento dell'autorità non dichiarato, fatti MANCANTE, da confermare o in conflitto, fonti nazionali non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se l'Italia è dichiarata (VERIFICATO o DICHIARATO), il procedimento dell'autorità è dichiarato, ogni fatto è VERIFICATO, DICHIARATO o NON_APPLICABILE dichiarato, ogni ambito ha almeno una fonte collegata VERIFICATO, le quattro categorie di fonte sono VERIFICATO e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non dice che la disciplina nazionale sia stata rispettata né quale sia il suo contenuto.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, Stato membro Italia solo se dichiarato, etichette di lavoro degli ambiti, collegamenti per id esistente fra ambiti e fonti, lacune coerenti con gli stati e con le fonti esaminate, rinvio obbligatorio a `gdpr-garante-proceedings`, priorità e numero delle domande, assenza di giudizi, di formule che riportano il contenuto della norma, di articoli, importi e termini a memoria, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, e la coerenza dell'esito. Non legge le fonti: non verifica che esistano né che dicano quanto riportato; non riconosce ogni modo di riportare a memoria il contenuto di una norma; non verifica che le fonti collegate a un ambito siano davvero pertinenti; non verifica la correttezza giuridica. Non sostituisce un professionista abilitato.

## Fonti ufficiali di partenza
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare: testo vigente del regolamento, atto nazionale di integrazione nella versione vigente (con le modifiche successive), atti nazionali di settore pertinenti agli ambiti, provvedimenti, linee guida e indicazioni dell'autorità di controllo, distinguendo per ciascuno il valore giuridico. Le URL sono punti di partenza: verificare consolidamento, aggiornamenti e decorrenza al momento dell'uso.
