# GDPR Skills

Catalogo di 14 skill per analisi documentale e normativa GDPR, con disciplina UE e italiana: 13 skill autonome e un orchestratore di instradamento.

**Stato:** prima versione operativa documentale, non validazione giuridica né certificazione di conformità. Ogni skill può essere invocata indipendentemente, anche senza l'orchestratore.

## Skill disponibili

| Skill | Competenza |
| --- | --- |
| [`gdpr-scope-roles`](gdpr-scope-roles/SKILL.md) | Ambito e ruoli GDPR |
| [`gdpr-lawful-basis`](gdpr-lawful-basis/SKILL.md) | Basi giuridiche |
| [`gdpr-notices`](gdpr-notices/SKILL.md) | Informative e trasparenza |
| [`gdpr-data-subject-rights`](gdpr-data-subject-rights/SKILL.md) | Diritti degli interessati |
| [`gdpr-ropa`](gdpr-ropa/SKILL.md) | Registro delle attività di trattamento |
| [`gdpr-dpia`](gdpr-dpia/SKILL.md) | Valutazione d'impatto DPIA |
| [`gdpr-dpo`](gdpr-dpo/SKILL.md) | Responsabile protezione dati DPO |
| [`gdpr-processors`](gdpr-processors/SKILL.md) | Accordi e sub-responsabili |
| [`gdpr-security`](gdpr-security/SKILL.md) | Sicurezza e privacy by design |
| [`gdpr-breach`](gdpr-breach/SKILL.md) | Violazioni dati personali |
| [`gdpr-international-transfers`](gdpr-international-transfers/SKILL.md) | Trasferimenti extra SEE |
| [`gdpr-cookies-marketing`](gdpr-cookies-marketing/SKILL.md) | Cookie e marketing digitale |
| [`gdpr-italy`](gdpr-italy/SKILL.md) | Disciplina italiana sulla protezione dati |
| [`gdpr-orchestrator`](gdpr-orchestrator/SKILL.md) | Orchestratore: instrada una richiesta verso le skill, con ordine, prerequisiti e piano di lavoro verificabile |

## Principi

1. Verificare sempre testo vigente, versione, data di applicazione, eventuali eccezioni e giurisdizione.
2. Citare fonti primarie, articoli, URL, data di consultazione e fatti probatori; non inventare citazioni.
3. Separare fatto verificato, dichiarazione del richiedente, ipotesi, lacuna, proposta e decisione autorizzata, usando gli stati e gli esiti del [vocabolario comune skills-core](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md) (sezione «Stati e esiti» di ogni skill; verificato in CI).
4. Non dichiarare conformità giuridica; richiedere valutazione professionale quando necessaria.
5. Nessun invio, notifica, accettazione, pubblicazione o modifica operativa senza esplicita autorizzazione.
6. La normativa italiana integra/specífica i regolamenti UE direttamente applicabili: non chiamarla trasposizione generalizzata.

## Fonti primarie

- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

## Utilizzo

Ogni cartella contiene `SKILL.md` in formato Agent Skills. Copiare la singola cartella nella directory skill del proprio client (es. `~/.claude/skills/`, `~/.config/opencode/skills/`, `.agents/skills/`). Le skill guidano la produzione di documenti: non eseguono azioni verso autorità o terzi.

## Orchestratore

[`gdpr-orchestrator`](gdpr-orchestrator/SKILL.md) è una skill di instradamento: dato il messaggio di un utente decide quali skill usare, in che ordine e con quali prerequisiti, e produce un piano di lavoro in JSON. Non svolge l'analisi di merito, non duplica le regole delle skill e non dà pareri legali né certificazioni. Le 13 skill restano autonome e invocabili da sole.

Il piano si valida dalla radice del repo con:

```
python3 scripts/validate_routing_plan.py piano.json
```

Il validatore controlla che le skill citate esistano, che l'ordine rispetti i prerequisiti della [mappa di instradamento](gdpr-orchestrator/references/routing-map.md), che stati ed esiti siano quelli del vocabolario comune, che un passo con prerequisito MANCANTE o DA_CONFERMARE non sia pronto e sia preceduto da una domanda (massimo 3), che non ci siano campi di conclusione e che i rinvii ad altri repo siano solo testo. Limiti: non verifica la correttezza giuridica delle scelte, né che la richiesta dell'utente sia stata compresa bene, né che le skill siano poi eseguite correttamente; i [casi di prova](gdpr-orchestrator/references/test-cases.md) non sono stati eseguiti con un agente isolato; una prima prova su otto scenari distinti è in [eval-results.md](gdpr-orchestrator/references/eval-results.md).

## Progetto e limiti

La [scheda obiettivo](https://github.com/aigconsulting/GDPR-skills/issues/1) documenta perimetro e criteri di accettazione. Sono ancora da implementare test automatici, un catalogo HTTP/versionato, casi di prova E2E, integrazioni applicative e review giuridica. La presenza del file SKILL.md non certifica il risultato prodotto da un agente.
