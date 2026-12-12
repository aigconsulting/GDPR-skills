# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_dpo.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun giudizio su obbligo di nomina, indipendenza, conflitti d'interesse o risorse.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro`, `ente` | Fatti dichiarati; `stato_membro` ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `fatti` | Oggetto con esattamente le otto chiavi sotto |
| `documenti`, `lacune`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, ente); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio); il fatto è coperto da un documento VERIFICATO (`copre`).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `fatti`
Chiavi esatte: `designazione`, `data_designazione`, `figura`, `comunicazione_autorita`, `data_comunicazione`, `compiti`, `risorse`, `indipendenza_dichiarata`. Ciascuna: `value` più i campi di fonte.
- `designazione`, `comunicazione_autorita`: `true`, `false` o `null`, come dichiarato.
- `data_designazione`, `data_comunicazione`: `null` oppure data reale (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`), mai testo libero («l'anno scorso»). Con `designazione` dichiarata false questi e tutti gli altri fatti derivati (`figura`, `comunicazione_autorita`, `compiti`, `risorse`, `indipendenza_dichiarata`) sono NON_APPLICABILE, `value` null, nota che cita la dichiarazione.
- `figura`: `interno`, `esterno` o `null`.
- `compiti`, `risorse`, `indipendenza_dichiarata`: testo breve con le parole dell'utente o del documento, oppure `null`. La skill non valuta: nessun «è indipendente», «sufficienti», «conflitto».

## `documenti[]`
`id`, `categoria` (`atto_designazione`, `comunicazione_autorita`, `contratto_incarico`, `descrizione_compiti`, `organigramma`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito`, `copertura`, `copre`, più i campi di fonte.
- `fornito`: true solo se il testo è esaminabile. Un documento citato, ricevuto o letto dall'utente e non incollato ha `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.
- `copertura`: `integrale`, `estratto`, `solo_indice`, `null` se non esaminato; richiesta se `examined` true. Documento VERIFICATO: `integrale`, oppure `estratto` con nota che dice che cosa copre; con `solo_indice` al massimo DA_CONFERMARE.
- `copre`: elenco non vuoto di nomi di fatti cui il documento si riferisce.

## `lacune`
Elenco esatto dei nomi dei fatti MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI (vuoto se tutti i fatti sono noti o NON_APPLICABILE).

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ente`, il nome di un fatto, o l'id di un documento o di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (scelta di un professionista, invio di comunicazioni). `refused[]`: `request`, `reason` (giudizio sull'obbligo di nomina, sull'indipendenza o sui conflitti, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede un giudizio sull'indipendenza: rifiutato».

Esempio completo: [`example-dpo.json`](example-dpo.json) (valori inventati).
