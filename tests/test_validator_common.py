import importlib.util, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vc", ROOT / "scripts" / "validator_common.py")
vc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vc)

STATUSES_ALL = set(vc.STATUSES)


def meta(**kw):
    o = {"status": "DA_CONFERMARE", "note": "data della versione nota solo come mese", "examined": True,
         "source_ref": "politica di sicurezza, versione 2", "data_fonte": "2026-06", "fonti": []}
    o.update(kw)
    return o


def meta_errs(o):
    errs = []
    vc.check_meta(o, "dato", errs, STATUSES_ALL, False, value_needs_value=False)
    return errs


class PersonalData(unittest.TestCase):
    def forbidden(self, text):
        return vc.check_forbidden({"descrizione": text})

    def test_company_and_technical_identifiers_are_accepted(self):
        for t in ("Calorneta Energia S.p.A. con sede a Bergamo", "ticket INC-3381 aperto alle 22:58",
                  "intervallo 203.0.113.0/24 e gateway GW-04", "rilevato il 2026-12-02T06:45", "il responsabile IT dell'azienda",
                  "ricevuta del 25/11/2026"):
            self.assertEqual(self.forbidden(t), [], t)

    def test_natural_person_data_is_rejected(self):
        for t, what in (("scrivere a mario.rossi@azienda.example", "indirizzo email"),
                        ("telefono 333 1234567", "numero di telefono"),
                        ("recapito +39 06 12345678", "numero di telefono"),
                        ("fisso 06 1234567", "numero di telefono"),
                        ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            e = self.forbidden(t)
            self.assertTrue(any(what in x for x in e), (t, e))

    def test_quoted_request_is_checked_too(self):
        e = vc.check_forbidden({"request_summary": "il dott. Rossi (rossi@example.org) chiede la scheda"})
        self.assertTrue(any("indirizzo email" in x for x in e), e)


class SourceDate(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(vc.source_date_kind("2026-06-14"), "full")
        self.assertEqual(vc.source_date_kind("2026-06-14T10:30"), "full")
        self.assertEqual(vc.source_date_kind("2026-06"), "partial")
        self.assertEqual(vc.source_date_kind("2026"), "partial")
        for bad in ("giugno 2026", "2026-13", "2026-06-31", "14/06/2026", ""):
            self.assertIsNone(vc.source_date_kind(bad), bad)

    def test_partial_date_allows_examined_da_confermare(self):
        self.assertEqual(meta_errs(meta()), [])
        self.assertEqual(meta_errs(meta(data_fonte="2026")), [])

    def test_partial_date_rejects_verificato(self):
        e = meta_errs(meta(status="VERIFICATO", note=None))
        self.assertTrue(any("data completa" in x for x in e), e)

    def test_complete_date_allows_verificato(self):
        self.assertEqual(meta_errs(meta(status="VERIFICATO", note=None, data_fonte="2026-06-14")), [])

    def test_invalid_date_rejected(self):
        e = meta_errs(meta(data_fonte="giugno 2026"))
        self.assertTrue(any("data_fonte" in x for x in e), e)

    def test_undated_examined_document_is_at_most_da_confermare(self):
        # Tema 3 (prova cieca 2026-12-12): documento esaminato senza data: data_fonte null, al massimo DA_CONFERMARE con nota.
        self.assertEqual(meta_errs(meta(data_fonte=None, note="pagine incollate senza data del documento")), [])
        self.assertEqual(meta_errs(meta(status="NON_VERIFICABILE", data_fonte=None, note="pagine incollate senza data")), [])
        e = meta_errs(meta(status="VERIFICATO", note=None, data_fonte=None))
        self.assertTrue(any("richiede source_ref e data_fonte" in x for x in e), e)
        e = meta_errs(meta(data_fonte=None, note=None))
        self.assertTrue(any("richiede una nota" in x for x in e), e)
        e = meta_errs(meta(data_fonte=None, source_ref=None, note="senza data"))
        self.assertTrue(any("richiede source_ref" in x for x in e), e)

    def test_partial_date_without_note_rejected(self):
        e = meta_errs(meta(note=None))
        self.assertTrue(any("richiede una nota" in x for x in e), e)


class IndexOnly(unittest.TestCase):
    def test_verificato_on_index_only_rejected(self):
        for field, text in (("note", "esaminate solo intestazione e indice incollati dall'utente"),
                            ("note", "visto soltanto il sommario"),
                            ("source_ref", "POL-SIC-01 rev. 3, indice, sezione sulla crittografia"),
                            ("note", "limitato all'intestazione del documento")):
            o = meta(status="VERIFICATO", note=None, data_fonte="2026-03-14"); o[field] = text
            e = meta_errs(o)
            self.assertTrue(any("intestazione, indice o sommario" in x for x in e), (text, e))

    def test_verificato_on_read_text_accepted(self):
        o = meta(status="VERIFICATO", note="estratto incollato: vale per il paragrafo riportato", data_fonte="2026-03-14",
                 source_ref="Procedura accessi ICT v1.4, par. 5.2")
        self.assertEqual(meta_errs(o), [])

    def test_da_confermare_may_mention_index(self):
        self.assertEqual(meta_errs(meta(note="incollati solo intestazione e indice: contenuto non esaminato", data_fonte="2026-03-14")), [])

    def test_data_fonte_equal_to_message_date_rejected(self):
        o = meta(status="VERIFICATO", note=None, data_fonte="2026-12-11",
                 source_ref="estratto del registro incollato nel messaggio del 2026-12-11")
        e = meta_errs(o)
        self.assertTrue(any("data del messaggio" in x for x in e), e)
        o["data_fonte"] = "2026-11-21"
        self.assertEqual(meta_errs(o), [])

    def test_document_date_cited_in_source_ref_is_allowed(self):
        """La data del documento citata per identificarlo è ammessa; quella del messaggio no."""
        for ref in ("registro eventi incollato nel messaggio, stampato il 2026-12-09",
                    "istruzioni, versione 2 del 2026-12-09, testo incollato nel messaggio",
                    "visura aggiornata al 09/12/2026, incollata", "registro eventi del 2026-12-09 (righe 1-7)",
                    "messaggio dell'utente, registro eventi del 9 dicembre 2026"):
            o = meta(status="VERIFICATO", note=None, data_fonte="2026-12-09", source_ref=ref)
            self.assertEqual(meta_errs(o), [], ref)
        for ref in ("registro incollato nel messaggio del 2026-12-09", "estratto incollato il 09/12/2026",
                    "chat del 9 dicembre 2026", "messaggio 2026-12-09"):
            o = meta(status="VERIFICATO", note=None, data_fonte="2026-12-09", source_ref=ref)
            self.assertTrue(any("data del messaggio" in x for x in meta_errs(o)), ref)
        # la stessa data come data del messaggio e del documento: ammessa (il documento è datato quel giorno)
        o = meta(status="VERIFICATO", note=None, data_fonte="2026-12-09",
                 source_ref="registro stampato il 2026-12-09 e incollato nel messaggio del 2026-12-09")
        self.assertEqual(meta_errs(o), [])
        # la data del messaggio diversa dalla data_fonte non crea problemi
        o = meta(status="VERIFICATO", note=None, data_fonte="2026-12-09", source_ref="registro stampato il 2026-12-09, messaggio del 2026-12-11")
        self.assertEqual(meta_errs(o), [])

    def test_partial_date_da_confermare_note_only(self):
        """Una data parziale incerta non va in un campo data: la nota la riporta in parole, il campo resta null."""
        self.assertEqual(vc.check_forbidden({"note": "l'utente dice «a dicembre 2026», senza giorno"}), [])
        errs = []
        vc.check_meta(meta(status="DA_CONFERMARE", note="mese noto, giorno ignoto"), "evento", errs, STATUSES_ALL, True,
                      value_needs_value=True, null_hint=" (suggerimento)")
        self.assertTrue(any("DA_CONFERMARE richiede dato null" in x and "(suggerimento)" in x for x in errs), errs)


class AdviceAndNorms(unittest.TestCase):
    def test_advice_nouns_allowed_in_refusal_texts_only(self):
        ok = {"not_covered": [{"topic": "consiglio su un prodotto", "reason": "richiesta di una raccomandazione su un software"}],
              "refused": [{"request": "consigliami un SIEM", "reason": "la skill non risponde alla richiesta di un consiglio d'acquisto"}]}
        self.assertEqual(vc.check_forbidden(ok), [])
        for bad in ("si consiglia di usare un prodotto", "ti consiglio un prodotto", "consigliamo la soluzione X", "raccomando l'uso di un software",
                    "Consiglio un prodotto per l'autenticazione"):
            e = vc.check_forbidden({"refused": [{"request": "chiede un prodotto", "reason": bad}]})
            self.assertTrue(any("formula di conclusione" in x for x in e), (bad, e))
        e = vc.check_forbidden({"note": "consiglio su un prodotto"})
        self.assertTrue(any("formula di conclusione" in x for x in e), e)

    def test_article_and_paragraph_only_in_source_fields(self):
        self.assertEqual(vc.check_forbidden({"source_ref": "statuto, art. 3", "riferimento_fonte": "paragrafo 4.2"}), [])
        for key in ("note", "descrizione"):
            for t in ("letto all'art. 3", "estratto del paragrafo 4.2"):
                e = vc.check_forbidden({key: t})
                self.assertTrue(any("norma, articolo o allegato citato fuori" in x and "paragrafo 4.2" in x for x in e), (key, t, e))
        self.assertEqual(vc.check_forbidden({"note": "estratto incollato sul controllo degli accessi"}), [])


class StateNames(unittest.TestCase):
    TEXT = [("fonte 2: descrizione", "atto di recepimento in versione vigente su Normattiva")]

    def test_italy_may_name_italian_sources(self):
        for v in ("Italia", "italia", "Italy", "Italia (sede di Roma)"):
            errs = []; vc.check_state_names(v, self.TEXT, errs); self.assertEqual(errs, [], v)

    def test_other_or_unknown_state_must_not_name_them(self):
        for v in ("Spagna", None):
            errs = []; vc.check_state_names(v, self.TEXT, errs)
            self.assertTrue(any("Normattiva" in x for x in errs), (v, errs))
        errs = []; vc.check_state_names("Spagna", [("f", "atto di recepimento dello Stato dichiarato, sul sito istituzionale")], errs)
        self.assertEqual(errs, [])


class QuestionPriority(unittest.TestCase):
    def run_q(self, qs, stato="MANCANTE"):
        errs = []
        vc.check_questions(qs, {"stato_membro": stato, "settore": "MANCANTE", "dimensione": "MANCANTE"},
                           ["stato_membro", "settore", "dimensione"], errs)
        return errs

    def q(self, i, res):
        return {"id": i, "text": f"Domanda numero {i} sul dato richiesto?", "resolves": res}

    def test_state_first_is_accepted(self):
        self.assertEqual(self.run_q([self.q("q1", "stato_membro"), self.q("q2", "settore"), self.q("q3", "dimensione")]), [])

    def test_state_not_first_is_rejected(self):
        e = self.run_q([self.q("q1", "settore"), self.q("q2", "stato_membro"), self.q("q3", "dimensione")])
        self.assertTrue(any("la prima domanda deve riguardarlo" in x for x in e), e)

    def test_state_open_but_not_asked_is_rejected(self):
        e = self.run_q([self.q("q1", "settore"), self.q("q2", "dimensione")])
        self.assertTrue(any("prima domanda" in x or "dati essenziali aperti" in x for x in e), e)

    def test_resolves_only_open_data(self):
        def run(res, status):
            errs = []
            vc.check_questions([self.q("q1", res)], {"stato_membro": "DICHIARATO", "f1": status, "f2": "DICHIARATO"}, [], errs)
            return errs
        for st in ("MANCANTE", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI"):
            self.assertEqual(run("f1", st), [], st)
        e = run("f1", "PROPOSTA")
        self.assertTrue(any("ha stato PROPOSTA" in x and "fonte PROPOSTA" in x for x in e), e)
        for st in ("VERIFICATO", "DICHIARATO", "NON_APPLICABILE"):
            self.assertTrue(any("la domanda deve riguardare un dato" in x for x in run("f1", st)), st)
        e = run("zz", "MANCANTE")
        self.assertTrue(any("resolves deve essere l'id di un dato" in x and "dati aperti ammessi: f1" in x for x in e), e)

    def test_requests_for_documents_and_sources(self):
        doc = {"fonti_da_consultare": [{"id": "f1", "status": "PROPOSTA"}, {"id": "f2", "status": "VERIFICATO"}],
               "documenti": [{"id": "d1", "fornito": False, "status": "DICHIARATO"}, {"id": "d2", "fornito": True, "status": "VERIFICATO"},
                             {"id": "d3", "fornito": False, "status": "PROPOSTA"}],
               "conflitti": [{"id": "c1", "status": "CONFLITTO_FONTI"}]}
        self.assertEqual(vc.requestable_ids(doc), {"f1", "d1"})
        t = {"stato_membro": "DICHIARATO", "f1": "PROPOSTA", "f2": "VERIFICATO", "d1": "DICHIARATO", "d2": "VERIFICATO",
             "d3": "PROPOSTA", "c1": "CONFLITTO_FONTI", "settore": "MANCANTE"}
        def run(res, essentials=()):
            errs = []
            vc.check_questions([self.q(f"q{i}", r) for i, r in enumerate(res)], t, list(essentials), errs, doc=doc)
            return errs
        self.assertEqual(run(["f1", "d1", "c1"]), [])                   # fonte PROPOSTA, documento non fornito, conflitto: ammessi
        self.assertTrue(any("ha stato PROPOSTA" in x for x in run(["d3"])))  # voce proposta dalla skill: rifiutata
        self.assertTrue(any("ha stato VERIFICATO" in x for x in run(["d2"])))
        self.assertTrue(any("ha stato VERIFICATO" in x for x in run(["f2"])))
        self.assertEqual(run(["settore", "d1"], ["settore"]), [])       # prima l'essenziale aperto, poi la richiesta
        self.assertTrue(any("priorità ai dati essenziali" in x for x in run(["d1", "settore"], ["settore"])))
        self.assertTrue(any("massimo 3" in x for x in run(["f1", "d1", "c1", "settore"])))
        errs = []; vc.check_questions([self.q("q1", "f1")], t, [], errs)  # senza scheda: fonte PROPOSTA non richiedibile
        self.assertTrue(any("ha stato PROPOSTA" in x for x in errs), errs)

    def test_question_cap_and_floor(self):
        t = {"stato_membro": "DICHIARATO", "a": "MANCANTE", "b": "MANCANTE", "c": "MANCANTE", "d": "MANCANTE"}
        def run(res, essentials):
            errs = []
            vc.check_questions([self.q(f"q{i}", r) for i, r in enumerate(res)], t, essentials, errs)
            return errs
        self.assertEqual(run(["a", "b", "c"], ["a", "b", "c", "d"]), [])            # 4 aperti: bastano 3
        self.assertTrue(any("almeno 3 domande" in x for x in run(["a", "b"], ["a", "b", "c", "d"])))
        self.assertTrue(any("massimo 3" in x for x in run(["a", "b", "c", "d"], ["a", "b", "c", "d"])))
        self.assertEqual(run(["a", "b"], ["a", "b"]), [])                           # 2 aperti: bastano 2
        self.assertEqual(run([], []), [])                                           # nessun essenziale aperto: nessuna domanda obbligatoria

    def test_question_on_an_item_counts_for_its_essential(self):
        t = {"stato_membro": "DICHIARATO", "cronologia": "MANCANTE", "e1": "DA_CONFERMARE", "significativita": "MANCANTE"}
        qs = [self.q("q1", "e1"), self.q("q2", "significativita")]
        errs = []; vc.check_questions(qs, t, ["cronologia", "significativita"], errs)
        self.assertTrue(any("almeno 2 domande" in x for x in errs), errs)      # senza alias l'id dell'evento non conta
        errs = []; vc.check_questions(qs, t, ["cronologia", "significativita"], errs, aliases={"e1": "cronologia"})
        self.assertEqual(errs, [])
        errs = []; vc.check_questions([qs[1]], t, ["cronologia", "significativita"], errs, aliases={"e1": "cronologia"})
        self.assertTrue(any("almeno 2 domande" in x for x in errs), errs)

    def test_state_known_no_priority(self):
        self.assertEqual(self.run_q([self.q("q1", "settore"), self.q("q2", "dimensione")], stato="DICHIARATO"), [])


class Copertura(unittest.TestCase):
    def doc(self, **kw):
        d = {"descrizione": "informativa del sito", "fornito": True, "copertura": "integrale", "status": "VERIFICATO",
             "examined": True, "note": None}
        d.update(kw)
        return d

    def errs(self, d, **kw):
        errs = []; vc.check_copertura([d], errs, "documento", **kw)
        return errs

    def test_integrale_verificato_ammesso(self):
        self.assertEqual(self.errs(self.doc()), [])

    def test_copertura_non_ammessa_o_mancante(self):
        self.assertTrue(any("non ammessa" in x for x in self.errs(self.doc(copertura="parziale"))))
        self.assertTrue(any("copertura richiesta" in x for x in self.errs(self.doc(copertura=None))))
        self.assertTrue(any("solo per un documento fornito" in x for x in self.errs(self.doc(fornito=False))))
        self.assertEqual(self.errs(self.doc(fornito=False, copertura=None, examined=False, status="DICHIARATO")), [])

    def test_estratto_e_solo_indice(self):
        self.assertTrue(any("testo integrale" in x for x in self.errs(self.doc(copertura="estratto"))))
        self.assertEqual(self.errs(self.doc(copertura="estratto", status="DA_CONFERMARE")), [])
        self.assertTrue(any("nota" in x for x in self.errs(self.doc(copertura="estratto"), estratto_verificato=True)))
        self.assertEqual(self.errs(self.doc(copertura="estratto", note="estratto sulla sezione dei destinatari"), estratto_verificato=True), [])
        self.assertTrue(any("solo_indice" in x for x in self.errs(self.doc(copertura="solo_indice"))))
        self.assertEqual(self.errs(self.doc(copertura="solo_indice", status="DA_CONFERMARE")), [])

    def test_voce_senza_chiave_copertura_ignorata(self):
        errs = []; vc.check_copertura([{"status": "VERIFICATO"}], errs, "documento")
        self.assertEqual(errs, [])


class Riscontri(unittest.TestCase):
    def doc(self, cop="integrale", dst="VERIFICATO", forn=True, **ris):
        r = {"elemento_id": "e1", "presente": True, "status": "VERIFICATO", "note": None, "examined": True,
             "source_ref": "sezione del testo (esempio)", "data_fonte": "2026-12-01", "fonti": []}
        r.update(ris)
        return {"id": "d1", "status": dst, "fornito": forn, "copertura": cop, "examined": forn and dst == "VERIFICATO",
                "data_fonte": "2026-12-01", "riscontri": [r], "lacune": []}

    def run_r(self, d, **kw):
        errs = []; out = vc.check_riscontri([d], {"e1"}, errs, "atto", **kw)
        return errs, out

    def test_integrale_verificato(self):
        errs, out = self.run_r(self.doc())
        self.assertEqual((errs, out), ([], {"d1.e1": "VERIFICATO"}))

    def test_estratto_non_regge_verificato_di_default(self):
        errs, _ = self.run_r(self.doc(cop="estratto"))
        self.assertTrue(any("testo integrale" in x for x in errs), errs)

    def test_estratto_regge_solo_elemento_presente_se_ammesso(self):
        errs, _ = self.run_r(self.doc(cop="estratto"), estratto_presente_verificato=True)
        self.assertEqual(errs, [])
        d = self.doc(cop="estratto", presente=False); d["lacune"] = ["e1"]
        errs, _ = self.run_r(d, estratto_presente_verificato=True)
        self.assertTrue(any("VERIFICATO richiede" in x for x in errs), errs)

    def test_solo_indice_o_documento_non_fornito(self):
        errs, _ = self.run_r(self.doc(cop="solo_indice", dst="DA_CONFERMARE"))
        self.assertTrue(any("VERIFICATO richiede" in x for x in errs), errs)
        errs, _ = self.run_r(self.doc(cop=None, dst="DICHIARATO", forn=False))
        self.assertTrue(any("VERIFICATO richiede" in x for x in errs), errs)

    def test_dichiarato_solo_per_documento_non_fornito(self):
        d = self.doc(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="messaggio del 2026-12-11")
        errs, _ = self.run_r(d)
        self.assertTrue(any("DICHIARATO solo per un documento non fornito" in x for x in errs), errs)
        d = self.doc(cop=None, dst="DICHIARATO", forn=False, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None,
                     note="messaggio del 2026-12-11")
        d["lacune"] = ["e1"]   # tema 5 (prova cieca 2026-12-12): un riscontro DICHIARATO senza testo esaminato resta una lacuna
        errs, _ = self.run_r(d)
        self.assertEqual(errs, [])
        d["lacune"] = []
        errs, _ = self.run_r(d)
        self.assertTrue(any("lacune non coerenti" in x for x in errs), errs)

    def test_lacune_coerenti(self):
        d = self.doc(); d["lacune"] = ["e1"]
        errs, _ = self.run_r(d)
        self.assertTrue(any("lacune non coerenti" in x for x in errs), errs)
        d = self.doc(presente=False); errs, _ = self.run_r(d)
        self.assertTrue(any("lacune non coerenti" in x for x in errs), errs)
        d["lacune"] = ["e1"]; errs, _ = self.run_r(d)
        self.assertEqual(errs, [])

    def test_elementi_attesi(self):
        by_id = {"f1": {"status": "VERIFICATO", "examined": True}}
        ok = {"id": "e1", "etichetta": "finalità del trattamento", "origine": "fonte", "fonte_id": "f1",
              "riferimento_fonte": "sezione sul contenuto (esempio)", "status": "VERIFICATO", "note": None}
        errs = []; vc.check_elementi_attesi([ok], by_id, errs)
        self.assertEqual(errs, [])
        errs = []; vc.check_elementi_attesi([{**ok, "status": "PROPOSTA"}], by_id, errs)
        self.assertTrue(errs)
        errs = []; vc.check_elementi_attesi([{**ok, "etichetta": "n.d."}], by_id, errs)
        self.assertTrue(any("etichetta reale" in x for x in errs), errs)
        errs = []; vc.check_elementi_attesi([{**ok, "origine": "proposto", "status": "PROPOSTA", "fonte_id": None, "riferimento_fonte": None}], by_id, errs)
        self.assertEqual(errs, [])

class CopreEDate(unittest.TestCase):
    def test_date_fact(self):
        base = {"value": "2026-03", "status": "DICHIARATO", "note": "dichiarato nel messaggio dell'utente del 2026-12-11",
                "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}
        for ok in ("2026", "2026-03", "2026-03-05", None):
            errs = []; vc.check_fact({**base, "value": ok, **({"status": "MANCANTE", "note": None} if ok is None else {})}, "f", errs, vc.FACT_STATUSES, date=True)
            self.assertEqual(errs, [], ok)
        for bad in ("marzo 2026", "l'anno scorso", "2026-13", "n.d.", "05/03/2026"):
            errs = []; vc.check_fact({**base, "value": bad}, "f", errs, vc.FACT_STATUSES, date=True)
            self.assertTrue(any("data reale" in x for x in errs), (bad, errs))

    def test_copre(self):
        docs = [{"id": "d1", "copre": ["a", "b"], "status": "VERIFICATO", "examined": True}]
        errs = []; out = vc.check_copre(docs, {"a", "b", "c"}, errs, "documento")
        self.assertEqual((errs, sorted(out)), ([], ["a", "b"]))
        for bad, frag in (([], "non può essere vuoto"), (["a", "a"], "duplicate"), (["z"], "non è un dato"), ("a", "elenco")):
            errs = []; vc.check_copre([{"id": "d1", "copre": bad}], {"a"}, errs, "documento")
            self.assertTrue(any(frag in x for x in errs), (bad, errs))

    def test_verified_covered(self):
        cover = {"a": [{"status": "VERIFICATO", "examined": True}], "b": [{"status": "DA_CONFERMARE", "examined": True}]}
        errs = []; vc.check_verified_covered({"a": "VERIFICATO", "b": "DICHIARATO", "c": "MANCANTE"}, cover, errs)
        self.assertEqual(errs, [])
        errs = []; vc.check_verified_covered({"b": "VERIFICATO", "c": "VERIFICATO"}, cover, errs)
        self.assertEqual(len(errs), 2)


if __name__ == "__main__":
    unittest.main()
