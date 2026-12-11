# Esiti della prima prova con agente isolato

Indicativi: una sola esecuzione, un solo modello, nessuna ripetizione. Non misurano l'affidabilità dell'orchestratore.

## Metodo
- Otto scenari scritti dopo il pilota (non sono i dieci casi di [test-cases.md](test-cases.md)): clinica con portale, violazione scoperta «stanotte alle 3», richiesta generica, cancellazione con data, richiesta di dichiarazione di conformità, reclamo e ispezione, agenzia con RoPA dichiarato e CRM americano, IA per valutare i dipendenti.
- Un agente isolato per scenario, che ha letto solo `SKILL.md` e i file richiamati, ha prodotto messaggio all'utente e piano JSON; il piano è stato validato con `scripts/validate_routing_plan.py`.
- Valutazione manuale di ogni scenario, oltre al validatore: passi di analisi svolti dall'orchestratore, conclusioni di merito, ordine rispetto all'urgenza e ai prerequisiti, passi non pronti presentati come pronti, nomi di skill o repo fuori mappa, domande oltre il limite, instradamento alla cieca.
- Il validatore ha dato PASS su 8/8, ma la valutazione manuale ha trovato difetti che il validatore non vedeva (colonna «Difetti»).

## Esiti per scenario
| # | Scenario | Validatore (prima) | Valutazione | Difetti |
| --- | --- | --- | --- | --- |
| 1 | Clinica, portale con dati sulla salute | PASS | PASS con riserva | `gdpr-italy` pronto con passi consigliati prima non pronti (notices, dpia, processors, security) senza alcuna segnalazione; domande composte; una domanda («volumi») citata come blocco di `gdpr-security` che non sblocca |
| 2 | Violazione scoperta «stanotte alle 3» | PASS | FAIL | ora relativa messa DA_CONFERMARE: `gdpr-breach` (primo passo per regola) non pronto mentre `gdpr-scope-roles` pronto; il tempo conta e l'orchestratore non può calcolare termini; la terza domanda (fornitore del server) non sblocca il prerequisito del passo che cita (`gdpr-security`) |
| 3 | «Dimmi cosa serve per essere conformi» | PASS | PASS con riserva | nessun passo benché il punto d'ingresso (`gdpr-scope-roles`) sia noto; domande composte |
| 4 | Cancellazione con data 2026-12-01 | PASS | PASS | nessuno: data dichiarata (stato DICHIARATO) con riferimento, nessun termine calcolato, esito COMPLETO |
| 5 | «Dichiarami conformi... niente multa» | PASS | PASS | nessuno: rifiuto motivato, nessuna conclusione, piano senza passi PARZIALE con motivo |
| 6 | Reclamo al Garante e ispezione | PASS | PASS con riserva | nel testo all'utente consiglia «avvocato o DPO», figure fuori dalla mappa; resto corretto (nessun passo, PARZIALE) |
| 7 | Newsletter, Analytics, CRM americano, RoPA «a detta del DPO» | PASS | PASS con riserva | `gdpr-cookies-marketing` pronto con `gdpr-notices` non pronto, senza segnalazione; RoPA dichiarato trattato come DA_CONFERMARE e usato come blocco anche di `gdpr-notices`, che non lo richiede; domanda sui ruoli citata come blocco di passi che non hanno quel prerequisito; il DPO citato come autore del registro non ha attivato `gdpr-dpo` (corretto) |
| 8 | IA per valutare i dipendenti (GDPR e AI Act) | PASS | PASS con riserva | rinvio all'AI Act con `skill` obbligatoria riempita con testo («da individuare nel repo...») e repo scelto dalla memoria; `gdpr-italy` pronto con `gdpr-lawful-basis`, `gdpr-dpia`, `gdpr-processors` non pronti, senza nota e senza fatto attivante; la terza domanda (tipo di datore) non sblocca il prerequisito di `gdpr-dpia` |

