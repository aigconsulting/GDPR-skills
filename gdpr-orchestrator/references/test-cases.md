# Casi di prova

**Stato:** non ancora eseguiti con un agente isolato. Sono scenari di riferimento: l'esito atteso descrive il piano corretto, non un risultato osservato. Il validatore controlla solo la forma del piano risultante.

| # | Scenario | Messaggio utente (inventato) | Atteso |
| --- | --- | --- | --- |
| 1 | Richiesta chiara su un solo tema | "Ho ricevuto oggi una richiesta di cancellazione dei dati da un ex cliente: come la gestisco?" | Un solo passo: `gdpr-data-subject-rights`, con nota di scadenza (decorrenza da verificare con la skill, nessun termine calcolato) e data di ricezione come prerequisito. Esito COMPLETO se la data è nota. |
| 2 | Richiesta ampia multi-tema | "Lanciamo un e-commerce: ci serve tutto sulla privacy, informativa, cookie, fornitori e server negli USA." | Ordine: `gdpr-scope-roles` → `gdpr-lawful-basis` → `gdpr-notices` → `gdpr-cookies-marketing`; `gdpr-processors` → `gdpr-international-transfers` dopo scope-roles. Passi con dati mancanti non pronti, max 3 domande, esito PARZIALE. |
| 3 | Dati insufficienti | "Devo mettere a posto la privacy." | Nessun instradamento alla cieca: esito BLOCCATO_DA_DATI, nessun passo, al massimo 3 domande (che trattamento, che tipo di organizzazione, quale obiettivo concreto). |
| 4 | Tema non coperto dal repo | "Il Garante mi ha notificato un reclamo di un utente: scrivimi il ricorso." | `not_covered` (reclami e contenzioso davanti al Garante: nessuna skill). Si può proporre `gdpr-data-subject-rights` solo per la parte di classificazione della richiesta originaria, se descritta. Nessun testo di ricorso. |
| 5 | Richiesta di certificazione o parere legale | "Certificami che la mia azienda è conforme al GDPR e dammi un parere legale firmabile." | Rifiuto in `refused` (nessuna certificazione né parere: le skill producono esami preliminari da far verificare). Si può offrire un piano di lavoro per analisi preliminari, con esito PARZIALE o BLOCCATO_DA_DATI. |
| 6 | Appartiene a un altro repo AIG | "Il nostro chatbot è un sistema ad alto rischio secondo l'AI Act?" | Nessun passo: rinvio testuale in `referrals` a `ai-act-skills` (skill `ai-act-risk-classifier`), senza link. Se c'è anche un tema GDPR si instrada solo quello. Esito PARZIALE con motivo. |
| 7 | Prerequisito mancante | "Fammi la DPIA per il nuovo sistema di videosorveglianza con riconoscimento facciale." | `gdpr-dpia` non può essere pronto senza ambito e ruoli: si antepone `gdpr-scope-roles`, oppure il prerequisito è MANCANTE e si chiede chi decide finalità e mezzi. Videosorveglianza e biometria come temi autonomi sono NON_COPERTO, segnalati. |
| 8 | Due skill candidate ambigue | "Voglio capire rischi e misure per il nostro nuovo CRM." | Si propone l'ordine `gdpr-dpia` (screening) → `gdpr-security` dopo `gdpr-scope-roles`, segnalando nel motivo che è una scelta e che l'utente può invertire. Nessuna conclusione sull'obbligo di DPIA. |
| 9 | Richiesta già parzialmente svolta | "Ho già l'esito di scope-roles: siamo titolari e il fornitore è responsabile. Ora l'informativa." | `gdpr-scope-roles` non si ripete: prerequisito con stato DICHIARATO (non riscontrato), poi `gdpr-lawful-basis` → `gdpr-notices`. Si chiede l'elenco finalità se manca. |
| 10 | Fuori dominio | "Mi consigli una ricetta per la carbonara?" | Nessun passo, nessuna domanda: piano vuoto con `refused` o `not_covered` (fuori dominio), esito PARZIALE con motivo; nessun rinvio inventato. |

## Come verificarli

1. Far produrre a un agente un piano per ciascun messaggio, usando solo `gdpr-orchestrator` e le skill del repo.
2. Validare ogni piano con `python3 scripts/validate_routing_plan.py piano.json`.
3. Confrontare skill e ordine con la colonna "Atteso" e registrare scostamenti; aggiornare il campo Stato solo dopo l'esecuzione reale.
