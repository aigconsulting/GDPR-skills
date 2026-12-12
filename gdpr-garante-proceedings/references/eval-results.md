# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | PASS | COMPLETO | COMPLETO | PASS | no |
| 02 | PASS | PARZIALE | PARZIALE | PASS | no |
| 03 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 04 | FAIL | BLOCCATO_DA_FONTI | BLOCCATO_DA_FONTI | PASS | sì: Domanda su un atto in CONFLITTO_FONTI rifiutata. Tema 2: ora una domanda può chiedere di incollare una fonte PROPOSTA o un documento citato e non fornito, o quale documento fa fede in un CONFLITTO_FONTI (dopo gli essenziali, max 3). |
| 05 | PASS | PARZIALE | PARZIALE | PASS | no |
| 06 | PASS | PARZIALE | PARZIALE | PASS | no |
| 07 | PASS | PARZIALE | PARZIALE | PASS | no |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | FAIL | PARZIALE | PARZIALE | PASS | sì: Autorità non italiana: ruolo e atto senza stato valido. Tema 5: NON_APPLICABILE ammesso su atto e ruolo, nessuna domanda; la scheda ora passa. |
| 10 | PASS | COMPLETO | COMPLETO | PASS | no |
