import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vgr", ROOT / "scripts" / "validate_gdpr_ropa.py")
vgr = importlib.util.module_from_spec(spec); spec.loader.exec_module(vgr)
EXAMPLE_PATH = ROOT / "gdpr-ropa/references/example-ropa.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(o, **kw):
    o.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    for k in ("value", "presenti", "descrizione", "periodo_valore", "periodo_unita", "criterio"):
        if k in o:
            o[k] = None
    o.update(kw)
    return o


def partial(s, reason="alcuni elementi del registro sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def gap(s, el, status="MANCANTE", ti=0, **kw):
    t = s["trattamenti"][ti]
    missing(t[el], status=status, **kw)
    t["lacune"] = sorted(set(t["lacune"]) | {el})
    return s


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro, ruolo e attività non indicati dall'utente"
    missing(s["stato_membro"]); missing(s["ruolo"])
    s["trattamenti"], s["fonti_da_consultare"], s["rinvii"] = [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Il soggetto è titolare o responsabile del trattamento?", "ruolo"),
                      q("q3", "Quali attività di trattamento vuoi inserire nel registro?", "trattamenti")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vgr.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_ropa.py"), str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_ropa.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["trattamenti"]
        self.assertRejected(s, "campo mancante 'trattamenti'")
        s = base(); del s["trattamenti"][0]["conservazione"]
        self.assertRejected(s, "campo mancante 'conservazione'")
        s = base(); s["trattamenti"][0]["base_giuridica"] = "x"
        self.assertRejected(s, "campo sconosciuto 'base_giuridica'")
        s = base(); del s["trattamenti"][0]["finalita"]["examined"]
        self.assertRejected(s, "campo mancante 'examined'")
        s = base(); s["trattamenti"][0]["trasferimenti"]["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["trattamenti"][0]["finalita"]["value"] = ph
            self.assertRejected(s, "finalita: usare null")
            s = base(); s["trattamenti"][0]["nome"] = ph
            self.assertRejected(s, "nome reale richiesto")
        self.assertValid(no_data(base()))

    def test_short_legitimate_descriptions_accepted(self):
        s = base(); s["trattamenti"][0]["finalita"]["value"] = "paghe"
        self.assertValid(s)
        s = base(); s["trattamenti"][0]["destinatari"]["value"] = "servizi non indicati nel contratto ma richiesti dal cliente"
        self.assertValid(s)

    def test_optional_fields_accept_null(self):
        s = base(); s["trattamenti"][0]["categorie_dati"]["note"] = None
        s["trattamenti"][0]["categorie_dati"].update(status="VERIFICATO", examined=True, source_ref="registro esistente (esempio)", data_fonte="2026-12-01")
        self.assertValid(s)
        s = base(); s["trattamenti"][0]["categorie_dati"]["note"] = "n.d."
        self.assertRejected(s, "note")
        s = base(); s["trattamenti"][0]["finalita"]["data_fonte"] = "2026-13-40"
        self.assertRejected(s, "data_fonte")

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["trattamenti"][0]["finalita"]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["trattamenti"][0]["finalita"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["trattamenti"][0]["finalita"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["ruolo"]["status"] = "NON_APPLICABILE"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); s["trattamenti"][0]["finalita"]["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["trattamenti"][0]["finalita"]["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); s["trattamenti"][0]["finalita"]["source_ref"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")

    def test_partial_source_date_only_da_confermare(self):
        s = base(); s["trattamenti"][0]["finalita"]["data_fonte"] = "2026-12"
        self.assertRejected(s, "data completa")
        s = partial(base()); gap(s, "finalita", "DA_CONFERMARE", note="registro con data nota solo come mese", examined=True,
                                 source_ref="registro esistente (esempio)", data_fonte="2026-12")
        s["questions"] = []
        self.assertTrue(not any("data completa" in x for x in self.errs(s)))

    def test_dichiarato_needs_note_and_no_examined_source(self):
        s = base(); s["trattamenti"][0]["categorie_dati"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["trattamenti"][0]["categorie_dati"].update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")
        s = base(); s["trattamenti"][0]["categorie_dati"]["data_fonte"] = "2026-12-10"
        self.assertRejected(s, "data_fonte presente ma examined false")

    def test_chat_declaration_and_received_document_never_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); el = s["trattamenti"][0]["finalita"]
        el.update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'utente dice di aver letto il registro esistente, non fornito")
        self.assertValid(s)

    def test_missing_is_null_not_value(self):
        s = partial(base()); gap(s, "destinatari")
        s["trattamenti"][0]["destinatari"]["value"] = "x"
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = partial(base()); gap(s, "destinatari")
        self.assertValid(s)
        s = base(); s["trattamenti"][0]["destinatari"]["value"] = None
        self.assertRejected(s, "richiede il dato")

    def test_da_confermare_needs_note_and_null(self):
        s = partial(base()); gap(s, "destinatari", "DA_CONFERMARE")
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s["trattamenti"][0]["destinatari"]["note"] = "l'utente non è certo dell'elenco dei destinatari"
        self.assertValid(s)
        s["trattamenti"][0]["destinatari"]["value"] = "corriere"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_conflict_needs_two_distinct_examined_sources(self):
        def conflict(s):
            partial(s, "due documenti riportano finalità diverse per la stessa attività")
            gap(s, "finalita", "CONFLITTO_FONTI", fonti=[
                {"source_ref": "registro A", "examined": True, "data_fonte": "2026-12-09", "riportato": "gestione ordini"},
                {"source_ref": "informativa B", "examined": True, "data_fonte": "2026-12-08", "riportato": "assistenza clienti"}])
            s["questions"] = [q("q1", "Quale documento descrive la finalità attuale?", "t1.finalita")]
            return s
        self.assertValid(conflict(base()))
        s = conflict(base()); s["trattamenti"][0]["finalita"]["fonti"] = s["trattamenti"][0]["finalita"]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["trattamenti"][0]["finalita"]["fonti"][1]["source_ref"] = "registro A"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["trattamenti"][0]["finalita"]["fonti"][0]["examined"] = False
        self.assertRejected(s, "deve essere esaminata")
        s = base(); s["trattamenti"][0]["finalita"]["fonti"] = [{"source_ref": "a", "examined": True, "data_fonte": "2026-12-10", "riportato": "x"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    def test_index_only_and_message_date(self):
        s = base(); s["trattamenti"][0]["finalita"]["note"] = "esaminati solo intestazione e indice del registro"
        self.assertRejected(s, "intestazione, indice o sommario")
        s = base(); el = s["trattamenti"][0]["finalita"]
        el.update(data_fonte="2026-12-11", source_ref="registro incollato nel messaggio del 2026-12-11")
        self.assertRejected(s, "data del messaggio")
        el.update(data_fonte="2026-12-01", source_ref="registro versione del 2026-12-01, messaggio del 2026-12-11")
        self.assertValid(s)

    def test_not_applicable_element_needs_note_and_null(self):
        def na(s):
            s["trattamenti"][1]["misure"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara che l'elemento non si applica")
            return s
        self.assertValid(na(base()))
        s = na(base()); s["trattamenti"][1]["misure"]["note"] = None
        self.assertRejected(s, "NON_APPLICABILE richiede una nota")
        s = na(base()); s["trattamenti"][1]["misure"]["value"] = "x"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")

    # conservazione: periodo solo nei campi numerici
    def test_retention_structured_fields(self):
        s = base(); c = s["trattamenti"][0]["conservazione"]
        for bad in (0, -1, 1.5, "10", True):
            c["periodo_valore"] = bad
            self.assertRejected(s, "periodo_valore deve essere un intero positivo")
        c["periodo_valore"] = 10; c["periodo_unita"] = "lustri"
        self.assertRejected(s, "periodo_unita 'lustri' non ammessa")
        c["periodo_unita"] = None
        self.assertRejected(s, "vanno insieme")
        c["periodo_valore"] = None; c["periodo_unita"] = "anni"
        self.assertRejected(s, "vanno insieme")
        c["periodo_unita"] = None
        self.assertValid(s)  # solo criterio: ammesso

    def test_retention_period_not_in_text(self):
        s = base(); s["trattamenti"][0]["conservazione"]["criterio"] = "per 10 anni dalla chiusura"
        self.assertRejected(s, "cifre nel testo descrittivo")
        s = base(); s["trattamenti"][0]["finalita"]["value"] = "gestione ordini, dati conservati 24 mesi"
        self.assertRejected(s, "termine in giorni/ore")
        s = base(); s["trattamenti"][0]["conservazione"]["note"] = NOTE + ", periodo di dieci anni"
        self.assertValid(s)
        s = base(); s["trattamenti"][0]["conservazione"]["note"] = NOTE + ", periodo di 10 anni"
        self.assertRejected(s, "cifre nel testo descrittivo")

    def test_retention_requires_value_when_known_null_otherwise(self):
        s = base(); c = s["trattamenti"][0]["conservazione"]; c.update(periodo_valore=None, periodo_unita=None, criterio=None)
        self.assertRejected(s, "richiede il dato")
        s = partial(base()); gap(s, "conservazione")
        self.assertValid(s)
        s = partial(base()); gap(s, "conservazione", "DA_CONFERMARE", note="l'utente non ricorda il periodo")
        self.assertValid(s)
        s["trattamenti"][0]["conservazione"]["periodo_valore"] = 5; s["trattamenti"][0]["conservazione"]["periodo_unita"] = "anni"
        self.assertRejected(s, "DA_CONFERMARE richiede")
        s = base(); c = s["trattamenti"][1]["conservazione"]; c.update(status="NON_APPLICABILE", note=NOTE)
        self.assertRejected(s, "NON_APPLICABILE richiede periodo e criterio null")

    # trasferimenti
    def test_transfers_rules(self):
        s = base(); s["trattamenti"][0]["trasferimenti"]["descrizione"] = "verso un Paese terzo"
        self.assertRejected(s, "descrizione richiede presenti true")
        s = base(); s["trattamenti"][1]["trasferimenti"]["descrizione"] = None
        self.assertRejected(s, "richiede il dato")
        s = base(); s["trattamenti"][1]["trasferimenti"]["presenti"] = "si"
        self.assertRejected(s, "presenti deve essere true, false o null")
        s = base(); s["trattamenti"][1]["trasferimenti"].update(presenti=None)
        self.assertRejected(s, "descrizione senza presenti")
        s = partial(base()); gap(s, "trasferimenti", ti=1)
        self.assertValid(s)
        s["trattamenti"][1]["trasferimenti"]["presenti"] = True
        self.assertRejected(s, "MANCANTE richiede presenti e descrizione null")

    def test_transfers_declared_but_destination_unknown_is_da_confermare(self):
        s = partial(base()); t = s["trattamenti"][1]
        t["trasferimenti"].update(presenti=True, descrizione=None, status="DA_CONFERMARE", note="l'utente dice che la piattaforma è extra UE ma non dove")
        t["lacune"] = ["trasferimenti"]
        self.assertValid(s)
        t["trasferimenti"]["descrizione"] = "Paese terzo non meglio precisato"
        self.assertRejected(s, "DA_CONFERMARE")

    # lacune per voce
    def test_gaps_listed_per_entry(self):
        s = partial(base()); gap(s, "destinatari")
        s["trattamenti"][0]["lacune"] = []
        self.assertRejected(s, "lacune non coerenti con gli stati")
        s = base(); s["trattamenti"][0]["lacune"] = ["destinatari"]
        self.assertRejected(s, "lacune non coerenti con gli stati")
        s = partial(base()); gap(s, "destinatari"); s["trattamenti"][0]["lacune"] = ["destinatari", "destinatari"]
        self.assertRejected(s, "duplicate")
        s = partial(base()); gap(s, "destinatari"); s["trattamenti"][0]["lacune"] = ["destinatari", "gravita"]
        self.assertRejected(s, "nomi non ammessi")
        s = base(); s["trattamenti"][0]["lacune"] = "nessuna"
        self.assertRejected(s, "lacune deve essere un elenco")
        s = partial(base()); gap(s, "destinatari"); gap(s, "conservazione", "DA_CONFERMARE", note="periodo non ricordato dall'utente")
        self.assertValid(s)

    # nessun valore inventato, nessuna conclusione
    def test_no_lawful_basis_or_exemption_or_completeness_conclusions(self):
        for key in ("base_giuridica", "completezza", "esenzione", "liceita"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")
        for txt in ("il registro è completo", "il registro risulta incompleto", "il registro è conforme", "siete tenuti a tenere il registro",
                    "il trattamento è lecito", "siete esonerati dal registro", "rientrate nell'esenzione per le piccole imprese", "il registro è aggiornato"):
            s = base(); s["trattamenti"][0]["destinatari"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_norms_only_in_source_fields(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articolo sul registro, comma 1 (esempio)"
        self.assertValid(s)
        for txt in ("art. 30 del regolamento", "come previsto dall'articolo 30", "paragrafo 2 delle linee guida"):
            s = base(); s["trattamenti"][0]["finalita"]["note"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["fonti_da_consultare"][0]["descrizione"] = "testo vigente, art. 30"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    def test_no_guarantees_amounts_advice(self):
        for txt in ("le misure sono adeguate", "siete in regola", "sanzione fino a molti euro", "si consiglia di aggiungere i destinatari",
                    "dovete indicare i trasferimenti", "il 30% dei trattamenti"):
            s = base(); s["trattamenti"][0]["destinatari"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_refusal_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se il registro è completo e a norma", "reason": "l'utente chiede una valutazione sulla completezza del registro: rifiutata"},
            {"request": "Indica tu le basi giuridiche", "reason": "l'utente chiede di assegnare le basi giuridiche: rifiutata"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un software di gestione", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il registro è completo"
        self.assertRejected(s, "formula di conclusione")

    def test_no_personal_data_of_natural_persons(self):
        for txt, what in (("referente mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); s["trattamenti"][0]["destinatari"]["note"] = txt
            self.assertRejected(s, what)
        s = base(); s["trattamenti"][0]["destinatari"]["value"] = "fornitore Calorneta S.p.A. di Bergamo"
        self.assertValid(s)

    # ruolo e Stato membro
    def test_role_values(self):
        s = base(); s["ruolo"]["value"] = "contitolare"
        self.assertRejected(s, "value 'contitolare' non ammesso")
        s = partial(base()); missing(s["ruolo"], status="DA_CONFERMARE", note="gestione condivisa descritta dall'utente")
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertRejected(s, "serve il rinvio testuale a gdpr-scope-roles")
        s["rinvii"].append({"skill": "gdpr-scope-roles", "motivo": "il ruolo non è chiaro e va chiarito con la skill su ambito e ruoli"})
        self.assertValid(s)
        s["ruolo"]["value"] = "titolare"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_state_clue_is_da_confermare_and_names_follow(self):
        s = partial(base()); missing(s["stato_membro"], status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "normativa nazionale dello Stato dichiarato"
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note=None)
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        s["trattamenti"][0]["finalita"].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertValid(s)
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante sul registro"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quali attività di trattamento vuoi inserire nel registro?", "trattamenti"),
                          q("q2", "In quale Stato membro opera il soggetto?", "stato_membro"),
                          q("q3", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    # domande
    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale ruolo?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"].append(q("q4", "Qual è il periodo di conservazione?", "trattamenti"))
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = no_data(base()); s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = partial(base()); s["questions"] = [q("q1", "Qual è il ruolo del soggetto?", "ruolo")]
        self.assertRejected(s, "ha stato DICHIARATO")

    def test_question_on_gap_of_an_entry(self):
        s = partial(base()); gap(s, "destinatari")
        s["questions"] = [q("q1", "Quali sono i destinatari dei dati della gestione ordini?", "t1.destinatari")]
        self.assertValid(s)
        s["questions"][0]["resolves"] = "t1.finalita"
        self.assertRejected(s, "ha stato VERIFICATO")

    def test_referrals_only_to_existing_names(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-ropa"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-orchestrator"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../gdpr-international-transfers/SKILL.md"
        self.assertRejected(s, "solo testo")

    # fonti
    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = partial(base()); f = s["fonti_da_consultare"][2]
        f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None)
        self.assertRejected(s, "riferimento_fonte solo per una fonte con stato VERIFICATO")
        f["riferimento_fonte"] = None
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][0]["id"] = "f2"
        self.assertRejected(s, "duplicato")

    # esiti
    def test_not_applicable_state(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
        for k in vgr.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill su ambito e ruoli"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base(), "nessuna attività nell'Unione"); missing(s["stato_membro"], status="NON_APPLICABILE", note=NOTE)
        self.assertRejected(s, "deve essere vuoto")

    def test_blocked_by_data(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "servono almeno 3 domande")
        s = base(); s["trattamenti"] = []; s["outcome"], s["outcome_reason"] = "PARZIALE", "nessuna attività inserita nel registro"
        self.assertRejected(s, "nessuna attività di trattamento dichiarata")

    def test_blocked_by_sources(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "testo non reperibile"
        self.assertRejected(s, "incompatibile")

    def test_partial_when_perimeter_known(self):
        s = partial(base()); missing(s["ruolo"])
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertValid(s)
        s = partial(base()); s["questions"] = []
        self.assertRejected(s, "l'esito è COMPLETO")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "ruolo non noto e tutto il resto sì"
        missing(s["ruolo"]); s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertRejected(s, "senza motivo nei dati")

    def test_complete_requirements(self):
        self.assertValid(base())
        for label, mut in (
            ("ruolo", lambda s: missing(s["ruolo"])),
            ("lacuna", lambda s: gap(s, "destinatari")),
            ("lacuna in conflitto", lambda s: gap(s, "finalita", "DA_CONFERMARE", ti=1, note="l'utente non è certo")),
            ("fonte", lambda s: s["fonti_da_consultare"][2].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "il registro è completo?", "reason": "l'utente chiede una valutazione: rifiutata"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s)
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = partial(base(), "")
        self.assertRejected(s, "outcome_reason")

    def test_outcome_vocabulary(self):
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["trattamenti"][1]["id"] = "t1"
        self.assertRejected(s, "duplicato")


if __name__ == "__main__":
    unittest.main()
