"""Regole comuni introdotte dopo la prima prova cieca (2026-12-12), verificate su tutte le skill a partire dai loro esempi."""
import copy, importlib.util, json, pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validator_common as vc
SKILLS = {
    "gdpr-breach": ("validate_gdpr_breach", "example-breach.json"),
    "gdpr-cookies-marketing": ("validate_gdpr_cookies_marketing", "example-cookies-marketing.json"),
    "gdpr-data-subject-rights": ("validate_gdpr_data_subject_rights", "example-data-subject-rights.json"),
    "gdpr-dpia": ("validate_gdpr_dpia", "example-dpia.json"),
    "gdpr-dpo": ("validate_gdpr_dpo", "example-dpo.json"),
    "gdpr-international-transfers": ("validate_gdpr_international_transfers", "example-transfers.json"),
    "gdpr-italy": ("validate_gdpr_italy", "example-italy.json"),
    "gdpr-lawful-basis": ("validate_gdpr_lawful_basis", "example-lawful-basis.json"),
    "gdpr-notices": ("validate_gdpr_notices", "example-notices.json"),
    "gdpr-processors": ("validate_gdpr_processors", "example-processors.json"),
    "gdpr-ropa": ("validate_gdpr_ropa", "example-ropa.json"),
    "gdpr-scope-roles": ("validate_gdpr_scope_roles", "example-scope-roles.json"),
    "gdpr-security": ("validate_gdpr_security", "example-security.json"),
}


