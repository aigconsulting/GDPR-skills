---
name: gdpr-orchestrator
description: Instradare una richiesta GDPR verso le skill del repo, con ordine, prerequisiti e piano di lavoro verificabile, senza svolgere l'analisi di merito.
---

# Orchestratore GDPR

## Obiettivo
Dato il messaggio di un utente, decidere quali skill di questo repo usare, in quale ordine e con quali prerequisiti, e produrre un piano di lavoro verificabile con [`scripts/validate_routing_plan.py`](../scripts/validate_routing_plan.py). Attivare per richieste ampie o multi-tema, o quando non è chiaro da quale skill partire. Per una richiesta chiaramente su un solo tema si può invocare direttamente la skill dedicata: le skill del repo restano autonome.

L'orchestratore NON svolge l'analisi di merito, NON ripete le regole delle skill, NON assegna ruoli, basi giuridiche, esigenza di DPIA, obbligo di notifica o classificazioni di rischio, e NON dà pareri legali né certificazioni di conformità. Queste valutazioni spettano alla skill dedicata, come esame preliminare da far verificare.

## Input
Messaggio dell'utente e, se presenti, esiti già ottenuti da altre skill (con il loro stato). Se mancano i dati per procedere, chiedere al massimo 3 domande e non instradare alla cieca: il punto d'ingresso noto della mappa (`gdpr-scope-roles`) si propone come passo non pronto, mai come pronto. Non presumere ruoli, giurisdizione, data o settore.

## Procedura
1. Scomporre la richiesta in temi e confrontarli con la [mappa di instradamento](references/routing-map.md).
2. Per ogni tema coperto scegliere la skill: [`gdpr-scope-roles`](../gdpr-scope-roles/SKILL.md), [`gdpr-lawful-basis`](../gdpr-lawful-basis/SKILL.md), [`gdpr-notices`](../gdpr-notices/SKILL.md), [`gdpr-data-subject-rights`](../gdpr-data-subject-rights/SKILL.md), [`gdpr-ropa`](../gdpr-ropa/SKILL.md), [`gdpr-dpia`](../gdpr-dpia/SKILL.md), [`gdpr-dpo`](../gdpr-dpo/SKILL.md), [`gdpr-processors`](../gdpr-processors/SKILL.md), [`gdpr-security`](../gdpr-security/SKILL.md), [`gdpr-breach`](../gdpr-breach/SKILL.md), [`gdpr-international-transfers`](../gdpr-international-transfers/SKILL.md), [`gdpr-cookies-marketing`](../gdpr-cookies-marketing/SKILL.md), [`gdpr-italy`](../gdpr-italy/SKILL.md).
3. Ordinare i passi rispettando i prerequisiti obbligatori (`requires`: es. ambito e ruoli prima di base giuridica, informativa, DPIA, trasferimenti) e l'ordine consigliato (`after_if_present`). Le violazioni di dati e le richieste degli interessati sono sensibili al tempo: nota di scadenza nel passo, nessun termine calcolato (raccolta e calcolo spettano alla skill dedicata). `gdpr-breach` è sempre il primo passo; `gdpr-scope-roles` non è un suo prerequisito: se segue al passo 2 i due passi procedono in parallelo.
4. Registrare per ogni passo i prerequisiti con stato. Regola unica su `ready`: un prerequisito (anche uno solo) MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI o IPOTESI rende il passo non pronto e richiede una domanda; vale lo stato più severo. Anche un passo che dipende da un passo obbligatorio non pronto è non pronto. Un passo consigliato prima (`after_if_present`) non pronto NON blocca: il piano lo segnala in `notes`. Dato parziale: un trattamento descritto in modo minimo ma dichiarato (es. «registro elettronico di un fornitore») basta per `ready` di `gdpr-scope-roles` se tutti i prerequisiti bloccanti dichiarati per lui nella sezione «Dati richiesti dalla mappa» di [`routing-map.md`](references/routing-map.md) (`descrizione_trattamento`) sono DICHIARATO con nota; le lacune vanno in `inputs_needed` e, se serve, in una domanda non bloccante, non in uno stato DA_CONFERMARE.
5. Includere `gdpr-italy` solo se il contesto indicato dall'utente è PA, sanità, lavoro o minori (o se chiede profili italiani) E la giurisdizione italiana è dichiarata nel messaggio o in un prerequisito DICHIARATO; la giurisdizione non si presume dal contesto, dal nome di un istituto o dalla lingua (se l'utente chiede profili italiani, la richiesta stessa la dichiara). Il passo porta `contesto_settoriale_italiano` (DICHIARATO o VERIFICATO) e `giurisdizione_italiana`; se questa non è dichiarata è MANCANTE: passo non pronto, con una domanda che blocca solo il passo `gdpr-italy` e non gli altri. Includere `gdpr-dpo` solo se l'utente chiede del DPO, con `richiesta_dpo` DICHIARATO. Un DPO citato come autore di una valutazione o di un documento NON attiva `gdpr-dpo`: si registra come prerequisito del passo che lo usa (es. `valutazione_dpo` in `gdpr-dpia`), DICHIARATO, con nota che cita il messaggio e dice che il documento non è stato fornito (mai VERIFICATO), e il documento in `inputs_needed`. Non includere altre skill senza un tema della richiesta o un prerequisito della mappa.
6. Dichiarare in `not_covered` i temi senza skill nel repo; rinviare ad altri repo solo come testo, scegliendo il repo dall'elenco «Repo di rinvio» della mappa (mai dalla memoria), `skill` `null` salvo skill elencata, senza link, mai come passo; un tema senza skill propria ma con skill vicina (es. videosorveglianza e `gdpr-dpia`) resta sempre in `not_covered`, e la skill vicina si instrada solo se la richiesta chiede esplicitamente quell'esito (es. «la DPIA»); non consigliare professionisti o strumenti fuori dalla mappa; rifiutare per iscritto richieste di certificazione o parere legale.
7. Se due skill sono candidate, proporre un ordine e segnalare la scelta nel motivo del passo.
8. Compilare il piano con [`references/plan-template.md`](references/plan-template.md) (esempio in [`references/example-plan.json`](references/example-plan.json)) e validarlo dalla radice del repo con `python3 scripts/validate_routing_plan.py piano.json`. Percorsi dei file richiamati: relativi alla cartella della skill (`references/...`).

