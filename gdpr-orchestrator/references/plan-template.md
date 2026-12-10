# Modello di piano di lavoro

Il piano è un file JSON validato con `python3 scripts/validate_routing_plan.py piano.json` (dalla radice del repo). Campi:

| Campo | Obbligatorio | Contenuto |
| --- | --- | --- |
| `plan_version` | sì | `"1.0"` |
| `request_summary` | sì | Sintesi della richiesta, senza dati personali non necessari |
| `outcome` | sì | `COMPLETO`, `PARZIALE` o `BLOCCATO_DA_DATI` |
| `outcome_reason` | sì | `null` se COMPLETO, altrimenti motivo |
| `steps` | sì | Elenco (anche vuoto) di passi |
| `questions` | sì | Elenco (anche vuoto), massimo 3 |
| `not_covered` | sì | Elenco di `{topic, reason}` |
| `referrals` | sì | Elenco di `{repo, skill, note}`, solo testo, mai link |
| `refused` | sì | Elenco di `{request, reason}` |

Passo (`steps[]`): `order` (1, 2, ...), `skill` (nome di una skill del repo), `reason` (motivo non segnaposto), `prerequisites` (elenco di `{id, status, skill?, note?}`; `status` dal vocabolario), `ready` (true/false), `deadline_note` (testo o `null`; obbligatorio per le skill sensibili al tempo, senza calcolare termini), `inputs_needed` (elenco di testi).

Domanda (`questions[]`): `id`, `text`, `blocks` (elenco degli `order` dei passi che attende).

Regole principali: un prerequisito di tipo skill obbligatorio compare come passo precedente oppure come prerequisito con `skill` e stato; un passo con prerequisito MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI o IPOTESI ha `ready: false` ed è citato da almeno una domanda; il piano non contiene campi di conclusione (conformità, certificazione, parere legale, ruolo, base giuridica, rischio, obbligo di DPIA o notifica). Segnaposto come "n.d.", "non indicato", "TBD" non sono ammessi: usare `null` dove il campo è opzionale.
