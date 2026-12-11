# Modello di piano di lavoro

Il piano è un file JSON validato con `python3 scripts/validate_routing_plan.py piano.json` (dalla radice del repo). Campi:

| Campo | Obbligatorio | Contenuto |
| --- | --- | --- |
| `plan_version` | sì | `"1.0"` |
| `request_summary` | sì | Sintesi della richiesta, senza dati personali non necessari |
| `outcome` | sì | `COMPLETO` (tutti i passi pronti), `PARZIALE` (almeno un passo pronto, oppure nessun passo e nessuna domanda) o `BLOCCATO_DA_DATI` (nessun passo pronto e almeno una domanda, anche se c'è un rifiuto) |
| `outcome_reason` | sì | `null` se COMPLETO, altrimenti motivo |
| `steps` | sì | Elenco (anche vuoto) di passi |
| `questions` | sì | Elenco (anche vuoto), massimo 3 |
| `not_covered` | sì | Elenco di `{topic, reason}` |
| `referrals` | sì | Elenco di `{repo, skill, note}`: `repo` dall'elenco «Repo di rinvio» della routing-map, `skill` `null` salvo skill elencata, solo testo, mai link |
| `refused` | sì | Elenco di `{request, reason}`; `request` cita la richiesta (tra virgolette o «richiesta di…»), `reason` motiva senza concludere |
| `notes` | no | Elenco di `{step, text}`: obbligatorio per un passo pronto che segue un passo consigliato (`after_if_present`) non pronto; il testo cita la skill |

Passo (`steps[]`): `order` (1, 2, ...), `skill` (nome di una skill del repo), `reason` (motivo non segnaposto), `prerequisites` (elenco di `{id, status, skill?, note?}`; `status` dal vocabolario), `ready` (true/false), `deadline_note` (testo o `null`; obbligatorio per le skill sensibili al tempo, senza calcolare termini), `inputs_needed` (elenco di testi).

Domanda (`questions[]`): `id`, `text` (un solo dato, un solo punto interrogativo), `blocks` (elenco degli `order` dei passi non pronti che la risposta sblocca, anche in parte; vuoto = domanda non bloccante), `resolves` (id del prerequisito risolto, obbligatorio se `blocks` non è vuoto, altrimenti assente o `null`; una domanda per voce).

Regole principali: un prerequisito di tipo skill obbligatorio compare come passo precedente oppure come prerequisito con `skill` e stato; un passo con prerequisito MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI o IPOTESI ha `ready: false` ed è citato da almeno una domanda; i dati richiesti dalla mappa (`conoscenza_violazione`, `data_ricezione_richiesta`, `contesto_settoriale_italiano`, `richiesta_dpo`) sono prerequisiti, e se DICHIARATI la nota cita il messaggio dell'utente; `gdpr-scope-roles` richiede `descrizione_trattamento` e `gdpr-italy` richiede `contesto_settoriale_italiano` e `giurisdizione_italiana` (non dichiarata = MANCANTE, passo non pronto); un DPO citato come autore di un documento è un prerequisito DICHIARATO del passo che lo usa, non attiva `gdpr-dpo`; un tema non coperto resta in `not_covered` anche se si instrada una skill vicina richiesta esplicitamente; il piano non contiene campi di conclusione (conformità, certificazione, parere legale, ruolo, base giuridica, rischio, obbligo di DPIA o notifica). Segnaposto come "n.d.", "non indicato", "TBD" non sono ammessi come valore intero del campo (un'etichetta descrittiva più lunga sì): usare `null` dove il campo è opzionale.
