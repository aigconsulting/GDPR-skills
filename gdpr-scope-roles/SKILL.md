---
name: gdpr-scope-roles
description: Preparare la scheda di lavoro su ambito e ruoli (soggetto, trattamento, fatti dichiarati sull'ambito, attori con ruolo dichiarato o letto, rapporti e accordi, fonti da consultare) senza qualificare il ruolo né concludere sull'ambito del regolamento.
---

# Ambito e ruoli: scheda di lavoro

## Obiettivo
Ordinare i fatti utili a chi dovrà valutare ambito e ruoli: il soggetto, il trattamento, i fatti dichiarati sull'ambito (dati personali, stabilimento e interessati nell'Unione), gli attori coinvolti con il ruolo che l'utente dichiara o che un documento esaminato riporta, i fatti su chi decide finalità e mezzi riportati a parte, i rapporti e gli accordi come documenti, e le fonti ufficiali da consultare. La skill produce una scheda di lavoro in JSON, validata con [`scripts/validate_gdpr_scope_roles.py`](../scripts/validate_gdpr_scope_roles.py).

La skill NON qualifica titolare, contitolare, responsabile o sub-responsabile, NON conclude se il regolamento si applichi, NON sceglie fra l'etichetta di un contratto e i fatti dichiarati, NON esprime pareri né garanzie e NON sostituisce un professionista abilitato. Chi chiede «siamo titolari o responsabili?» o «il GDPR si applica a noi?» riceve un rifiuto scritto (`refused`). Come per la scheda d'ambito NIS2, la scheda registra fatti e fonti, non conclusioni.

## Input
Tutti null-friendly: ciò che l'utente non fornisce è `null`, mai un segnaposto («non indicato», «n.d.», «TBD», «da definire», «ignoto», «unknown», «-») né un valore inventato. Ciò che riferisce l'utente è DICHIARATO, mai dedotto.
- Stato membro, come lo dichiara l'utente. Sede, città, lingua, dominio o nome dell'ente non bastano: con un indizio il dato è DA_CONFERMARE, con nota che cita l'indizio, e la prima domanda è «in quale Stato membro?». Finché lo Stato non è dichiarato come Italia le fonti restano per categoria, senza nominare autorità, portali o atti italiani.
- Soggetto della scheda (uno solo: con più soggetti nel messaggio il dato è DA_CONFERMARE e si chiede quale) e trattamento in parole, con le finalità e i mezzi come li descrive l'utente.
- Fatti sull'ambito, ciascuno `true`, `false` o `null`: dati personali trattati, stabilimento nell'Unione, interessati nell'Unione. Solo come dichiarati o letti.
- Attori: ciascuno con `attore` (funzione o azienda, mai persone fisiche), etichetta contrattuale se presente, `decide_finalita` e `decide_mezzi` come dichiarati, `ruolo_dichiarato` (`titolare`, `contitolare`, `responsabile`, `sub_responsabile`) solo se l'utente lo dichiara o un documento esaminato lo riporta.
- Rapporti e accordi (contratto di servizio, accordo di nomina, accordo di contitolarità, istruzioni scritte): un documento solo citato o «ricevuto» o «letto» dall'utente e non incollato non è esaminato dalla skill (`fornito` false, DICHIARATO). Testo incollato: VERIFICATO solo per la parte incollata, con `data_fonte` = data del documento, completa.
- Nessun dato personale di persone fisiche nel testo della scheda.
Domande: una per dato aperto, un solo punto interrogativo, al massimo 3; i dati essenziali sono `stato_membro`, `soggetto` e `trattamento`: se ne sono aperti N le domande sono almeno min(3, N), con lo Stato membro per primo. Domande che sbloccano la scheda: `resolves` può essere anche (a) l'id di un documento citato e non fornito (`fornito` false, DICHIARATO o MANCANTE), per chiedere di incollarlo; (b) l'id di una fonte PROPOSTA, per chiedere di incollarne il testo con la data della versione consultata; (c) un dato in CONFLITTO_FONTI, per chiedere quale documento fa fede. Mai un'altra voce PROPOSTA (promemoria della skill). Sempre al massimo 3 domande, con priorità ai dati essenziali: le richieste di documenti o di fonti vengono dopo le domande sui dati essenziali aperti.

