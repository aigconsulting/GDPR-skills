# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_processors.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun giudizio di adeguatezza, nessuna scelta del fornitore, nessuna firma.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `soggetti`, `atti`, `elementi_attesi`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno un fornitore); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `soggetti[]`
`id`, `nome` (azienda o funzione), `servizio` (testo o `null`), `ruolo_dichiarato`, `a_monte_id`, `trasferimenti_extra_ue`.
- `ruolo_dichiarato`: `value` fra `responsabile`, `sub_responsabile`, `altro_dichiarato` o `null`, più i campi di fonte. È ciò che l'utente dichiara o l'atto riporta: la skill non lo assegna. `altro_dichiarato` richiede il rinvio a `gdpr-scope-roles`.
- `a_monte_id`: id del soggetto a monte per un sub-responsabile (o `null`); mai per un responsabile dichiarato.
- `trasferimenti_extra_ue`: `value` `true`, `false` o `null`, più i campi di fonte. Solo il fatto dichiarato: nessun Paese, strumento o garanzia. Con `true` serve il rinvio testuale a `gdpr-international-transfers`.

## `atti[]`
`id`, `categoria` (`contratto_servizio`, `accordo_nomina`, `istruzioni_scritte`, `allegato_misure`, `elenco_sub_responsabili`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito`, `copertura`, `soggetto_id`, `riscontri`, `lacune`, più i campi di fonte.
- `fornito`: true solo se il testo è esaminabile. Un atto citato, ricevuto o letto dall'utente e non incollato ha `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.
- `copertura`: `integrale`, `estratto`, `solo_indice`, `null` se non esaminato; richiesta se `examined` true. Atto VERIFICATO: `integrale`, oppure `estratto` con nota che dice che cosa copre; con `solo_indice` al massimo DA_CONFERMARE.
- `riscontri[]`: `elemento_id` (uno per elemento atteso), `presente` (`true`, `false`, `null`), più i campi di fonte. VERIFICATO con atto `integrale`; con atto `estratto` solo per un elemento trovato nell'estratto (`presente` true); altrimenti DA_CONFERMARE con `presente` null. `source_ref` indica il punto del testo e `data_fonte` è uguale a quella dell'atto. DICHIARATO solo se l'atto non è fornito. NON_APPLICABILE solo dichiarato dall'utente.
- `lacune`: id degli elementi non riscontrati presenti nel testo esaminato (nessun riscontro, riscontro DICHIARATO senza testo esaminato, riscontro non VERIFICATO con `presente` true, o `presente` false); esclusi i NON_APPLICABILE. Elenco esatto.

## `elementi_attesi[]`
`id`, `etichetta` (nome neutro, senza numeri di articolo), `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status`, `note`. `fonte`: VERIFICATO con `fonte_id` di una fonte VERIFICATO e `riferimento_fonte`. `dichiarato_utente`: DICHIARATO con nota. `proposto`: PROPOSTA, promemoria da riscontrare con la fonte; impedisce COMPLETO.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `soggetti`, `<id soggetto>.ruolo_dichiarato`, `<id soggetto>.trasferimenti_extra_ue`, `<id atto>.<id elemento>`, o l'id di un atto o di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (firma, posta o invio di email, scelta di un prodotto). `refused[]`: `request`, `reason` (giudizio sul fornitore o sull'accordo, scelta del fornitore, firma o accettazione, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede un giudizio sul fornitore: rifiutato».

Esempio completo: [`example-processors.json`](example-processors.json) (valori inventati).
