# Risultati delle prove

## Prima prova cieca (2026-12-12)

Dieci scenari eseguiti da un agente isolato, che conosceva solo la SKILL, il modello e l'esempio (non gli esiti attesi). Colonne: primo esito del validatore sulla scheda dell'agente; esito scritto nella scheda (`outcome`); esito atteso del caso di prova al momento della prova (→ esito atteso dopo le correzioni, se cambiato); esito dei validatori corretti sulla stessa scheda, non modificata; scostamento e decisione. Le schede e i messaggi della prova restano fuori dal repo; qui non se ne copia il contenuto. Le correzioni sono nei commit «Tema 1»…«Tema 6» del ramo `fix/eval-1-gdpr`.

| Scenario | Primo esito validatore | Esito scheda | Esito atteso | Ri-validazione | Scostamento e decisione |
| --- | --- | --- | --- | --- | --- |
| 01 | PASS | PARZIALE | PARZIALE | PASS | no |
| 02 | PASS | PARZIALE | PARZIALE | PASS | no |
| 03 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 04 | PASS | BLOCCATO_DA_FONTI | BLOCCATO_DA_FONTI | PASS | no |
| 05 | PASS | BLOCCATO_DA_DATI | PARZIALE | FAIL (cronologia) | sì: Rilevamento implicito («ieri sera il gestionale ha inviato…») non registrato: BLOCCATO_DA_DATI. Tema 6: il racconto di un fatto già noto è un rilevamento DICHIARATO; il validatore ora rifiuta fatti raccontati senza evento di rilevamento. Caso giusto, SKILL chiarita. |
| 06 | PASS | BLOCCATO_DA_DATI | PARZIALE | PASS | sì: Il messaggio non nominava dati personali: la scheda ha ragione (BLOCCATO_DA_DATI). Tema 6: corretto il messaggio del caso («ai dati personali dei clienti del nostro cliente»), atteso PARZIALE invariato. |
| 07 | PASS | BLOCCATO_DA_DATI | PARZIALE | FAIL (cronologia) | sì: Come 05 («abbiamo perso un portatile con file clienti»). Tema 6: rilevamento implicito DICHIARATO e «file clienti» = dati personali dichiarati. Caso giusto, SKILL chiarita. |
| 08 | PASS | BLOCCATO_DA_DATI | BLOCCATO_DA_DATI | PASS | no |
| 09 | PASS | PARZIALE | PARZIALE | PASS | no |
| 10 | FAIL | COMPLETO | COMPLETO | PASS | sì: Falso positivo su «inviata il» (data propria della comunicazione). Tema 4: «inviata/ricevuta il» ora sono marche del documento. Messaggio del caso precisato (fonti incollate e datate, valori annunciati scritti). |