## Output
Piano di lavoro in JSON, validato dalla radice del repo con `python3 scripts/validate_routing_plan.py piano.json`. Nessuna conclusione di merito. Esempi in [`references/example-plan.json`](references/example-plan.json) (generico), [`example-plan-breach.json`](references/example-plan-breach.json) (violazione), [`example-plan-entry-point.json`](references/example-plan-entry-point.json) (richiesta generica), [`example-plan-referral.json`](references/example-plan-referral.json) (rinvio ad altro repo) e [`example-plan-refusal.json`](references/example-plan-refusal.json) (rifiuto con passo non pronto: BLOCCATO_DA_DATI); casi di prova in [`references/test-cases.md`](references/test-cases.md), esiti in [`references/eval-results.md`](references/eval-results.md).

Chiavi essenziali (modello completo in [`references/plan-template.md`](references/plan-template.md)):
- piano: `plan_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `steps`, `questions`, `not_covered`, `referrals`, `refused`, `notes` (facoltativo).
- `steps[]`: `order`, `skill`, `reason`, `prerequisites[]` (`id`, `status`, `skill`, `note`), `ready`, `deadline_note`, `inputs_needed`.
- `questions[]`: `id`, `text`, `blocks` (ordini dei passi non pronti che la risposta sblocca, anche solo in parte), `resolves` (id del prerequisito che la risposta risolve).
- `notes[]`: `step`, `text`. `referrals[]`: `repo`, `skill` (`null` ammesso), `note`. `refused[]`: `request`, `reason`. `not_covered[]`: `topic`, `reason`.

## Domande
- Massimo 3 per piano; UNA DOMANDA PER VOCE: ogni domanda chiede un solo dato (un solo punto interrogativo) e `resolves` indica il prerequisito che risolve. Un dato che resta senza domanda rimane MANCANTE ed è elencato in `inputs_needed`, da chiedere al giro successivo.
- Domanda bloccante: `blocks` elenca i passi non pronti il cui prerequisito `resolves` è MANCANTE o simile; se il passo ha altri prerequisiti bloccanti la risposta lo sblocca solo in parte e il passo resta non pronto finché tutti sono risolti. Non citare in `blocks` un passo che la risposta non sblocca (neanche in parte).
- Domanda NON bloccante (es. data, ora e fuso esatti di una violazione): `blocks` vuoto e `resolves` assente o `null`; non impedisce `ready` né l'esito COMPLETO. Se tutti i passi sono già pronti le domande non bloccanti sono facoltative; il tetto di 3 vale sul totale (bloccanti e non), e se i candidati sono di più si tengono le bloccanti e il resto va in `inputs_needed`.
- Ogni passo non pronto per un prerequisito bloccante è citato da almeno una domanda.

## Tempo e dichiarazioni
- Una dichiarazione dell'utente in chat è DICHIARATO con riferimento (messaggio e, se nota, data) nella nota del prerequisito; mai VERIFICATO. Anche un documento che dice di avere (es. un registro) è DICHIARATO.
- Un'ora o una data relativa o approssimativa («stanotte alle 3», «un'ora fa», «ieri») è DICHIARATO, non DA_CONFERMARE; data, ora e fuso esatti sono una domanda non bloccante. `gdpr-breach` è pronto con la sola dichiarazione di aver scoperto una violazione (prerequisito `conoscenza_violazione`); se l'utente dice solo di sospettarla il prerequisito è DA_CONFERMARE e il passo non è pronto. Per i diritti degli interessati la data di ricezione assente è MANCANTE. L'orchestratore non calcola mai scadenze né dice se la notifica è dovuta.

## Rifiuti e rinvii
- Per rifiutare, citare la richiesta tra virgolette o con «richiesta di…» in `refused[].request` (come in `request_summary`: i testi che citano l'utente non attivano il controllo sulle frasi di conclusione); non riformularla come conclusione. `reason`, `note`, domande e ogni altro testo libero restano controllati.
- Rinvio: `repo` dall'elenco «Repo di rinvio» della [mappa](references/routing-map.md), `skill` `null` se non elencata, `note` solo testo, nessun link. `skill: null` è ammesso solo nei rinvii, mai in un passo.
- Segnaposto: è rifiutato il valore INTERO del campo se, ignorando maiuscole, spazi e punteggiatura, è uno fra n.d., n/a, non indicato/a/i/e, non specificato/a, TBD, TBA, TODO, da definire, da compilare, xxx, lorem ipsum, null, none, nessuno, boh, oppure vuoto o fatto di soli simboli. Un'etichetta descrittiva più lunga («volumi non indicati dall'utente») è ammessa. Dove il campo è facoltativo usare `null`.

## Stati e esiti
Ogni prerequisito e ogni elemento del piano porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte primaria o evidenza datata consultata), DICHIARATO (fornito dal richiedente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE non vale zero. L'orchestratore non consulta fonti, quindi non usa mai BLOCCATO_DA_FONTI.

Esito complessivo (`outcome`, con `outcome_reason` se non COMPLETO):
- COMPLETO: solo se tutti i passi sono pronti (almeno uno), nessuna domanda bloccante, nessun tema non coperto e nessun rifiuto; sono ammesse domande non bloccanti.
- PARZIALE: richiede almeno un passo pronto, più passi in attesa di dati, un tema non coperto o un rifiuto; oppure nessun passo e nessuna domanda (richiesta solo rifiutata, fuori dominio, tema non coperto o solo rinvio), con `outcome_reason`.
- BLOCCATO_DA_DATI: nessun passo pronto perché mancano dati; almeno una domanda. Vale anche se il piano contiene un rifiuto o un tema non coperto: un piano con passi tutti non pronti è BLOCCATO_DA_DATI, mai PARZIALE. Se il punto d'ingresso è noto, il piano contiene `gdpr-scope-roles` come primo passo non pronto con la domanda che lo sblocca; un piano senza passi è BLOCCATO_DA_DATI solo se non si capisce nemmeno a quale tema appartiene la richiesta (domande, nessun passo).

## Limiti
Il validatore controlla struttura, coerenza e ordine del piano, non la correttezza giuridica delle scelte né che il messaggio dell'utente sia stato compreso bene. Non invia nulla ad autorità o terzi, non esegue le skill, non modifica sistemi. Evitare dati personali non necessari nel piano.

## Fonti ufficiali
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Le fonti normative sono consultate dalle skill instradate; l'orchestratore non le interpreta.
