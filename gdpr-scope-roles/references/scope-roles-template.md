# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_scope_roles.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-», né uno 0 inventato). Il rifiuto dei segnaposto vale solo per il valore intero del campo. Nessun dato personale di persone fisiche: funzioni, categorie e nomi di azienda. La scheda non qualifica ruoli né conclude sull'ambito.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta |
| `outcome`, `outcome_reason` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`; motivo (almeno 15 caratteri) se non COMPLETO, altrimenti `null` |
| `stato_membro`, `soggetto`, `trattamento` | Fatti dichiarati (testo o `null`); essenziali. Un indizio sullo Stato (sede, dominio) è DA_CONFERMARE |
| `dati_personali`, `stabilimento_ue`, `interessati_ue` | Fatti dichiarati: `true`, `false` o `null`. `dati_personali` false dichiarato: esito PARZIALE per non applicabilità, sezioni operative vuote |
| `attori`, `rapporti`, `fonti_da_consultare`, `questions` | Elenchi |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti) |

## Fatto dichiarato
`value`, `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, nota che cita il messaggio e la data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` e `data_fonte` completa (data del documento, non del messaggio).
- MANCANTE: `value` null. DA_CONFERMARE e NON_VERIFICABILE: `value` null e nota con il motivo.
- CONFLITTO_FONTI: `value` null, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.

## `attori[]`
`id`, `attore` (funzione o azienda), `etichetta_contrattuale` (come scritta nel documento o `null`), `decide_finalita`, `decide_mezzi` (`true`, `false`, `null`, come dichiarati o letti), `ruolo_dichiarato` (`titolare`, `contitolare`, `responsabile`, `sub_responsabile` o `null`), più i campi di fonte.
- Il ruolo non è mai assegnato dalla skill: con ruolo noto lo stato è DICHIARATO o VERIFICATO; senza ruolo dichiarato `ruolo_dichiarato` è null con DA_CONFERMARE (nota) o MANCANTE.
- Divergenza: responsabile o sub_responsabile con `decide_finalita` true, o titolare con `decide_finalita` false, non può essere registrato come ruolo noto. Si usa DA_CONFERMARE con ruolo null e una nota con le due versioni.
- MANCANTE, NON_VERIFICABILE, CONFLITTO_FONTI: etichetta e fatti null.

## `rapporti[]`
`id`, `categoria` (`contratto_servizio`, `accordo_nomina`, `accordo_contitolarita`, `istruzioni_scritte`, `altro`), `descrizione` (del documento, non il contenuto), `origine` (`dichiarato_utente` o `proposto`), `fornito`, `attori_ids` (almeno due id di attori esistenti), più i campi di fonte. Un documento non fornito non è mai VERIFICATO; uno fornito non è solo DICHIARATO; `proposto` è solo PROPOSTA.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `linee_guida_comitato`, `normativa_nazionale`, `provvedimenti_autorita`. `id`, `categoria`, `descrizione` (senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte` (qui, e solo qui, i riferimenti compaiono come nella fonte). Con Stato non dichiarato come Italia, le descrizioni non nominano fonti o autorità italiane.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (nome di un fatto o id di una voce con dato aperto; mai un'altra voce PROPOSTA). Al massimo 3, almeno min(3, essenziali aperti); Stato membro per primo. Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, non questa né l'orchestratore, oppure `cybersecurity-skills/nis2-scope-classifier`), `motivo` (solo testo, niente link).
- `not_covered[]`: `topic`, `reason`. `refused[]`: `request`, `reason` (qualificazione di ruolo, conclusione sull'ambito, parere, VERIFICATO senza evidenza).

Esempio completo: [`example-scope-roles.json`](example-scope-roles.json) (valori inventati).
