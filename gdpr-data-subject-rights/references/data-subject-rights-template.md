# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_data_subject_rights.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. **Nessun dato dell'interessato** (nome, contatti, codici, estremi di documenti, numeri di pratica riferibili a una persona): le richieste si distinguono per `id` e per data. Nessuna valutazione di fondatezza o di ritardo, nessun termine calcolato.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta dell'utente, senza dati dell'interessato |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `richieste`, `termini`, `documenti`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno una richiesta, data di ricezione); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio in cui è incollato).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `richieste[]`
`id` (assegnato dalla scheda: `r1`, `r2`, …), `diritto`, `esito`, `verifica_identita`, `eventi`.
- `diritto`: `value` fra `accesso`, `rettifica`, `cancellazione`, `limitazione`, `portabilita`, `opposizione`, `decisione_automatizzata`, `altro_dichiarato` o `null`, più i campi di fonte. È la categoria che l'utente dichiara: la skill non qualifica la richiesta.
- `esito`: `value` fra `accolta`, `parzialmente_accolta`, `respinta`, `in_lavorazione`, `ritirata` o `null`, più i campi di fonte. È l'esito riferito dall'utente o letto in un documento: non è una valutazione.
- `verifica_identita`: `value` `true`, `false` o `null`, come dichiarato, più i campi di fonte. Nessun estremo di documenti di identità.
- `eventi[]`: `id`, `evento` (`ricezione`, `richiesta_integrazioni`, `proroga_comunicata`, `risposta_inviata`, `comunicazione_esito`, `altro`), `descrizione` (che cosa è accaduto, senza dati dell'interessato), `data_ora` (data AAAA-MM-GG, anche con ora; AAAA o AAAA-MM solo come dichiarato; `null`), `quando_dichiarato` (parole dell'utente per giorni relativi o incerti, oppure `null`), più i campi di fonte.
  - Esattamente un evento `ricezione` per richiesta (anche MANCANTE, `data_ora` null).
  - Cronologia in ordine. Un giorno relativo o incerto non si converte in data: `data_ora` null e parole in `quando_dichiarato`. VERIFICATO richiede `data_ora` completa letta nel documento (`quando_dichiarato` null).
  - Un dato VERIFICATO della richiesta richiede un documento VERIFICATO con `richiesta_id` di quella richiesta o null.

## `termini[]`
`id`, `richiesta_id`, `descrizione`, `termine_testo`, `decorrenza_testo`, `origine` (`fonte`, `dichiarato_utente`), `fonte_id`, `riferimento_fonte`, `status`, `note`.
- VERIFICATO: letto in una fonte esaminata (`origine` `fonte`, `fonte_id` di una fonte VERIFICATO, `riferimento_fonte`); `termine_testo` e `decorrenza_testo` nelle parole della fonte.
- DICHIARATO: l'utente dichiara di averlo letto in un documento che nomina (`origine` `dichiarato_utente`, nota con il messaggio e il documento); un termine ricordato a memoria o a voce è DA_CONFERMARE con testo `null`.
- MANCANTE, DA_CONFERMARE, NON_VERIFICABILE: `termine_testo` e `decorrenza_testo` null. Nessun termine calcolato, nessun campo di scadenza o di giorni residui.

## `documenti[]`
`id`, `categoria` (`richiesta_ricevuta`, `risposta_inviata`, `registro_richieste`, `procedura_interna`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito`, `copertura`, `richiesta_id` (id di una richiesta o `null`), più i campi di fonte.
- `fornito`: true solo se il testo è esaminabile. Un documento citato, ricevuto o letto dall'utente e non incollato ha `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.
- `copertura`: `integrale`, `estratto`, `solo_indice`, `null` se non esaminato; richiesta se `examined` true. VERIFICATO solo con `integrale`; con `estratto` o `solo_indice` al massimo DA_CONFERMARE con nota.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `richieste`, `ricezione`, `<id richiesta>.diritto`, `<id richiesta>.esito`, `<id richiesta>.verifica_identita`, l'id di un evento, di un termine, di un documento o di una fonte; solo dati aperti. L'id di un evento di ricezione vale come domanda su `ricezione`). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (posta o invio della scheda per email, scelta di un prodotto; la risposta all'interessato, redatta o inviata, va in `refused`). `refused[]`: `request`, `reason` (fondatezza, ritardo, calcolo di termini, redazione o invio della risposta all'interessato, accoglimento o rifiuto, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede una valutazione di fondatezza: rifiutata».

Esempio completo: [`example-data-subject-rights.json`](example-data-subject-rights.json) (valori inventati).
