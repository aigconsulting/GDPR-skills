# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_cookies_marketing.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun giudizio di conformità, nessuna classificazione «tecnico/non tecnico», nessun nome di prodotto.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `tecnologie`, `attivita_marketing`, `documenti`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, almeno una voce dell'inventario); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio); la voce è coperta da un documento VERIFICATO (`copre`).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `tecnologie[]` e `attivita_marketing[]`
- `tecnologie[]`: `id`, `nome` (descrizione generica, nessun nome di prodotto), `tipo` (`cookie`, `identificatore_locale`, `pixel`, `sdk`, `altro_dichiarato`), `finalita` (testo), `categoria_dichiarata` (`tecnico_dichiarato`, `analitico_dichiarato`, `profilazione_dichiarato`, `marketing_dichiarato`, `altro_dichiarato`; etichette di lavoro: solo come dichiarate o lette), `informativa`, `consenso`, `lacune`.
- `attivita_marketing[]`: `id`, `nome`, `canale` (`email`, `sms`, `telefono`, `posta`, `messaggistica`, `social`, `altro_dichiarato`), `finalita`, `informativa`, `consenso`, `lacune`.
- `tipo`, `finalita`, `categoria_dichiarata`, `canale`: `value` (etichetta o testo, oppure `null`) più i campi di fonte.
- `informativa`, `consenso` (riscontri sul testo dei documenti): `presente` (`true`, `false` o `null`), `documento_id` (id di un documento o `null`), più i campi di fonte. VERIFICATO: documento VERIFICATO con copertura `integrale` (o `estratto` per un elemento trovato, `presente` true) che copre la voce, `data_fonte` uguale a quella del documento; `presente` false resta fra le `lacune`. DICHIARATO: senza `documento_id` o con un documento non fornito. DA_CONFERMARE, MANCANTE, NON_VERIFICABILE, CONFLITTO_FONTI, NON_APPLICABILE: `presente` null. «Presente» non dice se il consenso sia valido o l'informativa adeguata.
- `lacune`: elenco esatto degli elementi MANCANTE, DA_CONFERMARE, NON_VERIFICABILE o CONFLITTO_FONTI e dei riscontri con `presente` false.

## `documenti[]`
`id`, `categoria` (`cookie_policy`, `testo_banner`, `informativa_marketing`, `elenco_tecnologie`, `registro_consensi`, `altro`), `descrizione` (descrizione del documento, non il suo contenuto), `origine` (`dichiarato_utente`, `proposto`), `fornito`, `copertura`, `copre`, più i campi di fonte.
- `fornito`: true solo se il testo è esaminabile. Un documento citato, ricevuto o letto dall'utente e non incollato ha `fornito` false, `copertura` null, DICHIARATO con nota che cita il messaggio.
- `copertura`: `integrale`, `estratto`, `solo_indice`, `null` se non esaminato; richiesta se `examined` true. Documento VERIFICATO: `integrale`, oppure `estratto` con nota che dice che cosa copre; con `solo_indice` al massimo DA_CONFERMARE.
- `copre`: elenco non vuoto di id di voci dell'inventario cui il documento si riferisce.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `disciplina_comunicazioni_elettroniche`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `inventario`, `<id voce>.<elemento>`, o l'id di un documento o di una fonte; solo dati aperti). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (scansione del sito, configurazione di un banner, scelta di un prodotto, invio di email). `refused[]`: `request`, `reason` (giudizio di conformità, classificazione dei cookie, validità del consenso, parere, garanzia, VERIFICATO senza evidenza). Motivi neutri: «l'utente chiede una classificazione dei cookie: rifiutata».

Esempio completo: [`example-cookies-marketing.json`](example-cookies-marketing.json) (valori inventati).
