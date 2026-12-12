# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_dpia.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno 0 inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo. Nessun dato personale di persone fisiche (nomi, email, telefoni, codici fiscali): ruoli e categorie; il nome dell'azienda è ammesso. La scheda non contiene conclusioni su obbligatorietà, rischio o rischio residuo, né pareri.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `ruolo` | Fatto dichiarato; `value` `"titolare"`, `"responsabile"` o `null` |
| `trattamento` | Oggetto con sei fatti dichiarati: `descrizione`, `finalita`, `categorie_dati`, `categorie_interessati`, `mezzi`, `portata` |
| `rischi`, `misure`, `consultazioni`, `evidenze`, `fonti_da_consultare` | Elenchi |
| `questions` | Elenco: una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, descrizione, finalità); priorità: Stato membro, poi i dati che sbloccano più sezioni, poi gli altri |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` completa (documento fornito ed esaminato).
- MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e `note` con il motivo.
- CONFLITTO_FONTI: `value` null, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?»; la sola forma societaria è MANCANTE. Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali, elenchi o atti italiani.
- `portata`: in parole, senza cifre.
- `data_fonte`: data del documento (non del messaggio); in `source_ref` si può citare la data del documento («versione del…»), non quella del messaggio come data della fonte; data parziale: stato massimo DA_CONFERMARE; intestazione, indice o sommario non bastano per VERIFICATO.

## `rischi[]`
`id`, `descrizione` (evento o minaccia in parole, non una valutazione), `valutazione_dichiarata` (testo o `null`), più `status` (VERIFICATO, DICHIARATO, PROPOSTA, DA_CONFERMARE, NON_VERIFICABILE), `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO/VERIFICATO: `valutazione_dichiarata` solo se qualcuno l'ha data (parole di chi l'ha fatta, senza cifre), con nota che dice da chi proviene; altrimenti `null`.
- PROPOSTA: promemoria neutro della skill, `valutazione_dichiarata` null, `examined` false, nota obbligatoria; non è un dato aperto (nessuna domanda la cita). Nessuna probabilità, gravità o livello.

## `misure[]`
`id`, `descrizione` (misura dichiarata o letta), `rischio_ids` (id di rischi esistenti, anche vuoto), più i campi di fonte; stati VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE. Nessuna misura proposta, nessun giudizio su efficacia o adeguatezza.

## `consultazioni[]`
`id`, `tipo` (`dpo`, `interessati`, `responsabile`, `autorita_controllo`, `altro`), `descrizione`, `data` (`AAAA`, `AAAA-MM`, `AAAA-MM-GG` o `null`), `esito_dichiarato` (parole di chi ha espresso l'esito o `null`), più i campi di fonte. Stati: VERIFICATO, DICHIARATO, PROPOSTA (solo `dpo`, `interessati`, `responsabile`, `altro`; nota obbligatoria), MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, NON_APPLICABILE (nota che cita il messaggio). `data` ed `esito_dichiarato` solo con VERIFICATO o DICHIARATO. La consultazione dell'autorità è solo dichiarata o letta, mai proposta.

## `evidenze[]`
`id`, `categoria` (`descrizione_trattamento`, `registro_trattamenti`, `analisi_rischi`, `valutazione_dpo`, `documentazione_misure`, `bozza_dpia`, `altro`), `descrizione` (del documento, non il contenuto), `origine` (`dichiarato_utente` o `proposto`), `fornito`, più i campi di fonte. Un documento non fornito non è mai VERIFICATO; uno fornito non è solo DICHIARATO; `proposto` è solo PROPOSTA. Il documento di un DPO citato e non fornito è DICHIARATO con `fornito` false. Per l'esito: un'evidenza PROPOSTA (promemoria della skill) non impedisce COMPLETO; un'evidenza DICHIARATO (citata e non fornita) lo impedisce; una consultazione DICHIARATO è un fatto riferito e non lo impedisce.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `linee_guida_comitato`, `elenchi_autorita`, `normativa_nazionale`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null, non è un dato aperto. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (qui, e solo qui, i riferimenti possono comparire come nella fonte). La skill non dice se il trattamento rientri negli elenchi.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ruolo`, `descrizione`, `finalita`, `categorie_dati`, `categorie_interessati`, `mezzi`, `portata` oppure l'id di una voce con dato aperto; mai un'altra voce PROPOSTA). Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore), `motivo` (solo testo, niente link, almeno 15 caratteri). Con `ruolo` DA_CONFERMARE il rinvio a `gdpr-scope-roles` è obbligatorio.
- `not_covered[]`: `topic`, `reason` (posta o invio di email, scelta di un prodotto). `refused[]`: `request`, `reason` (obbligatorietà, rischio, rischio residuo, parere, redazione, VERIFICATO senza evidenza, elenchi normativi a memoria). Motivi neutri: «l'utente chiede una valutazione sull'obbligatorietà della valutazione d'impatto: rifiutata».

Esempio completo: [`example-dpia.json`](example-dpia.json) (valori inventati).
