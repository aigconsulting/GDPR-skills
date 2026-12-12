# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_international_transfers.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun giudizio su adeguatezza o liceità, nessun elenco di Paesi o di strumenti a memoria.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `strumenti_etichette_di_lavoro` | Deve essere `true`: le etichette dello strumento sono di lavoro, non l'elenco normativo |
| `soggetti`, `trasferimenti`, `documenti`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno un trasferimento); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio); il trasferimento è coperto da un documento VERIFICATO (`copre`).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `soggetti[]`
`id`, `nome` (azienda o funzione), `descrizione` (testo o `null`).

## `trasferimenti[]`
`id`, `nome`, `esportatore_id`, `importatore_id`, `paese_destinazione`, `categorie_dati`, `finalita`, `strumento`, `lacune`.
- `esportatore_id`, `importatore_id`: id di un soggetto o `null` (soggetti distinti).
- `paese_destinazione`, `categorie_dati`, `finalita`: `value` (testo o `null`) più i campi di fonte. Un solo Paese, come dichiarato o letto: più Paesi sono più trasferimenti. Nessun elenco di Paesi.
- `strumento`: `etichetta` (`decisione_dichiarata`, `clausole_tipo_dichiarate`, `regole_vincolanti_dichiarate`, `deroga_dichiarata`, `altro_dichiarato`, `nessuno_dichiarato`, oppure `null`; etichette di lavoro, non l'elenco normativo), `descrizione` (parole dell'utente o `null`; `null` con `nessuno_dichiarato`), più i campi di fonte. DA_CONFERMARE, MANCANTE e NON_APPLICABILE: etichetta e descrizione `null`.
- `lacune`: elenco esatto degli elementi non noti: `esportatore` o `importatore` se l'id è `null`; `paese_destinazione`, `categorie_dati`, `finalita`, `strumento` se MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI.

## `documenti[]`
`id`, `categoria` (`accordo_trasferimento`, `allegato_garanzie`, `documentazione_valutazione`, `registro_interno`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito`, `copertura`, `copre`, più i campi di fonte.
- `fornito`: true solo se il testo è esaminabile. Un documento citato, ricevuto o letto dall'utente e non incollato ha `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.
- `copertura`: `integrale`, `estratto`, `solo_indice`, `null` se non esaminato; richiesta se `examined` true. Documento VERIFICATO: `integrale`, oppure `estratto` con nota che dice che cosa copre; con `solo_indice` al massimo DA_CONFERMARE.
- `copre`: elenco non vuoto di id di trasferimenti cui il documento si riferisce. Uno strumento dichiarato (diverso da `nessuno_dichiarato`) senza un documento VERIFICATO che copra il trasferimento impedisce COMPLETO.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`, `atti_istituzioni_ue`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo e senza nomi di Paesi), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `trasferimenti`, `<id trasferimento>.<elemento>`, o l'id di un documento o di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (firma, invio di documenti, scelta di un fornitore). `refused[]`: `request`, `reason` (giudizio su Paese, strumento o liceità, elenchi di Paesi, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede un giudizio sul Paese: rifiutato».

Esempio completo: [`example-transfers.json`](example-transfers.json) (valori inventati).
