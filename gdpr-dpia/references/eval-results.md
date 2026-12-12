# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | PASS | PARZIALE | COMPLETO | PASS | sì: Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. Il messaggio ora dichiara anche mezzi e portata, che mancavano. |
| 02 | PASS | PARZIALE | PARZIALE | PASS | no |
| 03 | FAIL | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | sì: Falso positivo su «deve» in una domanda neutra. Tema 4: «deve» ammesso nelle domande sul perimetro della scheda. |
| 04 | PASS | BLOCCATO_DA_FONTI | BLOCCATO_DA_FONTI | PASS | no |
| 05 | PASS | PARZIALE | PARZIALE | PASS | no |
| 06 | PASS | PARZIALE | PARZIALE | PASS | no |
| 07 | PASS | PARZIALE | PARZIALE | PASS | no |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | PASS | PARZIALE | PARZIALE | PASS | no |
| 10 | PASS | COMPLETO | COMPLETO | PASS | no: Tema 5: chiarito che un'evidenza PROPOSTA non impedisce COMPLETO e una DICHIARATO sì. |

Nota: negli scenari con decisione «Tema 1» la scheda è stata prodotta sul messaggio originale (fonti solo scaricate); il suo esito PARZIALE è coerente con la regola, mentre l'atteso COMPLETO vale per il messaggio corretto del caso di prova.