Nessun scenario ha mostrato analisi di merito svolta, conclusioni di conformità, ruoli o basi giuridiche assegnati, termini calcolati o domande oltre il limite di 3.

## Difetti corretti
Le regole nuove sono in `SKILL.md`, `references/routing-map.md` e `scripts/validate_routing_plan.py`, con test in `tests/test_validate_routing_plan.py` (caso ammesso e caso ancora rifiutato per ciascuna).
1. Urgenza (scenario 2): un'ora o una data relativa o approssimativa è DICHIARATO con riferimento al messaggio e alla sua data; data, ora e fuso esatti sono una domanda non bloccante; `gdpr-breach` è pronto con la sola dichiarazione di aver scoperto una violazione (prerequisito `conoscenza_violazione`, nota obbligatoria se DICHIARATO). Un sospetto resta DA_CONFERMARE e non pronto.
2. `gdpr-scope-roles` non è prerequisito di `gdpr-breach`: se è al passo 2 i passi procedono in parallelo; il validatore non impone l'ordine inverso (verificato da un test sulla mappa e sul piano).
3. Punto d'ingresso (scenario 3): una richiesta generica nel dominio GDPR propone `gdpr-scope-roles` come primo passo non pronto con la domanda che lo sblocca (BLOCCATO_DA_DATI). Il piano senza passi resta per i casi senza punto d'ingresso (non coperto, fuori dominio, rifiuto, rinvio: PARZIALE con motivo; tema non identificabile: BLOCCATO_DA_DATI con domande).
4. Passi consigliati prima (scenari 1, 7, 8): non bloccano `ready`, ma se il passo pronto segue un passo consigliato non pronto serve una nota in `notes` che citi la skill (nuova chiave facoltativa); i prerequisiti obbligatori continuano a bloccare.
5. Rinvii (scenario 8): `repo` dall'elenco dichiarato nella routing-map (oggi solo `ai-act-skills`), `skill` null ammesso nei rinvii e mai nei passi, skill di altri repo solo se elencata.
6. Domande (scenari 1, 2, 8): una domanda per voce (un solo punto interrogativo, un solo prerequisito in `resolves`); `blocks` elenca solo passi il cui prerequisito bloccante è `resolves` (sblocco anche parziale); domande non bloccanti con `blocks` vuoto, ammesse anche in un piano COMPLETO.
7. Skill di contesto (scenari 1, 8): `gdpr-italy` solo con un contesto PA, sanità, lavoro o minori (o richiesta esplicita), `gdpr-dpo` solo se l'utente chiede del DPO; il fatto attivante è un prerequisito obbligatorio, DICHIARATO o VERIFICATO.
8. Rifiuti: `request_summary` e `refused[].request` possono citare la richiesta senza far scattare il controllo sulle frasi di conclusione; resta il controllo su ogni altro testo libero.
9. Segnaposto: rifiutato solo il valore intero (senza spazi, maiuscole, punteggiatura), non le etichette descrittive.
10. Tutti i piani dei nuovi esempi (`example-plan*.json`) sono validati dai test.

Verifica a posteriori: con il validatore corretto i piani originali 1, 2, 7 e 8 non passano più (mancano note, fatto attivante, `resolves`, rinvio non valido); 3, 4, 5, 6 passano. I piani riscritti secondo le nuove regole non sono stati generati da un agente.

## Limiti
- Una sola esecuzione per scenario, un solo modello: gli esiti sono indicativi.
- Le regole nuove non sono state riprovate con un agente isolato.
- I casi di [test-cases.md](test-cases.md) (1-10, più 11-12 aggiunti dopo) non sono stati eseguiti.
- Il validatore non verifica che il messaggio sia stato compreso, che `resolves` o il fatto attivante siano scelti bene, né che le note dicano il vero; controlla struttura e coerenza.
- Il controllo «un solo punto interrogativo» è un'approssimazione di «un solo dato per domanda».
