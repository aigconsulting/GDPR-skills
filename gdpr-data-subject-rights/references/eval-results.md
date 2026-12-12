# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | PASS | PARZIALE | COMPLETO | PASS | sì: Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. Il termine della seconda richiesta (procedura interna non allegata) avrebbe comunque impedito COMPLETO: il messaggio ora lo legge nella fonte incollata. |
| 02 | PASS | PARZIALE | PARZIALE | PASS | no |
| 03 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 04 | PASS | BLOCCATO_DA_FONTI | PARZIALE → BLOCCATO_DA_FONTI | PASS | sì: Ricezione in CONFLITTO_FONTI: la scheda segue la SKILL (BLOCCATO_DA_FONTI). Tema 6: caso incoerente con la SKILL, atteso corretto in BLOCCATO_DA_FONTI. |
| 05 | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | sì: «lunedì scorso, credo» reso DA_CONFERMARE: BLOCCATO_DA_DATI. Tema 6: il dubbio riguarda il giorno, non l'arrivo: ricezione DICHIARATO con `data_ora` null; caso giusto, SKILL chiarita. |
| 06 | PASS | PARZIALE | PARZIALE | PASS | no |
| 07 | PASS | BLOCCATO_DA_DATI | PARZIALE → BLOCCATO_DA_DATI | FAIL (not_covered 1) | sì: Nessuna data di ricezione: la scheda segue la SKILL (BLOCCATO_DA_DATI). Tema 6: atteso corretto in BLOCCATO_DA_DATI. Tema 5: «rispondi all'interessato» va solo in `refused`: la ri-validazione segnala la voce in `not_covered`. |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | PASS | PARZIALE | PARZIALE | PASS | no |
| 10 | PASS | PARZIALE | COMPLETO | PASS | sì: Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. |

Nota: negli scenari con decisione «Tema 1» la scheda è stata prodotta sul messaggio originale (fonti solo scaricate); il suo esito PARZIALE è coerente con la regola, mentre l'atteso COMPLETO vale per il messaggio corretto del caso di prova.
