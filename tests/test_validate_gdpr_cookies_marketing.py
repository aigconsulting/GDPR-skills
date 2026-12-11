import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vcm", ROOT / "scripts" / "validate_gdpr_cookies_marketing.py")
vcm = importlib.util.module_from_spec(spec); spec.loader.exec_module(vcm)
EXAMPLE_PATH = ROOT / "gdpr-cookies-marketing/references/example-cookies-marketing.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
OPEN = dict(examined=False, source_ref=None, data_fonte=None, fonti=[])


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni elementi sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def tec(s):
    return s["tecnologie"][0]


def att(s):
    return s["attivita_marketing"][0]


def open_fact(item, el, status="MANCANTE", note="l'utente non è certo di questo elemento"):
    item[el].update(value=None, status=status, note=None if status == "MANCANTE" else note, **OPEN)
    item["lacune"] = sorted(set(item["lacune"]) | {el})


def open_risc(item, el, status="DA_CONFERMARE", note="testo non esaminato per intero", did=None):
    item[el].update(presente=None, documento_id=did, status=status, note=None if status == "MANCANTE" else note, **OPEN)
    item["lacune"] = sorted(set(item["lacune"]) | {el})


def declared_risc(item, el, presente=True):
    item[el].update(presente=presente, documento_id=None, status="DICHIARATO", note=NOTE, **OPEN)
    item["lacune"] = sorted((set(item["lacune"]) - {el}) | ({el} if presente is False else set()))


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e inventario non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["tecnologie"], s["attivita_marketing"], s["documenti"], s["fonti_da_consultare"], s["rinvii"] = [], [], [], [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il sito?", "stato_membro"),
                      q("q2", "Quali tecnologie o attività vuoi inserire nell'inventario?", "inventario")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vcm.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_cookies_marketing.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["tecnologie"]
        self.assertRejected(s, "campo mancante 'tecnologie'")
        s = base(); del tec(s)["consenso"]
        self.assertRejected(s, "campo mancante 'consenso'")
        s = base(); tec(s)["prodotto"] = "x"
        self.assertRejected(s, "campo")
        s = base(); del tec(s)["informativa"]["documento_id"]
        self.assertRejected(s, "campo mancante 'documento_id'")
        s = base(); del s["documenti"][0]["copre"]
        self.assertRejected(s, "campo mancante 'copre'")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); tec(s)["nome"] = ph
            self.assertRejected(s, "nome reale richiesto")
            s = base(); tec(s)["finalita"]["value"] = ph
            self.assertRejected(s, "finalita")
            s = base(); att(s)["finalita"]["value"] = ph
            self.assertRejected(s, "finalita")
        s = base(); open_fact(att(s), "finalita"); partial(s)
        self.assertValid(s)
        self.assertValid(no_data(base()))
        s = base(); att(s)["finalita"]["value"] = "invio"
        self.assertValid(s)

    # tecnologie e canali: etichette dichiarate
    def test_declared_labels_only(self):
        s = base(); tec(s)["tipo"]["value"] = "web_beacon"
        self.assertRejected(s, "non ammesso")
        s = base(); tec(s)["categoria_dichiarata"]["value"] = "tecnico"
        self.assertRejected(s, "non ammesso")
        s = base(); att(s)["canale"]["value"] = "piccione"
        self.assertRejected(s, "non ammesso")
        for v in ("tecnico_dichiarato", "profilazione_dichiarato", "marketing_dichiarato"):
            s = base(); tec(s)["categoria_dichiarata"].update(value=v, status="DICHIARATO", note=NOTE, **OPEN)
            self.assertValid(s)
        s = base(); tec(s)["categoria_dichiarata"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso")
        s = base(); tec(s)["categoria_dichiarata"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso")

    def test_no_skill_classification_or_conformity(self):
        for key in ("tecnico", "classificazione", "conformita", "esenzione_consenso", "valido", "adeguatezza", "punteggio", "parere", "prodotto_consigliato"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo")
        for txt in ("il cookie è tecnico", "i cookie sono tecnici e non richiedono consenso", "non richiede il consenso", "il tracker risulta analitico",
                    "il consenso è valido", "il consenso risulta libero e specifico", "il banner è corretto", "l'informativa è completa",
                    "il tracciamento è lecito", "si può usare senza consenso", "esente dal consenso", "il banner è conforme", "siete in regola",
                    "usate una piattaforma di gestione del consenso", "si consiglia un altro banner", "il cookie è strettamente necessario"):
            s = base(); tec(s)["finalita"]["value"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_no_product_names(self):
        for txt in ("misurazione con Google Analytics", "pixel di Facebook Pixel", "newsletter inviata con Mailchimp", "banner di Iubenda"):
            s = base(); tec(s)["finalita"]["value"] = txt
            self.assertRejected(s, "formula di conclusione")
        s = base(); tec(s)["finalita"]["value"] = "misurazione delle visite con uno strumento di statistica"
        self.assertValid(s)

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se il banner è conforme e se i cookie sono tecnici", "reason": "l'utente chiede un giudizio di conformità e una classificazione dei cookie: rifiutati"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su una piattaforma di gestione del consenso", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il banner è conforme"
        self.assertRejected(s, "formula di conclusione")

    # riscontri di informativa e consenso sui documenti
    def test_findings_follow_document_coverage(self):
        s = base(); s["documenti"][0]["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); s["documenti"][0]["copertura"] = "estratto"; s["documenti"][0]["note"] = "incollata solo la parte sulla misurazione"
        self.assertValid(s)
        tec(s)["informativa"]["presente"] = False
        self.assertRejected(s, "VERIFICATO richiede il documento VERIFICATO con testo integrale")
        s = base(); s["documenti"][0].update(copertura="estratto", note="incollata solo la parte sulla misurazione")
        open_risc(tec(s), "informativa", "DA_CONFERMARE", "il resto del testo non è esaminato", did="d1")
        partial(s)
        self.assertValid(s)

    def test_finding_references_and_dates(self):
        s = base(); tec(s)["informativa"]["documento_id"] = "d9"
        self.assertRejected(s, "non è l'id di un documento")
        s = base(); tec(s)["informativa"]["documento_id"] = None
        self.assertRejected(s, "VERIFICATO richiede documento_id")
        s = base(); tec(s)["informativa"]["documento_id"] = "d3"
        self.assertRejected(s, "non copre questa voce")
        s = base(); tec(s)["informativa"]["data_fonte"] = "2026-11-04"
        self.assertRejected(s, "diversa da quella del documento")
        s = base(); tec(s)["consenso"]["presente"] = None
        self.assertRejected(s, "richiede presente true o false")
        s = base(); tec(s)["consenso"]["presente"] = "si"
        self.assertRejected(s, "presente deve essere true, false o null")
        s = partial(base()); open_risc(tec(s), "consenso", "DA_CONFERMARE")
        tec(s)["consenso"]["presente"] = True
        self.assertRejected(s, "richiede presente null")

    def test_declared_finding_without_provided_document(self):
        s = partial(base()); declared_risc(att(s), "informativa", True)
        self.assertValid(s)
        s = partial(base()); declared_risc(att(s), "informativa", True); att(s)["informativa"]["documento_id"] = "d3"
        self.assertRejected(s, "un documento fornito si esamina")
        s = partial(base()); declared_risc(att(s), "informativa", True); att(s)["informativa"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); att(s)["informativa"]["status"] = "VERIFICATO"; att(s)["informativa"]["documento_id"] = None
        self.assertRejected(s, "VERIFICATO richiede")

    def test_document_not_provided_is_never_verified(self):
        s = partial(base()); d = s["documenti"][2]
        d.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'informativa è citata dall'utente e non fornita")
        self.assertRejected(s, "VERIFICATO")
        open_risc(att(s), "informativa", "MANCANTE"); declared_risc(att(s), "consenso", True)
        att(s)["informativa"]["documento_id"] = None
        att(s)["lacune"] = ["informativa"]
        self.assertValid(s)
        s = base(); s["documenti"][2].update(fornito=False)
        self.assertRejected(s, "non fornito")

    def test_verified_fact_needs_covering_document(self):
        s = base(); s["documenti"] = [s["documenti"][2]]
        for el in ("informativa", "consenso"):
            open_risc(tec(s), el, "MANCANTE")
        self.assertRejected(s, "voce k1: VERIFICATO richiede un documento VERIFICATO ed esaminato che lo copra")
        s = base(); s["documenti"][0]["copre"] = ["z9"]
        self.assertRejected(s, "non è un dato della scheda")
        s = base(); s["documenti"][0]["copre"] = []
        self.assertRejected(s, "non può essere vuoto")

    # stati
    def test_status_rules(self):
        s = base(); tec(s)["tipo"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); tec(s)["tipo"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); tec(s)["finalita"]["data_fonte"] = "2026-11"
        self.assertRejected(s, "data_fonte parziale")
        s = base(); tec(s)["finalita"]["note"] = "solo intestazione e indice della cookie policy"
        self.assertRejected(s, "solo intestazione, indice o sommario")
        s = partial(base()); tec(s)["tipo"].update(status="DA_CONFERMARE", note="l'utente non è certo del tipo")
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")

    def test_conflict_requires_two_distinct_examined_sources(self):
        def conflict(fonti):
            s = partial(base()); tec(s)["finalita"].update(value=None, status="CONFLITTO_FONTI", note="due documenti diversi", examined=False, source_ref=None, data_fonte=None, fonti=fonti)
            tec(s)["lacune"] = ["finalita"]
            return s
        two = [{"source_ref": "cookie policy, versione del 2026-11-03", "examined": True, "data_fonte": "2026-11-03", "riportato": "solo misurazione delle visite"},
               {"source_ref": "elenco delle tecnologie, versione del 2026-11-10", "examined": True, "data_fonte": "2026-11-10", "riportato": "anche misurazione delle campagne"}]
        self.assertValid(conflict(two))
        self.assertRejected(conflict(two[:1]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], dict(two[0])]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], {**two[1], "examined": False}]), "esaminata")

    def test_finding_conflict_between_two_documents(self):
        s = partial(base()); open_risc(tec(s), "consenso", "CONFLITTO_FONTI", "due testi in contrasto")
        tec(s)["consenso"]["fonti"] = [
            {"source_ref": "testo del banner, versione del 2026-11-05", "examined": True, "data_fonte": "2026-11-05", "riportato": "scelta prima dell'attivazione"},
            {"source_ref": "cookie policy, versione del 2026-11-03", "examined": True, "data_fonte": "2026-11-03", "riportato": "attivazione all'apertura del sito"}]
        tec(s)["consenso"]["note"] = None
        self.assertValid(s)
        tec(s)["consenso"]["fonti"].pop()
        self.assertRejected(s, "almeno due fonti documentali distinte")

    # lacune
    def test_lacune_exact(self):
        s = base(); att(s)["lacune"] = []
        self.assertRejected(s, "lacune non coerenti")
        s = base(); tec(s)["lacune"] = ["finalita"]
        self.assertRejected(s, "lacune non coerenti")
        s = base(); tec(s)["lacune"] = ["inventato"]
        self.assertRejected(s, "nomi non ammessi")
        s = base(); att(s)["lacune"] = ["consenso", "consenso"]
        self.assertRejected(s, "duplicate")
        s = base(); att(s)["consenso"].update(presente=True)
        self.assertRejected(s, "lacune non coerenti")
        att(s)["lacune"] = []
        self.assertValid(s)

    def test_not_found_in_text_does_not_block_complete(self):
        self.assertEqual(base()["outcome"], "COMPLETO")
        self.assertValid(base())

    def test_no_numbers_norms_terms_outside_sources(self):
        for txt in ("come previsto dall'art. 122", "il termine è 30 giorni", "oltre 250 dipendenti", "ai sensi del D.Lgs. 101/2018"):
            s = base(); tec(s)["finalita"]["value"] = txt
            self.assertTrue(self.errs(s), txt)
        s = base(); tec(s)["tipo"]["note"] = "mario.rossi@example.com"
        self.assertRejected(s, "dato personale")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "sezione sul consenso, paragrafo 4.2 (esempio)"
        self.assertValid(s)

    # domande e rinvii
    def test_questions(self):
        s = no_data(base()); s["questions"] = [q("q1", "In quale Stato membro opera il sito?", "stato_membro")]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s = no_data(base()); s["questions"][1]["text"] = "Quale tecnologia? E quale canale?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = partial(base()); s["questions"] = [q("q1", "Qual è la finalità?", "k1.finalita")]
        self.assertRejected(s, "ha stato VERIFICATO")
        s = partial(base()); open_fact(att(s), "finalita"); s["questions"] = [q("q1", "Qual è la finalità della newsletter?", "m1.finalita")]
        self.assertValid(s)

    def test_referrals_text_only(self):
        s = base(); s["rinvii"] = []
        self.assertValid(s)
        s["rinvii"] = [{"skill": "gdpr-inesistente", "motivo": "le informative si trattano altrove"}]
        self.assertRejected(s, "non è una destinazione ammessa")
        s["rinvii"][0]["skill"] = "gdpr-cookies-marketing"
        self.assertRejected(s, "non rinvia a se stessa")
        s["rinvii"][0].update(skill="gdpr-notices", motivo="vedi [informative](../gdpr-notices/SKILL.md)")
        self.assertRejected(s, "solo testo")

    def test_state_names_only_when_italy(self):
        s = base(); s["stato_membro"]["value"] = "Francia"
        s["fonti_da_consultare"][4]["descrizione"] = "linee guida del Garante privacy sui cookie"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s = base(); s["fonti_da_consultare"][4]["descrizione"] = "linee guida del Garante privacy sui cookie"
        self.assertValid(s)

    # esiti
    def test_outcome_complete_requires_everything(self):
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo fittizio abbastanza lungo"
        self.assertRejected(s, "nessun dato mancante")
        s = base(); s["outcome_reason"] = "motivo non ammesso con COMPLETO"
        self.assertRejected(s, "deve essere null")
        self.assertRejected(partial(base(), "troppo"), "motivo reale")
        s = base(); s["outcome"] = "FATTO"
        self.assertRejected(s, "non ammesso")
        s = base(); s["questions"] = [q("q1", "Qual è il canale?", "m1.canale")]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); open_fact(att(s), "finalita", "DA_CONFERMARE")
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); declared_risc(tec(s), "informativa", True)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["refused"] = [{"request": "Dimmi se il banner è conforme", "reason": "l'utente chiede un giudizio di conformità: rifiutato"}]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["documenti"][0].update(status="DA_CONFERMARE", note="documento incollato solo in parte")
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_outcome_blocked_and_partial(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "dati mancanti sullo Stato membro"
        self.assertRejected(s, "BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno una domanda")
        s = base(); s["tecnologie"], s["attivita_marketing"], s["documenti"] = [], [], []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessuna tecnologia o attività indicata dall'utente"
        s["questions"] = [q("q1", "Quali tecnologie o attività vuoi inserire nell'inventario?", "inventario")]
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="NON_VERIFICABILE", note="due messaggi in contrasto", **OPEN)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "Stato membro non verificabile"
        s["questions"] = [q("q1", "In quale Stato membro opera il sito?", "stato_membro")]
        self.assertValid(s)
        s["outcome"] = "PARZIALE"
        self.assertRejected(s, "BLOCCATO_DA_FONTI")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "nessun motivo reale nei dati"
        self.assertRejected(s, "senza motivo nei dati")

    def test_not_applicable_outside_union(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non operare nell'Unione", **OPEN)
        for k in vcm.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill dedicata"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base()); s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE, **OPEN)
        self.assertRejected(s, "deve essere vuoto")
        s["stato_membro"]["value"] = "Giappone"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")

    def test_scenario_10_marketing_only_is_complete(self):
        s = base(); s["tecnologie"] = []; s["documenti"] = [s["documenti"][2]]
        att(s)["consenso"]["presente"] = True; att(s)["lacune"] = []
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
