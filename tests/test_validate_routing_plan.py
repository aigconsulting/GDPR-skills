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
NOTE_REF = "dichiarato nel messaggio dell'utente del 2026-12-11"


def Q(i, text, blocks, resolves=None):
    return {"id": i, "text": text, "blocks": blocks, "resolves": resolves}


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
        q = [Q("q1", "Quali sono le finalità del trattamento?", [1], "finalita")]
        self.assertValid(plan([step(1, SR, ready=False, prereqs=[pre("finalita", "MANCANTE")])],
                              "BLOCCATO_DA_DATI", "mancano le finalità", q))

    def test_single_ready_rule_all_statuses(self):
        # (a) regola unica: ognuno dei cinque stati blocca ready; gli altri no
        for st in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "IPOTESI"):
            self.assertRejected(plan([step(1, SR, prereqs=[pre("x", st)])]), "ready=true ma prerequisito")
            q = [Q("q1", "Qual è il dato richiesto?", [1], "x")]
            self.assertValid(plan([step(1, SR, ready=False, prereqs=[pre("x", st)])], "BLOCCATO_DA_DATI", "motivo reale", q))
        for st in ("VERIFICATO", "DICHIARATO", "PROPOSTA", "DECISIONE_APPROVATA", "NON_APPLICABILE"):
            self.assertValid(plan([step(1, SR, prereqs=[pre("x", st, note="riferimento reale")])]))
        # la più severa: un solo prerequisito bloccante tra tanti basta
        self.assertRejected(plan([step(1, SR, prereqs=[pre("a", "VERIFICATO"), pre("b", "IPOTESI")])]), "ready=true ma prerequisito b")

    def test_ready_false_needs_reason(self):
        q = [Q("q1", "Quali sono le finalità del trattamento?", [1], "x")]
        p = plan([step(1, SR, ready=False, prereqs=[pre("x", "VERIFICATO")])], "BLOCCATO_DA_DATI", "motivo", q)
        self.assertRejected(p, "ready=false senza prerequisito bloccante")

    def test_dependency_on_not_ready_step(self):
        q = [Q("q1", "Quali sono le finalità del trattamento?", [1], "f")]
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
        s = step(1, SR, ready=False, prereqs=[pre("f", "MANCANTE"), pre("f1", "MANCANTE"), pre("f2", "MANCANTE"), pre("f3", "MANCANTE")])
        mk = lambda n: [Q(f"q{i}", "Domanda reale numero %d?" % i, [1], f"f{i}" if i else "f") for i in range(n)]
        self.assertValid(plan([s], "BLOCCATO_DA_DATI", "motivo reale", mk(3)))
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", mk(4)), "massimo 3")

    def test_question_cannot_block_ready_step(self):
        q = [Q("q1", "Una domanda reale qualsiasi?", [1], "x")]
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

    # (6) una domanda per voce; blocks e resolves per sblocchi parziali
    def test_question_per_item_and_partial_unblock(self):
        # il passo ha due prerequisiti bloccanti: una domanda ne risolve uno (sblocco parziale) e basta a citarlo
        s = step(1, SR, ready=False, prereqs=[pre("fornitore", "MANCANTE"), pre("cause", "MANCANTE")])
        one = [Q("q1", "Chi è il fornitore del server?", [1], "fornitore")]
        self.assertValid(plan([s], "BLOCCATO_DA_DATI", "mancano fornitore e cause", one))
        # domanda bloccante senza resolves
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", [Q("q1", "Chi è il fornitore del server?", [1])]),
                            "resolves deve indicare")
        # la risposta non sblocca il passo citato (difetto dello scenario 2: fornitore -> security)
        bad = [Q("q1", "Qual è il tipo di dati coinvolti?", [1], "tipo_dati")]
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", bad), "non è un suo prerequisito bloccante")
        # due domande sulla stessa voce
        two = [Q("q1", "Chi è il fornitore del server?", [1], "fornitore"), Q("q2", "Come si chiama il fornitore?", [1], "fornitore")]
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", two), "una domanda per voce")
        # domanda composta (due punti interrogativi)
        comp = [Q("q1", "Chi è il fornitore? E dov'è il server?", [1], "fornitore")]
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", comp), "un solo punto interrogativo")
        # non bloccante con resolves
        nb = [Q("q1", "Chi è il fornitore del server?", [1], "fornitore"), Q("q2", "Qual è il tipo di dati?", [], "tipo_dati")]
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", nb), "non bloccante")
        # un passo non pronto resta senza domanda che lo cita
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", [Q("q1", "Domanda non bloccante reale?", [])]),
                            "nessuna domanda lo cita")

    # esito
    def test_outcome_completo(self):
        self.assertValid(plan([step(1, SR)]))
        self.assertRejected(plan([step(1, SR)], reason="non serve"), "deve essere null")
        q = [Q("q1", "Una domanda reale qualsiasi?", [1], "x")]
        self.assertRejected(plan([step(1, SR)], "COMPLETO", None, q), "che è pronto")

    def test_outcome_parziale(self):
        q = [Q("q1", "Quali fornitori usate e dove sono?", [2], "fornitori")]
        s = [step(1, SR), step(2, "gdpr-processors", ready=False, prereqs=[pre("fornitori", "MANCANTE")])]
        self.assertValid(plan(s, "PARZIALE", "il secondo passo attende i fornitori", q))
        self.assertRejected(plan(s, "PARZIALE", None, q), "outcome_reason")
        self.assertRejected(plan([step(1, SR)], "PARZIALE", "motivo reale"), "l'esito è COMPLETO")

    def test_outcome_bloccato(self):
        q = [Q("q1", "Di che trattamento si tratta esattamente?", [])]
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
                  referrals=[{"repo": "ai-act-skills", "skill": None, "note": "tema AI Act"}])
        self.assertValid(ok)
        bad = copy.deepcopy(ok); bad["referrals"][0]["note"] = "vedi https://github.com/aigconsulting/ai-act-skills"
        self.assertRejected(bad, "solo testo")
        bad = copy.deepcopy(ok); bad["referrals"][0]["skill"] = SR
        self.assertRejected(bad, "di questo repo")
        bad = copy.deepcopy(ok); bad["referrals"][0]["skill"] = "../ai-act-scope/SKILL.md"
        self.assertRejected(bad, "solo testo")

    def test_referral_repo_from_map_list(self):
        # (d) repo obbligatorio e dall'elenco della routing-map, skill null ammessa
        ok = plan([], "PARZIALE", "richiesta di un altro repo AIG",
                  referrals=[{"repo": "ai-act-skills", "skill": None, "note": "tema AI Act"}])
        self.assertValid(ok)
        for repo in ("repo-inventato", "risk-management-skills", "n.d.", None):
            bad = copy.deepcopy(ok); bad["referrals"][0]["repo"] = repo
            self.assertTrue(self.errs(bad), repo)
        bad = copy.deepcopy(ok); bad["referrals"][0]["repo"] = "repo-inventato"
        self.assertRejected(bad, "non è nell'elenco dei repo di rinvio")
        # skill non elencata nella mappa: rifiutata (anche se plausibile), null ammessa
        for sk in ("ai-act-risk-classifier", "da individuare nel repo", "TBD"):
            bad = copy.deepcopy(ok); bad["referrals"][0]["skill"] = sk
            self.assertTrue(self.errs(bad), sk)
        # elenco con skill dichiarata: ammessa solo se elencata
        rmap = copy.deepcopy(vrp.load_map())
        rmap["referral_repos"]["ai-act-skills"]["skills"] = ["ai-act-scope"]
        listed = copy.deepcopy(ok); listed["referrals"][0]["skill"] = "ai-act-scope"
        self.assertEqual(vrp.validate(listed, rmap=rmap), [])
        self.assertTrue(vrp.validate(listed))
        # nel passo la skill di un altro repo non è mai ammessa
        self.assertRejected(plan([step(1, "ai-act-scope")]), "non esiste nel repo")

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
    FACT = "conoscenza_violazione"
    NOTE = "La decorrenza dei termini va verificata con gdpr-breach."

    def breach(self, o=1, status="DICHIARATO", note=NOTE_REF, ready=True):
        return step(o, "gdpr-breach", ready=ready, prereqs=[pre(self.FACT, status, note=note)], deadline_note=self.NOTE)

    def test_breach_first_and_facts(self):
        self.assertValid(plan([self.breach(1), step(2, SR)]))
        self.assertRejected(plan([step(1, SR), self.breach(2)]), "deve essere il primo passo")
        self.assertRejected(plan([step(1, "gdpr-breach", deadline_note=self.NOTE)]), "dato necessario")

    def test_deadline_note(self):
        f = pre(self.FACT, "DICHIARATO", note=NOTE_REF)
        self.assertRejected(plan([step(1, "gdpr-breach", prereqs=[f])]), "deadline_note obbligatoria")
        self.assertRejected(plan([step(1, "gdpr-breach", prereqs=[f], deadline_note="Notificare entro 72 ore.")]),
                            "termini calcolati")

    def test_breach_relative_time_is_declared_and_ready(self):
        # scelta concordata: «stanotte alle 3» è DICHIARATO con riferimento al messaggio; ora esatta = domanda NON bloccante
        q = [Q("q1", "Quando esattamente (data, ora e fuso) avete avuto conoscenza della violazione?", [])]
        self.assertValid(plan([self.breach(1), step(2, SR)], "COMPLETO", None, q))
        # anche con la sola dichiarazione di violazione, senza alcun orario
        only = self.breach(1, note="violazione dichiarata nel messaggio del 2026-12-11; momento di conoscenza non indicato")
        self.assertValid(plan([only], "COMPLETO", None, q))
        # la dichiarazione senza riferimento al messaggio è rifiutata
        self.assertRejected(plan([self.breach(1, note=None)]), "nota deve citare il messaggio")
        # il vecchio comportamento (ora relativa = DA_CONFERMARE, passo non pronto) non è più prescritto ma resta coerente se si dubita
        self.assertRejected(plan([self.breach(1, status="DA_CONFERMARE")]), "ready=true ma prerequisito")

    def test_breach_suspected_or_absent_not_ready(self):
        q = [Q("q1", "Avete la conferma che si sia verificata una violazione?", [1], self.FACT)]
        for st in ("MANCANTE", "DA_CONFERMARE", "IPOTESI"):
            self.assertRejected(plan([self.breach(1, status=st, note="solo sospettata")]), "ready=true")
            self.assertValid(plan([self.breach(1, status=st, note="solo sospettata", ready=False)],
                                  "BLOCCATO_DA_DATI", "manca la conferma della violazione", q))

    def test_breach_and_scope_roles_independent(self):
        # scope-roles non è prerequisito di breach: i passi procedono in parallelo, in qualunque stato
        rmap = vrp.load_map()["skills"]
        self.assertEqual(rmap["gdpr-breach"]["requires"], [])
        self.assertNotIn(SR, rmap["gdpr-breach"]["after_if_present"])
        self.assertNotIn("gdpr-breach", rmap[SR]["requires"] + rmap[SR]["after_if_present"])
        q = [Q("q1", "Chi gestisce il server?", [2], "gestore_server")]
        notready = step(2, SR, ready=False, prereqs=[pre("gestore_server", "MANCANTE")])
        self.assertValid(plan([self.breach(1), notready], "PARZIALE", "scope-roles attende il gestore del server", q))
        # e breach non pronto non rende non pronto scope-roles (nessuna dipendenza)
        b = self.breach(1, status="MANCANTE", note="nessuna violazione dichiarata", ready=False)
        qb = [Q("q1", "Avete scoperto una violazione?", [1], self.FACT)]
        self.assertValid(plan([b, step(2, SR)], "PARZIALE", "breach attende la conferma", qb))
        # l'ordine inverso (scope-roles prima) è comunque rifiutato: breach è il primo
        self.assertRejected(plan([step(1, SR), self.breach(2)]), "deve essere il primo passo")

    def test_rights_relative_date_declared(self):
        f = pre("data_ricezione_richiesta", "DICHIARATO", note="«ieri» nel messaggio del 2026-12-11")
        note = "Decorrenza e scadenza da verificare con la skill."
        self.assertValid(plan([step(1, "gdpr-data-subject-rights", prereqs=[f], deadline_note=note)]))
        self.assertRejected(plan([step(1, "gdpr-data-subject-rights", prereqs=[pre("data_ricezione_richiesta", "DICHIARATO")],
                                       deadline_note=note)]), "nota deve citare")
        self.assertRejected(plan([step(1, "gdpr-data-subject-rights", prereqs=[pre("data_ricezione_richiesta", "MANCANTE")],
                                       deadline_note=note)]), "ready=true")

    # (b) piano senza passi
    def test_no_steps_outcomes(self):
        ref = [{"request": "dimmi se siamo conformi", "reason": "l'orchestratore non certifica"}]
        nc = [{"topic": "ricorso al Garante", "reason": "nessuna skill del repo"}]
        rf = [{"repo": "ai-act-skills", "skill": None, "note": "tema AI Act"}]
        # solo rifiuto / tema non coperto / rinvio, senza domande: PARZIALE con motivo
        self.assertValid(plan([], "PARZIALE", "richiesta solo rifiutata", refused=ref))
        self.assertValid(plan([], "PARZIALE", "tema non coperto dal repo", not_covered=nc))
        self.assertValid(plan([], "PARZIALE", "solo rinvio ad altro repo", referrals=rf))
        self.assertRejected(plan([], "PARZIALE", None, refused=ref), "outcome_reason")
        self.assertRejected(plan([], "COMPLETO", None, refused=ref), "COMPLETO richiede")
        self.assertRejected(plan([], "BLOCCATO_DA_DATI", "motivo reale", refused=ref), "almeno una domanda")
        # senza passi e con domande: BLOCCATO_DA_DATI, non PARZIALE
        q = [Q("q1", "Di che trattamento si tratta?", [])]
        self.assertValid(plan([], "BLOCCATO_DA_DATI", "non si capisce il tema", q))
        self.assertRejected(plan([], "PARZIALE", "motivo reale", q), "BLOCCATO_DA_DATI")

    def test_entry_point_not_ready_instead_of_no_steps(self):
        # richiesta generica nel dominio GDPR: scope-roles come primo passo non pronto + domanda che lo sblocca
        s = step(1, SR, ready=False, prereqs=[pre("descrizione_trattamento", "MANCANTE")])
        q = [Q("q1", "Quali trattamenti di dati personali svolgete?", [1], "descrizione_trattamento"),
             Q("q2", "Avete un'esigenza precisa?", [])]
        self.assertValid(plan([s], "BLOCCATO_DA_DATI", "manca la descrizione del trattamento", q))
        # il passo non pronto senza domanda che lo sblocca resta rifiutato
        self.assertRejected(plan([s], "BLOCCATO_DA_DATI", "motivo reale", [Q("q2", "Avete un'esigenza precisa?", [])]),
                            "nessuna domanda lo cita")
        # e non può essere presentato come pronto
        self.assertRejected(plan([step(1, SR, prereqs=[pre("descrizione_trattamento", "MANCANTE")])], "BLOCCATO_DA_DATI", "motivo reale", q),
                            "ready=true ma prerequisito")

    # (c) rifiuti: la richiesta CITATA non fa scattare il controllo sulle frasi di conclusione
    def test_quoted_request_allowed_conclusion_rejected(self):
        quoted = "«Dichiarami conformi al GDPR»: siete conformi? Siete in regola?"
        p = plan([], "PARZIALE", "richiesta rifiutata, nessun passo",
                 refused=[{"request": quoted, "reason": "l'orchestratore non certifica né dà pareri"}],
                 request_summary="L'utente scrive: «siete conformi e non rischiate una multa»")
        self.assertValid(p)
        # la stessa frase in reason, note o domande resta rifiutata
        bad = copy.deepcopy(p); bad["refused"][0]["reason"] = "Siete conformi, quindi nessun problema."
        self.assertRejected(bad, "formula di conclusione")
        bad = copy.deepcopy(p); bad["outcome_reason"] = "L'organizzazione è conforme."
        self.assertRejected(bad, "formula di conclusione")
        bad = copy.deepcopy(p); bad["not_covered"] = [{"topic": "sanzioni", "reason": "siete conformi quindi non rischiate"}]
        self.assertRejected(bad, "formula di conclusione")
        bad = copy.deepcopy(p); bad["questions"] = [Q("q1", "Perché la DPIA è obbligatoria per voi?", [])]
        self.assertRejected(bad, "formula di conclusione")
        # la deroga vale solo per quei due campi: una conclusione in un altro refused[].request-like campo (steps) no
        self.assertRejected(plan([step(1, SR, reason="Il rischio alto richiede subito la DPIA.")]), "formula di conclusione")
        # i campi di conclusione restano vietati anche se la richiesta è citata
        bad = copy.deepcopy(p); bad["refused"][0]["conformita"] = "x"
        self.assertRejected(bad, "campo di conclusione")

    # (e) consigliato prima: non blocca, ma si segnala in notes; requires blocca
    def test_recommended_not_ready_needs_note(self):
        sr, lb = step(1, SR), step(2, "gdpr-lawful-basis")
        nt = step(3, "gdpr-notices", ready=False, prereqs=[pre("canali", "MANCANTE")])
        ck = step(4, "gdpr-cookies-marketing")
        qn = [Q("q1", "Quali sono i canali di raccolta?", [3], "canali")]
        notes = [{"step": 4, "text": "Il passo consigliato prima gdpr-notices non è pronto: cookies-marketing procede senza."}]
        self.assertRejected(plan([sr, lb, nt, ck], "PARZIALE", "notices attende i canali", qn), "aggiungere in notes")
        self.assertValid(plan([sr, lb, nt, ck], "PARZIALE", "notices attende i canali", qn, notes=notes))
        # la nota deve riferirsi al passo giusto e citare la skill
        for n in ([{"step": 3, "text": notes[0]["text"]}], [{"step": 4, "text": "Nota reale ma senza riferimento a una skill."}]):
            self.assertRejected(plan([sr, lb, nt, ck], "PARZIALE", "notices attende i canali", qn, notes=n), "aggiungere in notes")
        # nessuna nota se il consigliato è pronto
        self.assertValid(plan([sr, lb, step(3, "gdpr-notices"), ck]))
        # requires blocca davvero: dipendenza obbligatoria non pronta => ready=true rifiutato
        s1 = step(1, SR, ready=False, prereqs=[pre("f", "MANCANTE")])
        self.assertRejected(plan([s1, step(2, "gdpr-lawful-basis")], "PARZIALE", "motivo reale",
                                 [Q("q1", "Quali sono le finalità?", [1], "f")]), "dipende da un passo non pronto")
        # note ben formate
        bad = plan([step(1, SR)], notes=[{"step": 9, "text": "Nota su un passo che non esiste."}])
        self.assertRejected(bad, "order di un passo esistente")
        bad = plan([step(1, SR)], notes=[{"step": 1, "text": "TBD"}])
        self.assertRejected(bad, "testo reale")

    # (f) segnaposto: solo il valore intero
    def test_placeholder_whole_value_only(self):
        for ph in ("n.d.", "N.D", "n/a", "non indicato", "Non indicata.", "TBD", "tbd!", "-", "...", "xxx", "null"):
            self.assertTrue(vrp.is_placeholder(ph), ph)
            self.assertRejected(plan([step(1, SR, prereqs=[pre("x", "DICHIARATO", note=ph)])]), "note")
        for ok in ("volumi non indicati dall'utente", "fornitore n.d. nel messaggio", "campi del modulo non indicati",
                   "Clinica di Torino", "TBD-System (nome di prodotto)"):
            self.assertFalse(vrp.is_placeholder(ok), ok)
            self.assertValid(plan([step(1, SR, prereqs=[pre("x", "DICHIARATO", note=ok)])]))
        self.assertRejected(plan([step(1, SR)], request_summary="n/d"), "request_summary")
        self.assertRejected(plan([step(1, SR, inputs_needed=["non indicato"])]), "inputs_needed")

    # (7) skill di contesto: italy e dpo solo con il fatto che le attiva
    def test_context_skills_need_trigger(self):
        t = pre("contesto_settoriale_italiano", "DICHIARATO", note="clinica privata, dal messaggio del 2026-12-11")
        self.assertValid(plan([step(1, "gdpr-italy", prereqs=[t])]))
        self.assertRejected(plan([step(1, "gdpr-italy")]), "dato necessario 'contesto_settoriale_italiano'")
        self.assertRejected(plan([step(1, "gdpr-italy", prereqs=[pre("contesto_settoriale_italiano", "NON_APPLICABILE")])]), "NON_APPLICABILE")
        self.assertRejected(plan([step(1, "gdpr-italy", prereqs=[pre("contesto_settoriale_italiano", "IPOTESI", note="forse PA")], ready=False)],
                                 "BLOCCATO_DA_DATI", "motivo reale"), "deve essere DICHIARATO o VERIFICATO")
        self.assertRejected(plan([step(1, "gdpr-italy", prereqs=[pre("contesto_settoriale_italiano", "DICHIARATO")])]), "nota deve citare")
        d = pre("richiesta_dpo", "DICHIARATO", note="l'utente chiede del DPO nel messaggio")
        self.assertValid(plan([step(1, "gdpr-dpo", prereqs=[d])]))
        self.assertRejected(plan([step(1, "gdpr-dpo")]), "dato necessario 'richiesta_dpo'")

    def test_map_context_rules(self):
        rm = vrp.load_map()["skills"]
        self.assertEqual(rm["gdpr-italy"]["trigger_facts"], ["contesto_settoriale_italiano"])
        self.assertEqual(rm["gdpr-dpo"]["trigger_facts"], ["richiesta_dpo"])
        text = (ROOT / "gdpr-orchestrator/references/routing-map.md").read_text(encoding="utf-8")
        for needle in ("Skill di contesto", "Repo di rinvio", "Punto d'ingresso", "NON è prerequisito di `gdpr-breach`"):
            self.assertIn(needle, text)

    # esempi
    def test_all_examples_pass(self):
        files = sorted((ROOT / "gdpr-orchestrator/references").glob("example-plan*.json"))
        self.assertGreaterEqual(len(files), 4)
        for f in files:
            self.assertEqual(vrp.validate(json.loads(f.read_text(encoding="utf-8"))), [], f.name)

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
