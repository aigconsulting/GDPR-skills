import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vrp", ROOT / "scripts" / "validate_routing_plan.py")
vrp = importlib.util.module_from_spec(spec); spec.loader.exec_module(vrp)
EXAMPLE = json.loads((ROOT / "gdpr-orchestrator/references/example-plan.json").read_text(encoding="utf-8"))


def step(order, skill, ready=True, prereqs=None, **kw):
    s = {"order": order, "skill": skill, "reason": "Motivo reale del passo nel piano di lavoro.",
         "prerequisites": prereqs if prereqs is not None else [], "ready": ready,
         "deadline_note": None, "inputs_needed": ["dato reale"]}
    s.update(kw)
    return s


def plan(steps, outcome="COMPLETO", reason=None, questions=None, **kw):
    p = {"plan_version": "1.0", "request_summary": "Richiesta di prova.", "outcome": outcome,
         "outcome_reason": reason, "steps": steps, "questions": questions or [],
         "not_covered": [], "referrals": [], "refused": []}
    p.update(kw)
    return p


def pre(i, status, skill=None, note=None):
    return {"id": i, "status": status, "skill": skill, "note": note}


SR = "gdpr-scope-roles"


class Validator(unittest.TestCase):
    def errs(self, p):
        return vrp.validate(p)

    def assertRejected(self, p, fragment):
        e = self.errs(p)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, p):
        self.assertEqual(self.errs(p), [])

    # esempio e mappa
    def test_example_passes(self):
        self.assertValid(copy.deepcopy(EXAMPLE))

    def test_map_matches_repo_and_table(self):
        rmap = vrp.load_map()
        self.assertEqual(sorted(rmap["skills"]), vrp.repo_skills())
        text = (ROOT / "gdpr-orchestrator/references/routing-map.md").read_text(encoding="utf-8")
        for n, r in rmap["skills"].items():
            self.assertIn(f"[`{n}`](../../{n}/SKILL.md)", text)
            for x in r["requires"] + r["after_if_present"]:
                self.assertIn(x, rmap["skills"])

    # skill esistente
    def test_skill_exists(self):
        self.assertValid(plan([step(1, SR)]))
        self.assertRejected(plan([step(1, "gdpr-inventata")]), "non esiste nel repo")
        self.assertRejected(plan([step(1, "gdpr-orchestrator")]), "orchestratore")

    # ordine e prerequisiti
    def test_required_skill_before(self):
        self.assertValid(plan([step(1, SR), step(2, "gdpr-lawful-basis")]))
        self.assertRejected(plan([step(1, "gdpr-lawful-basis"), step(2, SR)]), "richiede 'gdpr-scope-roles' PRIMA")

    def test_required_skill_absent_or_declared(self):
        self.assertRejected(plan([step(1, "gdpr-dpia")]), "prerequisito 'gdpr-scope-roles' assente")
        self.assertValid(plan([step(1, "gdpr-dpia", prereqs=[pre("ruoli", "DICHIARATO", SR)])]))
        self.assertRejected(plan([step(1, "gdpr-dpia", prereqs=[pre("ruoli", "NON_APPLICABILE", SR)])]), "NON_APPLICABILE")

    def test_soft_order(self):
        self.assertValid(plan([step(1, SR), step(2, "gdpr-ropa"), step(3, "gdpr-dpia")]))
        self.assertRejected(plan([step(1, SR), step(2, "gdpr-dpia"), step(3, "gdpr-ropa")]), "deve seguire 'gdpr-ropa'")
        self.assertRejected(plan([step(1, SR), step(2, "gdpr-italy"), step(3, "gdpr-ropa")]), "deve seguire 'gdpr-ropa'")

    def test_order_sequence(self):
        self.assertRejected(plan([step(2, SR)]), "order deve essere 1")

    # reason non segnaposto
    def test_reason(self):
        self.assertRejected(plan([step(1, SR, reason="TBD")]), "reason")
        self.assertRejected(plan([step(1, SR, reason="breve")]), "reason")
        self.assertValid(plan([step(1, SR)]))

    # stati del vocabolario
    def test_status_vocabulary(self):
        # sigla obsoleta costruita a pezzi per non violare il check del vocabolario
        bad = plan([step(1, SR, prereqs=[pre("x", "NON_VERIFIC" + "ATO")])], "PARZIALE", "motivo reale")
        self.assertRejected(bad, "fuori dal vocabolario")
        self.assertValid(plan([step(1, SR, prereqs=[pre("x", "VERIFICATO")])]))

    # ready e prerequisiti bloccanti
    def test_ready_vs_blocking(self):
        for st in ("MANCANTE", "DA_CONFERMARE"):
            p = plan([step(1, SR, ready=True, prereqs=[pre("finalita", st)])])
            self.assertRejected(p, "ready=true ma prerequisito")
        q = [{"id": "q1", "text": "Quali sono le finalità del trattamento?", "blocks": [1]}]
        self.assertValid(plan([step(1, SR, ready=False, prereqs=[pre("finalita", "MANCANTE")])],
                              "BLOCCATO_DA_DATI", "mancano le finalità", q))

    def test_ready_false_needs_reason(self):
        q = [{"id": "q1", "text": "Quali sono le finalità del trattamento?", "blocks": [1]}]
        p = plan([step(1, SR, ready=False, prereqs=[pre("x", "VERIFICATO")])], "BLOCCATO_DA_DATI", "motivo", q)
        self.assertRejected(p, "ready=false senza prerequisito bloccante")

    def test_dependency_on_not_ready_step(self):
        q = [{"id": "q1", "text": "Quali sono le finalità del trattamento?", "blocks": [1]}]
        s1 = step(1, SR, ready=False, prereqs=[pre("f", "MANCANTE")])
        self.assertRejected(plan([s1, step(2, "gdpr-lawful-basis", ready=True)], "PARZIALE", "motivo reale", q),
                            "dipende da un passo non pronto")
        self.assertValid(plan([s1, step(2, "gdpr-lawful-basis", ready=False)], "BLOCCATO_DA_DATI", "motivo reale", q))

    # domanda obbligatoria e massimo 3
    def test_question_required(self):
        s = step(1, SR, ready=False, prereqs=[pre("f", "MANCANTE")])
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo"), "nessuna domanda lo cita")
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo"), "almeno una domanda")

    def test_max_three_questions(self):
        s = step(1, SR, ready=False, prereqs=[pre("f", "MANCANTE")])
        mk = lambda n: [{"id": f"q{i}", "text": "Domanda reale numero %d?" % i, "blocks": [1]} for i in range(n)]
        self.assertValid(plan([s], "BLOCCATO_DA_DATI", "motivo reale", mk(3)))
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", mk(4)), "massimo 3")

    def test_question_cannot_block_ready_step(self):
        q = [{"id": "q1", "text": "Una domanda reale qualsiasi?", "blocks": [1]}]
        self.assertRejected(plan([step(1, SR)], "PARZIALE", "motivo reale", q), "che è pronto")

    # nessun campo di conclusione
    def test_no_conclusions(self):
        for key in ("conformita", "certificazione", "parere_legale", "classificazione_rischio", "ruolo", "base_giuridica"):
            p = plan([step(1, SR)]); p[key] = "x"
            self.assertRejected(p, "campo di conclusione")
        p = plan([step(1, SR)]); p["steps"][0][ "livello_rischio"] = "alto"
        self.assertRejected(p, "campo di conclusione")
        p = plan([step(1, SR, reason="L'organizzazione è conforme e può procedere.")])
        self.assertRejected(p, "formula di conclusione")
        self.assertValid(plan([step(1, SR)]))

    # esito
    def test_outcome_completo(self):
        self.assertValid(plan([step(1, SR)]))
        self.assertRejected(plan([step(1, SR)], reason="non serve"), "deve essere null")
        q = [{"id": "q1", "text": "Una domanda reale qualsiasi?", "blocks": [1]}]
        self.assertRejected(plan([step(1, SR)], "COMPLETO", None, q), "COMPLETO richiede")

    def test_outcome_parziale(self):
        q = [{"id": "q1", "text": "Quali fornitori usate e dove sono?", "blocks": [2]}]
        s = [step(1, SR), step(2, "gdpr-processors", ready=False, prereqs=[pre("fornitori", "MANCANTE")])]
        self.assertValid(plan(s, "PARZIALE", "il secondo passo attende i fornitori", q))
        self.assertRejected(plan(s, "PARZIALE", None, q), "outcome_reason")
        self.assertRejected(plan([step(1, SR)], "PARZIALE", "motivo reale"), "l'esito è COMPLETO")

    def test_outcome_bloccato(self):
        q = [{"id": "q1", "text": "Di che trattamento si tratta esattamente?", "blocks": []}]
        self.assertValid(plan([], "BLOCCATO_DA_DATI", "richiesta troppo generica", q))
        self.assertRejected(plan([step(1, SR)], "BLOCCATO_DA_DATI", "motivo reale"), "incompatibile con passi pronti")
        self.assertRejected(plan([], "PARZIALE", "motivo reale", q), "BLOCCATO_DA_DATI")

    def test_outcome_values(self):
        self.assertRejected(plan([step(1, SR)], "BLOCCATO_DA_FONTI", "motivo reale"), "non ammesso")

    # temi non coperti, rinvii, rifiuti
    def test_not_covered(self):
        p = plan([step(1, SR)], "PARZIALE", "un tema non è coperto",
                 not_covered=[{"topic": "ricorso al Garante", "reason": "nessuna skill del repo"}])
        self.assertValid(p)
        p["not_covered"] = [{"topic": "ricorso al Garante", "reason": "n.d."}]
        self.assertRejected(p, "not_covered 1: reason")

    def test_referral_text_only(self):
        ok = plan([], "PARZIALE", "richiesta di un altro repo AIG",
                  referrals=[{"repo": "ai-act-skills", "skill": "ai-act-scope", "note": "tema AI Act"}])
        self.assertValid(ok)
        bad = copy.deepcopy(ok); bad["referrals"][0]["note"] = "vedi https://github.com/aigconsulting/ai-act-skills"
        self.assertRejected(bad, "solo testo")
        bad = copy.deepcopy(ok); bad["referrals"][0]["skill"] = SR
        self.assertRejected(bad, "di questo repo")
        bad = copy.deepcopy(ok); bad["referrals"][0]["skill"] = "../ai-act-scope/SKILL.md"
        self.assertRejected(bad, "solo testo")

    def test_referral_never_a_step(self):
        self.assertRejected(plan([step(1, "ai-act-scope")]), "non esiste nel repo")

    def test_refused_only(self):
        p = plan([], "PARZIALE", "richiesta di certificazione rifiutata",
                 refused=[{"request": "certificare la conformità", "reason": "l'orchestratore non certifica"}])
        self.assertValid(p)
        self.assertRejected(plan([], "PARZIALE", "motivo reale"), "piano vuoto")

    # placeholder
    def test_placeholders(self):
        for ph in ("n.d.", "non indicato", "TBD", "", "  "):
            self.assertRejected(plan([step(1, SR, prereqs=[pre("x", "DICHIARATO", note=ph)])]), "note")
        self.assertRejected(plan([step(1, SR, deadline_note="n.d.")]), "deadline_note")
        self.assertValid(plan([step(1, SR, prereqs=[pre("x", "DICHIARATO", note=None)])]))
        self.assertRejected(plan([step(1, SR)], request_summary="TBD"), "request_summary")

    # skill sensibili al tempo
    def test_breach_first_and_facts(self):
        f = pre("data_ora_conoscenza_violazione", "DICHIARATO")
        note = "La decorrenza dei termini va verificata con gdpr-breach."
        b = lambda o: step(o, "gdpr-breach", prereqs=[f], deadline_note=note)
        self.assertValid(plan([b(1), step(2, SR)]))
        self.assertRejected(plan([step(1, SR), b(2)]), "deve essere il primo passo")
        self.assertRejected(plan([step(1, "gdpr-breach", deadline_note=note)]), "dato necessario")

    def test_deadline_note(self):
        f = pre("data_ora_conoscenza_violazione", "DICHIARATO")
        self.assertRejected(plan([step(1, "gdpr-breach", prereqs=[f])]), "deadline_note obbligatoria")
        self.assertRejected(plan([step(1, "gdpr-breach", prereqs=[f], deadline_note="Notificare entro 72 ore.")]),
                            "termini calcolati")

    def test_breach_missing_date_not_ready(self):
        f = pre("data_ora_conoscenza_violazione", "MANCANTE")
        note = "La decorrenza dei termini va verificata con gdpr-breach."
        q = [{"id": "q1", "text": "Quando avete avuto conoscenza della violazione?", "blocks": [1]}]
        self.assertRejected(plan([step(1, "gdpr-breach", prereqs=[f], deadline_note=note)]), "ready=true")
        self.assertValid(plan([step(1, "gdpr-breach", ready=False, prereqs=[f], deadline_note=note)],
                              "BLOCCATO_DA_DATI", "manca la data di conoscenza", q))

    # struttura
    def test_structure(self):
        self.assertRejected([], "oggetto")
        p = plan([step(1, SR)]); del p["refused"]
        self.assertRejected(p, "campo mancante 'refused'")
        p = plan([step(1, SR)]); p["steps"][0]["extra"] = 1
        self.assertRejected(p, "campo sconosciuto")

    def test_cli_example(self):
        self.assertEqual(vrp.main(["x", str(ROOT / "gdpr-orchestrator/references/example-plan.json")]), 0)


if __name__ == "__main__":
    unittest.main()
