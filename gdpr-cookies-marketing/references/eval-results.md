# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | FAIL | PARZIALE | COMPLETO | PASS | sì: «adeguatezza» nel motivo di un rinvio (tema 4: ammesso il nome del tema) e domande su fonti PROPOSTA (tema 2). Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. |
| 02 | FAIL | PARZIALE | PARZIALE | PASS | sì: Indice incollato senza data: nessuna codifica valida. Tema 3: ammesso `data_fonte` null con DA_CONFERMARE; la scheda ora passa. |
| 03 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 04 | FAIL | PARZIALE | PARZIALE | PASS | sì: Domande su fonti PROPOSTA rifiutate. Tema 2: ora una domanda può chiedere di incollare una fonte PROPOSTA o un documento citato e non fornito, o quale documento fa fede in un CONFLITTO_FONTI (dopo gli essenziali, max 3). |
| 05 | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | sì: Inventario vuoto ma dichiarazioni sul consenso e sulla policy: BLOCCATO_DA_DATI. Tema 6: voce generica («tecnologie del sito, non elencate») e PARZIALE; caso giusto, SKILL chiarita; il validatore rifiuta documenti senza voci. |
| 06 | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | sì: Come 05 con la cookie policy citata e non incollata. Tema 6: voce generica coperta dal documento DICHIARATO, PARZIALE; caso giusto. |
| 07 | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | sì: Solo pareri ma con oggetti nominati («il banner», «i nostri cookie»). Tema 6: voce generica, PARZIALE; caso giusto. |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | PASS | PARZIALE | PARZIALE | PASS | no |
| 10 | FAIL | PARZIALE | COMPLETO | PASS | sì: Domande su fonti PROPOSTA (tema 2). Fonti solo «scaricate» o «indicate» e non incollate: la scheda applica la regola (PROPOSTA, quindi non COMPLETO). Tema 1: regola esplicita nella SKILL; il messaggio del caso di prova ora incolla i testi delle fonti con la data, e l'atteso COMPLETO resta. |

Nota: negli scenari con decisione «Tema 1» la scheda è stata prodotta sul messaggio originale (fonti solo scaricate); il suo esito PARZIALE è coerente con la regola, mentre l'atteso COMPLETO vale per il messaggio corretto del caso di prova.
