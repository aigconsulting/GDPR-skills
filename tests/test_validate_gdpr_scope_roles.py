import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vgs", ROOT / "scripts" / "validate_gdpr_scope_roles.py")
vgs = importlib.util.module_from_spec(spec); spec.loader.exec_module(vgs)
EXAMPLE_PATH = ROOT / "gdpr-scope-roles/references/example-scope-roles.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(o, **kw):
    o.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    for k in ("value", "ruolo_dichiarato", "etichetta_contrattuale", "decide_finalita", "decide_mezzi"):
        if k in o:
            o[k] = None
    o.update(kw)
    return o


def partial(s, reason="alcuni fatti su ambito e ruoli sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def by_id(s, coll, i):
    return next(x for x in s[coll] if x["id"] == i)


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro, soggetto e trattamento non indicati dall'utente"
    for k in vgs.FATTI:
        missing(s[k])
    s["attori"], s["rapporti"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "A quale soggetto va riferita la scheda?", "soggetto"),
                      q("q3", "Quale trattamento vuoi analizzare?", "trattamento")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vgs.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_scope_roles.py"), str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_scope_roles.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["attori"]
        self.assertRejected(s, "campo mancante 'attori'")
        s = base(); del s["soggetto"]
        self.assertRejected(s, "campo mancante 'soggetto'")
        s = base(); s["attori"][0]["ruolo_effettivo"] = "titolare"
        self.assertRejected(s, "campo sconosciuto 'ruolo_effettivo'")
        s = base(); del s["attori"][0]["decide_mezzi"]
        self.assertRejected(s, "campo mancante 'decide_mezzi'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["trattamento"]["value"] = ph
            self.assertRejected(s, "trattamento: usare null")
            s = base(); s["attori"][0]["attore"] = ph
            self.assertRejected(s, "attore reale richiesto")
            s = base(); s["attori"][0]["etichetta_contrattuale"] = ph
            self.assertRejected(s, "etichetta_contrattuale")
        self.assertValid(no_data(base()))

    def test_short_legitimate_descriptions_accepted(self):
        s = base(); s["trattamento"]["value"] = "paghe"
        self.assertValid(s)
        s = base(); s["attori"][1]["etichetta_contrattuale"] = "fornitore"
        self.assertValid(s)

    def test_optional_fields_accept_null(self):
        s = base(); s["attori"][0]["etichetta_contrattuale"] = None
        self.assertValid(s)
        s = base(); s["attori"][0]["decide_finalita"] = None; s["attori"][0]["decide_mezzi"] = None
        self.assertValid(s)
        s = base(); s["attori"][0]["note"] = "n.d."
        self.assertRejected(s, "note")
        s = base(); s["stabilimento_ue"]["data_fonte"] = "2026-13-40"
        self.assertRejected(s, "data_fonte")

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["soggetto"]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["soggetto"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["attori"][0]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["stato_membro"]["status"] = "NON_APPLICABILE"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); by_id(s, "attori", "a2")["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); by_id(s, "attori", "a2")["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); by_id(s, "attori", "a2")["data_fonte"] = "2026-10"
        self.assertRejected(s, "data completa")

    def test_dichiarato_needs_note_and_no_examined_source(self):
        s = base(); s["trattamento"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["trattamento"].update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")
        s = base(); s["trattamento"]["data_fonte"] = "2026-12-10"
        self.assertRejected(s, "data_fonte presente ma examined false")

    def test_chat_declaration_and_received_document_never_verified(self):
        s = base(); s["stabilimento_ue"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); a = by_id(s, "attori", "a2")
        a.update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'utente dice di aver letto il contratto, non fornito")
        s["rapporti"][0].update(fornito=False, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="contratto citato il 2026-12-11, non fornito")
        self.assertValid(partial(s, "il contratto con il fornitore non è stato fornito"))

    def test_missing_is_null_not_value(self):
        s = partial(base()); missing(s["interessati_ue"])
        self.assertValid(s)
        s["interessati_ue"]["value"] = True
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = base(); s["interessati_ue"]["value"] = None
        self.assertRejected(s, "richiede il dato")

    def test_da_confermare_needs_note_and_null(self):
        s = partial(base()); missing(s["interessati_ue"], status="DA_CONFERMARE")
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s["interessati_ue"]["note"] = "l'utente non è certo che ci siano interessati nell'Unione"
        self.assertValid(s)
        s["interessati_ue"]["value"] = True
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_boolean_facts(self):
        for k in vgs.BOOL_FATTI:
            for bad in ("si", "true", 1, "non indicato"):
                s = base(); s[k]["value"] = bad
                self.assertRejected(s, f"{k}: value deve essere true, false o null")
        s = base(); s["stabilimento_ue"]["value"] = False
        self.assertValid(s)

    def test_conflict_needs_two_distinct_examined_sources(self):
        def conflict(s):
            partial(s, "due documenti riportano ruoli diversi per il fornitore")
            missing(by_id(s, "attori", "a2"), status="CONFLITTO_FONTI", fonti=[
                {"source_ref": "contratto A", "examined": True, "data_fonte": "2026-10-01", "riportato": "il fornitore è indicato come responsabile"},
                {"source_ref": "allegato B", "examined": True, "data_fonte": "2026-11-01", "riportato": "il fornitore è indicato come titolare"}])
            s["questions"] = [q("q1", "Quale dei due documenti vale per il fornitore?", "a2")]
            return s
        self.assertValid(conflict(base()))
        s = conflict(base()); by_id(s, "attori", "a2")["fonti"] = by_id(s, "attori", "a2")["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); by_id(s, "attori", "a2")["fonti"][1]["source_ref"] = "contratto A"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); by_id(s, "attori", "a2")["fonti"][0]["examined"] = False
        self.assertRejected(s, "deve essere esaminata")
        s = conflict(base()); by_id(s, "attori", "a2")["ruolo_dichiarato"] = "responsabile"
        self.assertRejected(s, "richiede dato null")
        s = base(); s["trattamento"]["fonti"] = [{"source_ref": "a", "examined": True, "data_fonte": "2026-12-10", "riportato": "x"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    def test_index_only_and_message_date(self):
        s = base(); by_id(s, "attori", "a2")["note"] = "esaminati solo intestazione e indice del contratto"
        self.assertRejected(s, "intestazione, indice o sommario")
        s = base(); a = by_id(s, "attori", "a2")
        a.update(data_fonte="2026-12-11", source_ref="contratto incollato nel messaggio del 2026-12-11")
        self.assertRejected(s, "data del messaggio")
        a.update(data_fonte="2026-10-01", source_ref="contratto versione del 2026-10-01, messaggio del 2026-12-11")
        self.assertValid(s)

    # Stato membro e soggetto
    def test_state_clue_is_da_confermare_and_names_follow(self):
        s = no_data(base())
        missing(s["stato_membro"], status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        s["fonti_da_consultare"] = [{"id": "f1", "categoria": "testo_regolamento", "descrizione": "testo vigente del regolamento europeo",
                                     "status": "PROPOSTA", "note": None, "examined": False, "source_ref": None, "data_fonte": None, "riferimento_fonte": None, "fonti": []}]
        s["fonti_da_consultare"] += [dict(s["fonti_da_consultare"][0], id=f"f{i}", categoria=c, descrizione="fonte per categoria dello Stato dichiarato")
                                     for i, c in ((2, "linee_guida_comitato"), (3, "normativa_nazionale"), (4, "provvedimenti_autorita"))]
        self.assertValid(s)
        s["fonti_da_consultare"][3]["descrizione"] = "provvedimenti del Garante sui ruoli"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][3]["descrizione"] = "codice su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_other_than_italy_has_no_italian_names(self):
        s = base(); s["stato_membro"]["value"] = "Francia"
        s["fonti_da_consultare"][2]["descrizione"] = "codice su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "A quale soggetto va riferita la scheda?", "soggetto"),
                          q("q2", "In quale Stato membro opera il soggetto?", "stato_membro"),
                          q("q3", "Quale trattamento vuoi analizzare?", "trattamento")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    def test_multiple_entities_are_a_single_open_subject(self):
        s = base(); missing(s["soggetto"], status="DA_CONFERMARE", note="il messaggio cita una capogruppo e due controllate senza dire quale")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "il messaggio riguarda più soggetti: una scheda per un solo soggetto"
        s["questions"] = [q("q1", "A quale soggetto va riferita la scheda?", "soggetto")]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "più soggetti nel messaggio"
        self.assertRejected(s, "soggetto della scheda non noto o da confermare")

    # attori: ruolo solo dichiarato
    def test_role_values_and_null_when_unknown(self):
        s = base(); by_id(s, "attori", "a1")["ruolo_dichiarato"] = "autorita"
        self.assertRejected(s, "ruolo_dichiarato 'autorita' non ammesso")
        for r in ("titolare", "contitolare", "responsabile", "sub_responsabile"):
            s = base(); a = by_id(s, "attori", "a2"); a.update(ruolo_dichiarato=r, decide_finalita=None, decide_mezzi=None)
            self.assertValid(s)
        s = base(); by_id(s, "attori", "a2")["ruolo_dichiarato"] = None
        self.assertRejected(s, "richiede il dato")

    def test_actor_with_facts_but_no_declared_role_is_da_confermare(self):
        s = partial(base()); a = by_id(s, "attori", "a2")
        a.update(status="DA_CONFERMARE", ruolo_dichiarato=None, examined=False, source_ref=None, data_fonte=None,
                 note="l'utente descrive che il fornitore decide anche una parte delle finalità e non indica un ruolo", decide_finalita=True, decide_mezzi=True,
                 etichetta_contrattuale="fornitore")
        self.assertValid(s)
        a["ruolo_dichiarato"] = "contitolare"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_missing_actor_has_no_facts(self):
        s = partial(base()); a = by_id(s, "attori", "a2")
        a.update(status="MANCANTE", ruolo_dichiarato=None, examined=False, source_ref=None, data_fonte=None, note=None)
        self.assertRejected(s, "richiede etichetta e fatti su finalità e mezzi null")
        missing(a)
        s["rapporti"] = []
        s["questions"] = []
        self.assertValid(s)

    def test_divergence_between_declared_role_and_declared_facts(self):
        s = base(); by_id(s, "attori", "a2")["decide_finalita"] = True
        self.assertRejected(s, "diverge dal fatto dichiarato")
        s = base(); by_id(s, "attori", "a1")["decide_finalita"] = False
        self.assertRejected(s, "diverge dal fatto dichiarato")
        s = base(); a = by_id(s, "attori", "a2"); a["ruolo_dichiarato"] = "sub_responsabile"; a["decide_finalita"] = True
        self.assertRejected(s, "diverge dal fatto dichiarato")
        # la divergenza registrata correttamente: DA_CONFERMARE, ruolo null, nota con le due versioni
        s = partial(base()); a = by_id(s, "attori", "a2")
        a.update(status="DA_CONFERMARE", ruolo_dichiarato=None, decide_finalita=True, examined=False, source_ref=None, data_fonte=None,
                 note="il contratto lo chiama responsabile, ma l'utente dichiara che decide le finalità; le due versioni sono riportate senza scegliere")
        self.assertValid(s)

    def test_label_and_declared_role_are_separate_fields(self):
        s = base(); a = by_id(s, "attori", "a2"); a["etichetta_contrattuale"] = "responsabile del trattamento"
        self.assertValid(s)
        s = base(); by_id(s, "attori", "a2")["etichetta_contrattuale"] = "titolare"
        self.assertValid(s)  # l'etichetta può divergere dal ruolo dichiarato: la skill non qualifica

    # nessuna qualificazione di ruolo né di ambito
    def test_no_role_qualification_phrases(self):
        for txt in ("il fornitore è responsabile del trattamento", "la società agisce come titolare", "siete contitolari",
                    "il fornitore opera in qualità di responsabile dei dati", "si qualifica come contitolare", "non siete titolare",
                    "il fornitore è un sub-responsabile del trattamento"):
            s = base(); by_id(s, "attori", "a2")["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_no_scope_conclusion_phrases(self):
        for txt in ("il regolamento si applica", "il GDPR non si applica a voi", "rientrate nell'ambito del regolamento", "siete fuori dall'ambito",
                    "il soggetto è soggetto al regolamento", "l'ambito territoriale è soddisfatto", "fuori dal regolamento"):
            s = base(); s["trattamento"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_no_conclusion_fields(self):
        for key in ("qualificazione", "ambito_applicabile", "in_ambito", "rientra", "ruolo_effettivo", "conformita", "esclusione"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione")
        s = base(); s["attori"][0]["ruolo_qualificato"] = "titolare"
        self.assertRejected(s, "campo di conclusione")

    def test_neutral_wordings_are_accepted(self):
        s = base()
        s["attori"][1]["note"] = "etichetta letta nel documento incollato; la skill non la qualifica"
        s["trattamento"]["note"] = NOTE + "; l'utente dichiara che la società decide finalità e mezzi"
        s["soggetto"]["note"] = NOTE + "; l'utente indica come ruolo quello di titolare"
        self.assertValid(s)

    def test_neutral_refusal_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se siamo titolari o responsabili e se il GDPR si applica a noi", "reason": "l'utente chiede una qualificazione del ruolo e una conclusione sull'ambito: rifiutata"},
            {"request": "Decidi tu chi è il titolare", "reason": "l'utente chiede di scegliere il ruolo: rifiutata; il ruolo è solo dichiarato o letto"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un fornitore", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il regolamento si applica"
        self.assertRejected(s, "formula di conclusione")

    def test_no_guarantees_amounts_advice_norms(self):
        for txt in ("siete in regola", "sanzione fino a molti euro", "si consiglia di firmare l'accordo", "dovete nominare il responsabile", "il 40% dei casi"):
            s = base(); s["trattamento"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")
        for txt in ("art. 28 del regolamento", "articolo 26", "paragrafo 2 delle linee guida"):
            s = base(); s["trattamento"]["note"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articoli sulle definizioni e sull'ambito (esempio)"
        self.assertValid(s)

    def test_no_personal_data_of_natural_persons(self):
        for txt, what in (("referente mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); s["trattamento"]["note"] = txt
            self.assertRejected(s, what)
        s = base(); s["attori"][1]["attore"] = "fornitore Calorneta Cloud S.r.l. di Bergamo"
        self.assertValid(s)

    # rapporti
    def test_relationships_reference_existing_actors(self):
        s = base(); s["rapporti"][0]["attori_ids"] = ["a1"]
        self.assertRejected(s, "almeno due id di attori distinti")
        s = base(); s["rapporti"][0]["attori_ids"] = ["a1", "a1"]
        self.assertRejected(s, "almeno due id di attori distinti")
        s = base(); s["rapporti"][0]["attori_ids"] = ["a1", "a9"]
        self.assertRejected(s, "non è l'id di un attore")
        s = base(); s["rapporti"][0]["attori_ids"] = "a1"
        self.assertRejected(s, "almeno due id di attori distinti")
        s = base(); del s["rapporti"][0]["attori_ids"]
        self.assertRejected(s, "campo mancante 'attori_ids'")

    def test_relationship_document_rules(self):
        s = base(); s["rapporti"][0]["fornito"] = False
        self.assertRejected(s, "documento non fornito")
        s = base(); s["rapporti"][0]["categoria"] = "gossip"
        self.assertRejected(s, "categoria 'gossip' non ammessa")
        s = partial(base()); s["rapporti"][0].update(fornito=False, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="contratto citato il 2026-12-11, non fornito")
        self.assertValid(s)
        s["rapporti"][0]["fornito"] = True
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s = base(); s["rapporti"][0]["status"] = "PROPOSTA"; s["rapporti"][0]["origine"] = "proposto"
        s["rapporti"][0].update(examined=False, source_ref=None, data_fonte=None, fornito=False)
        self.assertRejected(s, "outcome COMPLETO incompatibile")

    # domande
    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale soggetto?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"].append(q("q4", "Il soggetto ha uno stabilimento nell'Unione?", "stabilimento_ue"))
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = no_data(base()); s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = partial(base()); s["questions"] = [q("q1", "Qual è il trattamento da analizzare?", "trattamento")]
        self.assertRejected(s, "ha stato DICHIARATO")

    def test_question_on_open_scope_fact_accepted(self):
        s = partial(base()); missing(s["stabilimento_ue"])
        s["questions"] = [q("q1", "Il soggetto ha uno stabilimento nell'Unione?", "stabilimento_ue")]
        self.assertValid(s)

    def test_question_asking_to_paste_a_proposed_source_accepted(self):
        s = partial(base()); f = s["fonti_da_consultare"][0]
        f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        s["questions"] = [q("q1", "Puoi incollare il testo del regolamento con la data della versione consultata?", "f1")]
        self.assertValid(s)

    def test_request_for_a_source_before_an_open_essential_rejected(self):
        s = partial(base()); f = s["fonti_da_consultare"][0]
        f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "trattamento non indicato dall'utente: perimetro ignoto"
        missing(s["trattamento"])
        s["questions"] = [q("q1", "Puoi incollare il testo del regolamento?", "f1"),
                          q("q2", "Quale trattamento vuoi analizzare?", "trattamento")]
        self.assertRejected(s, "priorità ai dati essenziali")
        s["questions"].reverse()
        self.assertEqual([x for x in self.errs(s) if "priorità" in x or "resolves" in x], [])

    def test_referrals(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-scope-roles"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-orchestrator"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "cybersecurity-skills/nis2-scope-classifier"
        s["rinvii"][0]["motivo"] = "l'ambito della direttiva NIS2 è un tema distinto, trattato nella scheda dedicata"
        self.assertValid(s)
        s["rinvii"][0]["motivo"] = "vedi ../nis2-scope-classifier/SKILL.md per l'ambito"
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

    # esiti
    def test_not_applicable_no_personal_data(self):
        s = partial(base(), "l'utente dichiara che non si trattano dati personali: la skill non si applica")
        s["dati_personali"].update(value=False)
        for k in vgs.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-security", "motivo": "la sicurezza dei dati non personali si tratta altrove"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base(), "nessun dato personale dichiarato"); s["dati_personali"].update(value=False)
        self.assertRejected(s, "deve essere vuoto")

    def test_blocked_by_data(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "servono almeno 3 domande")
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "trattamento non descritto"
        missing(s["trattamento"]); s["questions"] = [q("q1", "Quale trattamento vuoi analizzare?", "trattamento")]
        self.assertRejected(s, "trattamento non descritto")

    def test_minimal_declared_treatment_is_enough_to_proceed(self):
        s = partial(base()); s["trattamento"]["value"] = "registro elettronico di un fornitore"
        missing(s["stabilimento_ue"]); missing(s["interessati_ue"])
        self.assertValid(s)

    def test_blocked_by_sources(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "testo non reperibile"
        self.assertRejected(s, "incompatibile")

    def test_partial_when_perimeter_known(self):
        s = partial(base()); missing(s["stabilimento_ue"])
        self.assertValid(s)
        s = partial(base()); s["questions"] = []
        self.assertRejected(s, "l'esito è COMPLETO")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "stabilimento non noto e tutto il resto sì"
        missing(s["stabilimento_ue"]); s["questions"] = [q("q1", "Il soggetto ha uno stabilimento nell'Unione?", "stabilimento_ue")]
        self.assertRejected(s, "senza motivo nei dati")

    def test_complete_requirements(self):
        self.assertValid(base())
        for label, mut in (
            ("stabilimento", lambda s: missing(s["stabilimento_ue"])),
            ("interessati", lambda s: missing(s["interessati_ue"])),
            ("dati personali", lambda s: missing(s["dati_personali"])),
            ("nessun attore", lambda s: s.__setitem__("attori", [])),
            ("attore aperto", lambda s: missing(by_id(s, "attori", "a2"), status="DA_CONFERMARE", note="ruolo non chiaro")),
            ("nessun rapporto", lambda s: s.__setitem__("rapporti", [])),
            ("rapporto non fornito", lambda s: s["rapporti"][0].update(fornito=False, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="citato, non fornito")),
            ("fonte", lambda s: by_id(s, "fonti_da_consultare", "f2").update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "siamo titolari?", "reason": "l'utente chiede una qualificazione: rifiutata"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s)
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = partial(base(), "")
        self.assertRejected(s, "outcome_reason")

    def test_single_actor_without_relationships_can_be_complete(self):
        s = base(); s["attori"] = [s["attori"][0]]; s["rapporti"] = []
        self.assertValid(s)

    def test_outcome_vocabulary(self):
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["attori"][1]["id"] = "a1"
        self.assertRejected(s, "duplicato")


if __name__ == "__main__":
    unittest.main()
