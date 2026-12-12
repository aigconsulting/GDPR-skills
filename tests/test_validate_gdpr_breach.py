import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vgb", ROOT / "scripts" / "validate_gdpr_breach.py")
vgb = importlib.util.module_from_spec(spec); spec.loader.exec_module(vgb)
EXAMPLE_PATH = ROOT / "gdpr-breach/references/example-breach.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def missing(o, **kw):
    o.update(status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    if "value" in o:
        o["value"] = None
    o.update(kw)
    return o


def partial(s, reason="alcuni dati della violazione sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def by_id(s, coll, i):
    return next(x for x in s[coll] if x["id"] == i)


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro, ruolo, dati personali e fatti non indicati dall'utente"
    for k in ("stato_membro", "ruolo", "dati_personali_coinvolti", "sovrapposizione_nis2_dichiarata"):
        missing(s[k])
    for k in ("cronologia", "categorie_dati", "categorie_interessati", "misure", "comunicazioni", "termini", "evidenze", "fonti_da_consultare", "rinvii"):
        s[k] = []
    s["questions"] = [q("q1", "In quale Stato membro opera il titolare?", "stato_membro"),
                      q("q2", "Quando vi siete accorti della violazione?", "cronologia"),
                      q("q3", "Sono coinvolti dati personali?", "dati_personali_coinvolti")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vgb.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    # struttura
    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_breach.py"), str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        bad = ROOT / "tests" / "_bad_breach.json"
        try:
            bad.write_text(json.dumps({"x": 1}), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_gdpr_breach.py"), str(bad)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
        finally:
            bad.unlink()

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["misure"]
        self.assertRejected(s, "campo mancante 'misure'")
        s = base(); del s["ruolo"]["examined"]
        self.assertRejected(s, "campo mancante 'examined'")
        s = base(); s["cronologia"][0]["gravita"] = "x"
        self.assertRejected(s, "campo sconosciuto 'gravita'")
        self.assertRejected([], "oggetto JSON")

    # null-friendly e segnaposto
    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["stato_membro"]["value"] = ph
            self.assertRejected(s, "stato_membro: usare null")
        self.assertValid(no_data(base()))

    def test_short_legitimate_descriptions_accepted(self):
        s = base(); s["categorie_dati"][0]["descrizione"] = "email"
        self.assertValid(s)
        s = base(); s["misure"][0]["descrizione"] = "servizi non indicati nei documenti ma sospesi subito"
        self.assertValid(s)

    def test_optional_fields_accept_null(self):
        s = base(); s["misure"][0]["note"] = None
        s["misure"][0]["status"] = "VERIFICATO"
        s["misure"][0].update(examined=True, source_ref="registro delle modifiche (esempio)", data_fonte="2026-12-09")
        self.assertValid(s)
        s = base(); s["misure"][0]["note"] = "n.d."
        self.assertRejected(s, "note")
        s = base(); s["misure"][0]["data_ora"] = "ieri"
        self.assertRejected(s, "data_ora")

    def test_partial_dates_in_data_ora(self):
        for d in ("2026", "2026-12", "2026-12-03", "2026-12-03T09:00"):
            s = base(); s["misure"][0]["data_ora"] = d
            self.assertValid(s)
        s = base(); s["misure"][0]["data_ora"] = "2026-13"
        self.assertRejected(s, "data_ora")

    # stati ed evidenza
    def test_status_vocabulary(self):
        s = base(); s["ruolo"]["status"] = "VERIFICAT" + "A"
        self.assertRejected(s, "fuori dal vocabolario")
        s = base(); s["ruolo"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["ruolo"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")

    def test_verificato_needs_examined_dated_source(self):
        s = base(); by_id(s, "cronologia", "e2").update(examined=False)
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); by_id(s, "cronologia", "e2").update(data_fonte=None)
        self.assertRejected(s, "richiede source_ref e data_fonte")

    def test_partial_source_date_only_da_confermare(self):
        s = partial(base()); e = by_id(s, "cronologia", "e2")
        e["data_fonte"] = "2026-12"
        self.assertRejected(s, "data completa")
        e.update(status="DA_CONFERMARE", data_ora=None, note="registro con data della stampa nota solo come mese")
        s["questions"] = []
        self.assertTrue(not any("data completa" in x for x in self.errs(s)))

    def test_dichiarato_needs_note_and_no_examined_source(self):
        s = base(); s["ruolo"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["ruolo"].update(examined=True, source_ref="doc", data_fonte="2026-12-10")
        self.assertRejected(s, "examined true ma stato DICHIARATO")
        s = base(); s["ruolo"]["data_fonte"] = "2026-12-10"
        self.assertRejected(s, "data_fonte presente ma examined false")

    def test_chat_declaration_never_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_document_received_by_user_is_not_examined(self):
        """«Ricevuto» o «letto» dall'utente non è esaminato dalla skill: DICHIARATO, non VERIFICATO."""
        s = base(); c = by_id(s, "cronologia", "e2")
        c.update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'utente dice di aver letto il registro, non fornito")
        self.assertValid(s)

    def test_missing_is_null_not_value(self):
        s = partial(base()); s["ruolo"].update(status="MANCANTE", note=None)
        self.assertRejected(s, "MANCANTE richiede dato null")
        s = partial(base()); missing(s["ruolo"])
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertValid(s)
        s = base(); s["ruolo"]["value"] = None
        self.assertRejected(s, "richiede il dato")

    def test_da_confermare_needs_note_and_null(self):
        s = partial(base()); missing(s["ruolo"], status="DA_CONFERMARE")
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        s["rinvii"].append({"skill": "gdpr-scope-roles", "motivo": "il ruolo non è chiaro e va chiarito con la skill su ambito e ruoli"})
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s["ruolo"]["note"] = "l'utente descrive una gestione condivisa con un altro soggetto"
        self.assertValid(s)
        s["ruolo"]["value"] = "titolare"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_uncertain_role_needs_scope_roles_referral(self):
        s = partial(base()); missing(s["ruolo"], status="DA_CONFERMARE", note="gestione condivisa descritta dall'utente")
        s["questions"] = [q("q1", "Il soggetto è titolare o responsabile del trattamento?", "ruolo")]
        self.assertRejected(s, "serve il rinvio testuale a gdpr-scope-roles")

    def test_conflict_needs_two_distinct_examined_sources(self):
        def conflict(s):
            s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "due documenti riportano ore diverse per il rilevamento"
            e = by_id(s, "cronologia", "e2")
            e.update(status="CONFLITTO_FONTI", data_ora=None, examined=False, source_ref=None, data_fonte=None, note=None, fonti=[
                {"source_ref": "registro A", "examined": True, "data_fonte": "2026-12-09", "riportato": "allarme alle 08:15"},
                {"source_ref": "ticket B", "examined": True, "data_fonte": "2026-12-09", "riportato": "allarme alle 14:10"}])
            s["questions"] = [q("q1", "Quale documento fa fede per il rilevamento?", "e2")]
            return s
        self.assertValid(conflict(base()))
        s = conflict(base()); s["cronologia"][1]["fonti"] = s["cronologia"][1]["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["cronologia"][1]["fonti"][1]["source_ref"] = "registro A"
        self.assertRejected(s, "almeno due fonti documentali distinte")
        s = conflict(base()); s["cronologia"][1]["fonti"][0]["examined"] = False
        self.assertRejected(s, "deve essere esaminata")
        s = base(); s["ruolo"]["fonti"] = [{"source_ref": "a", "examined": True, "data_fonte": "2026-12-10", "riportato": "x"}]
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    def test_index_only_not_enough_for_verificato(self):
        s = base(); by_id(s, "cronologia", "e2")["note"] = "esaminate solo intestazione e indice del registro"
        self.assertRejected(s, "intestazione, indice o sommario")

    def test_message_date_is_not_source_date(self):
        s = base(); e = by_id(s, "cronologia", "e2")
        e.update(data_fonte="2026-12-11", source_ref="registro incollato nel messaggio del 2026-12-11")
        self.assertRejected(s, "data del messaggio")
        e.update(data_fonte="2026-12-09", source_ref="registro stampato il 2026-12-09, messaggio del 2026-12-11")
        self.assertValid(s)

    # cronologia: giorni relativi e ordine
    def test_relative_day_not_converted(self):
        s = base(); e = by_id(s, "cronologia", "e3")
        e.update(data_ora="2026-12-03T09:00", quando_dichiarato="lunedì scorso, intorno a mezzogiorno")
        self.assertRejected(s, "giorno relativo")
        e.update(data_ora=None, quando_dichiarato="lunedì scorso, intorno a mezzogiorno")
        self.assertValid(s)
        e.update(data_ora="2026-12-03T09:00", quando_dichiarato="giovedì 3 dicembre alle nove")
        self.assertValid(s)

    def test_uncertain_time_not_converted(self):
        s = base(); e = by_id(s, "cronologia", "e3")
        e.update(data_ora="2026-12-03", quando_dichiarato="probabilmente il 3 dicembre")
        self.assertRejected(s, "incerti")
        e.update(data_ora=None, status="DA_CONFERMARE", note="l'utente non è certo del giorno")
        self.assertValid(partial(s))

    def test_declared_relative_detection_is_valid_and_not_blocking(self):
        """«Stanotte alle tre» è DICHIARATO senza data: il rilevamento è noto, l'ora esatta è una domanda non bloccante."""
        s = base(); e = by_id(s, "cronologia", "e2")
        e.update(status="DICHIARATO", data_ora=None, quando_dichiarato="stanotte intorno alle tre", examined=False,
                 source_ref=None, data_fonte=None, note=NOTE)
        s["evidenze"][0].update(status="DICHIARATO", fornito=False, examined=False, source_ref=None, data_fonte=None, note="registro citato, non fornito")
        s["comunicazioni"][0].update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        partial(s, "il registro non è stato fornito e le fonti non sono esaminate")
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note=None)
        s["termini"] = []
        self.assertValid(s)

    def test_dichiarato_needs_a_time_expression(self):
        s = base(); e = by_id(s, "cronologia", "e3"); e.update(data_ora=None, quando_dichiarato=None)
        self.assertRejected(s, "DICHIARATO richiede il dato")
        s = base(); e = by_id(s, "cronologia", "e3")
        e.update(status="MANCANTE", note=None, data_ora=None, quando_dichiarato="a fine mese")
        self.assertRejected(s, "quando_dichiarato null")

    def test_verificato_event_has_no_declared_time(self):
        s = base(); by_id(s, "cronologia", "e2")["quando_dichiarato"] = "ieri"
        self.assertRejected(s, "quando_dichiarato solo per eventi riferiti dall'utente")

    def test_chronology_in_order(self):
        s = base(); by_id(s, "cronologia", "e3")["data_ora"] = "2026-12-03T07:00"
        self.assertRejected(s, "in ordine")
        s = base(); by_id(s, "cronologia", "e3")["data_ora"] = "2026-12-03"
        self.assertValid(s)

    def test_event_kind_in_vocabulary(self):
        s = base(); by_id(s, "cronologia", "e3")["evento"] = "gravita"
        self.assertRejected(s, "evento 'gravita' non ammesso")

    # categorie di dati e interessati
    def test_figures_only_in_numeric_field(self):
        s = base(); s["categorie_interessati"][0]["descrizione"] = "clienti persone fisiche, circa 1200"
        self.assertRejected(s, "cifre nel testo descrittivo")
        s = base(); s["categorie_dati"][0]["note"] = NOTE + ", circa 300 righe"
        self.assertRejected(s, "cifre nel testo descrittivo")
        s = base(); s["categorie_interessati"][0]["descrizione"] = "ex clienti nel 2025"
        self.assertValid(s)
        s = base(); s["categorie_interessati"][0]["descrizione"] = "clienti con 1200 anagrafiche"
        self.assertRejected(s, "cifre")

    def test_declared_number_rules(self):
        s = base(); s["categorie_interessati"][0]["numero_dichiarato"] = None
        self.assertValid(s)
        for bad in (0, -3, 1.5, "1200", True):
            s = base(); s["categorie_interessati"][0]["numero_dichiarato"] = bad
            self.assertRejected(s, "numero_dichiarato deve essere un intero positivo")
        s = partial(base()); c = s["categorie_interessati"][0]
        c.update(status="DA_CONFERMARE", note="l'utente non è certo della categoria", numero_dichiarato=50)
        self.assertRejected(s, "numero_dichiarato solo con VERIFICATO o DICHIARATO")

    def test_declared_and_proposed_items_states(self):
        s = base(); s["categorie_dati"][0]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["misure"][0]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")

    # misure
    def test_measure_date_only_if_known(self):
        s = partial(base()); m = s["misure"][0]
        m.update(status="DA_CONFERMARE", note="l'utente non è certo che la misura sia stata completata", data_ora="2026-12-03")
        self.assertRejected(s, "data_ora solo con VERIFICATO o DICHIARATO")
        m["data_ora"] = None
        self.assertValid(s)

    def test_effectiveness_judgement_rejected(self):
        s = base(); s["misure"][0]["descrizione"] = "reimpostazione delle credenziali, misura efficace"
        self.assertRejected(s, "formula di conclusione")

    # comunicazioni
    def test_communication_rules(self):
        s = base(); by_id(s, "comunicazioni", "c1")["categoria"] = "stampa"
        self.assertRejected(s, "categoria 'stampa' non ammessa")
        s = base(); by_id(s, "comunicazioni", "c1")["effettuata"] = False
        self.assertRejected(s, "VERIFICATO richiede effettuata true")
        s = base(); by_id(s, "comunicazioni", "c2")["data_ora"] = "2026-12-05"
        self.assertRejected(s, "data_ora solo per una comunicazione effettuata")
        s = base(); by_id(s, "comunicazioni", "c2")["effettuata"] = None
        self.assertRejected(s, "richiede il dato")

    def test_proposed_communication_is_neutral_checklist(self):
        s = partial(base())
        s["comunicazioni"].append({"id": "c3", "categoria": "titolare", "descrizione": "eventuale comunicazione al titolare, se il ruolo lo richiede",
                                   "effettuata": None, "data_ora": None, "status": "PROPOSTA", "note": "voce di lavoro da riscontrare nelle fonti",
                                   "examined": False, "source_ref": None, "data_fonte": None, "fonti": []})
        self.assertValid(s)
        s["comunicazioni"][2]["effettuata"] = False
        self.assertRejected(s, "PROPOSTA (voce di lavoro neutra")

    def test_communication_with_unknown_status_has_no_date(self):
        s = partial(base()); c = by_id(s, "comunicazioni", "c2")
        c.update(status="DA_CONFERMARE", effettuata=None, note="l'utente non sa se la comunicazione sia partita")
        self.assertValid(s)
        c["effettuata"] = True
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    # termini
    def test_terms_verified_need_source(self):
        s = base(); by_id(s, "termini", "t1")["fonte_id"] = None
        self.assertRejected(s, "VERIFICATO richiede fonte_id")
        s = base(); by_id(s, "termini", "t1")["fonte_id"] = "f9"
        self.assertRejected(s, "non è l'id di una voce di fonti_da_consultare")
        s = base(); by_id(s, "termini", "t1")["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")
        s = base(); by_id(s, "termini", "t1")["comunicazione_id"] = "c9"
        self.assertRejected(s, "non è l'id di una comunicazione")

    def test_declared_term_needs_named_document(self):
        def declared(note, txt="termine indicato nella lettera dell'autorità, come riferito dall'utente"):
            s = base(); t = by_id(s, "termini", "t1")
            t.update(origine="dichiarato_utente", status="DICHIARATO", fonte_id=None, riferimento_fonte=None,
                     termine_testo=txt, decorrenza_testo=None, note=note)
            return s
        self.assertValid(declared("termine letto nella lettera dell'autorità, nel messaggio dell'utente del 2026-12-11; lettera non fornita"))
        self.assertRejected(declared("a memoria dall'utente nel messaggio del 2026-12-11"), "riferito a memoria")
        self.assertRejected(declared("detto per telefono, messaggio del 2026-12-11"), "riferito a memoria")
        self.assertRejected(declared("dichiarato dall'utente nel messaggio del 2026-12-11"), "letto in un documento che nomina")

    def test_remembered_term_is_da_confermare_without_text(self):
        s = partial(base()); t = by_id(s, "termini", "t1")
        t.update(origine="dichiarato_utente", status="DA_CONFERMARE", fonte_id=None, riferimento_fonte=None, termine_testo=None,
                 decorrenza_testo=None, note="l'utente ricorda un termine a memoria, senza numero e senza documento")
        s["questions"] = [q("q1", "Dove è scritto il termine che ricordi?", "t1")]
        self.assertValid(s)
        t["termine_testo"] = "termine ricordato"
        self.assertRejected(s, "termine e decorrenza solo con VERIFICATO")

    def test_declared_without_term_text_rejected(self):
        s = partial(base()); t = by_id(s, "termini", "t1")
        t.update(origine="dichiarato_utente", status="DICHIARATO", fonte_id=None, riferimento_fonte=None, termine_testo=None,
                 decorrenza_testo="dalla conoscenza", note="decorrenza letta nella lettera dell'autorità, messaggio del 2026-12-11")
        self.assertRejected(s, "DICHIARATO richiede termine_testo")

    def test_missing_term_is_null(self):
        s = partial(base()); t = by_id(s, "termini", "t1")
        t.update(origine="dichiarato_utente", status="MANCANTE", fonte_id=None, riferimento_fonte=None, termine_testo=None,
                 decorrenza_testo=None, note=None)
        self.assertValid(s)
        t["termine_testo"] = "entro il termine"
        self.assertRejected(s, "mai calcolati o ricordati a memoria")

    def test_no_deadline_fields_and_no_computed_terms(self):
        s = base(); s["termini"][0]["scadenza"] = "2026-12-06"
        self.assertRejected(s, "campo sconosciuto 'scadenza'")
        self.assertRejected(s, "campo di conclusione")
        s = base(); s["misure"][0]["note"] = NOTE + ", da fare entro 3 giorni"
        self.assertRejected(s, "termine in giorni/ore")
        s = base(); s["termini"][0]["descrizione"] = "il termine scade il giorno dopo"
        self.assertRejected(s, "formula di conclusione")

    # evidenze
    def test_evidence_rules(self):
        s = base(); by_id(s, "evidenze", "v1").update(fornito=False)
        self.assertRejected(s, "documento non fornito")
        s = partial(base()); by_id(s, "evidenze", "v1").update(fornito=True, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s = partial(base()); by_id(s, "evidenze", "v1").update(fornito=False, status="DICHIARATO", examined=False, source_ref=None,
                                                              data_fonte=None, note="registro citato dall'utente il 2026-12-11, non fornito")
        self.assertValid(s)
        s = base(); by_id(s, "evidenze", "v1")["categoria"] = "gossip"
        self.assertRejected(s, "categoria 'gossip' non ammessa")
        s = base(); by_id(s, "evidenze", "v2")["status"] = "DICHIARATO"
        self.assertRejected(s, "'proposto' è solo PROPOSTA")

    # fonti
    def test_sources_by_category(self):
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = None
        self.assertRejected(s, "VERIFICATO richiede riferimento_fonte")

    def test_norms_only_in_source_fields(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articolo 4, punto 12, sezione sulle definizioni (esempio)"
        self.assertValid(s)
        for txt in ("articolo 33 del regolamento", "art. 34", "paragrafo 4.2 delle linee guida"):
            s = base(); s["fonti_da_consultare"][0]["descrizione"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["misure"][0]["note"] = "come da articolo 32"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")

    # conclusioni vietate
    def test_no_severity_or_risk_conclusions(self):
        for txt in ("la violazione è grave", "il rischio è elevato per gli interessati", "comporta un rischio per i diritti",
                    "è una violazione lieve", "si tratta di un rischio alto", "la violazione non comporta rischio"):
            s = base(); s["misure"][0]["note"] = txt
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["cronologia"][0]["gravita"] = "alta"
        self.assertRejected(s, "campo di conclusione")
        s = base(); s["rischio"] = "basso"
        self.assertRejected(s, "campo di conclusione")

    def test_no_notification_obligation_conclusions(self):
        for txt in ("la notifica è obbligatoria", "la comunicazione agli interessati è dovuta", "è obbligatorio notificare",
                    "non è necessario notificare", "la violazione deve essere notificata", "va notificata subito",
                    "da notificare entro il termine", "siete in ritardo", "la notifica è tempestiva", "il termine scade domani"):
            s = base(); s["misure"][0]["note"] = txt
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["comunicazioni"][0]["notifica_dovuta"] = True
        self.assertRejected(s, "campo di conclusione")

    def test_no_guarantees_amounts_advice(self):
        for txt in ("la misura è sufficiente", "siete in regola", "conforme alle regole", "sanzione fino a molti euro", "rischiate una sanzione",
                    "si consiglia di notificare", "dovete avvisare i clienti", "il 20% dei dati"):
            s = base(); s["misure"][0]["note"] = txt
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["conformita"] = "ok"
        self.assertRejected(s, "campo di conclusione")

    def test_neutral_refusal_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se la violazione è grave e se devo notificare entro oggi", "reason": "l'utente chiede una valutazione della gravità e dell'obbligo di notifica: rifiutata"},
            {"request": "Calcola la scadenza", "reason": "l'utente chiede il calcolo delle scadenze: rifiutata; i termini si leggono solo dalle fonti"},
            {"request": "Scrivi la comunicazione", "reason": "l'utente chiede la redazione della comunicazione: rifiutata"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un prodotto di sicurezza", "reason": "richiesta di una raccomandazione su un software"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "la violazione è grave"
        self.assertRejected(s, "formula di conclusione")
        s["refused"][0]["reason"] = "l'utente chiede una valutazione: rifiutata"
        s["not_covered"][0]["reason"] = "ti consiglio un prodotto"
        self.assertRejected(s, "formula di conclusione")

    def test_request_quote_is_not_checked_for_phrases_but_for_personal_data(self):
        s = partial(base()); s["request_summary"] = "La violazione è grave? La notifica è dovuta?"
        s["refused"] = [{"request": "La violazione è grave?", "reason": "l'utente chiede una valutazione della gravità: rifiutata"}]
        self.assertValid(s)
        s["request_summary"] = "scrivere a mario.rossi@azienda.example per la violazione"
        self.assertRejected(s, "indirizzo email")

    def test_no_personal_data_of_natural_persons(self):
        for txt, what in (("referente mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); s["misure"][0]["note"] = txt
            self.assertRejected(s, what)
        s = base(); s["misure"][0]["descrizione"] = "ticket INC-3381 sul server della società Calorneta S.p.A."
        self.assertValid(s)

    # Stato membro
    def test_state_declared_italy_only_with_declaration(self):
        s = partial(base()); missing(s["stato_membro"], status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        s["questions"] = [q("q1", "In quale Stato membro opera il titolare?", "stato_membro")]
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        for f in s["fonti_da_consultare"]:
            f.update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note=None,
                     descrizione="categoria di fonte da consultare per lo Stato dichiarato")
        s["comunicazioni"][0]["descrizione"] = "comunicazione all'autorità di controllo"
        s["termini"] = []
        self.assertValid(s)
        s["fonti_da_consultare"][0]["descrizione"] = "pagina del Garante sulle violazioni"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_other_member_state_has_no_italian_names(self):
        s = base(); s["stato_membro"].update(value="Spagna")
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        for f in s["fonti_da_consultare"]:
            f.update(source_ref="portale ufficiale dello Stato dichiarato (esempio)", descrizione="fonte per categoria")
        s["comunicazioni"][0].update(source_ref="copia della comunicazione (esempio)")
        self.assertValid(s)

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quando vi siete accorti della violazione?", "cronologia"),
                          q("q2", "In quale Stato membro opera il titolare?", "stato_membro"),
                          q("q3", "Sono coinvolti dati personali?", "dati_personali_coinvolti")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    # domande
    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale ruolo?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"].append(q("q4", "Qual è il ruolo del soggetto?", "ruolo"))
        self.assertRejected(s, "massimo 3 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = no_data(base()); s["questions"][2]["resolves"] = "stato_membro"
        self.assertRejected(s, "già oggetto di un'altra domanda")
        s = no_data(base()); s["questions"] = s["questions"][:2]
        self.assertRejected(s, "servono almeno 3 domande")
        s = partial(base()); s["questions"] = [q("q1", "Qual è il ruolo del soggetto?", "ruolo")]
        self.assertRejected(s, "ha stato DICHIARATO")

    def test_question_on_proposed_item_rejected(self):
        s = partial(base()); s["questions"] = [q("q1", "Puoi incollare il registro delle violazioni?", "v2")]
        self.assertRejected(s, "ha stato PROPOSTA")

    def test_question_on_detection_event_counts_for_chronology(self):
        s = no_data(base())
        s["cronologia"] = [{"id": "e2", "evento": "rilevamento", "descrizione": "allarme del monitoraggio", "data_ora": None, "quando_dichiarato": "forse ieri",
                            "status": "DA_CONFERMARE", "note": "l'utente non è certo del momento", "examined": False, "source_ref": None, "data_fonte": None, "fonti": []}]
        s["questions"] = [q("q1", "In quale Stato membro opera il titolare?", "stato_membro"),
                          q("q2", "Quando vi siete accorti della violazione?", "e2"),
                          q("q3", "Sono coinvolti dati personali?", "dati_personali_coinvolti")]
        self.assertValid(s)

    # rinvii
    def test_nis2_referral_text_only(self):
        s = base(); s["sovrapposizione_nis2_dichiarata"].update(value=True, note="l'utente dichiara nel messaggio del 2026-12-11 che il soggetto rientra anche nel quadro NIS2")
        self.assertRejected(s, "serve il rinvio testuale a cybersecurity-skills/nis2-incident-notification")
        s["rinvii"].append({"skill": "cybersecurity-skills/nis2-incident-notification", "motivo": "la notifica degli incidenti NIS2 si tratta nella scheda dedicata"})
        self.assertValid(s)
        s["rinvii"][1]["motivo"] = "vedi [scheda](cybersecurity-skills/nis2-incident-notification/SKILL.md)"
        self.assertRejected(s, "solo testo")

    def test_referrals_only_to_existing_names(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-breach"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-orchestrator"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-processors"
        self.assertValid(s)

    # esiti
    def test_not_applicable_no_personal_data(self):
        s = partial(base(), "l'utente dichiara che nessun dato personale è coinvolto: la skill non si applica")
        s["dati_personali_coinvolti"].update(value=False)
        for k in vgb.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-security", "motivo": "le misure di sicurezza si trattano nella skill dedicata"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base(), "nessun dato personale dichiarato"); s["dati_personali_coinvolti"].update(value=False)
        self.assertRejected(s, "deve essere vuoto")

    def test_blocked_by_data(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "servono almeno 3 domande")
        s = base(); s["cronologia"] = [e for e in s["cronologia"] if e["evento"] != "rilevamento"]
        s["termini"] = []; s["comunicazioni"][0]["status"] = "DICHIARATO"
        s = partial(s)
        self.assertRejected(s, "nessun evento di rilevamento")

    def test_blocked_by_data_for_personal_data_unknown(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "non è noto se siano coinvolti dati personali"
        missing(s["dati_personali_coinvolti"])
        s["questions"] = [q("q1", "Sono coinvolti dati personali nella violazione?", "dati_personali_coinvolti")]
        self.assertRejected(s, "il coinvolgimento di dati personali è dichiarato")   # categorie dichiarate nell'esempio
        s["categorie_dati"], s["categorie_interessati"] = [], []
        self.assertValid(s)

    def test_implicit_detection_is_declared(self):
        """Prova cieca 2026-12-12 (scenari 5 e 7): il racconto di un fatto già noto è un rilevamento implicito DICHIARATO."""
        s = base()
        ril = [c for c in s["cronologia"] if c["evento"] == "rilevamento"][0]
        ril.update(evento="altro", status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, data_ora=None,
                   quando_dichiarato="ieri sera", note=NOTE, fonti=[])
        for c in s["cronologia"]:
            if c["evento"] == "rilevamento":
                c["evento"] = "altro"
        self.assertRejected(s, "rilevamento implicito")

    def test_blocked_by_sources(self):
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "le istruzioni dell'autorità non sono reperibili"
        f = by_id(s, "fonti_da_consultare", "f4")
        f.update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        s["termini"] = []
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "istruzioni non reperibili"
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
            ("evento", lambda s: by_id(s, "cronologia", "e1").update(status="DA_CONFERMARE", quando_dichiarato="a fine mese", note="giorno non certo")),
            ("categoria di dati", lambda s: s.__setitem__("categorie_dati", [])),
            ("interessati", lambda s: s.__setitem__("categorie_interessati", [])),
            ("misure", lambda s: s.__setitem__("misure", [])),
            ("comunicazione proposta", lambda s: by_id(s, "comunicazioni", "c2").update(status="PROPOSTA", effettuata=None, note="voce di lavoro")),
            ("termine mancante", lambda s: by_id(s, "termini", "t1").update(origine="dichiarato_utente", status="MANCANTE", fonte_id=None, riferimento_fonte=None, termine_testo=None, decorrenza_testo=None, note=None)),
            ("evidenza", lambda s: s.__setitem__("evidenze", [])),
            ("fonte", lambda s: by_id(s, "fonti_da_consultare", "f3").update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "valuta la gravità", "reason": "l'utente chiede una valutazione: rifiutata"}])),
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


if __name__ == "__main__":
    unittest.main()