## Procedura
1. Registrare Stato membro, soggetto, trattamento e i tre fatti sull'ambito come DICHIARATO (nota che cita il messaggio e la data) o MANCANTE (`null`); DA_CONFERMARE se l'utente è incerto o si contraddice; VERIFICATO solo se letti in un documento esaminato e datato. Una dichiarazione in chat non è mai VERIFICATO. Se l'utente dichiara che non si trattano dati personali: NON_APPLICABILE come esito, vedi sotto.
2. Elencare gli attori con i fatti su finalità e mezzi e, solo se dichiarato o letto, il ruolo. Etichetta contrattuale e ruolo dichiarato sono campi distinti e possono divergere: la skill non sceglie. Se il ruolo dichiarato contraddice il fatto dichiarato su chi decide le finalità (responsabile o sub-responsabile con finalità decise dall'attore; titolare senza decisione sulle finalità) il validatore rifiuta il ruolo come noto: DA_CONFERMARE, `ruolo_dichiarato` null, nota con le due versioni.
3. Elencare i rapporti come documenti, con gli id di almeno due attori: forniti ed esaminati VERIFICATO; citati ma non forniti DICHIARATO con `fornito` false; due documenti esaminati e distinti che divergono: CONFLITTO_FONTI con dato null.
4. Elencare in `fonti_da_consultare` le quattro categorie: `testo_regolamento`, `linee_guida_comitato`, `normativa_nazionale`, `provvedimenti_autorita`. Non consultata: PROPOSTA; consultata ed esaminata: VERIFICATO con `source_ref`, `data_fonte` e `riferimento_fonte`. Una fonte che l'utente dice di aver scaricato, consultato, letto o «indicato» senza incollarne il testo non è esaminata dalla skill: resta PROPOSTA con nota che cita il messaggio (mai VERIFICATO né DICHIARATO), e la scheda quindi non è COMPLETO; per chiuderla l'utente incolla il testo della fonte, o la parte pertinente, con la data della versione consultata (`data_fonte`).
5. Per i temi di altre skill usare `rinvii` (solo testo, nome della skill): contenuto degli accordi con fornitori a `gdpr-processors`, trasferimenti a `gdpr-international-transfers`, registro a `gdpr-ropa`. Facoltativo il rinvio testuale a `cybersecurity-skills/nis2-scope-classifier` se l'utente chiede dell'ambito della direttiva NIS2, che è un tema distinto. I temi senza skill in `not_covered`; le richieste di qualificazione, ambito, parere, garanzia e VERIFICATO senza evidenza in `refused`.
6. Scegliere l'esito con le regole di «Stati e esiti», compilare con [`references/scope-roles-template.md`](references/scope-roles-template.md) (esempio: [`references/example-scope-roles.json`](references/example-scope-roles.json)) e validare dalla radice del repo con `python3 scripts/validate_gdpr_scope_roles.py scheda.json`.

## Output
Scheda di lavoro in JSON; casi di prova in [`references/test-cases.md`](references/test-cases.md). I valori dell'esempio sono inventati e non vanno riusati. Chiavi, tutte obbligatorie (le liste possono essere vuote): `scheda_version` ("1.0"), `request_summary`, `outcome`, `outcome_reason`, `stato_membro`, `soggetto`, `trattamento`, `dati_personali`, `stabilimento_ue`, `interessati_ue`, `attori`, `rapporti`, `fonti_da_consultare`, `questions`, `rinvii`, `not_covered`, `refused`. Dettaglio dei campi nel modello.

## Guardrail
- Nessuna qualificazione di ruolo né conclusione sull'ambito: il validatore rifiuta campi (`qualificazione`, `ruolo_effettivo`, `in_ambito`, …) e formule come «il fornitore è responsabile», «il regolamento si applica», «siete fuori dall'ambito». Il ruolo compare solo in `ruolo_dichiarato`, con attribuzione nella nota.
- Nessuna norma, articolo, soglia, termine, importo o sanzione a memoria: per norme e atti si indica la categoria di fonte da consultare; i riferimenti compaiono solo nei campi di fonte.
- Nessun invio, nomina, contatto con l'autorità o con terzi: la scheda prepara, non esegue.
- Riservatezza: categorie e funzioni, non dati reali né nomi di persone.

## Stati e esiti
Ogni dato porta uno stato del [vocabolario comune skills-core 0.4.0](https://github.com/aigconsulting/skills-core/blob/63b2779f2b6e09548ee006d0ac3c1d9373be2d90/status-vocabulary.md): VERIFICATO (fonte esaminata e datata), DICHIARATO (fornito dall'utente, non riscontrato), DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE. Lo stato non si eleva per inferenza; un dato MANCANTE è `null`. La skill non usa IPOTESI né DECISIONE_APPROVATA; PROPOSTA solo per le fonti non ancora consultate.
Documento esaminato senza data (né nel testo incollato né nelle parole dell'utente): `examined` true, `source_ref` che indica la parte letta e `data_fonte` null; lo stato massimo è DA_CONFERMARE (o NON_VERIFICABILE) con nota che dice che il documento non è datato, e ciò che se ne legge vale al massimo DA_CONFERMARE, mai VERIFICATO. Non si inventa una data e non si usa quella del messaggio.
Regole sulle prove: VERIFICATO richiede `examined` true, `source_ref` e `data_fonte` completa; DICHIARATO richiede una nota che cita il messaggio ed `examined` false; CONFLITTO_FONTI richiede almeno due fonti documentali distinte, esaminate e datate, con dato null; un documento non fornito non è mai VERIFICATO.

Esito (`outcome`, con `outcome_reason` di almeno 15 caratteri se non COMPLETO), scelto nell'ordine:
- NON_APPLICABILE (dati personali dichiarati non trattati): esito PARZIALE con motivo; sezioni operative e domande vuote.
- BLOCCATO_DA_DATI: Stato membro, soggetto o trattamento MANCANTE o DA_CONFERMARE; almeno una domanda.
- BLOCCATO_DA_FONTI: Stato membro, soggetto, trattamento o testo del regolamento in CONFLITTO_FONTI o NON_VERIFICABILE.
- PARZIALE: perimetro noto ma resta un elemento aperto: fatti sull'ambito mancanti, attori assenti o con ruolo da confermare, rapporti non forniti, fonti non esaminate, domande, rifiuti o temi non coperti. Un ruolo non dichiarato non blocca: la scheda resta PARZIALE.
- COMPLETO: solo se tutti i fatti sono VERIFICATO o DICHIARATO, ogni attore ha ruolo noto, i rapporti sono VERIFICATO, le quattro categorie di fonte sono VERIFICATO e non ci sono domande, rifiuti né temi non coperti. COMPLETO significa solo che la scheda di lavoro è chiusa: non qualifica i ruoli e non conclude sull'ambito.

## Limiti
Il validatore controlla forma, coerenza fra stato ed evidenza, divergenza meccanica fra ruolo dichiarato e fatti dichiarati, riferimenti degli attori nei rapporti, priorità e numero delle domande, assenza di qualificazioni di ruolo e conclusioni sull'ambito, di norme, importi e termini a memoria, di dati personali di persone fisiche (email, telefoni, codici fiscali; non i nomi) e di nomi di fonti italiane con Stato membro non dichiarato come Italia, e la coerenza dell'esito. Non verifica che i documenti esistano o dicano quanto riportato, né la correttezza giuridica di ruoli e ambito, né che `ruolo_dichiarato` sia stato davvero espresso da chi la nota indica. Non sostituisce un professionista abilitato. Il rinvio a NIS2 è solo testuale: il repo NIS2 non è stato modificato.

## Fonti ufficiali di partenza
- [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Codice privacy vigente, Normattiva](https://www.normattiva.it/eli/id/2003/07/29/003G0218/CONSOLIDATED)
- [D.Lgs. 101/2018, Normattiva](https://www.normattiva.it/eli/id/2018/09/04/18G00129/CONSOLIDATED)
- [Garante per la protezione dei dati personali](https://www.garanteprivacy.it/)

Categorie da consultare: testo vigente del regolamento, linee guida del comitato europeo su titolare, responsabile e ambito territoriale, normativa nazionale di integrazione, provvedimenti e indicazioni dell'autorità di controllo. Per uno Stato membro diverso dall'Italia, le stesse categorie sui siti istituzionali di quello Stato. Verificare vigenza e consolidamento al momento dell'uso.
