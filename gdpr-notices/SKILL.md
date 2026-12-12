---
name: gdpr-notices
description: Preparare la scheda di lavoro sulle informative (elementi attesi, riscontro per elemento sul solo testo fornito, lacune per elemento) senza giudicare la conformità dell'informativa e senza riscriverla.
---

# Informative e trasparenza: scheda di lavoro

## Obiettivo
Verificare, elemento per elemento, che cosa il testo di un'informativa fornito all'utente contiene o non contiene, e riportare le lacune per elemento. Gli elementi attesi si leggono da una fonte ufficiale esaminata, oppure li dichiara l'utente, oppure sono promemoria neutri (PROPOSTA) da riscontrare con la fonte. Un riscontro è VERIFICATO solo contro il testo integrale dell'informativa fornito ed esaminato, con la data completa del documento. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_gdpr_notices.py`](../scripts/validate_gdpr_notices.py).

La skill NON giudica se l'informativa sia conforme, completa, chiara o trasparente, NON la riscrive, NON propone formulazioni o integrazioni, NON dà pareri né garanzie e NON sostituisce un professionista abilitato. Chi chiede «l'informativa è a norma?» o «riscrivila» riceve un rifiuto scritto (`refused`). La scheda registra fatti e fonti: un elemento non trovato nel testo esaminato è una lacuna, non una violazione.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto.
- Stato membro, come lo dichiara l'utente. Sede, città, lingua, dominio o nome dell'ente non bastano: con un indizio il dato è DA_CONFERMARE, con nota che cita l'indizio, e la prima domanda è «in quale Stato membro?». Finché lo Stato non è dichiarato come Italia le fonti restano per categoria, senza nominare autorità, portali o atti italiani. Se l'utente dichiara di non operare nell'Unione: NON_APPLICABILE con nota che cita il messaggio.
- Informative (una voce per informativa: sito, cartacea, app): il testo solo se incollato o allegato. Un'informativa «ricevuta», «letta» o solo citata dall'utente non è esaminata dalla skill (`fornito` false, DICHIARATO). La `copertura` dice che cosa è stato esaminato: `integrale` (testo completo), `estratto` (una parte) o `solo_indice` (intestazione, indice o sommario). Il tipo di raccolta (`diretta`, `indiretta`, `entrambe`) è un fatto dichiarato, mai dedotto.
- Date: `data_fonte` è la data del DOCUMENTO (versione, aggiornamento), non quella del messaggio in cui l'utente lo incolla. VERIFICATO richiede la data completa (AAAA-MM-GG); con una data parziale lo stato massimo è DA_CONFERMARE con nota.
- Nessun dato personale di persone fisiche nel testo della scheda, e nessuna citazione del testo dell'informativa oltre ai punti indicati in `source_ref`: si descrive, non si ricopia.
Domande: una per dato aperto, un solo punto interrogativo, al massimo 3; i dati essenziali sono `stato_membro` e `informative` (almeno una): se ne sono aperti N le domande sono almeno min(3, N), con lo Stato membro per primo. `resolves` è il nome del campo oppure l'id di un riscontro aperto nella forma `<id informativa>.<id elemento>` (per esempio `i1.e2`), o l'id di un'informativa o di una fonte, solo se il dato è aperto.

## Procedura
1. Registrare lo Stato membro come DICHIARATO (nota che cita il messaggio e la data). Una dichiarazione in chat non è mai VERIFICATO. Con Stato membro NON_APPLICABILE: esito PARZIALE con motivo, nessuna voce e nessuna domanda.
2. Elencare in `fonti_da_consultare` le quattro categorie: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. Non consultata: PROPOSTA; consultata ed esaminata: VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte`. Una fonte che l'utente dice di aver scaricato, consultato, letto o «indicato» senza incollarne il testo non è esaminata dalla skill: resta PROPOSTA con nota che cita il messaggio (mai VERIFICATO né DICHIARATO), e la scheda quindi non è COMPLETO; per chiuderla l'utente incolla il testo della fonte, o la parte pertinente, con la data della versione consultata (`data_fonte`).
3. Elencare in `elementi_attesi` gli elementi che l'informativa dovrebbe contenere secondo la fonte, ciascuno con `id`, `etichetta` neutra (per esempio «finalità del trattamento», «destinatari», «periodo o criteri di conservazione»; mai numeri di articolo) e provenienza: `fonte` (VERIFICATO con `fonte_id` di una fonte VERIFICATO e `riferimento_fonte`), `dichiarato_utente` (DICHIARATO con nota) o `proposto` (PROPOSTA: promemoria da riscontrare con la fonte, non è un elenco normativo). Un elenco a memoria resta PROPOSTA; non si elevano per inferenza.
4. Per ogni informativa registrare in `riscontri` un riscontro per ciascun elemento: `elemento_id`, `presente` (`true` o `false` come risulta dal testo, `null` se non noto) e i campi di fonte. VERIFICATO solo se l'informativa è VERIFICATO con copertura `integrale` (esaminata, data completa), `examined` true, `source_ref` che indica il punto del testo e `data_fonte` uguale a quella dell'informativa. Con un estratto, con il solo indice o con un documento non fornito: DA_CONFERMARE con `presente` null e nota che dice che cosa è stato visto (l'elemento visto in un estratto non è VERIFICATO: il resto del testo non è esaminato). DICHIARATO solo se l'informativa non è fornita e l'utente dice cosa contiene (nota con il messaggio). CONFLITTO_FONTI se due informative esaminate e distinte divergono sullo stesso elemento (valore `null`, `fonti` con le due voci). NON_APPLICABILE solo se l'utente lo dichiara (per esempio elemento sulla raccolta indiretta con raccolta dichiarata diretta), con nota che cita il messaggio.
5. Compilare `lacune` per informativa: l'elenco esatto degli id degli elementi non riscontrati presenti, cioè senza riscontro, DICHIARATO senza testo, DA_CONFERMARE, MANCANTE, CONFLITTO_FONTI o `presente` false nel testo integrale (esclusi i NON_APPLICABILE). La lacuna non è un giudizio: dice che l'elemento non è stato trovato presente nel testo esaminato.
6. Per i temi di altre skill usare `rinvii` (solo testo, nome della skill, nessun link): basi giuridiche a `gdpr-lawful-basis`, registro a `gdpr-ropa`, trasferimenti a `gdpr-international-transfers`, ambito e ruoli a `gdpr-scope-roles`, cookie e marketing a `gdpr-cookies-marketing`, disciplina italiana a `gdpr-italy`. I temi senza skill in `not_covered`; le richieste di giudizio di conformità, riscrittura, parere, garanzia, VERIFICATO senza evidenza ed elenchi normativi a memoria in `refused`.
7. Scegliere l'esito con le regole di «Stati e esiti», compilare con [`references/notices-template.md`](references/notices-template.md) (esempio: [`references/example-notices.json`](references/example-notices.json)) e validare dalla radice del repo con `python3 scripts/validate_gdpr_notices.py scheda.json`.

## Output
Scheda di lavoro in JSON; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati.

Chiavi essenziali (modello completo nel template); tutte obbligatorie, le liste possono essere vuote:
- scheda: `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `informative`, `elementi_attesi`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`.
- `stato_membro`: `value` (testo o `null`), `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- `informative[]`: `id`, `categoria` (`informativa_online`, `informativa_cartacea`, `informativa_app`, `altro`), `descrizione`, `origine` (`dichiarato_utente` o `proposto`), `fornito`, `copertura` (`integrale`, `estratto`, `solo_indice` o `null`), `tipo_raccolta` (`value` fra `diretta`, `indiretta`, `entrambe` o `null`, più i campi di fonte), `riscontri`, `lacune`, più i campi di fonte.
- `riscontri[]`: `elemento_id`, `presente` (`true`, `false`, `null`), più i campi di fonte (`status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`).
- `elementi_attesi[]`: `id`, `etichetta`, `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status`, `note`.
- `fonti_da_consultare[]`: `id`, `categoria`, `descrizione`, `riferimento_fonte`, più i campi di fonte. `questions[]`: `id`, `text`, `resolves`. `rinvii[]`: `skill`, `motivo`. `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason`.

## Guardrail
- Nessun giudizio di conformità, completezza o chiarezza, nessuna riscrittura né testo proposto: il validatore rifiuta campi (`conformita`, `riscrittura`, `bozza`, `testo_proposto`, …) e formule come «l'informativa è conforme», «è incompleta», «andrebbe aggiunta», «testo proposto», «dovete aggiungere».
- Nessuna norma, articolo, soglia, termine, importo o sanzione a memoria: per norme e atti si indica la categoria di fonte da consultare; i riferimenti compaiono solo nei campi di fonte. Gli elementi attesi non nominano articoli.
- Nessun invio, pubblicazione o modifica del sito: la scheda prepara, non esegue.
- Riservatezza: categorie e funzioni, non dati reali né nomi di persone; il testo dell'informativa non si ricopia.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non ancora consultate e per i promemoria degli elementi attesi.
Regole sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa (data parziale solo con DA_CONFERMARE; una nota o un `source_ref` che dichiarano solo intestazione, indice o sommario non stanno con VERIFICATO) e, per un'informativa e per i suoi riscontri, copertura `integrale`; DICHIARATO richiede una nota che cita il messaggio ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con dato null; un documento non fornito non è mai VERIFICATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (Stato membro dichiarato fuori dall'Unione): esito PARZIALE con motivo; `informative`, `elementi_attesi`, `fonti_da_consultare` e `questions` vuoti.
- BLOCCATO_DA_DATI: Stato membro MANCANTE o DA_CONFERMARE, oppure nessuna informativa dichiarata o fornita (perimetro ignoto); almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro in CONFLITTO_FONTI o NON_VERIFICABILE, oppure testo del regolamento in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta un elemento aperto: informativa non fornita o solo in estratto o indice, elementi attesi PROPOSTA o da confermare, riscontri mancanti o non VERIFICATO, fonti non esaminate, domande, rifiuti o temi non coperti.
- COMPLETO: solo se Stato membro è noto, ogni informativa è VERIFICATO con testo integrale, gli elementi attesi sono VERIFICATO o DICHIARATO, ogni elemento ha un riscontro VERIFICATO (o NON_APPLICABILE dichiarato), le quattro categorie di fonte sono VERIFICATO e non ci sono domande, rifiuti né temi non coperti. Un elemento VERIFICATO non presente nel testo resta fra le `lacune` e non impedisce COMPLETO. COMPLETO significa solo che la scheda di lavoro è chiusa: non dice che l'informativa sia conforme.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, copertura e date dei documenti, riscontri per elemento rispetto alla copertura, lacune coerenti con i riscontri, riferimenti degli elementi attesi alle fonti, priorità e numero delle domande, assenza di giudizi di conformità e di riscritture, di norme, importi e termini a memoria, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, e la coerenza dell'esito. Non legge il testo dell'informativa: non verifica che l'elemento sia davvero presente o assente, che i documenti esistano né che la `copertura` dichiarata sia vera; non verifica che l'elenco degli elementi attesi sia quello della fonte né la correttezza giuridica. Non sostituisce un professionista abilitato.

## Fonti ufficiali di partenza
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare: testo vigente del regolamento (parti sul contenuto dell'informativa per raccolta diretta e indiretta), normativa nazionale di integrazione, linee guida del comitato europeo sulla trasparenza, provvedimenti e indicazioni dell'autorità di controllo. Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Le URL sono punti di partenza: verificare consolidamento, aggiornamenti e decorrenza al momento dell'uso.
