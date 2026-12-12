# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_garante_proceedings.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno 0 inventato: sono rifiutati). Le date sono `AAAA-MM-GG`. La scheda non contiene conclusioni.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta dell'utente, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`, «Stati e esiti») |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `giurisdizione_italiana` | Prerequisito, stesso nome usato dall'orchestratore: dato con fonte (sotto) più `value` (`true`, `false` o `null`) |
| `ruolo` | Dato con fonte più `value` (`"titolare"`, `"responsabile"` o `null`) |
| `atto_ricevuto` | Dato con fonte più `tipo`, `data_atto`, `data_ricezione`, `canale_ricezione` |
| `documenti`, `scadenze`, `ruoli_interni`, `canali` | Elenchi (anche vuoti) |
| `questions` | Elenco, massimo 3 |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dato con fonte (`giurisdizione_italiana`, `ruolo`, `atto_ricevuto`, `documenti`)

`status` (vocabolario), `note`, `examined` (true/false), `source_ref`, `data_fonte`, `fonti` (elenco, vuoto salvo CONFLITTO_FONTI).
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` valorizzati; per l'atto anche `tipo` e `data_atto`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio dell'utente e, se nota, la data.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: `note` con il motivo. NON_APPLICABILE: `note`.
- CONFLITTO_FONTI: dato `null` e `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` con `source_ref` distinti.
- `giurisdizione_italiana`: `value` true con DICHIARATO o VERIFICATO; `value` false solo con NON_APPLICABILE; `value` null con MANCANTE o DA_CONFERMARE. Con giurisdizione NON_APPLICABILE, `ruolo` e `atto_ricevuto` sono NON_APPLICABILE con nota (valore, tipo e date null) o MANCANTE, senza domande; con giurisdizione italiana NON_APPLICABILE non è ammesso per ruolo e atto.
- `atto_ricevuto`: `tipo` fra `reclamo`, `richiesta_informazioni`, `ispezione` o `null`; con tipo noto e data dell'atto assente lo stato è DA_CONFERMARE (nota: data mancante).

## `documenti[]`

`id`, `descrizione`, `origine` (`indicato_dall_atto`: solo con atto VERIFICATO e `riferimento_atto`; `dichiarato_utente`; `proposto`: solo PROPOSTA), `riferimento_atto` (null salvo `indicato_dall_atto`), `fornito` (true/false), `responsabile_interno` (id di un ruolo interno o `null`), più i campi di fonte. Un documento non fornito non è mai VERIFICATO; un documento fornito non è solo DICHIARATO.

## `scadenze[]`

`id`, `descrizione`, `origine` (`atto` o `dichiarato_utente`), `termine_testo` (testo come compare nell'atto o come lo riferisce l'utente, oppure `null`), `data_scadenza` (data o `null`), `riferimento_atto`, `status`, `note`, `fonti`.
- VERIFICATO: origine `atto`, atto VERIFICATO, `riferimento_atto` valorizzato. DICHIARATO: origine `dichiarato_utente` e nota con il riferimento. NON_APPLICABILE: l'atto non fissa un termine (nota e `riferimento_atto`, termine e data null). MANCANTE: termine e data null.
- Nessuna scadenza calcolata o ipotizzata: IPOTESI e PROPOSTA non sono ammessi; un termine in giorni compare solo in `termine_testo`.

## `ruoli_interni[]` e `canali[]`

`ruoli_interni`: `id`, `funzione`, `assegnatario` (funzione o ufficio, `null` per PROPOSTA e MANCANTE), `status` (PROPOSTA, DICHIARATO, DECISIONE_APPROVATA, DA_CONFERMARE, MANCANTE), `note`.
`canali`: `id`, `canale`, `uso` (`ricezione`, `trasmissione`, `comunicazione_interna`), `origine` (`atto` o `dichiarato_utente`), `riferimento_atto`, `status` (VERIFICATO con atto VERIFICATO e riferimento; DICHIARATO; MANCANTE; DA_CONFERMARE; PROPOSTA solo per `comunicazione_interna`), `note`.

## Domande, rinvii, rifiuti

- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`giurisdizione_italiana`, `ruolo`, `atto_ricevuto` o l'id di una voce con stato MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI). Ogni dato essenziale aperto (giurisdizione, ruolo, atto) ha la sua domanda. Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, senza link né percorsi).
- `not_covered[]`: `topic`, `reason`. `refused[]`: `request` (citata tra virgolette o come «richiesta di…»), `reason` (senza concludere).

## Cosa il validatore rifiuta

Chiavi sconosciute o mancanti; segnaposto; stati fuori dal vocabolario o non ammessi nella sezione; VERIFICATO senza fonte esaminata e datata; DICHIARATO senza nota; CONFLITTO_FONTI senza due fonti distinte; scadenze non lette dall'atto esaminato; campi e frasi di conclusione, previsione o importo (conformità, esito, sanzione); norme e termini citati fuori dai campi di fonte; esito incoerente con i dati.
