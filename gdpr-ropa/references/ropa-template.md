# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_ropa.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno 0 inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): categorie e ruoli; il nome dell'azienda è ammesso. Nessuna conclusione di completezza o conformità.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `ruolo` | Fatto dichiarato; `value` `"titolare"`, `"responsabile"` o `null` |
| `trattamenti`, `fonti_da_consultare` | Elenchi |
| `questions` | Elenco: una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, ruolo, almeno un'attività); priorità: Stato membro, poi i dati che sbloccano più sezioni, poi le lacune |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` completa (documento fornito ed esaminato; il registro esistente solo se incollato o fornito).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio o la fonte. Solo se l'utente o la fonte dicono che l'elemento non si applica: un rinvio a un'altra voce («le misure sono quelle della prima voce») è DICHIARATO con quel valore.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?»; la sola forma societaria è MANCANTE. Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.
- `data_fonte`: data del documento (non del messaggio); in `source_ref` si può citare la data del documento («versione del…»), non quella del messaggio come data della fonte; data parziale: stato massimo DA_CONFERMARE; intestazione, indice o sommario non bastano per VERIFICATO.

## `trattamenti[]`
`id`, `nome` (attività, con le parole dell'utente), i cinque elementi di testo, `trasferimenti`, `conservazione` e `lacune`.
- Elementi di testo (`finalita`, `categorie_interessati`, `categorie_dati`, `destinatari`, `misure`): `value` (testo con le parole dell'utente o letto nel documento, oppure `null`) più i campi di fonte. Stati: VERIFICATO, DICHIARATO, MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE. Nessuna PROPOSTA: la skill non propone valori. Un valore «nessuno» si scrive per esteso («nessun destinatario esterno dichiarato»), non come parola isolata.
- `trasferimenti`: `presenti` (true, false, `null`), `descrizione` (destinazione e strumento come dichiarati o letti; `null` se `presenti` è false), più i campi di fonte. DICHIARATO/VERIFICATO richiede `presenti` e, se true, `descrizione`. DA_CONFERMARE con `presenti` true e `descrizione` null: trasferimento dichiarato, destinazione non indicata. MANCANTE: entrambi null.
- `conservazione`: `periodo_valore` (intero positivo o `null`), `periodo_unita` (`giorni`, `mesi`, `anni` o `null`; i due insieme), `criterio` (parole, senza cifre, o `null`), più i campi di fonte. DICHIARATO/VERIFICATO richiede il periodo o il criterio. Le cifre stanno solo qui: un termine con unità di tempo nel testo di un altro campo è rifiutato; niente periodi «di legge» a memoria.
- `lacune`: elenco esatto dei nomi degli elementi (`finalita`, `categorie_interessati`, `categorie_dati`, `destinatari`, `trasferimenti`, `conservazione`, `misure`) con stato MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; vuoto se la voce è chiusa.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `indicazioni_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null, non è un dato aperto (nessuna domanda la cita). VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (qui, e solo qui, i riferimenti possono comparire come nella fonte).

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ruolo`, `trattamenti`; oppure `<id voce>.<elemento>` per una lacuna, per esempio `t1.destinatari`; oppure l'id di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri). Con `ruolo` DA_CONFERMARE il rinvio a `gdpr-scope-roles` è obbligatorio.
- `not_covered[]`: `topic`, `reason` (posta o invio di email, scelta di un prodotto). `refused[]`: `request`, `reason` (completezza, esenzione, conformità, basi giuridiche, VERIFICATO senza evidenza, elenchi normativi a memoria). Motivi neutri: «l'utente chiede una valutazione sulla completezza del registro: rifiutata».

Esempio completo: [`example-ropa.json`](example-ropa.json) (valori inventati).
