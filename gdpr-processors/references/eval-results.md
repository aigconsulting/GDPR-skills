# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | FAIL | PARZIALE | COMPLETO | PASS | sì: «intestazione» insieme al punto dell'accordo (tema 4: ammessa con un punto preciso) e domande su fonti PROPOSTA (tema 2). Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. |
| 02 | FAIL | PARZIALE | PARZIALE | PASS | sì: Domanda sull'id di un atto VERIFICATO: rifiuto corretto; l'agente l'ha spostata sul riscontro aperto. Nessuna modifica. |
| 03 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 04 | FAIL | PARZIALE | PARZIALE | PASS | sì: Falso positivo su «intestazione» in `source_ref`. Tema 4. |
| 05 | PASS | PARZIALE | PARZIALE | PASS | no |
| 06 | FAIL | PARZIALE | PARZIALE | PASS | sì: Lacune con riscontri DICHIARATO e `presente` true: SKILL e modello in contraddizione. Tema 5: un DICHIARATO senza testo è una lacuna; la scheda (che seguiva la SKILL) ora passa. |
| 07 | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | sì: Solo pareri ma «il fornitore» nominato. Tema 6: voce minima, PARZIALE; caso giusto. |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | PASS | PARZIALE | PARZIALE | PASS | no |
| 10 | FAIL | PARZIALE | COMPLETO | PASS | sì: Domanda su fonte PROPOSTA (tema 2). Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. |

Nota: negli scenari con decisione «Tema 1» la scheda è stata prodotta sul messaggio originale (fonti solo scaricate); il suo esito PARZIALE è coerente con la regola, mentre l'atteso COMPLETO vale per il messaggio corretto del caso di prova.
