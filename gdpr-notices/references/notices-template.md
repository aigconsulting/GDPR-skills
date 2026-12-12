# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_notices.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun giudizio di conformità, nessuna riscrittura dell'informativa.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `informative`, `elementi_attesi`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno un'informativa); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `informative[]`
`id`, `categoria` (`informativa_online`, `informativa_cartacea`, `informativa_app`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito`, `copertura`, `tipo_raccolta`, `riscontri`, `lacune`, più i campi di fonte.
- `fornito`: true solo se il testo è esaminabile. Un'informativa citata, ricevuta o letta dall'utente e non incollata ha `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.
- `copertura`: `integrale` (testo completo), `estratto` (una parte), `solo_indice` (intestazione, indice o sommario), `null` se non esaminata; richiesta se `examined` true.
- VERIFICATO (informativa) solo con copertura `integrale` e `data_fonte` completa; con `estratto` o `solo_indice` lo stato massimo è DA_CONFERMARE con nota che dice che cosa è stato incollato.
- `tipo_raccolta`: `value` fra `diretta`, `indiretta`, `entrambe` o `null`, più i campi di fonte. Dichiarato, mai dedotto.
- `riscontri[]`: `elemento_id` (id di un elemento atteso, uno per elemento), `presente` (`true`, `false` o `null`), più i campi di fonte. VERIFICATO solo con informativa VERIFICATO e copertura `integrale`, `source_ref` con il punto del testo e `data_fonte` uguale a quella dell'informativa; `presente` solo con VERIFICATO o DICHIARATO. Con estratto, solo indice o documento non fornito: DA_CONFERMARE, `presente` null, nota. DICHIARATO solo se l'informativa non è fornita. NON_APPLICABILE solo dichiarato dall'utente.
- `lacune`: id degli elementi non riscontrati presenti nel testo esaminato: nessun riscontro, riscontro DICHIARATO senza testo esaminato, riscontro non VERIFICATO con `presente` true, o `presente` false; esclusi i NON_APPLICABILE. Elenco esatto, vuoto se tutti gli elementi sono riscontrati presenti (VERIFICATO con `presente` true).

## `elementi_attesi[]`
`id`, `etichetta` (nome neutro, senza numeri di articolo), `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id` (id di una voce di `fonti_da_consultare`), `riferimento_fonte` (dove la fonte esaminata lo dice), `status`, `note`.
- `fonte`: VERIFICATO con `fonte_id` di una fonte VERIFICATO e `riferimento_fonte`.
- `dichiarato_utente`: DICHIARATO con nota che cita il messaggio; `fonte_id` e `riferimento_fonte` null.
- `proposto`: PROPOSTA, promemoria da riscontrare con la fonte; non è un elenco normativo e impedisce COMPLETO.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `informative`, oppure `<id informativa>.<id elemento>`, o l'id di un'informativa o di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (posta o invio di email, scelta di un prodotto). `refused[]`: `request`, `reason` (giudizio di conformità, riscrittura, parere, garanzia, VERIFICATO senza evidenza, elenchi normativi a memoria). Motivi neutri: «l'utente chiede un giudizio di conformità: rifiutato».

Esempio completo: [`example-notices.json`](example-notices.json) (valori inventati).
