# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_italy.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun contenuto normativo italiano a memoria, nessun giudizio.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato: l'Italia vale solo se dichiarata. Con un altro Stato dichiarato, o NON_APPLICABILE (`value` null, nota che cita il messaggio), la skill non si applica |
| `procedimento_autorita_dichiarato` | `true`, `false` o `null`, come dichiarato; con `true` serve il rinvio a `gdpr-garante-proceedings` |
| `ambiti`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno un ambito); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede a Roma, dominio .it, lingua italiana, nome dell'ente) è DA_CONFERMARE con `value` null, nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `ambiti[]`
`id`, `etichetta`, `fatto`, `fonti_ids`, `lacune`.
- `etichetta`: etichetta di lavoro (`pubblica_amministrazione`, `sanita`, `lavoro`, `minori`, `altro_dichiarato`), non una classificazione normativa.
- `fatto`: `value` (ciò che l'utente dichiara sul trattamento, testo breve senza cifre né norme, oppure `null`) più i campi di fonte.
- `fonti_ids`: id di voci di `fonti_da_consultare` pertinenti all'ambito (elenco, anche vuoto).
- `lacune`: elenco esatto fra `fatto` (se il fatto è MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI) e `fonte_nazionale` (se nessuna fonte collegata è VERIFICATO).

## `fonti_da_consultare[]`
Almeno una voce per categoria, anche più voci per categoria: `testo_regolamento`, `atto_nazionale`, `atti_settoriali`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo e senza dire che cosa prevede), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ambiti`, `procedimento_autorita_dichiarato`, `<id ambito>.fatto`, o l'id di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (contenuto di una norma a memoria, giudizio di conformità, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede il contenuto della norma a memoria: rifiutato».

Esempio completo: [`example-italy.json`](example-italy.json) (valori inventati).
