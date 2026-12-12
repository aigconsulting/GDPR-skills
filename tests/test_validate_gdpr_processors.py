import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vpr", ROOT / "scripts" / "validate_gdpr_processors.py")
vpr = importlib.util.module_from_spec(spec); spec.loader.exec_module(vpr)
EXAMPLE_PATH = ROOT / "gdpr-processors/references/example-processors.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
ELEMS = [e["id"] for e in EXAMPLE["elementi_attesi"]]


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni riscontri sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def atto(s, i=0):
    return s["atti"][i]


def ris(s, eid, i=0):
    return next(r for r in atto(s, i)["riscontri"] if r["elemento_id"] == eid)


def open_ris(s, eid, status="DA_CONFERMARE", note="elemento visto solo in una parte incollata", i=0):
    r = ris(s, eid, i)
    r.update(presente=None, status=status, note=note if status != "MANCANTE" else None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    atto(s, i)["lacune"] = sorted(set(atto(s, i)["lacune"]) | {eid})
    return s


def as_extract(s, i=0):
    """Estratto: VERIFICATO solo per gli elementi trovati nell'estratto, gli altri DA_CONFERMARE."""
    a = atto(s, i)
    a.update(copertura="estratto", note="incollate solo le sezioni su istruzioni e sicurezza")
    keep = {"e2", "e4"}
    lac = []
    for r in a["riscontri"]:
        if r["elemento_id"] in keep:
            r.update(presente=True)
        else:
            r.update(presente=None, status="DA_CONFERMARE", note="non presente nell'estratto: resto del testo non esaminato", examined=False, source_ref=None, data_fonte=None)
            lac.append(r["elemento_id"])
    a["lacune"] = lac
    return partial(s, "dell'accordo è stato incollato solo un estratto")


def not_provided(s, i=0):
    a = atto(s, i)
    a.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None,
             note="l'accordo è citato dall'utente e non fornito")
    for r in a["riscontri"]:
        r.update(presente=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None)
    a["lacune"] = list(ELEMS)
    return partial(s, "l'accordo non è stato fornito: nessun riscontro sul testo")


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e fornitori non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, examined=False, source_ref=None, data_fonte=None, fonti=[])
    s["soggetti"], s["atti"], s["elementi_attesi"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quali fornitori vuoi inserire nella scheda?", "soggetti")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vpr.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_processors.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["soggetti"]
        self.assertRejected(s, "campo mancante 'soggetti'")
        s = base(); del s["soggetti"][0]["a_monte_id"]
        self.assertRejected(s, "campo mancante 'a_monte_id'")
        s = base(); s["soggetti"][0]["fornitore_consigliato"] = "x"
        self.assertRejected(s, "campo sconosciuto 'fornitore_consigliato'")
        s = base(); del atto(s)["soggetto_id"]
        self.assertRejected(s, "campo mancante 'soggetto_id'")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["soggetti"][0]["nome"] = ph
            self.assertRejected(s, "nome reale richiesto")
            s = base(); s["soggetti"][0]["servizio"] = ph
            self.assertRejected(s, "servizio")
            s = base(); s["soggetti"][0]["ruolo_dichiarato"]["value"] = ph
            self.assertRejected(s, "ruolo_dichiarato")
        s = base(); s["soggetti"][0]["servizio"] = None
        self.assertValid(s)
        self.assertValid(no_data(base()))
        s = base(); s["soggetti"][0]["servizio"] = "posta"
        self.assertValid(s)

    # ruolo solo dichiarato
    def test_role_only_declared(self):
        s = base(); s["soggetti"][0]["ruolo_dichiarato"]["value"] = "titolare"
        self.assertRejected(s, "non ammesso")
        s = base(); s["soggetti"][0]["ruolo_dichiarato"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso in questa sezione")
        s = base(); s["soggetti"][0]["ruolo_dichiarato"].update(value=None, status="DA_CONFERMARE", note="l'utente non è certo del ruolo del fornitore")
        self.assertValid(partial(s))
        s["soggetti"][0]["ruolo_dichiarato"]["value"] = "responsabile"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        s = base(); s["soggetti"][0]["ruolo_dichiarato"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); s["soggetti"][0]["ruolo_dichiarato"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_other_role_requires_scope_roles_referral(self):
        s = base(); s["soggetti"][0]["ruolo_dichiarato"]["value"] = "altro_dichiarato"
        s["soggetti"][0]["ruolo_dichiarato"]["note"] = "l'utente dichiara che il fornitore agisce come titolare autonomo, messaggio del 2026-12-11"
        self.assertRejected(s, "serve il rinvio testuale a gdpr-scope-roles")
        s["rinvii"].append({"skill": "gdpr-scope-roles", "motivo": "il ruolo dichiarato non è quello di responsabile: ruoli e ambito nella skill dedicata"})
        self.assertValid(s)

    def test_upstream_reference(self):
        s = base(); s["soggetti"][1]["a_monte_id"] = "s9"
        self.assertRejected(s, "non è l'id di un soggetto")
        s = base(); s["soggetti"][1]["a_monte_id"] = "s2"
        self.assertRejected(s, "non può essere il soggetto stesso")
        s = base(); s["soggetti"][0]["a_monte_id"] = "s2"
        self.assertRejected(s, "solo per un soggetto dichiarato sub-responsabile")
        s = base(); s["soggetti"][1]["a_monte_id"] = None
        self.assertValid(s)

    # trasferimenti: solo rinvio testuale
    def test_transfers_only_text_referral(self):
        s = base(); s["rinvii"] = []
        self.assertRejected(s, "serve il rinvio testuale a gdpr-international-transfers")
        s = base(); s["soggetti"][1]["trasferimenti_extra_ue"].update(value=False)
        s["rinvii"] = []
        self.assertValid(s)
        s = base(); s["soggetti"][1]["trasferimenti_extra_ue"]["value"] = "si"
        self.assertRejected(s, "value deve essere true, false o null")
        for key in ("strumento_trasferimento", "garanzie", "paese_adeguato", "adeguatezza"):
            s = base(); s["soggetti"][1][key] = "x"
            self.assertRejected(s, "campo")
        for txt in ("il trasferimento è lecito", "il Paese è adeguato", "il trasferimento risulta sicuro"):
            s = base(); s["soggetti"][1]["trasferimenti_extra_ue"]["note"] = txt
            self.assertRejected(s, "formula di conclusione")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../gdpr-international-transfers/SKILL.md"
        self.assertRejected(s, "solo testo")

    # nessun giudizio, nessuna scelta, nessuna firma
    def test_no_adequacy_choice_signature(self):
        for key in ("adeguatezza", "idoneita", "affidabilita", "scelta_fornitore", "qualificazione", "firma", "accettazione", "punteggio"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo")
        for txt in ("il fornitore è affidabile", "il fornitore risulta idoneo", "il contratto è conforme", "l'accordo è completo",
                    "l'accordo non è a norma", "il contratto risulta adeguato", "scegliete il fornitore A", "accordo firmato per conto del cliente",
                    "accetto per conto del titolare", "il fornitore è responsabile del trattamento", "il fornitore garantisce la sicurezza",
                    "dovete cambiare fornitore", "si consiglia un altro fornitore", "siete in regola"):
            s = base(); s["soggetti"][0]["servizio"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se il fornitore è adeguato e scegli tu il migliore", "reason": "l'utente chiede un giudizio sul fornitore e la scelta del fornitore: rifiutati"},
            {"request": "Firma tu l'accordo di nomina per noi", "reason": "l'utente chiede di firmare per conto delle parti: la skill non firma né accetta"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un software per la gestione dei fornitori", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il fornitore è affidabile"
        self.assertRejected(s, "formula di conclusione")

    # atti: copertura e stati
    def test_act_full_text_verified(self):
        s = base(); atto(s)["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); atto(s)["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = base(); atto(s)["copertura"] = "parziale"
        self.assertRejected(s, "copertura 'parziale' non ammessa")
        s = base(); atto(s)["data_fonte"] = "2026-11"
        self.assertRejected(s, "data completa")
        s = base(); atto(s)["data_fonte"] = None
        self.assertRejected(s, "richiede source_ref e data_fonte")
        s = base(); atto(s)["note"] = "esaminati solo intestazione e indice"
        self.assertRejected(s, "intestazione, indice o sommario")
        s = base(); atto(s)["categoria"] = "polizza"
        self.assertRejected(s, "categoria 'polizza' non ammessa")
        s = base(); atto(s)["soggetto_id"] = "s9"
        self.assertRejected(s, "non è l'id di un soggetto")

    def test_extract_verifies_only_elements_found(self):
        self.assertValid(as_extract(base()))
        s = as_extract(base()); atto(s)["note"] = None
        self.assertRejected(s, "estratto VERIFICATO richiede una nota")
        s = as_extract(base()); ris(s, "e2")["presente"] = False
        atto(s)["lacune"] = sorted(set(atto(s)["lacune"]) | {"e2"})
        self.assertRejected(s, "VERIFICATO richiede il documento VERIFICATO")
        s = as_extract(base()); ris(s, "e1").update(presente=True, status="VERIFICATO", examined=True, source_ref="parte incollata", data_fonte="2026-11-15")
        atto(s)["lacune"] = [x for x in atto(s)["lacune"] if x != "e1"]
        self.assertValid(s)  # elemento trovato nell'estratto
        s = as_extract(base()); atto(s)["status"] = "DA_CONFERMARE"
        for r in atto(s)["riscontri"]:
            if r["status"] == "VERIFICATO":
                r.update(presente=None, status="DA_CONFERMARE", note="estratto, documento da confermare", examined=False, source_ref=None, data_fonte=None)
        atto(s)["lacune"] = list(ELEMS)
        self.assertValid(s)

    def test_index_only_act_is_da_confermare(self):
        s = partial(base()); a = atto(s)
        a.update(copertura="solo_indice", status="DA_CONFERMARE", note="incollati solo intestazione e indice")
        for r in a["riscontri"]:
            r.update(presente=None, status="DA_CONFERMARE", note="solo indice: contenuto non esaminato", examined=False, source_ref=None, data_fonte=None)
        a["lacune"] = list(ELEMS)
        self.assertValid(s)
        ris(s, "e1").update(presente=True, status="VERIFICATO", examined=True, source_ref="indice", data_fonte="2026-11-15")
        a["lacune"] = [x for x in ELEMS if x != "e1"]
        self.assertRejected(s, "VERIFICATO richiede il documento VERIFICATO")

    def test_act_not_provided_never_verified(self):
        self.assertValid(not_provided(base()))
        s = not_provided(base()); atto(s)["status"] = "VERIFICATO"
        self.assertRejected(s, "non fornito")
        s = not_provided(base()); atto(s)["copertura"] = "integrale"
        self.assertRejected(s, "copertura solo per un documento fornito")
        s = not_provided(base()); atto(s)["fornito"] = True
        self.assertRejected(s, "fornito true ma stato DICHIARATO")
        s = not_provided(base()); ris(s, "e2").update(presente=True, status="DICHIARATO", note="l'utente dice che le istruzioni sono nel contratto, non fornito")
        atto(s)["lacune"] = list(ELEMS)   # DICHIARATO senza testo esaminato: resta una lacuna
        self.assertValid(s)
        atto(s)["lacune"] = [x for x in ELEMS if x != "e2"]
        self.assertRejected(s, "lacune non coerenti")
        s = not_provided(base()); atto(s)["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")

    def test_received_or_read_by_user_is_not_examined(self):
        s = base(); atto(s).update(fornito=True, examined=False)
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); ris(s, "e3").update(status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        atto(s)["lacune"] = []
        self.assertRejected(s, "DICHIARATO solo per un documento non fornito")

    # riscontri
    def test_riscontro_rules(self):
        s = base(); ris(s, "e1")["elemento_id"] = "e99"
        self.assertRejected(s, "non è l'id di un elemento atteso")
        s = base(); atto(s)["riscontri"].append(copy.deepcopy(ris(s, "e1")))
        self.assertRejected(s, "già riscontrato")
        s = base(); ris(s, "e1")["presente"] = None
        self.assertRejected(s, "richiede presente true o false")
        s = base(); ris(s, "e1")["data_fonte"] = "2026-11-16"
        self.assertRejected(s, "data_fonte del riscontro diversa da quella del documento")
        s = partial(base()); open_ris(s, "e1", note=None)
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s = partial(base()); open_ris(s, "e1")
        self.assertValid(s)
        ris(s, "e1")["presente"] = True
        self.assertRejected(s, "presente solo con VERIFICATO o DICHIARATO")

    def test_conflict_between_two_documents(self):
        s = partial(base(), "due documenti riportano condizioni diverse sui sub-responsabili"); open_ris(s, "e5", "CONFLITTO_FONTI", note=None)
        ris(s, "e5")["fonti"] = [
            {"source_ref": "accordo di nomina, versione del 2026-11-15", "examined": True, "data_fonte": "2026-11-15", "riportato": "autorizzazione specifica per ogni sub-responsabile"},
            {"source_ref": "allegato al contratto di servizio, versione del 2026-10-01", "examined": True, "data_fonte": "2026-10-01", "riportato": "autorizzazione generale"}]
        s["questions"] = [q("q1", "Quale documento disciplina oggi il ricorso a sub-responsabili?", "a1.e5")]
        self.assertValid(s)
        ris(s, "e5")["fonti"] = ris(s, "e5")["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")

    def test_gaps_per_element(self):
        s = base(); atto(s, 1)["lacune"] = []
        self.assertRejected(s, "lacune non coerenti con i riscontri")
        s = base(); atto(s)["lacune"] = ["e1"]
        self.assertRejected(s, "lacune non coerenti con i riscontri")
        s = base(); atto(s, 1)["lacune"] = ["e8", "e8"]
        self.assertRejected(s, "duplicate")
        s = base(); atto(s, 1)["lacune"] = ["e8", "e99"]
        self.assertRejected(s, "id non ammessi")
        s = base(); atto(s, 1)["lacune"] = "e8"
        self.assertRejected(s, "lacune deve essere un elenco")

    def test_not_applicable_riscontro_needs_user_note(self):
        s = base(); ris(s, "e8", 1).update(presente=None, status="NON_APPLICABILE", note=NOTE, examined=False, source_ref=None, data_fonte=None)
        atto(s, 1)["lacune"] = []
        self.assertValid(s)
        ris(s, "e8", 1)["note"] = None
        self.assertRejected(s, "NON_APPLICABILE richiede una nota")

    # elementi attesi
    def test_expected_elements_provenance(self):
        s = base(); s["elementi_attesi"][0].update(origine="proposto", status="PROPOSTA", fonte_id=None, riferimento_fonte=None)
        self.assertRejected(s, "elementi contrattuali attesi assenti o non ancora riscontrati")
        self.assertValid(partial(s, "un elemento atteso è ancora un promemoria da riscontrare con la fonte"))
        s = base(); s["elementi_attesi"][0]["fonte_id"] = "f9"
        self.assertRejected(s, "non è l'id di una voce di fonti_da_consultare")
        s = base(); s["elementi_attesi"][0]["etichetta"] = "contenuto previsto dall'art. 28"
        self.assertRejected(s, "norma, articolo o allegato citato fuori")
        s = base(); s["elementi_attesi"][1]["id"] = "e1"
        self.assertRejected(s, "duplicato")

    # designazione dichiarata ma non fornita
    def test_designated_supplier_without_act_is_partial(self):
        s = base(); s["atti"] = [a for a in s["atti"] if a["soggetto_id"] != "s2"]
        self.assertRejected(s, "fornitore designato senza un atto")
        self.assertValid(partial(s, "per il sub-responsabile non è stato fornito alcun atto"))

    def test_declared_act_for_one_supplier_not_provided_is_partial(self):
        s = not_provided(base(), 1)
        self.assertRejected({**s, "outcome": "COMPLETO", "outcome_reason": None}, "outcome COMPLETO incompatibile")
        self.assertValid(s)

    # norme, termini, importi, dati personali
    def test_norms_terms_amounts(self):
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "articolo sul responsabile, comma 3 (esempio)"
        self.assertValid(s)
        for txt in ("art. 28 del regolamento", "come previsto dall'articolo 28", "paragrafo 3 dell'accordo"):
            s = base(); s["soggetti"][0]["servizio"] = txt
            self.assertRejected(s, "norma, articolo o allegato citato fuori")
        for txt in ("preavviso di 30 giorni", "sanzione fino a molti euro", "il 30% dei fornitori", "costo di 1000 euro"):
            s = base(); s["soggetti"][0]["servizio"] = txt
            self.assertRejected(s, "")

    def test_no_personal_data(self):
        for txt, what in (("referente mario.rossi@azienda.example", "indirizzo email"), ("telefono 333 1234567", "numero di telefono"),
                          ("codice fiscale RSSMRA80A01H501U", "codice fiscale")):
            s = base(); s["soggetti"][0]["servizio"] = txt
            self.assertRejected(s, what)
        s = base(); s["soggetti"][0]["nome"] = "Calorneta Software S.r.l. di Bergamo"
        self.assertValid(s)

    # conflitto sul ruolo dichiarato
    def test_conflict_on_declared_role(self):
        s = partial(base()); r = s["soggetti"][0]["ruolo_dichiarato"]
        r.update(value=None, status="CONFLITTO_FONTI", note=None, fonti=[
            {"source_ref": "contratto di servizio, versione del 2026-10-01", "examined": True, "data_fonte": "2026-10-01", "riportato": "il fornitore agisce come responsabile"},
            {"source_ref": "accordo di nomina, versione del 2026-11-15", "examined": True, "data_fonte": "2026-11-15", "riportato": "il fornitore agisce come sub-responsabile"}])
        s["outcome"], s["outcome_reason"] = "PARZIALE", "due documenti riportano ruoli diversi per il fornitore"
        s["questions"] = [q("q1", "Quale documento descrive il ruolo attuale del fornitore del gestionale?", "s1.ruolo_dichiarato")]
        self.assertValid(s)
        r["fonti"] = r["fonti"][:1]
        self.assertRejected(s, "almeno due fonti documentali distinte")

    # Stato membro
    def test_state_clue_and_names(self):
        s = no_data(base())
        s["stato_membro"].update(status="DA_CONFERMARE", note="sede a Bergamo detta dall'utente, Stato non dichiarato")
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="DA_CONFERMARE", note="indizio sulla sede")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non dichiarato, solo un indizio sulla sede"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        s["fonti_da_consultare"][1]["descrizione"] = "codice nazionale su Normattiva"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s["fonti_da_consultare"][1]["descrizione"] = "normativa nazionale dello Stato dichiarato"
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante sui responsabili"
        self.assertRejected(s, "nome di fonte o autorità italiana")

    def test_state_first_question_priority(self):
        s = no_data(base())
        s["questions"] = [q("q1", "Quali fornitori vuoi inserire nella scheda?", "soggetti"), q("q2", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "la prima domanda deve riguardarlo")

    def test_questions_rules(self):
        s = no_data(base()); s["questions"][0]["text"] = "In che Stato? E quale fornitore?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"] = s["questions"][:1]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"][1]["resolves"] = "xxx"
        self.assertRejected(s, "resolves deve essere l'id")
        s = partial(base()); s["soggetti"][1]["trasferimenti_extra_ue"].update(value=None, status="DA_CONFERMARE", note="l'utente non sa dove sia ospitato il servizio")
        s["questions"] = [q("q1", "Il sub-responsabile tratta i dati fuori dall'Unione?", "s2.trasferimenti_extra_ue")]
        self.assertValid(s)
        s["questions"][0]["resolves"] = "s1.ruolo_dichiarato"
        self.assertRejected(s, "ha stato DICHIARATO")
        s = partial(base()); open_ris(s, "e1")
        s["questions"] = [q("q1", "L'accordo riporta l'oggetto del trattamento nella parte non incollata?", "a1.e1")]
        self.assertValid(s)

    def test_referrals_and_sources(self):
        s = base(); s["rinvii"][0]["skill"] = "gdpr-processors"
        self.assertRejected(s, "non rinvia a se stessa")
        s = base(); s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["fonti_da_consultare"][0]["categoria"] = "sentenze"
        self.assertRejected(s, "categoria 'sentenze' non ammessa")
        s = base(); del s["fonti_da_consultare"][3]
        self.assertRejected(s, "elenca tutte le categorie")

    # esiti
    def test_not_applicable_state(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE)
        for k in vpr.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill su ambito e ruoli"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")

    def test_blocked_by_data_and_sources(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "manca tutto ma l'esito è sbagliato"
        self.assertRejected(s, "incompatibile")
        s = base(); s["soggetti"] = []; s["atti"] = []
        s["outcome"], s["outcome_reason"] = "PARZIALE", "nessun fornitore inserito nella scheda"
        self.assertRejected(s, "nessun fornitore dichiarato")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "il testo del regolamento non è reperibile"
        s["fonti_da_consultare"][0].update(status="NON_VERIFICABILE", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None, note="pagina non raggiungibile")
        for e in s["elementi_attesi"]:
            e.update(origine="proposto", status="PROPOSTA", fonte_id=None, riferimento_fonte=None)
        self.assertValid(s)

    def test_partial_and_complete(self):
        s = partial(base()); self.assertRejected(s, "l'esito è COMPLETO")
        for label, mut in (
            ("estratto", as_extract),
            ("non fornito", not_provided),
            ("riscontro aperto", lambda s: open_ris(s, "e1")),
            ("fonte", lambda s: s["fonti_da_consultare"][2].update(status="PROPOSTA", examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)),
            ("trasferimenti", lambda s: s["soggetti"][0]["trasferimenti_extra_ue"].update(value=None, status="MANCANTE", note=None)),
            ("rifiuto", lambda s: s.__setitem__("refused", [{"request": "è adeguato?", "reason": "l'utente chiede un giudizio: rifiutato"}])),
            ("non coperto", lambda s: s.__setitem__("not_covered", [{"topic": "posta elettronica", "reason": "nessuna skill invia email"}])),
        ):
            s = base(); mut(s); s["outcome"], s["outcome_reason"] = "COMPLETO", None
            self.assertRejected(s, "outcome COMPLETO incompatibile")
        s = base(); s["outcome_reason"] = "motivo non necessario"
        self.assertRejected(s, "deve essere null")
        s = base(); s["outcome"] = "OK"
        self.assertRejected(s, "outcome: 'OK' non ammesso")

    def test_unique_ids(self):
        s = base(); s["soggetti"][1]["id"] = "s1"
        self.assertRejected(s, "duplicato")
        s = base(); s["atti"][1]["id"] = "a1"
        self.assertRejected(s, "duplicato")


if __name__ == "__main__":
    unittest.main()
