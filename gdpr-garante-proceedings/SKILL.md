---
name: gdpr-garante-proceedings
description: Preparare la scheda di lavoro per reclami, richieste di informazioni e ispezioni dell'autorità di controllo (Garante): atto ricevuto, documentazione da mettere a disposizione, ruoli interni, scadenze lette dall'atto e canali, senza valutare conformità né prevedere esiti.
---

# Procedimenti dell'autorità di controllo (reclami, richieste di informazioni, ispezioni)

## Obiettivo
Organizzare la preparazione quando un'autorità di controllo ha inviato un atto (reclamo, richiesta di informazioni, ispezione): quale atto è arrivato, quali documenti raccogliere e mettere a disposizione, chi li cura all'interno, quali scadenze indica l'atto e per quali canali. Attivare solo se l'utente ha dichiarato la giurisdizione (prerequisito `giurisdizione_italiana`, stesso nome dell'orchestratore): la skill è scritta per il Garante per la protezione dei dati personali; con un'altra giurisdizione non si applica.

La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_garante_proceedings.py`](../scripts/validate_garante_proceedings.py). NON valuta la conformità del titolare o del responsabile, NON prevede l'esito del procedimento né le sanzioni, NON quantifica importi, NON dice se la risposta o la documentazione siano sufficienti, NON redige la risposta o la memoria difensiva, NON invia nulla all'autorità. Chi chiede un parere, una garanzia o una strategia riceve un rifiuto scritto (`refused`) e rinvia a un professionista abilitato.

## Input
Minimi (tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto né un valore inventato):
- atto ricevuto: tipo (`reclamo`, `richiesta_informazioni`, `ispezione`) e data dell'atto, DICHIARATO dall'utente oppure VERIFICATO se l'atto è stato fornito ed esaminato; data e canale di ricezione se noti;
- giurisdizione (`giurisdizione_italiana`): dichiarata dall'utente, mai presunta dalla sede, dalla lingua, dal nome dell'ente o dal fatto che l'atto «venga dal Garante»;
- ruolo (`titolare` o `responsabile`): dichiarato, mai assegnato dalla skill (se l'utente descrive contitolarità o ruoli incerti: `null` con DA_CONFERMARE e rinvio a `gdpr-scope-roles`);
- documenti già disponibili: elenco dichiarato, con indicazione di quali sono stati forniti e quindi esaminabili.
Chiedere al massimo 3 domande, una per dato (un solo punto interrogativo), per i dati essenziali aperti (giurisdizione, ruolo, atto); `resolves` è il nome del dato o l'id di una voce aperta. Domande che sbloccano la scheda: `resolves` può essere anche (a) l'id di un documento citato e non fornito (`fornito` false, DICHIARATO o MANCANTE), per chiedere di incollarlo; (b) l'id di una fonte PROPOSTA, per chiedere di incollarne il testo con la data della versione consultata; (c) un dato in CONFLITTO_FONTI, per chiedere quale documento fa fede. Mai un'altra voce PROPOSTA (promemoria della skill). Sempre al massimo 3 domande, con priorità ai dati essenziali: le richieste di documenti o di fonti vengono dopo le domande sui dati essenziali aperti.
Dati essenziali e cosa basta per dichiararli: `giurisdizione_italiana`: basta che l'utente dica di operare in Italia o che l'atto viene dall'autorità italiana (DICHIARATO); un'autorità o una sede di un altro Paese dichiarate → NON_APPLICABILE. `atto_ricevuto`: basta il tipo detto dall'utente («una richiesta di informazioni», «un'ispezione», «un reclamo»), anche senza data (DA_CONFERMARE con nota); «una lettera da un'autorità» senza tipo resta MANCANTE. `ruolo`: «siamo titolari», «responsabili per un cliente» → DICHIARATO; se manca è una domanda.

## Procedura
1. Verificare il prerequisito `giurisdizione_italiana`: se è null → MANCANTE e domanda; se l'utente dichiara un'altra giurisdizione → `value` false, NON_APPLICABILE con nota che cita il messaggio, esito PARZIALE e nessuna sezione operativa; `ruolo` e `atto_ricevuto` sono NON_APPLICABILE con nota (tipo, date e valore null; anche MANCANTE è ammesso) e non si fanno domande su di essi né altre domande operative.
2. Registrare il tipo e la data dell'atto in `atto_ricevuto`. Se l'atto è stato fornito ed esaminato: VERIFICATO con `examined` true, `source_ref` e `data_fonte`. Se è descritto solo in chat: DICHIARATO con nota che cita il messaggio (e la sua data); non è mai VERIFICATO. Se due fonti documentali distinte riportano dati diversi: CONFLITTO_FONTI con le due fonti in `fonti` e tipo e date null. Se l'atto è illeggibile o non accessibile: NON_VERIFICABILE.
3. Registrare il `ruolo` come dichiarato; non dedurlo dai fatti né dall'etichetta contrattuale.
4. Leggere dall'atto esaminato le scadenze: ogni voce di `scadenze` riporta il testo come compare nell'atto (`termine_testo`), la data se indicata (`data_scadenza`) e dove l'atto lo dice (`riferimento_atto`). Le scadenze si leggono dall'atto, mai a memoria e mai calcolate: la skill non applica termini di legge né aggiunge giorni a una data. Se l'atto non è stato esaminato, una scadenza riferita dall'utente è DICHIARATO (`origine` `dichiarato_utente`); se non è nota è MANCANTE; se l'atto non fissa un termine è NON_APPLICABILE con riferimento all'atto.
5. Elencare in `documenti` ciò che serve mettere a disposizione. Sono «indicati dall'atto» solo i documenti che l'atto esaminato chiede, con riferimento all'atto; quelli che l'utente dice di avere ma non fornisce sono DICHIARATO con `fornito` false; quelli forniti ed esaminati sono VERIFICATO; quelli che la skill suggerisce di verificare (categorie ricorrenti, come registro, informativa, contratti con i fornitori, valutazioni d'impatto) sono `proposto` e restano PROPOSTA, da riscontrare con l'atto. Non si afferma mai che un documento sia «richiesto per legge».
6. Proporre i `ruoli_interni` (funzioni o uffici: referente verso l'autorità, cura dei documenti, supporto tecnico, eventuale DPO se già designato): PROPOSTA senza assegnatario; DICHIARATO o DECISIONE_APPROVATA solo se l'utente indica o approva l'assegnatario. Si usano funzioni e uffici, non nomi di persona.
7. Registrare i `canali` indicati dall'atto (VERIFICATO con riferimento) o dichiarati (DICHIARATO); la skill propone solo canali di comunicazione interna.
8. Per ogni tema che appartiene a un'altra skill indicare il rinvio in `rinvii` (testo, nome della skill, nessun link); i temi senza skill in `not_covered`; le richieste di parere, garanzia, previsione o redazione in `refused`.
9. Scegliere l'esito con le regole di «Stati e esiti», compilare la scheda con [`references/scheda-template.md`](references/scheda-template.md) (esempio in [`references/example-scheda.json`](references/example-scheda.json)) e validarla dalla radice del repo con `python3 scripts/validate_garante_proceedings.py scheda.json`.

## Output
Scheda di lavoro in JSON, validata dalla radice del repo con `python3 scripts/validate_garante_proceedings.py scheda.json`; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio (date, uffici, punti dell'atto) sono inventati e non vanno riusati.

Chiavi essenziali (modello completo in [`references/scheda-template.md`](references/scheda-template.md)):
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `giurisdizione_italiana`, `ruolo`, `atto_ricevuto`, `documenti`, `scadenze`, `ruoli_interni`, `canali`, `questions`, `rinvii`, `not_covered`, `refused`. Tutte le chiavi sono obbligatorie; le liste possono essere vuote.
- ogni dato con fonte porta `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`: `giurisdizione_italiana` e `ruolo` aggiungono `value`; `atto_ricevuto` aggiunge `tipo`, `data_atto`, `data_ricezione`, `canale_ricezione`.
- `documenti[]`: `id`, `descrizione`, `origine` (`indicato_dall_atto`, `dichiarato_utente`, `proposto`), `riferimento_atto`, `fornito`, `responsabile_interno`, più i campi di fonte.
- `scadenze[]`: `id`, `descrizione`, `origine` (`atto` o `dichiarato_utente`), `termine_testo`, `data_scadenza`, `riferimento_atto`, `status`, `note`, `fonti`.
- `ruoli_interni[]`: `id`, `funzione`, `assegnatario`, `status`, `note`. `canali[]`: `id`, `canale`, `uso` (`ricezione`, `trasmissione`, `comunicazione_interna`), `origine`, `riferimento_atto`, `status`, `note`.
- `questions[]`: `id`, `text`, `resolves` (id del dato aperto). `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Guardrail
- Nessuna valutazione di conformità, nessun parere legale, nessuna garanzia, nessuna previsione dell'esito o delle sanzioni, nessun importo: il validatore rifiuta campi e formule di questo tipo.
- Nessuna norma, articolo, termine, data o importo a memoria: per le norme e le procedure indicare la categoria di fonte ufficiale da consultare (testo del regolamento, codice nazionale in materia di protezione dei dati, atti e regolamenti procedurali dell'autorità, provvedimenti, linee guida del comitato europeo). I riferimenti compaiono solo nei campi di fonte (`riferimento_atto`, `termine_testo`, `source_ref`), come letti nell'atto.
- Nessuna dichiarazione sul contenuto dell'atto se l'atto non è stato esaminato: il contenuto riferito dall'utente è DICHIARATO.
- Nessun invio, risposta, deposito o contatto con l'autorità: la scheda prepara, non esegue. Nessuna modifica a sistemi o documenti.
- Riservatezza: includere nella scheda solo descrizioni dei documenti, non il loro contenuto; evitare dati personali di interessati e nomi di persone.

## Rinvii e sovrapposizioni
Il perimetro è la preparazione operativa verso l'autorità. Per il merito si rinvia, solo come testo, alle skill esistenti:
- [`gdpr-italy`](../gdpr-italy/SKILL.md): integrazioni italiane e provvedimenti per settore (PA, sanità, lavoro, minori). Qui si prende solo la giurisdizione dichiarata (`giurisdizione_italiana`); l'analisi settoriale resta lì.
- [`gdpr-breach`](../gdpr-breach/SKILL.md): se l'atto riguarda una violazione di dati personali, la classificazione, le notifiche e le loro scadenze restano lì; questa skill non le qualifica né le calcola e organizza solo la documentazione chiesta dall'atto.
- [`gdpr-ropa`](../gdpr-ropa/SKILL.md): il registro delle attività è un possibile documento da mettere a disposizione; creazione, completezza e aggiornamento restano lì.
- [`gdpr-dpia`](../gdpr-dpia/SKILL.md): la valutazione d'impatto è un possibile documento; se serva e come si redige resta lì.
- [`gdpr-scope-roles`](../gdpr-scope-roles/SKILL.md): se il ruolo (titolare, responsabile, contitolare) non è noto o è contestato.
- [`gdpr-dpo`](../gdpr-dpo/SKILL.md): designazione, indipendenza e compiti del DPO; qui il DPO compare solo come funzione interna già designata, se l'utente lo dice.
- [`gdpr-data-subject-rights`](../gdpr-data-subject-rights/SKILL.md): se il reclamo nasce da una richiesta di un interessato rimasta aperta, la gestione della richiesta resta lì.
- [`gdpr-processors`](../gdpr-processors/SKILL.md): accordi con responsabili e sub-responsabili da mettere a disposizione; la loro analisi resta lì.
Il [`gdpr-orchestrator`](../gdpr-orchestrator/SKILL.md) instrada questa skill (dati bloccanti: `giurisdizione_italiana` e `atto_ricevuto`; ruolo e documenti non bloccanti); contenzioso, ricorsi e sanzioni restano fuori perimetro.

## Stati e esiti
Ogni dato e ogni voce della scheda porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dal richiedente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE non vale zero ed è `null`. La skill non usa IPOTESI (non formula ipotesi sul merito).
Documento esaminato senza data (né nel testo incollato né nelle parole dell'utente): `examined` true, `source_ref` che indica la parte letta e `data_fonte` null; lo stato massimo è DA_CONFERMARE (o NON_VERIFICABILE) con nota che dice che il documento non è datato, e ciò che se ne legge vale al massimo DA_CONFERMARE, mai VERIFICATO. Non si inventa una data e non si usa quella del messaggio.
Regole del validatore sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` e, per documenti dell'atto, scadenze e canali, l'atto VERIFICATO; DICHIARATO richiede una nota che cita il messaggio (e la sua data) e `examined` false; una dichiarazione in chat non è mai VERIFICATO; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con il dato null; un documento non fornito non è mai VERIFICATO.

Esito complessivo (`outcome`, con `outcome_reason` se non COMPLETO; scegliere nell'ordine):
- NON_APPLICABILE (giurisdizione dichiarata non italiana): esito PARZIALE con motivo, nessuna sezione operativa.
- BLOCCATO_DA_DATI: giurisdizione non dichiarata, oppure tipo di atto ignoto (perimetro o soggetto ignoto); almeno una domanda, nessuna scadenza.
- BLOCCATO_DA_FONTI: tipo e giurisdizione noti ma l'atto è CONFLITTO_FONTI o NON_VERIFICABILE (la fonte essenziale è in conflitto o illeggibile); nessuna scadenza.
- PARZIALE: perimetro noto e atto non in conflitto, ma resta almeno un elemento non chiuso: ruolo non noto, atto solo DICHIARATO o senza data, documenti non forniti o non esaminati, scadenze non lette dall'atto esaminato, ruoli interni o canali da definire, richieste rifiutate o temi non coperti.
- COMPLETO: solo se giurisdizione e ruolo sono DICHIARATO o VERIFICATO, l'atto è VERIFICATO con data, c'è almeno un documento VERIFICATO e nessun documento è DICHIARATO, MANCANTE, DA_CONFERMARE o NON_VERIFICABILE (sono ammessi PROPOSTA e NON_APPLICABILE), tutte le scadenze sono VERIFICATO o NON_APPLICABILE (lette dall'atto), c'è almeno un ruolo interno DICHIARATO o DECISIONE_APPROVATA e nessuno MANCANTE o DA_CONFERMARE, i canali sono noti, e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non significa che la documentazione sia adeguata né che l'esito sia favorevole.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, assenza di conclusioni e di norme o termini a memoria. Non verifica che l'atto o i documenti esistano né che dicano quanto riportato, non legge gli allegati, non controlla che il tipo di atto sia stato qualificato correttamente, né che l'elenco dei documenti sia completo o che le scadenze siano state lette bene, né che l'utente abbia davvero dichiarato quanto la nota afferma. Non sostituisce un professionista abilitato.

## Fonti ufficiali
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare per ogni procedura: testo del regolamento e del codice nazionale vigenti alla data, atti e regolamenti procedurali dell'autorità, provvedimenti e linee guida pertinenti, pagine istituzionali sui canali di comunicazione. Verificare vigenza e consolidamento al momento dell'uso.
