# Mappa di instradamento

Costruita solo sul contenuto reale delle 14 skill del repo (campi "Obiettivo/Competenza", "Input", "Regole specifiche"). Se un tema non è nella tabella, o è nella sezione NON_COPERTO, non va instradato: va dichiarato in `not_covered`.

## Tema → skill

| Tema | Skill | Prerequisiti obbligatori (skill prima) | Ordine consigliato / note |
| --- | --- | --- | --- |
| Ambito materiale/territoriale, titolare, contitolare, responsabile, sub-responsabile | [`gdpr-scope-roles`](../../gdpr-scope-roles/SKILL.md) | nessuno | Punto di ingresso per quasi ogni richiesta. NON è prerequisito di `gdpr-breach`. |
| Base giuridica per finalità, dati particolari e giudiziari | [`gdpr-lawful-basis`](../../gdpr-lawful-basis/SKILL.md) | scope-roles | Dopo l'ambito e i ruoli. |
| Informativa, trasparenza, raccolta diretta/indiretta | [`gdpr-notices`](../../gdpr-notices/SKILL.md) | scope-roles, lawful-basis | Se esiste un registro, prima [`gdpr-ropa`](../../gdpr-ropa/SKILL.md). |
| Richieste degli interessati (accesso, rettifica, cancellazione, opposizione, portabilità, art. 22) | [`gdpr-data-subject-rights`](../../gdpr-data-subject-rights/SKILL.md) | nessuno (ruolo noto = meglio) | Sensibile al tempo: serve la data di ricezione. |
| Registro art. 30 | [`gdpr-ropa`](../../gdpr-ropa/SKILL.md) | scope-roles | Prima di notices e dpia, se serve. |
| Necessità e redazione DPIA, consultazione preventiva | [`gdpr-dpia`](../../gdpr-dpia/SKILL.md) | scope-roles | Dopo ropa se presente; con security l'ordine è ambiguo (vedi sotto). |
| DPO: designazione, indipendenza, conflitti, compiti | [`gdpr-dpo`](../../gdpr-dpo/SKILL.md) | nessuno (ruolo noto = meglio) | Dopo scope-roles se presente. Solo su richiesta: vedi «Skill di contesto». |
| Nomina e accordi art. 28, sub-responsabili, contitolarità art. 26 | [`gdpr-processors`](../../gdpr-processors/SKILL.md) | scope-roles | Prima di international-transfers se presenti entrambe. |
| Misure tecniche e organizzative, privacy by design/default | [`gdpr-security`](../../gdpr-security/SKILL.md) | nessuno | Dopo dpia se presenti entrambe (scelta da segnalare). |
| Violazione di dati personali, notifica all'autorità e agli interessati | [`gdpr-breach`](../../gdpr-breach/SKILL.md) | nessuno | PRIMO passo, sensibile al tempo. Pronto con la sola dichiarazione di aver scoperto una violazione; data, ora e fuso esatti sono una domanda NON bloccante (vedi «Tempo»). Procede in parallelo agli altri passi. |
| Trasferimenti extra SEE | [`gdpr-international-transfers`](../../gdpr-international-transfers/SKILL.md) | scope-roles | Dopo processors e ropa se presenti. |
| Cookie, tracker, marketing e canali digitali (art. 122 Codice privacy) | [`gdpr-cookies-marketing`](../../gdpr-cookies-marketing/SKILL.md) | nessuno | Dopo scope-roles e lawful-basis se presenti. |
| Integrazioni italiane e settoriali (PA, sanità, lavoro, minori) | [`gdpr-italy`](../../gdpr-italy/SKILL.md) | nessuno | Ultimo passo: integra le altre skill. Solo se il contesto lo richiede: vedi «Skill di contesto». |
| Reclami, richieste di informazioni e ispezioni dell'autorità di controllo: scheda di lavoro su atto ricevuto, documentazione, ruoli interni, scadenze lette dall'atto, canali | [`gdpr-garante-proceedings`](../../gdpr-garante-proceedings/SKILL.md) | nessuno (il ruolo è dichiarato dall'utente, non qualificato da `gdpr-scope-roles`) | Sensibile al tempo: le scadenze sono lette dall'atto dalla skill, mai calcolate. Dati bloccanti: giurisdizione dichiarata e atto ricevuto (vedi «Dati richiesti dalla mappa»). Vedi «Autorità di controllo e sovrapposizioni». |

## Regole di instradamento

- **Punto d'ingresso.** Se la richiesta è nel dominio GDPR ma non dice da dove partire (es. «cosa serve per essere conformi?»), il piano propone sempre il punto d'ingresso noto, `gdpr-scope-roles`, come primo passo NON pronto (prerequisito MANCANTE `descrizione_trattamento`), con la domanda che lo sblocca; l'esito è `BLOCCATO_DA_DATI`. Un piano senza passi è ammesso solo quando nessun punto d'ingresso è noto: il tema è non coperto, fuori dominio, solo un rifiuto o solo un rinvio (esito `PARZIALE` con motivo, senza domande), oppure non si capisce nemmeno a quale tema appartiene la richiesta (esito `BLOCCATO_DA_DATI` con domande).
- **Tempo.** Un'ora o una data RELATIVA o APPROSSIMATA detta dall'utente («stanotte alle 3», «un'ora fa», «ieri») è DICHIARATO, con nota che cita il messaggio e la sua data. Data, ora e fuso esatti sono una domanda NON bloccante (`blocks` vuoto): non impediscono `ready`. Per `gdpr-breach` basta la dichiarazione di aver scoperto una violazione (dato `conoscenza_violazione`); se l'utente dice solo di sospettarla, il dato è DA_CONFERMARE e il passo non è pronto. Per `gdpr-data-subject-rights` l'assenza totale di una data di ricezione è MANCANTE (passo non pronto). L'orchestratore non calcola mai scadenze: raccolta e calcolo dei termini spettano alla skill dedicata.
- **Breach e scope-roles.** `gdpr-breach` è sempre il primo passo; `gdpr-scope-roles` può seguire al passo 2 ma non è un suo prerequisito: i due passi possono procedere in parallelo e lo stato di uno non rende non pronto l'altro.
- **Skill di contesto.** `gdpr-italy` entra solo se il contesto indicato dall'utente è uno di PA, sanità, lavoro, minori (come nella tabella) o se l'utente chiede profili italiani, E la giurisdizione italiana è dichiarata nel messaggio o in un prerequisito DICHIARATO (la sola sede in Italia non attiva la skill; la giurisdizione non si presume dal contesto, dal nome di un istituto o dalla lingua). Il passo porta due prerequisiti: `contesto_settoriale_italiano` (DICHIARATO o VERIFICATO, nota che cita il messaggio) e `giurisdizione_italiana`. Se la giurisdizione non è dichiarata il secondo è MANCANTE: passo NON pronto, con una domanda (`blocks` solo il passo `gdpr-italy`, `resolves` `giurisdizione_italiana`) che non blocca gli altri passi. Se l'utente chiede profili italiani, la richiesta stessa dichiara la giurisdizione (la nota la cita). `gdpr-dpo` entra solo se l'utente chiede del DPO (designazione, indipendenza, conflitti, compiti); l'orchestratore non stabilisce se un DPO sia obbligatorio. Il passo `gdpr-dpo` porta `richiesta_dpo`, DICHIARATO con nota che cita il messaggio.
- **DPO citato come autore.** Un DPO citato come autore di una valutazione, di un documento o di una decisione («il DPO dice che non serve la DPIA») NON attiva `gdpr-dpo` e non genera `richiesta_dpo`. Si registra come prerequisito del passo che lo usa (es. `valutazione_dpo` nel passo `gdpr-dpia`), DICHIARATO con nota che cita il messaggio e annota che il documento non è stato fornito (mai VERIFICATO); il documento va in `inputs_needed`. L'orchestratore non giudica la valutazione del DPO.
- **Tema senza skill propria, skill vicina.** Un tema in NON_COPERTO (es. videosorveglianza) resta sempre in `not_covered`. Si instrada una skill vicina (es. `gdpr-dpia`) solo se la richiesta chiede esplicitamente quell'esito (es. «la DPIA»); senza richiesta esplicita nessuna skill vicina viene aggiunta. Il piano con tema non coperto non è mai COMPLETO.
- **Dato parziale.** Un trattamento descritto in modo minimo ma dichiarato (es. «registro elettronico di un fornitore») basta per `ready` di `gdpr-scope-roles` se tutti i suoi prerequisiti bloccanti dichiarati in «Dati richiesti dalla mappa» (oggi `descrizione_trattamento`) sono DICHIARATO con nota che cita il messaggio. Le lacune si elencano in `inputs_needed` e, se serve, in una domanda non bloccante; la genericità non rende il dato DA_CONFERMARE. Se il dato non c'è, è MANCANTE (punto d'ingresso).
- **Autorità di controllo e sovrapposizioni.** `gdpr-garante-proceedings` entra quando l'utente dice di aver ricevuto o di attendere un reclamo, una richiesta di informazioni o un'ispezione dell'autorità, o chiede come prepararsi. Non ha prerequisiti obbligatori: ruolo (titolare o responsabile) e documenti già disponibili sono dichiarati dall'utente, non qualificati da `gdpr-scope-roles`, e se mancano vanno in `inputs_needed` e in una domanda non bloccante, non rendono il passo non pronto. Sono bloccanti la giurisdizione (`giurisdizione_italiana`, come per `gdpr-italy`: mai presunta dalla parola «Garante», dalla sede o dalla lingua; se manca è MANCANTE con una domanda che blocca solo questo passo) e l'atto ricevuto (`atto_ricevuto`: tipo dichiarato; la data mancante è una lacuna in `inputs_needed`, non uno stato DA_CONFERMARE). Le scadenze si leggono dall'atto nella skill: il passo ha `deadline_note` senza termini. Sovrapposizioni lette dalle SKILL: `gdpr-italy` tratta le integrazioni italiane per settore e i provvedimenti del Garante (si instrada per quelle, non per preparare la risposta a un atto); `gdpr-breach` classifica le violazioni e decorrenza delle notifiche (se l'atto riguarda una violazione il passo `gdpr-breach` è il primo e quello delle autorità segue, indipendente da scope-roles); `gdpr-ropa` e `gdpr-dpia` producono registro e valutazione d'impatto, che `gdpr-garante-proceedings` considera solo come documenti da mettere a disposizione e per cui rinvia a loro; se sono nel piano seguono `gdpr-garante-proceedings` o lo precedono senza vincolo. Contenzioso, ricorsi e sanzioni restano NON_COPERTO, e la redazione della risposta o del ricorso è un rifiuto o un tema non coperto, mai un passo.
- **Passi consigliati prima (`after_if_present`).** Non bloccano `ready`; se un passo pronto segue un passo consigliato non pronto, il piano lo segnala in `notes`. I prerequisiti obbligatori (`requires`) bloccano.
- **Documenti dichiarati.** Un documento che l'utente dice di avere (es. un registro) è DICHIARATO, non DA_CONFERMARE; il passo che lo esamina elenca il documento in `inputs_needed`.
- **Rinvii.** Solo a un repo dell'elenco «Repo di rinvio»; la skill di rinvio è `null` salvo se elencata. Mai un nome di repo o di skill ricavato dalla memoria. Per altre normative senza repo di rinvio (NIS2, Data Act) si usa `not_covered`.
- **Figure e strumenti esterni.** Il piano non consiglia professionisti o strumenti fuori dalla mappa: dichiara che il tema non è coperto.

## Dati richiesti dalla mappa

Dati che il passo deve dichiarare tra i prerequisiti (vedi `required_facts` in «Dati leggibili dal validatore»).

| Skill | Dato | Note |
| --- | --- | --- |
| `gdpr-scope-roles` | `descrizione_trattamento` | DICHIARATO anche se minimo (vedi «Dato parziale»); MANCANTE per il punto d'ingresso |
| `gdpr-breach` | `conoscenza_violazione` | vedi «Tempo» |
| `gdpr-data-subject-rights` | `data_ricezione_richiesta` | vedi «Tempo» |
| `gdpr-italy` | `contesto_settoriale_italiano`, `giurisdizione_italiana` | giurisdizione non dichiarata = MANCANTE, passo non pronto |
| `gdpr-dpo` | `richiesta_dpo` | solo se l'utente chiede del DPO |
| `gdpr-garante-proceedings` | `giurisdizione_italiana`, `atto_ricevuto` | giurisdizione non dichiarata o atto ignoto = MANCANTE, passo non pronto; ruolo e documenti disponibili non bloccanti (`inputs_needed`) |

## Repo di rinvio

| Repo | Temi |
| --- | --- |
| `ai-act-skills` | Regolamento sull'intelligenza artificiale (AI Act). Nessuna skill elencata: nei rinvii `skill` è `null`. |

## Ambiguità da segnalare (non da risolvere in silenzio)

- DPIA e sicurezza: se la richiesta riguarda "rischi e misure" senza dire se è un trattamento da valutare, si propone prima `gdpr-dpia` (screening), poi `gdpr-security`, e si segnala la scelta nel motivo del passo.
- Informativa e cookie: se il tema è il banner/tracciamento si usa `gdpr-cookies-marketing`; se è l'informativa generale `gdpr-notices`; se entrambi, scope-roles → lawful-basis → notices → cookies-marketing.
- Contratto con un fornitore estero: processors prima, international-transfers dopo.

## NON_COPERTO (nessuna skill del repo)

Contenzioso, sanzioni e ricorsi (la preparazione di reclami, richieste di informazioni e ispezioni è instradata a `gdpr-garante-proceedings`); programma di conformità complessivo, audit e formazione; codici di condotta e certificazioni (artt. 40-43); videosorveglianza e biometria come temi autonomi; tecniche di anonimizzazione; whistleblowing; redazione definitiva di contratti o atti; pareri legali e certificazioni di conformità (rifiutati, non solo non coperti). Altre normative: AI Act con rinvio testuale (vedi «Repo di rinvio»); NIS2 e Data Act senza repo di rinvio, solo `not_covered`.

## Quando fermarsi

- Mancano i dati per procedere: `BLOCCATO_DA_DATI`, massimo 3 domande, con il punto d'ingresso come passo non pronto quando è noto. Vale anche se il piano contiene un rifiuto o un tema non coperto: `PARZIALE` richiede almeno un passo pronto (oppure nessun passo e nessuna domanda).
- Un prerequisito (anche solo uno) è MANCANTE, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI o IPOTESI: il passo non è pronto e va chiesto il dato. Regola unica, vale la più severa.
- La richiesta chiede una conclusione (conformità, certificazione, parere legale, ruolo, base giuridica, obbligo di DPIA o di notifica): l'orchestratore non la dà; la skill dedicata produce un esame preliminare.

## Dati leggibili dal validatore

Fonte unica per `scripts/validate_routing_plan.py`. Deve restare coerente con la tabella (lo verifica un test).

```json routing-data
{
  "skills": {
    "gdpr-scope-roles": {"requires": [], "after_if_present": [], "required_facts": ["descrizione_trattamento"]},
    "gdpr-lawful-basis": {"requires": ["gdpr-scope-roles"], "after_if_present": []},
    "gdpr-notices": {"requires": ["gdpr-scope-roles", "gdpr-lawful-basis"], "after_if_present": ["gdpr-ropa"]},
    "gdpr-data-subject-rights": {"requires": [], "after_if_present": ["gdpr-scope-roles", "gdpr-lawful-basis"], "time_sensitive": true, "required_facts": ["data_ricezione_richiesta"]},
    "gdpr-ropa": {"requires": ["gdpr-scope-roles"], "after_if_present": []},
    "gdpr-dpia": {"requires": ["gdpr-scope-roles"], "after_if_present": ["gdpr-ropa", "gdpr-lawful-basis"]},
    "gdpr-dpo": {"requires": [], "after_if_present": ["gdpr-scope-roles"], "trigger_facts": ["richiesta_dpo"]},
    "gdpr-processors": {"requires": ["gdpr-scope-roles"], "after_if_present": []},
    "gdpr-security": {"requires": [], "after_if_present": ["gdpr-scope-roles", "gdpr-dpia"]},
    "gdpr-breach": {"requires": [], "after_if_present": [], "first": true, "time_sensitive": true, "required_facts": ["conoscenza_violazione"]},
    "gdpr-international-transfers": {"requires": ["gdpr-scope-roles"], "after_if_present": ["gdpr-ropa", "gdpr-processors"]},
    "gdpr-cookies-marketing": {"requires": [], "after_if_present": ["gdpr-scope-roles", "gdpr-lawful-basis", "gdpr-notices"]},
    "gdpr-garante-proceedings": {"requires": [], "after_if_present": [], "time_sensitive": true, "required_facts": ["giurisdizione_italiana", "atto_ricevuto"]},
    "gdpr-italy": {"requires": [], "required_facts": ["contesto_settoriale_italiano", "giurisdizione_italiana"], "after_if_present": ["gdpr-scope-roles", "gdpr-lawful-basis", "gdpr-notices", "gdpr-data-subject-rights", "gdpr-ropa", "gdpr-dpia", "gdpr-dpo", "gdpr-processors", "gdpr-security", "gdpr-breach", "gdpr-international-transfers", "gdpr-cookies-marketing", "gdpr-garante-proceedings"], "trigger_facts": ["contesto_settoriale_italiano"]}
  },
  "referral_repos": {
    "ai-act-skills": {"topics": ["AI Act"], "skills": []}
  },
  "not_covered_topics": [
    "contenzioso, ricorsi e sanzioni",
    "programma di conformità, audit e formazione",
    "codici di condotta e certificazioni",
    "videosorveglianza e biometria",
    "anonimizzazione",
    "whistleblowing",
    "redazione definitiva di contratti",
    "altre normative senza repo di rinvio (NIS2, Data Act)"
  ]
}
```
