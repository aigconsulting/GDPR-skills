# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | PASS | PARZIALE | COMPLETO | PASS | sì: Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. Il modulo della newsletter, citato e non fornito, avrebbe comunque impedito COMPLETO: il messaggio ora lo incolla. |
| 02 | FAIL | PARZIALE | PARZIALE | PASS | sì: Falso positivo su «base giuridica è indicata». Tema 4: formula attribuita al documento ammessa. |
| 03 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 04 | PASS | PARZIALE | PARZIALE | PASS | no |
| 05 | PASS | PARZIALE | PARZIALE | PASS | no |
| 06 | FAIL | PARZIALE | PARZIALE | PASS | sì: Domanda su un documento citato e non fornito rifiutata. Tema 2: ora una domanda può chiedere di incollare una fonte PROPOSTA o un documento citato e non fornito, o quale documento fa fede in un CONFLITTO_FONTI (dopo gli essenziali, max 3). |
| 07 | PASS | PARZIALE | PARZIALE | PASS | no |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | PASS | PARZIALE | PARZIALE | PASS | no |
| 10 | PASS | PARZIALE | COMPLETO | PASS | sì: Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. |

Nota: negli scenari con decisione «Tema 1» la scheda è stata prodotta sul messaggio originale (fonti solo scaricate); il suo esito PARZIALE è coerente con la regola, mentre l'atteso COMPLETO vale per il messaggio corretto del caso di prova.
