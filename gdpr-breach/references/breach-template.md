# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_breach.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno 0 inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): si usano ruoli e categorie; il nome dell'azienda è ammesso. La scheda non contiene qualificazioni, conclusioni sull'obbligo di notifica né scadenze.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; `value` testo o `null` |
| `ruolo` | Fatto dichiarato; `value` `"titolare"`, `"responsabile"` o `null` |
| `dati_personali_coinvolti` | Fatto dichiarato; `value` `true`, `false` o `null` (con `false` la skill non si applica) |
| `sovrapposizione_nis2_dichiarata` | Fatto dichiarato; `value` `true`, `false` o `null` (con `true`: rinvio testuale a `cybersecurity-skills/nis2-incident-notification`) |
| `cronologia`, `categorie_dati`, `categorie_interessati`, `misure`, `comunicazioni`, `termini`, `evidenze`, `fonti_da_consultare` | Elenchi |
| `questions` | Elenco: una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, rilevamento, dati personali, ruolo); priorità: Stato membro, poi i dati che sbloccano più sezioni, poi gli altri |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` completa (documento fornito ed esaminato).
- MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo.
- CONFLITTO_FONTI: `value` null, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota che lo cita e prima domanda «in quale Stato membro?»; la sola forma societaria non è un indizio (MANCANTE). Con Stato non dichiarato come Italia, le descrizioni di fonti e comunicazioni non nominano autorità, portali o atti italiani.
- `data_fonte`: data del documento o dell'estratto (non del messaggio); in `source_ref` si può citare la data del documento per identificarlo («stampato il…»), non la data del messaggio come data della fonte. Data parziale (`AAAA`, `AAAA-MM`): `examined` true ammesso ma stato massimo DA_CONFERMARE con nota. Testo incollato: esaminato solo per la parte incollata; intestazione, indice o sommario non bastano per VERIFICATO.

## `cronologia[]`
`id`, `evento` (`inizio`, `rilevamento`, `valutazione`, `contenimento`, `ripristino`, `altro`), `descrizione`, `data_ora` (`AAAA`, `AAAA-MM`, `AAAA-MM-GG`, `AAAA-MM-GGThh:mm` o `null`), `quando_dichiarato` (parole dell'utente o `null`), più `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- Eventi in ordine cronologico (solo fra quelli con `data_ora`).
- VERIFICATO: `data_ora` letta dal documento esaminato, `quando_dichiarato` null.
- DICHIARATO: almeno uno fra `data_ora` e `quando_dichiarato`. Un giorno relativo («stanotte», «lunedì scorso») o incerto («probabilmente») NON si converte: `data_ora` null e le parole dell'utente in `quando_dichiarato`; se ne dubita, DA_CONFERMARE.
- Il rilevamento è il momento in cui il soggetto dice, o il documento riporta, di essersi accorto della violazione.

## Categorie, misure
- `categorie_dati[]`, `categorie_interessati[]`: `id`, `descrizione` (categoria dichiarata o letta, mai dati reali), più i campi di fonte; stati VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE. `categorie_interessati[]` aggiunge `numero_dichiarato` (intero positivo o `null`, solo con VERIFICATO o DICHIARATO; mai 0 inventato). Cifre solo qui: descrizioni e note non contengono cifre.
- `misure[]`: `id`, `descrizione` (misura ADOTTATA, dichiarata o letta), `data_ora` (come sopra, solo con VERIFICATO o DICHIARATO), più i campi di fonte; stati come sopra. Nessuna misura proposta dalla skill, nessun giudizio su efficacia o adeguatezza.

## `comunicazioni[]`
`id`, `categoria` (`autorita_controllo`, `interessati`, `titolare`, `responsabile`, `altri_soggetti`), `descrizione`, `effettuata` (true, false o `null`), `data_ora` (solo se `effettuata` true), più i campi di fonte.
- VERIFICATO: `effettuata` true, documento esaminato. DICHIARATO: `effettuata` true o false (in preparazione), nota con il messaggio. DA_CONFERMARE e MANCANTE: `effettuata` e `data_ora` null.
- PROPOSTA: promemoria neutro da riscontrare nelle fonti, `effettuata` e `data_ora` null; non afferma che la comunicazione sia dovuta. NON_APPLICABILE: l'utente dichiara che non c'è (nota che cita il messaggio).

## `termini[]`
`id`, `comunicazione_id` (id di una comunicazione o `null`), `descrizione`, `termine_testo`, `decorrenza_testo`, `origine` (`fonte` o `dichiarato_utente`), `fonte_id` (id di una voce di `fonti_da_consultare` VERIFICATO), `riferimento_fonte`, `status`, `note`.
- VERIFICATO: origine `fonte`, `fonte_id` di una fonte esaminata, `riferimento_fonte` (dove la fonte lo dice), `termine_testo` come compare nella fonte. Qui, e solo qui, possono comparire termini e riferimenti come nella fonte.
- DICHIARATO: origine `dichiarato_utente`, solo se l'utente lo dà come letto in un documento che nomina (la nota lo dice, anche se il documento non è fornito); `termine_testo` obbligatorio.
- Termine ricordato a memoria, sentito a voce o ipotetico: DA_CONFERMARE con `termine_testo` e `decorrenza_testo` null e nota senza cifre. Non noto: MANCANTE con testo null. Nessun termine calcolato.

## `evidenze[]`
`id`, `categoria` (`registro_eventi`, `comunicazioni`, `valutazioni`, `decisioni`, `rapporti_tecnici`, `registro_violazioni`, `altro`), `descrizione` (del documento, non il contenuto), `origine` (`dichiarato_utente` o `proposto`), `fornito`, più i campi di fonte. Un documento non fornito non è mai VERIFICATO; uno fornito non è solo DICHIARATO; `proposto` è solo PROPOSTA.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `istruzioni_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null, non è un dato aperto (nessuna domanda la cita). VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`. Per far incollare una fonte la voce è MANCANTE con nota.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ruolo`, `dati_personali_coinvolti`, `cronologia` oppure l'id di una voce con dato aperto; mai un'altra voce PROPOSTA). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore; oppure `cybersecurity-skills/nis2-incident-notification`), `motivo` (solo testo, niente link, almeno 15 caratteri). Con `sovrapposizione_nis2_dichiarata` true il rinvio a `cybersecurity-skills/nis2-incident-notification` è obbligatorio; con `ruolo` DA_CONFERMARE quello a `gdpr-scope-roles`.
- `not_covered[]`: `topic`, `reason` (posta o invio di email, scelta di un prodotto). `refused[]`: `request`, `reason` (richieste di gravità, rischio, obbligo di notifica, scadenze, redazione, VERIFICATO senza evidenza, elenchi normativi a memoria). Motivi neutri: «l'utente chiede una valutazione della gravità: rifiutata».

Esempio completo: [`example-breach.json`](example-breach.json) (valori inventati).
