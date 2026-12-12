# Modello di scheda di lavoro

La scheda è un file JSON validato con `python3 scripts/validate_gdpr_security.py scheda.json` (dalla radice del repo). Tutte le chiavi sono obbligatorie: ciò che l'utente non fornisce è `null` (mai «non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-»). Il rifiuto dei segnaposto vale solo per il valore intero del campo: una descrizione breve e legittima è ammessa. Nessun dato personale di persone fisiche. Nessun punteggio, giudizio di adeguatezza, priorità o prodotto.

## Livello superiore

| Campo | Contenuto |
| --- | --- |
| `scheda_version` | `"1.0"` |
| `request_summary` | Sintesi o citazione della richiesta, senza dati personali non necessari |
| `outcome` | `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI` (regole in `SKILL.md`) |
| `outcome_reason` | `null` se COMPLETO, altrimenti motivo reale (almeno 15 caratteri) |
| `stato_membro` | Fatto dichiarato; ammette anche NON_APPLICABILE (`value` null, nota che cita il messaggio) |
| `ambito_scheda` | Fatto dichiarato: trattamento, sistema, servizio o intero soggetto coperti dalla scheda; il solo nome della società non basta (DA_CONFERMARE) |
| `sovrapposizione_nis2_dichiarata` | `true`, `false` o `null`, come dichiarato; con `true` serve il rinvio a `cybersecurity-skills/nis2-security-measures` |
| `aree_etichette_di_lavoro` | Deve essere `true`: le dieci aree sono etichette di lavoro, non l'elenco normativo |
| `aree`, `lacune`, `documentazione_da_raccogliere`, `fonti_da_consultare` | Elenchi |
| `questions` | Una per dato aperto, al massimo 3, almeno min(3, dati essenziali aperti) (essenziali: Stato membro, ambito); lo Stato membro per primo |
| `rinvii`, `not_covered`, `refused` | Elenchi (anche vuoti); `rinvii` con `risk-management-skills/risk-assessment` quando le aree sono presenti |

## Dati con fonte
Campi di fonte: `status`, `note`, `examined`, `source_ref`, `data_fonte`, `fonti`.
- DICHIARATO: `examined` false, `data_fonte` null, `note` che cita il messaggio e la sua data. Una dichiarazione in chat non è mai VERIFICATO.
- Documento esaminato senza data: `examined` true, `source_ref`, `data_fonte` null; al massimo DA_CONFERMARE (o NON_VERIFICABILE) con nota che lo dice; i suoi contenuti valgono al massimo DA_CONFERMARE, mai VERIFICATO.
- VERIFICATO: `examined` true, `source_ref` che indica il punto, `data_fonte` completa (data del documento, non del messaggio).
- MANCANTE: dato `null`. DA_CONFERMARE e NON_VERIFICABILE: dato `null` e `note` con il motivo. NON_APPLICABILE: dato `null` e `note` che cita il messaggio.
- CONFLITTO_FONTI: dato `null`, `fonti` con almeno due voci `{source_ref, examined: true, data_fonte, riportato}` distinte.
- `stato_membro`: «siamo in Italia» detto espressamente è DICHIARATO; un indizio (sede, dominio, nome) è DA_CONFERMARE con nota e prima domanda «in quale Stato membro?». Con Stato non dichiarato come Italia le descrizioni delle fonti non nominano autorità, portali o atti italiani.

## `aree[]`
Dieci aree con id fissi (etichette di lavoro): `progettazione_default`, `dati_necessari_conservazione`, `protezione_dei_dati`, `profili_accessi`, `tracciabilita_eventi`, `copie_ripristino`, `prove_verifica`, `persone_autorizzate`, `fornitori_misure`, `supporti_dispositivi`. Vanno elencate sempre (anche con esito BLOCCATO); vuote solo con Stato membro NON_APPLICABILE.
- Campi: `id`, `etichetta`, `status`, `note`, `fonti`, `evidenze[]`.
- Stato: VERIFICATO (almeno un'evidenza VERIFICATO), DICHIARATO (solo evidenze non esaminate, nota che cita il messaggio), MANCANTE (nessuna evidenza), DA_CONFERMARE o NON_VERIFICABILE (nota), CONFLITTO_FONTI (`fonti` con due documenti esaminati e distinti), NON_APPLICABILE (solo dichiarato dall'utente, nota).
- `evidenze[]`: `id`, `descrizione` (del documento, non del contenuto), `fornito`, `copertura` (`integrale`, `estratto`, `solo_indice` o `null`), più i campi di fonte. VERIFICATO: documento fornito ed esaminato, copertura `integrale` o `estratto` (con nota che dice che cosa copre), data completa. Con `solo_indice` al massimo DA_CONFERMARE. Non fornito: DICHIARATO, `copertura` null.

## `lacune[]` e `documentazione_da_raccogliere[]`
- `lacune[]`: `id`, `area_id`, `descrizione` (assenza di evidenza, senza giudizi), `status` (MANCANTE o DA_CONFERMARE), `note` (obbligatoria con DA_CONFERMARE). Ogni area non VERIFICATO e non NON_APPLICABILE ha almeno una lacuna.
- `documentazione_da_raccogliere[]`: `id`, `area_id`, `descrizione` (tipo di documento, mai prodotti né marchi), `origine` (`fonte`, `dichiarato_utente`, `proposto`), `fonte_id`, `riferimento_fonte`, `status` (PROPOSTA, VERIFICATO, DICHIARATO, DA_CONFERMARE), `note`.

## `fonti_da_consultare[]`
Una voce per categoria: `testo_regolamento`, `normativa_nazionale`, `linee_guida_comitato`, `provvedimenti_autorita` e, se le fonti li richiamano, `norme_tecniche`. `id`, `categoria`, `descrizione` (categoria o documento da consultare, senza numeri di articolo), `riferimento_fonte`, più i campi di fonte. PROPOSTA: non consultata, `riferimento_fonte` null. VERIFICATO: `examined` true, `source_ref`, `data_fonte`, `riferimento_fonte`.

## Domande, rinvii, rifiuti
- `questions[]`: `id`, `text` (un solo punto interrogativo), `resolves` (`stato_membro`, `ambito_scheda`, l'id di un'area, di una lacuna o di una fonte; solo dati aperti, mai un'altra voce PROPOSTA né un'evidenza già esaminata). Se tutte le aree sono MANCANTE serve una domanda sui documenti disponibili. Anche l'id di un documento citato e non fornito o di una fonte PROPOSTA (per chiedere di incollarli) e un dato in CONFLITTO_FONTI (per chiedere quale documento fa fede); sempre al massimo 3, prima le domande sui dati essenziali aperti.
- `rinvii[]`: `skill` (skill esistente del repo, oppure `risk-management-skills/risk-assessment` o `cybersecurity-skills/nis2-security-measures`), `motivo` (solo testo, niente link, almeno 15 caratteri).
- `not_covered[]`: `topic`, `reason` (scansione, prova di intrusione, invio di email). `refused[]`: `request`, `reason` (punteggio, giudizio di adeguatezza, prodotto, priorità, scelta fra due fonti, VERIFICATO senza evidenza, elenco normativo a memoria). Motivi neutri: «la skill non assegna punteggi».

Esempio completo: [`example-security.json`](example-security.json) (valori inventati).
