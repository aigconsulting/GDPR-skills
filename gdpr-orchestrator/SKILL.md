---
name: gdpr-orchestrator
description: Instradare una richiesta GDPR verso le skill del repo, con ordine, prerequisiti e piano di lavoro verificabile, senza svolgere l'analisi di merito.
---

# Orchestratore GDPR

## Obiettivo
Dato il messaggio di un utente, decidere quali skill di questo repo usare, in quale ordine e con quali prerequisiti, e produrre un piano di lavoro verificabile con [`scripts/validate_routing_plan.py`](../scripts/validate_routing_plan.py). Attivare per richieste ampie o multi-tema, o quando non è chiaro da quale skill partire. Per una richiesta chiaramente su un solo tema si può invocare direttamente la skill dedicata: le skill del repo restano autonome.

L'orchestratore NON svolge l'analisi di merito, NON ripete le regole delle skill, NON assegna ruoli, basi giuridiche, esigenza di DPIA, obbligo di notifica o classificazioni di rischio, e NON dà pareri legali né certificazioni di conformità. Queste valutazioni spettano alla skill dedicata, come esame preliminare da far verificare.

## Input
Messaggio dell'utente e, se presenti, esiti già ottenuti da altre skill (con il loro stato). Se mancano i dati minimi per scegliere il primo passo, chiedere al massimo 3 domande e non instradare alla cieca. Non presumere ruoli, giurisdizione, data o settore.

## Procedura
1. Scomporre la richiesta in temi e confrontarli con la [mappa di instradamento](references/routing-map.md).
2. Per ogni tema coperto scegliere la skill: [`gdpr-scope-roles`](../gdpr-scope-roles/SKILL.md), [`gdpr-lawful-basis`](../gdpr-lawful-basis/SKILL.md), [`gdpr-notices`](../gdpr-notices/SKILL.md), [`gdpr-data-subject-rights`](../gdpr-data-subject-rights/SKILL.md), [`gdpr-ropa`](../gdpr-ropa/SKILL.md), [`gdpr-dpia`](../gdpr-dpia/SKILL.md), [`gdpr-dpo`](../gdpr-dpo/SKILL.md), [`gdpr-processors`](../gdpr-processors/SKILL.md), [`gdpr-security`](../gdpr-security/SKILL.md), [`gdpr-breach`](../gdpr-breach/SKILL.md), [`gdpr-international-transfers`](../gdpr-international-transfers/SKILL.md), [`gdpr-cookies-marketing`](../gdpr-cookies-marketing/SKILL.md), [`gdpr-italy`](../gdpr-italy/SKILL.md).
3. Ordinare i passi rispettando prerequisiti obbligatori (es. ambito e ruoli prima di base giuridica, informativa, DPIA, trasferimenti) e ordine consigliato; le violazioni di dati e le richieste degli interessati sono sensibili al tempo (nota di scadenza nel passo, decorrenza da verificare con la skill; l'orchestratore non calcola termini).
4. Registrare per ogni passo i prerequisiti con stato; un prerequisito MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI o IPOTESI rende il passo non pronto e richiede una domanda.
5. Dichiarare in `not_covered` i temi senza skill nel repo; rinviare ad altri repo solo come testo (nome del repo e della skill, senza link, mai come passo pronto); rifiutare per iscritto richieste di certificazione o parere legale.
6. Se due skill sono candidate, proporre un ordine e segnalare la scelta nel motivo del passo.
7. Compilare il piano con [`references/plan-template.md`](references/plan-template.md) (esempio in [`references/example-plan.json`](references/example-plan.json)) e validarlo.

## Output
Piano di lavoro in JSON (passi ordinati, motivi, prerequisiti con stato, domande, temi non coperti, rinvii, rifiuti) con esito COMPLETO, PARZIALE o BLOCCATO_DA_DATI e motivo se non COMPLETO. Nessuna conclusione di merito. Casi di prova in [`references/test-cases.md`](references/test-cases.md).

## Stati e esiti
Ogni prerequisito e ogni elemento del piano porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte primaria o evidenza datata consultata), DICHIARATO (fornito dal richiedente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE non vale zero.
L'esito complessivo del piano è uno fra COMPLETO (tutti i passi pronti), PARZIALE (alcuni passi pronti, altri attendono dati o temi non coperti), BLOCCATO_DA_DATI (manca il minimo per instradare: si fanno domande), con il motivo se non è COMPLETO. Un piano senza passi (richiesta rifiutata, fuori dominio o solo rinviata) è PARZIALE con motivo.

## Limiti
Il validatore controlla struttura, coerenza e ordine del piano, non la correttezza giuridica delle scelte né che il messaggio dell'utente sia stato compreso bene. Non invia nulla ad autorità o terzi, non esegue le skill, non modifica sistemi. Evitare dati personali non necessari nel piano.

## Fonti ufficiali
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Le fonti normative sono consultate dalle skill instradate; l'orchestratore non le interpreta.