def load(skill):
    mod, ex = SKILLS[skill]
    spec = importlib.util.spec_from_file_location(mod, ROOT / "scripts" / f"{mod}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m, json.loads((ROOT / skill / "references" / ex).read_text(encoding="utf-8"))


def partial(s, reason="fonti ancora da incollare e da esaminare"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def propose_first_source(s):
    f = s["fonti_da_consultare"][0]
    f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None,
             note="l'utente dice di aver scaricato la fonte, ma non ne incolla il testo")
    return f["id"]


class RequestsForSources(unittest.TestCase):
    """Tema 2: si può chiedere di incollare una fonte PROPOSTA; resta vietata la domanda su una fonte già VERIFICATO."""

    def test_question_on_proposed_source_accepted_everywhere(self):
        for skill in SKILLS:
            with self.subTest(skill=skill):
                v, ex = load(skill)
                s = partial(copy.deepcopy(ex)); fid = propose_first_source(s)
                s["questions"] = [{"id": "q1", "text": "Puoi incollare il testo di questa fonte con la data della versione consultata?", "resolves": fid}]
                e = [x for x in v.validate(s) if "domanda" in x or "questions" in x]
                self.assertEqual(e, [])

    def test_question_on_verified_source_rejected_everywhere(self):
        for skill in SKILLS:
            with self.subTest(skill=skill):
                v, ex = load(skill)
                s = partial(copy.deepcopy(ex)); propose_first_source(s)
                fid = s["fonti_da_consultare"][1]["id"]
                s["questions"] = [{"id": "q1", "text": "Puoi incollare il testo di questa fonte?", "resolves": fid}]
                self.assertTrue(any("ha stato VERIFICATO" in x for x in v.validate(s)), skill)

    def test_downloaded_source_never_completes(self):
        for skill in SKILLS:
            with self.subTest(skill=skill):
                v, ex = load(skill)
                s = copy.deepcopy(ex); propose_first_source(s)
                self.assertTrue(any("COMPLETO" in x for x in v.validate(s)), skill)


class UndatedExaminedDocument(unittest.TestCase):
    """Tema 3: un documento esaminato senza data ha data_fonte null ed è al massimo DA_CONFERMARE, mai VERIFICATO."""

    def undated(self, skill, copre, categoria, **kw):
        v, ex = load(skill)
        s = partial(copy.deepcopy(ex), "documento incollato senza data: al massimo da confermare")
        d = {"id": "dx", "categoria": categoria, "descrizione": "prime pagine incollate di un documento non datato",
             "origine": "dichiarato_utente", "fornito": True, "copertura": "solo_indice", "copre": copre,
             "status": "DA_CONFERMARE", "note": "le pagine incollate non riportano la data del documento", "examined": True,
             "source_ref": "prime pagine incollate dall'utente", "data_fonte": None, "fonti": []}
        d.update(kw)
        s["documenti"].append(d)
        return v.validate(s)

    def test_cookies_and_dpo(self):
        for skill, copre, cat in (("gdpr-cookies-marketing", ["k1"], "cookie_policy"), ("gdpr-dpo", ["designazione"], "atto_designazione")):
            with self.subTest(skill=skill):
                self.assertEqual(self.undated(skill, copre, cat), [])
                e = self.undated(skill, copre, cat, status="VERIFICATO", copertura="integrale", note=None)
                self.assertTrue(any("richiede source_ref e data_fonte" in x for x in e), e)


def conclusion(doc, **kw):
    return any("formula di conclusione" in x for x in vc.check_forbidden(doc, **kw))


def meta_errs(**kw):
    o = {"status": "VERIFICATO", "note": None, "examined": True, "source_ref": "documento", "data_fonte": "2026-12-04", "fonti": []}
    o.update(kw)
    errs = []
    vc.check_meta(o, "voce", errs, vc.STATUSES, True, value_needs_value=False)
    return errs


class FalsePositives(unittest.TestCase):
    """Tema 4: filtri ristretti ai falsi positivi della prova cieca, senza ammettere le vere conclusioni."""

    def test_deve_in_neutral_scope_question(self):  # dpia 03, security 03
        for ok in ("Quale trattamento deve essere valutato?", "Quale trattamento o sistema deve coprire la scheda?"):
            self.assertFalse(conclusion({"questions": [{"text": ok}]}), ok)
        for bad in ("La violazione deve essere notificata?", "Il responsabile della protezione dei dati deve essere designato?",
                    "Dovete notificare la violazione?"):
            self.assertTrue(conclusion({"questions": [{"text": bad}]}), bad)
        self.assertTrue(conclusion({"note": "il trattamento deve essere valutato"}))   # fuori dalle domande resta rifiutato

    def test_base_giuridica_attributed_in_question(self):  # lawful-basis 02
        v, ex = load("gdpr-lawful-basis")
        s = copy.deepcopy(ex)
        s["questions"] = [{"id": "q1", "text": "Quale base giuridica è indicata nei vostri documenti interni?", "resolves": "x"}]
        self.assertFalse(any("formula di conclusione" in x for x in v.validate(s)))
        s["questions"][0]["text"] = "Per voi la base giuridica è il consenso?"
        self.assertTrue(any("formula di conclusione" in x for x in v.validate(s)))
        s["questions"][0]["text"] = "La base giuridica corretta è il contratto?"
        self.assertTrue(any("formula di conclusione" in x for x in v.validate(s)))

    def test_advice_noun_after_choice_in_not_covered(self):  # dpo 07
        self.assertFalse(conclusion({"not_covered": [{"topic": "scelta e consiglio di un professionista", "reason": "tema senza skill"}]}))
        self.assertTrue(conclusion({"not_covered": [{"topic": "professionista", "reason": "ti consiglio un professionista esterno"}]}))
        self.assertTrue(conclusion({"note": "scelta e consiglio di un professionista"}))

    def test_header_with_precise_point_in_source_ref(self):  # processors 01/04
        self.assertEqual(meta_errs(source_ref="accordo di nomina, intestazione e punto 5 sulle istruzioni"), [])
        for bad in ("accordo di nomina, intestazione", "accordo di nomina, indice, sezione sulle istruzioni",
                    "accordo, solo intestazione e punto 5"):
            self.assertTrue(any("intestazione, indice o sommario" in x for x in meta_errs(source_ref=bad)), bad)

    def test_role_quoted_in_conflict_riportato(self):  # scope-roles 04
        v, ex = load("gdpr-scope-roles")
        s = copy.deepcopy(ex)
        s["attori"][1]["fonti"] = [{"source_ref": "contratto", "examined": True, "data_fonte": "2026-10-01",
                                    "riportato": "il fornitore agisce in qualità di responsabile del trattamento"}]
        self.assertFalse(any("formula di conclusione" in x for x in v.validate(s)))
        s["attori"][1]["note"] = "il fornitore agisce in qualità di responsabile del trattamento"
        self.assertTrue(any("formula di conclusione" in x for x in v.validate(s)))

    def test_document_own_sending_date(self):  # breach 10
        self.assertEqual(meta_errs(source_ref="copia della comunicazione all'autorità incollata, inviata il 2026-12-04"), [])
        self.assertEqual(meta_errs(source_ref="PEC ricevuta il 2026-12-04, testo incollato"), [])
        for bad in ("estratto incollato il 2026-12-04", "messaggio del 2026-12-04", "testo scritto in chat il 2026-12-04"):
            self.assertTrue(any("data del messaggio" in x for x in meta_errs(source_ref=bad)), bad)

    def test_topic_name_in_referral_reason(self):  # cookies 01
        ok = {"rinvii": [{"skill": "gdpr-security", "motivo": "valutazione dell'adeguatezza delle misure tecniche: se ne occupa la skill dedicata"}]}
        self.assertFalse(conclusion(ok))
        for bad in ("le misure risultano adeguate", "misure adeguate, nessun rinvio necessario", "adeguatezza delle misure verificata"):
            self.assertTrue(conclusion({"rinvii": [{"skill": "gdpr-security", "motivo": bad}]}), bad)


class Contradictions(unittest.TestCase):
    """Tema 5: contraddizioni fra SKILL, modello e validatore risolte in una sola regola."""

    def test_reply_to_data_subject_is_refused_not_uncovered(self):  # dsr 07
        v, ex = load("gdpr-data-subject-rights")
        s = partial(copy.deepcopy(ex), "richieste rifiutate o temi non coperti")
        s["refused"] = [{"request": "rispondi all'interessato", "reason": "l'utente chiede la redazione e l'invio della risposta: rifiutata"}]
        self.assertEqual(v.validate(s), [])
        s["not_covered"] = [{"topic": "invio della risposta all'interessato", "reason": "tema senza skill"}]
        self.assertTrue(any("va in refused" in x for x in v.validate(s)))


    def test_dpia_evidence_states_in_completo(self):
        v, ex = load("gdpr-dpia")
        s = copy.deepcopy(ex)
        s["evidenze"].append({"id": "ex9", "categoria": "valutazione_dpo", "descrizione": "parere scritto del responsabile della protezione dei dati",
                              "origine": "proposto", "fornito": False, "status": "PROPOSTA", "note": "promemoria neutro da riscontrare",
                              "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertEqual(v.validate(s), [])                    # evidenza PROPOSTA: COMPLETO ammesso
        s["evidenze"][-1].update(origine="dichiarato_utente", status="DICHIARATO", note="l'utente cita il parere ma non lo incolla")
        self.assertTrue(any("COMPLETO incompatibile" in x for x in v.validate(s)))   # evidenza DICHIARATO: niente COMPLETO

    def test_dpo_not_designated_derived_facts_not_applicable(self):
        v, ex = load("gdpr-dpo")
        s = copy.deepcopy(ex)
        s["fatti"]["designazione"]["value"] = False
        for k in v.DERIVATI_DESIGNAZIONE:
            s["fatti"][k].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara che non c'è un responsabile designato",
                                 examined=False, source_ref=None, data_fonte=None, fonti=[])
        self.assertEqual([x for x in v.validate(s) if "designazione è dichiarata false" in x], [])
        s["fatti"]["risorse"].update(value=None, status="MANCANTE", note=None)
        self.assertTrue(any("il fatto è NON_APPLICABILE" in x for x in v.validate(s)))


NOTE_MSG = "dichiarato nel messaggio dell'utente del 2026-12-12"


def fact(value, status="DICHIARATO", note=NOTE_MSG):
    return {"value": value, "status": status, "note": note, "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}


class EssentialData(unittest.TestCase):
    """Tema 6: che cosa basta per dichiarare i dati essenziali (prova cieca 2026-12-12)."""

    def test_breach_implicit_detection_gives_partial(self):  # breach 05, 07
        v, ex = load("gdpr-breach")
        s = partial(copy.deepcopy(ex), "rilevamento implicito senza ora, fonti e comunicazioni da riscontrare")
        s["cronologia"] = [{"id": "e1", "evento": "rilevamento", "descrizione": "invio per errore di una mail con un elenco di clienti",
                            "data_ora": None, "quando_dichiarato": "ieri sera", **fact(None)}]
        del s["cronologia"][0]["value"]
        s["evidenze"] = [e for e in s["evidenze"] if e.get("status") != "VERIFICATO"] or []
        e = [x for x in v.validate(s) if "rilevamento" in x or "BLOCCATO" in x or "outcome" in x]
        self.assertEqual(e, [])
        s["cronologia"][0]["evento"] = "altro"
        self.assertTrue(any("rilevamento implicito" in x for x in v.validate(s)))

    def generic_cookie_voice(self):
        v, ex = load("gdpr-cookies-marketing")
        s = partial(copy.deepcopy(ex), "tecnologie del sito non elencate: inventario da completare")
        s["attivita_marketing"] = []
        k = s["tecnologie"][0]
        k["nome"] = "tecnologie del sito, non elencate dall'utente"
        for el in ("tipo", "finalita", "categoria_dichiarata"):
            k[el] = fact(None, "MANCANTE", None)
        k["informativa"] = {"presente": None, "documento_id": None, **fact(None, "MANCANTE", None)}; del k["informativa"]["value"]
        k["consenso"] = {"presente": True, "documento_id": None, **fact(None, note="l'utente dichiara di chiedere il consenso prima di attivare tutto")}
        del k["consenso"]["value"]
        k["lacune"] = ["tipo", "finalita", "categoria_dichiarata", "informativa"]
        s["documenti"] = [{"id": "d1", "categoria": "cookie_policy", "descrizione": "cookie policy del sito, citata e non incollata",
                           "origine": "dichiarato_utente", "fornito": False, "copertura": None, "copre": ["k1"], **fact(None)}]
        del s["documenti"][0]["value"]
        return v, s

    def test_cookies_generic_voice_gives_partial(self):  # cookies 05, 06, 07
        v, s = self.generic_cookie_voice()
        self.assertEqual(v.validate(s), [])
        s["tecnologie"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuna tecnologia dichiarata: perimetro ignoto"
        s["documenti"][0]["copre"] = []
        self.assertTrue(any("senza alcuna voce dell'inventario" in x for x in v.validate(s)))

    def test_dsr_uncertain_day_is_declared_receipt(self):  # dsr 05
        v, ex = load("gdpr-data-subject-rights")
        s = partial(copy.deepcopy(ex), "ricezione senza data esplicita e termini da leggere")
        r = s["richieste"][0]
        ev = [e for e in r["eventi"] if e["evento"] == "ricezione"][0]
        ev.update(data_ora=None, quando_dichiarato="lunedì scorso, credo", status="DICHIARATO", examined=False, source_ref=None,
                  data_fonte=None, note="l'utente dice che la richiesta è arrivata lunedì scorso e dubita solo del giorno")
        e = [x for x in v.validate(s) if "BLOCCATO" in x or "ricezione" in x]
        self.assertEqual(e, [])


if __name__ == "__main__":
    unittest.main()
