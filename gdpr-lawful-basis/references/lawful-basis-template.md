# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_lawful_basis.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. La base è solo quella dichiarata dall'utente o letta in un documento esaminato: nessuna scelta, proposta o qualificazione, nessun giudizio su consenso o interesse legittimo.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `trattamenti`, `documenti`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno un trattamento); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio); per gli elementi di un trattamento anche un documento VERIFICATO in `documento_ids`.
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio (solo per `condizioni_dichiarate` e `condizione_dati_particolari`).
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `trattamenti[]`
`id`, `nome` (con le parole dell'utente), `finalita`, `base_dichiarata`, `condizioni_dichiarate`, `dati_particolari`, `condizione_dati_particolari`, `documento_ids`, `lacune`.
- `finalita`, `condizioni_dichiarate`, `condizione_dati_particolari`: `value` (testo con le parole dell'utente o letto nel documento, oppure `null`) più i campi di fonte. Le cifre non stanno nelle descrizioni.
- `base_dichiarata`: `value` fra `consenso`, `contratto`, `obbligo_legale`, `interessi_vitali`, `compito_interesse_pubblico`, `interesse_legittimo`, `altra_base_dichiarata`, oppure `null`. Etichette neutre di ciò che l'utente dichiara: non sono una scelta né una qualificazione. Nessuna PROPOSTA.
- `dati_particolari`: `value` `true`, `false` o `null`, come dichiarato. Se `false`, `condizione_dati_particolari` è NON_APPLICABILE (`value` null). Se `true`, la condizione è dichiarata o MANCANTE.
- `documento_ids`: id dei documenti che riportano la voce (anche vuoto). Un elemento VERIFICATO richiede almeno un documento VERIFICATO.
- `lacune`: elenco esatto dei nomi degli elementi (`finalita`, `base_dichiarata`, `condizioni_dichiarate`, `dati_particolari`, `condizione_dati_particolari`) con stato MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI; vuoto se la voce è chiusa.

## `documenti[]`
`id`, `categoria` (`registro_trattamenti`, `modulo_consenso`, `nota_interna`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito` (true solo se il testo è esaminabile), `copertura`, più i campi di fonte.
- `copertura`: `integrale` (testo completo), `estratto` (una parte), `solo_indice` (intestazione, indice o sommario) oppure `null` se il documento non è esaminato; richiesta se `examined` true; solo per un documento fornito.
- VERIFICATO solo con copertura `integrale`; con `estratto` o `solo_indice` lo stato massimo è DA_CONFERMARE con nota che dice che cosa è stato incollato.
- Documento citato ma non fornito: `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (qui, e solo qui, i riferimenti possono comparire come nella fonte).

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `trattamenti`, oppure `<id voce>.<elemento>`, o l'id di un documento o di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (posta o invio di email, scelta di un prodotto). `refused[]`: `request`, `reason` (scelta della base, giudizio su consenso o interesse legittimo, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede di scegliere la base: rifiutata».

Esempio completo: [`example-lawful-basis.json`](example-lawful-basis.json) (valori inventati).
