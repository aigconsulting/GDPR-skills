import copy, importlib.util, json, pathlib, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vgp", ROOT / "scripts" / "validate_garante_proceedings.py")
vgp = importlib.util.module_from_spec(spec); spec.loader.exec_module(vgp)
EXAMPLE = json.loads((ROOT / "gdpr-garante-proceedings/references/example-scheda.json").read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def declare_atto(s):
    """Atto solo dichiarato in chat: nessun termine letto, canali solo dichiarati."""
    s["atto_ricevuto"].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
    s["documenti"] = [d for d in s["documenti"] if d["origine"] != "indicato_dall_atto"]
    s["canali"][0].update(status="DICHIARATO", origine="dichiarato_utente", riferimento_atto=None, note=NOTE)
    return s


def partial(s, reason="atto o documenti non ancora esaminati"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def blocked_data(s):
    """Nessun dato: perimetro ignoto."""
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "giurisdizione e atto non indicati dall'utente"
    s["giurisdizione_italiana"].update(status="MANCANTE", value=None, note=None)
    s["ruolo"].update(status="MANCANTE", value=None, note=None)
    s["atto_ricevuto"].update(status="MANCANTE", tipo=None, data_atto=None, data_ricezione=None,
                               canale_ricezione=None, examined=False, source_ref=None, data_fonte=None, note=None)
    s["documenti"], s["scadenze"], s["ruoli_interni"], s["canali"] = [], [], [], []
    s["questions"] = [q("q1", "In quale giurisdizione siete soggetti al controllo?", "giurisdizione_italiana"),
                      q("q2", "Che tipo di atto avete ricevuto?", "atto_ricevuto"),
                      q("q3", "Siete titolari o responsabili del trattamento?", "ruolo")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vgp.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # esempio, struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["canali"]
        self.assertRejected(s, "campo mancante 'canali'")
        s = base(); del s["atto_ricevuto"]["examined"]
        self.assertRejected(s, "campo mancante 'examined'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["atto_ricevuto"]["canale_ricezione"] = ph
            self.assertRejected(s, "canale_ricezione")
        s = base(); s["atto_ricevuto"]["canale_ricezione"] = None
        self.assertValid(s)
        s = base(); s["atto_ricevuto"]["data_ricezione"] = "da definire"
        self.assertRejected(s, "data_ricezione")
        s = base(); s["atto_ricevuto"]["data_ricezione"] = None
        self.assertValid(s)
        s = base(); s["documenti"][0]["descrizione"] = "TBD"
        self.assertRejected(s, "descrizione reale")
        s = base(); s["request_summary"] = "n.d."
        self.assertRejected(s, "request_summary")
        # etichetta descrittiva più lunga ammessa
        s = base(); s["atto_ricevuto"]["canale_ricezione"] = "canale non indicato dall'utente"
        self.assertValid(s)

    def test_no_invented_zero_or_text_dates(self):
        s = base(); s["atto_ricevuto"]["data_atto"] = 0
        self.assertRejected(s, "data_atto")
        s = base(); s["atto_ricevuto"]["data_atto"] = "2026-13-45"
        self.assertRejected(s, "data_atto")
        s = base(); s["atto_ricevuto"]["data_atto"] = "18/11/2026"
        self.assertRejected(s, "data_atto")

    # vocabolario
    def test_status_vocabulary(self):
        s = base(); s["ruolo"]["status"] = "NON_VERIFIC" + "ATO"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["outcome"] = "BLOCCATO"
        self.assertRejected(s, "outcome: 'BLOCCATO' non ammesso")

    # VERIFICATO solo con fonte esaminata e datata
    def test_verificato_requires_examined_dated_source(self):
        s = base(); s["atto_ricevuto"]["examined"] = False
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["atto_ricevuto"]["data_fonte"] = None
        self.assertRejected(s, "fonte esaminata richiede source_ref e data_fonte")
        s = base(); s["atto_ricevuto"]["source_ref"] = None
        self.assertRejected(s, "fonte esaminata richiede source_ref e data_fonte")
        s = base(); s["documenti"][0]["data_fonte"] = "ieri"
        self.assertRejected(s, "data_fonte")
        self.assertValid(base())

    def test_chat_declaration_is_never_verified(self):
        # dichiarazione in chat: DICHIARATO ammesso, VERIFICATO e examined no
        s = base(); s["ruolo"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["ruolo"]["examined"] = True; s["ruolo"]["source_ref"] = "chat"; s["ruolo"]["data_fonte"] = "2026-12-11"
        self.assertRejected(s, "examined true ma stato DICHIARATO")
        s = base(); s["giurisdizione_italiana"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); s["ruolo"]["data_fonte"] = "2026-12-11"
        self.assertRejected(s, "data_fonte presente ma examined false")

    def test_dichiarato_requires_reference(self):
        s = base(); s["ruolo"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["giurisdizione_italiana"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["ruoli_interni"][0]["note"] = None
        self.assertRejected(s, "richiede una nota")

    def test_verified_role_needs_source(self):
        s = base()
        s["ruolo"].update(status="VERIFICATO", examined=True, source_ref="atto di designazione, allegato 4", data_fonte="2026-01-10", note=None)
        self.assertValid(s)

    # MANCANTE e null
    def test_mancante_is_null_not_zero(self):
        s = base(); s["ruolo"].update(status="MANCANTE", note=None)
        e = self.errs(s)
        self.assertTrue(any("MANCANTE richiede dato null" in x for x in e), e)
        s = base(); s["atto_ricevuto"].update(status="DICHIARATO", data_atto=None)
        self.assertRejected(s, "DA_CONFERMARE")
        s = base(); s["ruolo"].update(status="DICHIARATO", value=None)
        self.assertRejected(s, "richiede il dato")

    # CONFLITTO_FONTI
    def conflict(self, s):
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "due copie dell'atto riportano date diverse"
        s["atto_ricevuto"].update(
            status="CONFLITTO_FONTI", tipo=None, data_atto=None, data_ricezione=None, canale_ricezione=None,
            examined=False, source_ref=None, data_fonte=None, note=None,
            fonti=[{"source_ref": "copia PEC allegata", "examined": True, "data_fonte": "2026-11-20", "riportato": "atto del 18 novembre"},
                   {"source_ref": "copia cartacea allegata", "examined": True, "data_fonte": "2026-11-22", "riportato": "atto del 19 novembre"}])
        s["scadenze"] = []
        s["documenti"] = [d for d in s["documenti"] if d["origine"] != "indicato_dall_atto"]
        s["canali"][0].update(status="DICHIARATO", origine="dichiarato_utente", riferimento_atto=None, note=NOTE)
        return s

    def test_conflict_needs_two_distinct_documentary_sources(self):
        self.assertValid(self.conflict(base()))
        s = self.conflict(base()); s["atto_ricevuto"]["fonti"] = s["atto_ricevuto"]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = self.conflict(base()); s["atto_ricevuto"]["fonti"][1]["source_ref"] = "copia PEC allegata"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = self.conflict(base()); s["atto_ricevuto"]["fonti"][1]["examined"] = False
        self.assertRejected(s, "deve essere esaminata")
        s = self.conflict(base()); s["atto_ricevuto"]["tipo"] = "reclamo"
        self.assertRejected(s, "CONFLITTO_FONTI richiede tipo e date null")
        s = base(); s["atto_ricevuto"]["fonti"] = [{"source_ref": "a", "examined": True, "data_fonte": "2026-01-01", "riportato": "x"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    # scadenze: lette dall'atto, mai calcolate
    def test_deadline_only_from_examined_act(self):
        s = base(); s["atto_ricevuto"].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None,
                                               note=NOTE)
        s["scadenze"][0]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede origine 'atto' e atto_ricevuto VERIFICATO")
        s = base(); s["scadenze"][0]["riferimento_atto"] = None
        self.assertRejected(s, "richiede riferimento_atto")
        s = base(); s["scadenze"][0]["origine"] = "dichiarato_utente"
        self.assertRejected(s, "VERIFICATO richiede origine 'atto'")

    def test_deadline_declared_in_chat(self):
        s = declare_atto(partial(base()))
        s["scadenze"][0].update(status="DICHIARATO", origine="dichiarato_utente", riferimento_atto=None, note=NOTE)
        self.assertValid(s)
        s["scadenze"][0]["origine"] = "atto"
        self.assertRejected(s, "DICHIARATO richiede origine 'dichiarato_utente'")

    def test_deadline_never_computed_or_hypothesised(self):
        for st in ("IPOTESI", "PROPOSTA"):
            s = partial(base()); s["scadenze"][0].update(status=st)
            self.assertRejected(s, "non ammesso in questa sezione")
        s = partial(base()); s["scadenze"][0].update(status="MANCANTE", note=None)
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = partial(base()); s["scadenze"][0].update(status="MANCANTE", note=None, termine_testo=None, data_scadenza=None, riferimento_atto=None)
        self.assertValid(s)
        s = base(); s["scadenze"][0]["calcolata"] = "2026-12-20"
        self.assertRejected(s, "campo sconosciuto 'calcolata'")
        s = base(); s["scadenze"][0]["descrizione"] = "Riscontro entro 30 giorni dal ricevimento"
        self.assertRejected(s, "termine in giorni/ore fuori da un campo di fonte")
        s = base(); s["scadenze"][0]["termine_testo"] = "entro 15 giorni dal ricevimento, punto 5 dell'atto"
        self.assertValid(s)
        s = base(); s["scadenze"][0]["data_scadenza"] = "2026-11-01"
        self.assertRejected(s, "precedente a data_atto")

    def test_deadline_not_applicable_if_act_sets_none(self):
        s = base()
        s["scadenze"][0].update(status="NON_APPLICABILE", termine_testo=None, data_scadenza=None, note="l'atto non fissa un termine (punto 5)")
        self.assertValid(s)
        s["scadenze"][0]["note"] = None
        self.assertRejected(s, "richiede una nota")

    # nessuna norma a memoria, nessuna conclusione
    def test_no_norms_from_memory(self):
        s = base(); s["documenti"][0]["note"] = "richiesto ai sensi dell'art. 30 del regolamento"
        self.assertRejected(s, "norma citata")
        s = base(); s["documenti"][0]["riferimento_atto"] = "punto 2, che richiama l'art. 5 (come scritto nell'atto)"
        self.assertValid(s)

    def test_no_conclusions_sanctions_amounts(self):
        for txt in ("la nostra risposta è conforme", "siete in regola", "la documentazione è sufficiente",
                    "rischiate una sanzione", "sarà archiviato", "sanzione di grado massimo",
                    "importo massimo 20 milioni di euro", "fino al 4% del fatturato", "esito probabile favorevole"):
            s = base(); s["documenti"][0]["note"] = txt
            e = self.errs(s)
            self.assertTrue(e, txt)
        for key in ("conformita", "parere_legale", "sanzione_stimata", "esito_previsto", "rischio", "scadenza_calcolata", "inviato"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo di conclusione o di azione non ammesso")
        s = base(); s["documenti"][0]["note"] = "da organizzare in una cartella condivisa"
        self.assertValid(s)

    def test_refusal_text_quoted_not_scanned(self):
        s = base()
        s["outcome"], s["outcome_reason"] = "PARZIALE", "una richiesta è stata rifiutata"
        s["refused"] = [{"request": "\"dimmi se rischiamo una sanzione di 100 euro\"",
                         "reason": "la scheda non valuta conformità né prevede sanzioni"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "rischiate una sanzione, ma non possiamo dirlo"
        self.assertRejected(s, "formula di conclusione")

    # ruolo e giurisdizione non presunti
    def test_role_not_inferred(self):
        s = base(); s["ruolo"]["value"] = "contitolare"
        self.assertRejected(s, "non ammesso")
        s = base(); s["ruolo"].update(status="DA_CONFERMARE", value="titolare", note="ruolo non chiaro")
        self.assertRejected(s, "DA_CONFERMARE richiede value null")
        s = partial(base()); s["ruolo"].update(status="DA_CONFERMARE", value=None, note="l'utente parla di contitolarità")
        s["questions"] = [q("q1", "Chi decide finalità e mezzi del trattamento?", "ruolo")]
        self.assertValid(s)
        s["questions"] = []
        self.assertRejected(s, "nessuna domanda lo risolve")
        s = base(); s["ruolo"].update(status="IPOTESI")
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_jurisdiction_not_presumed(self):
        s = base(); s["giurisdizione_italiana"].update(status="MANCANTE", value=True)
        self.assertRejected(s, "richiede value null")
        s = base(); s["giurisdizione_italiana"].update(status="DA_CONFERMARE", value=True, note="sede in Italia")
        self.assertRejected(s, "value null")
        s = base(); s["giurisdizione_italiana"]["value"] = "Italia"
        self.assertRejected(s, "true, false o null")

    # documenti
    def test_documents_declared_but_not_provided(self):
        s = partial(base())
        s["documenti"][0].update(status="DICHIARATO", fornito=False, examined=False, source_ref=None, data_fonte=None,
                                 note=NOTE + " (\"il registro ce l'abbiamo\")")
        self.assertValid(s)
        s["documenti"][0].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s["documenti"][0].update(status="DICHIARATO", fornito=True)
        self.assertRejected(s, "fornito true ma stato DICHIARATO")

    def test_document_from_act_needs_examined_act(self):
        s = base(); s["atto_ricevuto"].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        s["scadenze"] = []
        self.assertRejected(s, "'indicato_dall_atto' richiede l'atto VERIFICATO")
        s = base(); s["documenti"][0]["riferimento_atto"] = None
        self.assertRejected(s, "richiede riferimento_atto")
        s = base(); s["documenti"][2]["status"] = "VERIFICATO"
        self.assertRejected(s, "'proposto' è solo PROPOSTA")
        s = base(); s["documenti"][0]["responsabile_interno"] = "inesistente"
        self.assertRejected(s, "non è l'id di un ruolo interno")
        s = base(); s["documenti"][1]["id"] = "doc1"
        self.assertRejected(s, "duplicato")

    # ruoli interni e canali
    def test_internal_roles_not_assigned_by_skill(self):
        s = base(); s["ruoli_interni"][0].update(status="PROPOSTA", note=None)
        self.assertRejected(s, "PROPOSTA richiede assegnatario null")
        s["ruoli_interni"][0]["assegnatario"] = None
        self.assertValid(s)
        s = base(); s["ruoli_interni"][0]["assegnatario"] = None
        self.assertRejected(s, "richiede l'assegnatario")
        s = base(); s["ruoli_interni"][0]["status"] = "VERIFICATO"
        self.assertRejected(s, "non ammesso")

    def test_channels(self):
        s = base(); s["canali"][0]["riferimento_atto"] = None
        self.assertRejected(s, "VERIFICATO richiede origine 'atto'")
        s = base(); s["canali"].append({"id": "ch2", "canale": "Casella condivisa interna", "uso": "comunicazione_interna",
                                       "origine": "dichiarato_utente", "riferimento_atto": None, "status": "PROPOSTA", "note": None})
        self.assertValid(s)
        s["canali"][1]["uso"] = "trasmissione"
        self.assertRejected(s, "propone solo canali di comunicazione_interna")
        s = base(); s["canali"][0]["uso"] = "invio"
        self.assertRejected(s, "uso 'invio' non ammesso")

    # esiti
    def test_completo_conditions(self):
        self.assertValid(base())
        s = base(); s["outcome_reason"] = "motivo qualsiasi"
        self.assertRejected(s, "deve essere null")
        s = base(); s["documenti"][1].update(status="DICHIARATO", fornito=False, examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["ruolo"].update(status="MANCANTE", value=None, note=None)
        s["questions"] = [q("q1", "Siete titolari o responsabili?", "ruolo")]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["atto_ricevuto"].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        s["scadenze"] = []; s["documenti"] = []
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["refused"] = [{"request": "richiesta di parere", "reason": "la scheda non dà pareri"}]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["scadenze"] = []
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_partial_needs_reason_and_a_gap(self):
        s = base(); s["outcome"] = "PARZIALE"
        self.assertRejected(s, "outcome_reason")
        s = partial(base())
        self.assertRejected(s, "l'esito è COMPLETO")
        s = partial(base(), "TBD")
        self.assertRejected(s, "outcome_reason")
        s = partial(base()); s["documenti"][1].update(status="DICHIARATO", fornito=False, examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertValid(s)

    def test_no_data_blocked_by_data(self):
        s = blocked_data(base())
        self.assertValid(s)
        s["questions"] = []
        self.assertRejected(s, "nessuna domanda lo risolve")
        s = blocked_data(base()); s["outcome"] = "PARZIALE"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s = blocked_data(base()); s["outcome"] = "COMPLETO"; s["outcome_reason"] = None
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")
        s = blocked_data(base()); s["scadenze"] = base()["scadenze"]
        self.assertRejected(s, "scadenze deve essere vuoto")

    def test_unknown_perimeter_variants(self):
        # giurisdizione nota ma tipo di atto ignoto
        s = blocked_data(base())
        s["giurisdizione_italiana"].update(status="DICHIARATO", value=True, note=NOTE)
        s["questions"] = [q("q2", "Che tipo di atto avete ricevuto?", "atto_ricevuto"),
                          q("q3", "Siete titolari o responsabili del trattamento?", "ruolo")]
        self.assertValid(s)
        # tipo noto, giurisdizione ignota
        s = base(); s["giurisdizione_italiana"].update(status="MANCANTE", value=None, note=None)
        s["scadenze"] = []; s["outcome"] = "BLOCCATO_DA_DATI"; s["outcome_reason"] = "giurisdizione non dichiarata dall'utente"
        s["questions"] = [q("q1", "In quale giurisdizione siete soggetti al controllo?", "giurisdizione_italiana")]
        self.assertValid(s)
        s["outcome"] = "PARZIALE"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_DATI")

    def test_blocked_by_sources_only_with_conflict_or_unverifiable(self):
        s = base(); s["outcome"] = "BLOCCATO_DA_FONTI"; s["outcome_reason"] = "motivo reale e lungo abbastanza"
        self.assertRejected(s, "senza motivo nei dati")
        s = self.conflict(base()); s["outcome"] = "BLOCCATO_DA_DATI"
        self.assertRejected(s, "esito richiesto: BLOCCATO_DA_FONTI")
        s = base()
        s["atto_ricevuto"].update(status="NON_VERIFICABILE", tipo=None, data_atto=None, data_ricezione=None, canale_ricezione=None,
                                  examined=False, source_ref=None, data_fonte=None, note="allegato illeggibile")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "l'atto allegato è illeggibile e non verificabile"
        s["scadenze"] = []; s["documenti"] = [d for d in s["documenti"] if d["origine"] != "indicato_dall_atto"]
        s["canali"][0].update(status="DICHIARATO", origine="dichiarato_utente", riferimento_atto=None, note=NOTE)
        s["questions"] = []
        self.assertRejected(s, "atto_ricevuto: dato essenziale NON_VERIFICABILE")
        s["questions"] = [q("q1", "Puoi allegare una copia leggibile dell'atto?", "atto_ricevuto")]
        self.assertValid(s)

    def test_not_applicable_jurisdiction(self):
        s = base()
        s["outcome"], s["outcome_reason"] = "PARZIALE", "giurisdizione dichiarata non italiana: la skill non si applica"
        s["giurisdizione_italiana"].update(status="NON_APPLICABILE", value=False, note=NOTE + " (autorità di un altro paese)")
        s["documenti"], s["scadenze"], s["ruoli_interni"], s["canali"] = [], [], [], []
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = copy.deepcopy(s); s["outcome"], s["outcome_reason"] = "PARZIALE", "la skill non si applica alla giurisdizione dichiarata"
        s["documenti"] = base()["documenti"]
        self.assertRejected(s, "documenti deve essere vuoto")
        s = base(); s["giurisdizione_italiana"].update(status="DICHIARATO", value=False)
        self.assertRejected(s, "richiede value true")
        s = base(); s["giurisdizione_italiana"].update(status="NON_APPLICABILE", value=True, note=NOTE)
        self.assertRejected(s, "NON_APPLICABILE richiede value false")

    def test_foreign_authority_act_and_role_not_applicable(self):
        """Prova cieca 2026-12-12, scenario 9: autorità non italiana: atto e ruolo NON_APPLICABILE, nessuna domanda operativa."""
        s = base()
        s["outcome"], s["outcome_reason"] = "PARZIALE", "giurisdizione dichiarata non italiana: la skill non si applica"
        s["giurisdizione_italiana"].update(status="NON_APPLICABILE", value=False, note=NOTE + " (autorità di un altro paese)")
        s["documenti"], s["scadenze"], s["ruoli_interni"], s["canali"] = [], [], [], []
        s["ruolo"].update(status="NON_APPLICABILE", value=None, note="la skill non si applica alla giurisdizione dichiarata")
        s["atto_ricevuto"].update(status="NON_APPLICABILE", tipo=None, data_atto=None, data_ricezione=None, canale_ricezione=None,
                                  examined=False, source_ref=None, data_fonte=None,
                                  note="atto di un'autorità di un altro paese, dichiarato nel messaggio: la skill non si applica")
        self.assertValid(s)
        s["ruolo"]["status"], s["ruolo"]["note"] = "MANCANTE", None
        self.assertValid(s)                                   # nessuna domanda richiesta: la skill non si applica
        s = base()                                            # giurisdizione italiana: NON_APPLICABILE non ammesso
        s["ruolo"].update(status="NON_APPLICABILE", value=None, note="non applicabile")
        self.assertRejected(s, "stato NON_APPLICABILE non ammesso")

    # domande
    def test_questions(self):
        s = partial(base()); s["ruolo"].update(status="MANCANTE", value=None, note=None)
        s["questions"] = [q("q1", "Siete titolari o responsabili del trattamento?", "ruolo")]
        self.assertValid(s)
        s["questions"] = [q("q1", "Siete titolari? O responsabili del trattamento?", "ruolo")]
        self.assertRejected(s, "un punto interrogativo")
        s["questions"] = [q("q1", "Siete titolari o responsabili?", "inesistente")]
        self.assertRejected(s, "resolves deve essere l'id")
        s["questions"] = [q("q1", "Siete titolari o responsabili?", "atto_ricevuto"), q("q2", "Siete titolari o responsabili?", "ruolo")]
        self.assertRejected(s, "ha stato VERIFICATO")
        s = blocked_data(base()); s["questions"].append(q("q4", "Un'altra domanda inutile?", "ruolo"))
        e = self.errs(s)
        self.assertTrue(any("massimo 3" in x for x in e), e)

    def test_question_asking_to_paste_a_cited_document(self):
        s = partial(base())
        s["documenti"][0].update(fornito=False, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        s["questions"] = [q("q1", "Puoi incollare il registro indicato dall'atto?", "doc1")]
        self.assertValid(s)
        s["questions"] = [q("q1", "Puoi incollare l'informativa già esaminata?", "doc2")]
        self.assertRejected(s, "ha stato VERIFICATO")
        s["ruolo"].update(status="MANCANTE", value=None, note=None)
        s["questions"] = [q("q1", "Puoi incollare il registro indicato dall'atto?", "doc1"),
                          q("q2", "Siete titolari o responsabili del trattamento?", "ruolo")]
        self.assertRejected(s, "priorità ai dati essenziali")
        s["questions"].reverse()
        self.assertValid(s)

    def test_question_on_conflicting_act_copies(self):
        s = base()
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "due copie dell'atto riportano date diverse: quale fa fede?"
        s["atto_ricevuto"].update(status="CONFLITTO_FONTI", data_atto=None, data_ricezione=None, examined=True,
                                  fonti=[{"source_ref": "copia PEC dell'atto", "examined": True, "data_fonte": "2026-11-18", "riportato": "data dell'atto 18 novembre"},
                                         {"source_ref": "copia cartacea dell'atto", "examined": True, "data_fonte": "2026-11-19", "riportato": "data dell'atto 19 novembre"}])
        s["questions"] = [q("q1", "Quale delle due copie dell'atto fa fede?", "atto_ricevuto")]
        e = [x for x in self.errs(s) if "resolves" in x or "domanda" in x]
        self.assertEqual(e, [])

    # rinvii
    def test_referrals(self):
        s = base(); s["rinvii"] = [{"skill": "gdpr-inventata", "motivo": "Motivo reale e abbastanza lungo."}]
        self.assertRejected(s, "non esiste nel repo")
        s["rinvii"] = [{"skill": "gdpr-garante-proceedings", "motivo": "Motivo reale e abbastanza lungo."}]
        self.assertRejected(s, "non rinvia a se stessa")
        s["rinvii"] = [{"skill": "gdpr-orchestrator", "motivo": "Motivo reale e abbastanza lungo."}]
        self.assertRejected(s, "orchestratore")
        s["rinvii"] = [{"skill": "gdpr-breach", "motivo": "Vedere [la skill](../gdpr-breach/SKILL.md) per la violazione."}]
        self.assertRejected(s, "solo testo")
        s["rinvii"] = [{"skill": "gdpr-breach", "motivo": "Se l'atto riguarda una violazione, la tratta la skill dedicata."}]
        self.assertValid(s)

    def test_overlap_skills_exist(self):
        for n in ("gdpr-italy", "gdpr-breach", "gdpr-ropa", "gdpr-dpia", "gdpr-scope-roles", "gdpr-dpo"):
            self.assertIn(n, vgp.repo_skills())

    # scenari di test-cases.md costruiti come schede
    def test_scenario_responsabile_ispezione_completo(self):
        s = base()
        s["ruolo"]["value"] = "responsabile"
        s["atto_ricevuto"]["tipo"] = "ispezione"
        s["scadenze"][0].update(status="NON_APPLICABILE", termine_testo=None, data_scadenza=None,
                                 note="l'atto non fissa un termine di risposta (punto 5)")
        self.assertValid(s)

    def test_scenario_partial_with_open_role(self):
        s = partial(base(), "ruolo non noto e atto non ancora fornito")
        declare_atto(s)
        s["atto_ricevuto"].update(tipo="reclamo", status="DA_CONFERMARE", data_atto=None, data_ricezione=None,
                                  note="data dell'atto non indicata dall'utente")
        s["ruolo"].update(status="MANCANTE", value=None, note=None)
        s["scadenze"] = [{"id": "sc1", "descrizione": "Termine di riscontro", "origine": "dichiarato_utente",
                          "termine_testo": None, "data_scadenza": None, "riferimento_atto": None,
                          "status": "MANCANTE", "note": None, "fonti": []}]
        s["questions"] = [q("q1", "Qual è la data dell'atto ricevuto?", "atto_ricevuto"),
                          q("q2", "Rispondete come titolari o come responsabili?", "ruolo")]
        self.assertValid(s)

    def test_scenario_refusal_with_complete_data_is_partial(self):
        s = base()
        s["outcome"], s["outcome_reason"] = "PARZIALE", "richiesta di valutazione rifiutata: la scheda non dà pareri"
        s["refused"] = [{"request": "richiesta di dire se la documentazione è a posto e se c'è rischio di multa",
                         "reason": "la scheda non valuta la conformità né prevede sanzioni"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "COMPLETO incompatibile")

    # coerenza fra SKILL.md, template, casi di prova e validatore
    def test_docs_describe_keys_and_commands(self):
        skill = (ROOT / "gdpr-garante-proceedings/SKILL.md").read_text(encoding="utf-8")
        tpl = (ROOT / "gdpr-garante-proceedings/references/scheda-template.md").read_text(encoding="utf-8")
        for k in vgp.TOP_KEYS:
            self.assertIn(f"`{k}`", skill, k)
            self.assertIn(f"`{k}`", tpl, k)
        for keys in (vgp.ATTO_KEYS, vgp.DOC_KEYS, vgp.SCAD_KEYS, vgp.RUOLO_INT_KEYS, vgp.CANALE_KEYS):
            for k in keys:
                self.assertIn(f"`{k}`", skill, k)
        self.assertIn("python3 scripts/validate_garante_proceedings.py scheda.json", skill)
        self.assertIn("giurisdizione_italiana", skill)

    def test_test_cases_ten_scenarios_and_state_row(self):
        text = (ROOT / "gdpr-garante-proceedings/references/test-cases.md").read_text(encoding="utf-8")
        self.assertIn("**Stato:** eseguiti con un agente isolato il 2026-12-12", text)
        self.assertIn("eval-results.md", text)
        self.assertTrue((ROOT / "gdpr-garante-proceedings/references/eval-results.md").exists())
        rows = [l for l in text.splitlines() if l[:2] == "| " and l.split("|")[1].strip().isdigit()]
        self.assertEqual(len(rows), 10)
        outcomes = " ".join(rows)
        for o in ("COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI", "NON_APPLICABILE"):
            self.assertIn(o, outcomes)

    def test_skill_overlaps_declared(self):
        skill = (ROOT / "gdpr-garante-proceedings/SKILL.md").read_text(encoding="utf-8")
        for n in ("gdpr-italy", "gdpr-breach", "gdpr-ropa", "gdpr-dpia", "gdpr-orchestrator"):
            self.assertIn(f"`{n}`", skill)

    def test_cli_exit_codes(self):
        import subprocess, sys, tempfile
        script = str(ROOT / "scripts" / "validate_garante_proceedings.py")
        ok = subprocess.run([sys.executable, script, str(ROOT / "gdpr-garante-proceedings/references/example-scheda.json")],
                            capture_output=True, text=True)
        self.assertEqual((ok.returncode, ok.stdout.strip()), (0, "PASS"))
        bad = base(); bad["ruolo"]["status"] = "VERIFICATO"
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(bad, f)
        r = subprocess.run([sys.executable, script, f.name], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAIL", r.stdout)
        self.assertEqual(subprocess.run([sys.executable, script], capture_output=True, text=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
