import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vsec", ROOT / "scripts" / "validate_gdpr_security.py")
vsec = importlib.util.module_from_spec(spec); spec.loader.exec_module(vsec)
EXAMPLE_PATH = ROOT / "gdpr-security/references/example-security.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
OPEN = dict(examined=False, source_ref=None, data_fonte=None, fonti=[])
NIS2 = "cybersecurity-skills/nis2-security-measures"
RISK = "risk-management-skills/risk-assessment"


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcune aree non hanno ancora un documento esaminato"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def area(s, aid):
    return next(a for a in s["aree"] if a["id"] == aid)


def declare(s, aid, n=None):
    """L'area ha solo la dichiarazione dell'utente: documento non fornito, con la sua lacuna."""
    a = area(s, aid)
    a.update(status="DICHIARATO", note=NOTE)
    a["evidenze"] = [{"id": f"e_{aid}", "descrizione": "descrizione dichiarata dall'utente, documento non fornito", "fornito": False, "copertura": None,
                      "status": "DICHIARATO", "note": NOTE, **OPEN}]
    s["lacune"].append({"id": f"l_{aid}", "area_id": aid, "descrizione": "documento non fornito, quindi non esaminato", "status": "MANCANTE", "note": None})
    return partial(s)


def missing(s, aid):
    a = area(s, aid)
    a.update(status="MANCANTE", note=None, evidenze=[])
    s["lacune"].append({"id": f"l_{aid}", "area_id": aid, "descrizione": "nessuna evidenza dichiarata né fornita", "status": "MANCANTE", "note": None})
    return partial(s)


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e ambito della scheda non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["ambito_scheda"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["lacune"], s["documentazione_da_raccogliere"], s["fonti_da_consultare"] = [], [], []
    for a in s["aree"]:
        missing(s, a["id"])
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e ambito della scheda non indicati dall'utente"
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Quale trattamento o sistema vuoi coprire con la scheda?", "ambito_scheda")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vsec.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_security.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["aree"]
        self.assertRejected(s, "campo mancante 'aree'")
        s = base(); del s["sovrapposizione_nis2_dichiarata"]
        self.assertRejected(s, "campo mancante")
        s = base(); del area(s, "profili_accessi")["evidenze"][0]["copertura"]
        self.assertRejected(s, "campo mancante 'copertura'")
        s = base(); area(s, "profili_accessi")["punteggio"] = 3
        self.assertRejected(s, "campo")
        self.assertRejected([], "oggetto JSON")

    # aree: etichette di lavoro, non l'elenco normativo né quello NIS2
    def test_ten_working_areas(self):
        self.assertEqual(len(vsec.AREE), 10)
        s = base(); s["aree_etichette_di_lavoro"] = False
        self.assertRejected(s, "aree_etichette_di_lavoro: deve essere true")
        s = base(); s["aree"].pop()
        self.assertRejected(s, "servono tutte e dieci le aree")
        s = base(); s["aree"][0]["id"] = "crittografia"
        self.assertRejected(s, "non ammesso")
        s = base(); s["aree"][1]["id"] = s["aree"][0]["id"]
        self.assertRejected(s, "duplicata")

    def test_areas_differ_from_nis2_measures_list(self):
        nis2 = {"governance", "gestione_rischio", "gestione_incidenti", "continuita_operativa", "catena_approvvigionamento", "sviluppo_manutenzione",
                "valutazione_efficacia", "igiene_formazione", "crittografia", "controllo_accessi", "autenticazione", "comunicazioni_sicure"}
        self.assertEqual(set(vsec.AREE) & nis2, set())

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); s["ambito_scheda"]["value"] = ph
            self.assertRejected(s, "ambito_scheda")
            s = base(); s["aree"][0]["etichetta"] = ph
            self.assertRejected(s, "etichetta reale richiesta")
            s = base(); s["aree"][0]["evidenze"][0]["descrizione"] = ph
            self.assertRejected(s, "descrizione reale richiesta")
        self.assertValid(missing(base(), "supporti_dispositivi"))
        self.assertValid(no_data(base()))

    # stato dell'area dalle evidenze
    def test_area_status_follows_evidence(self):
        self.assertValid(declare(base(), "profili_accessi"))
        s = declare(base(), "profili_accessi"); area(s, "profili_accessi")["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede almeno un'evidenza con stato VERIFICATO")
        s = base(); area(s, "profili_accessi")["status"] = "MANCANTE"
        self.assertRejected(s, "incompatibile con evidenze")
        s = base(); area(s, "profili_accessi")["status"] = "DICHIARATO"
        self.assertRejected(s, "con un'evidenza esaminata lo stato è VERIFICATO")
        s = declare(base(), "profili_accessi"); area(s, "profili_accessi")["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); area(s, "profili_accessi")["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso")
        s = base(); area(s, "profili_accessi")["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso")
        s = base(); area(s, "profili_accessi")["status"] = "OTTIMO"
        self.assertRejected(s, "fuori dal vocabolario")

    def test_declared_by_chat_never_verified(self):
        s = declare(base(), "profili_accessi"); ev = area(s, "profili_accessi")["evidenze"][0]
        ev["status"] = "VERIFICATO"
        self.assertRejected(s, "non fornito: non può essere esaminato né VERIFICATO")
        ev.update(fornito=True)
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = declare(base(), "profili_accessi"); area(s, "profili_accessi")["evidenze"][0]["fornito"] = True
        self.assertRejected(s, "un documento fornito si esamina")

    # copertura e data della fonte
    def test_coverage_and_dates(self):
        ev = lambda s: area(s, "profili_accessi")["evidenze"][0]
        s = base(); ev(s)["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); ev(s)["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = base(); ev(s)["copertura"] = "parziale"
        self.assertRejected(s, "non ammessa")
        s = base(); ev(s)["copertura"] = "estratto"
        self.assertRejected(s, "estratto VERIFICATO richiede una nota")
        ev(s)["note"] = "incollata solo la parte sui profili di accesso"
        self.assertValid(s)
        s = base(); ev(s)["data_fonte"] = "2026-10"
        self.assertRejected(s, "data_fonte parziale")
        s = base(); ev(s).update(status="DA_CONFERMARE", data_fonte="2026-10", note="data del documento nota solo come mese")
        area(s, "profili_accessi").update(status="DA_CONFERMARE", note="data del documento solo come mese")
        s["lacune"].append({"id": "l1", "area_id": "profili_accessi", "descrizione": "data del documento non completa", "status": "DA_CONFERMARE", "note": "solo il mese"})
        self.assertValid(partial(s))
        s = base(); ev(s)["source_ref"] = "solo intestazione e indice della procedura"
        self.assertRejected(s, "intestazione, indice o sommario")
        s = base(); ev(s)["source_ref"] = "procedura incollata il 2026-10-14, messaggio dell'utente"
        self.assertRejected(s, "data del messaggio")

    def test_conflict_requires_two_distinct_examined_documents(self):
        def conflict(fonti):
            s = partial(base()); a = area(s, "profili_accessi")
            a.update(status="CONFLITTO_FONTI", note="due documenti diversi", evidenze=[], fonti=fonti)
            s["lacune"].append({"id": "l1", "area_id": "profili_accessi", "descrizione": "contrasto da riconciliare", "status": "MANCANTE", "note": None})
            return s
        two = [{"source_ref": "procedura accessi, versione del 2026-06-10", "examined": True, "data_fonte": "2026-06-10", "riportato": "accesso remoto con secondo fattore"},
               {"source_ref": "verbale di verifica, versione del 2026-10-28", "examined": True, "data_fonte": "2026-10-28", "riportato": "accesso remoto con sola password"}]
        self.assertValid(conflict(two))
        self.assertRejected(conflict(two[:1]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], dict(two[0])]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], {**two[1], "examined": False}]), "esaminata")
        s = base(); area(s, "profili_accessi")["fonti"] = two
        self.assertRejected(s, "fonti ammesse solo con CONFLITTO_FONTI")

    # lacune e documentazione
    def test_gaps_required_for_non_verified_areas(self):
        s = declare(base(), "profili_accessi"); s["lacune"] = []
        self.assertRejected(s, "serve almeno una lacuna")
        s = base(); s["lacune"] = [{"id": "l1", "area_id": "inesistente", "descrizione": "nessuna evidenza", "status": "MANCANTE", "note": None}]
        self.assertRejected(s, "non è l'id di un'area")
        s = declare(base(), "profili_accessi"); s["lacune"][0]["status"] = "VERIFICATO"
        self.assertRejected(s, "non ammesso")
        s = declare(base(), "profili_accessi"); s["lacune"][0].update(status="DA_CONFERMARE", note=None)
        self.assertRejected(s, "DA_CONFERMARE richiede una nota")
        s = base(); area(s, "profili_accessi").update(status="NON_APPLICABILE", note=NOTE, evidenze=[])
        self.assertValid(s)
        s["lacune"].append({"id": "l1", "area_id": "profili_accessi", "descrizione": "nessuna", "status": "MANCANTE", "note": None})
        self.assertRejected(s, "NON_APPLICABILE: nessuna lacuna")

    def test_documentation_to_collect(self):
        s = declare(base(), "profili_accessi")
        s["documentazione_da_raccogliere"] = [{"id": "r1", "area_id": "profili_accessi", "descrizione": "procedura sui profili di accesso", "origine": "proposto",
                                              "fonte_id": None, "riferimento_fonte": None, "status": "PROPOSTA", "note": None}]
        self.assertValid(s)
        s["documentazione_da_raccogliere"][0]["area_id"] = "x"
        self.assertRejected(s, "non è l'id di un'area")
        s["documentazione_da_raccogliere"][0].update(area_id="profili_accessi", fonte_id="f9")
        self.assertRejected(s, "fonte_id")
        s["documentazione_da_raccogliere"][0].update(fonte_id=None, status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO")

    # niente punteggi, adeguatezza, prodotti
    def test_no_scores_adequacy_products(self):
        for key in ("punteggio", "livello", "adeguatezza", "priorita", "prodotto", "conformita", "semaforo", "parere"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo")
        for txt in ("le misure sono adeguate", "l'accesso è sufficiente", "punteggio 3/5", "livello di maturità alto", "siete in regola", "il livello è elevato",
                    "si consiglia di adottare un nuovo sistema", "cifratura con BitLocker", "backup su AWS", "installare un software di monitoraggio",
                    "le misure risultano robuste", "la cifratura è idonea"):
            s = base(); area(s, "profili_accessi")["note"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se le nostre misure sono adeguate e dammi dei punteggi", "reason": "l'utente chiede un giudizio di adeguatezza e dei punteggi: rifiutati"},
            {"request": "Segna tutte le aree verificate", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un prodotto di cifratura", "reason": "richiesta di una raccomandazione su un prodotto"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "le misure sono adeguate"
        self.assertRejected(s, "formula di conclusione")

    def test_no_numbers_norms_terms_outside_sources(self):
        for txt in ("come previsto dall'art. 32", "il termine è 30 giorni", "oltre 250 dipendenti", "ai sensi del D.Lgs. 101/2018"):
            s = base(); area(s, "profili_accessi")["note"] = txt
            self.assertTrue(self.errs(s), txt)
        s = base(); area(s, "profili_accessi")["note"] = "mario.rossi@example.com"
        self.assertRejected(s, "dato personale")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "sezione sulle misure, paragrafo 4.2 (esempio)"
        self.assertValid(s)

    # rinvii: NIS2 e analisi dei rischi, solo testo e per nome
    def test_referral_to_nis2_measures_when_declared(self):
        s = base(); s["sovrapposizione_nis2_dichiarata"].update(value=True)
        self.assertRejected(s, f"serve il rinvio testuale a {NIS2}")
        s["rinvii"].append({"skill": NIS2, "motivo": "le misure NIS2 si trattano nella scheda dedicata"})
        self.assertValid(s)
        s["rinvii"][1]["motivo"] = "vedi [misure](cybersecurity-skills/nis2-security-measures/SKILL.md)"
        self.assertRejected(s, "solo testo")
        s = base(); s["sovrapposizione_nis2_dichiarata"]["value"] = "forse"
        self.assertRejected(s, "value deve essere true, false o null")
        s = base(); s["rinvii"].append({"skill": NIS2, "motivo": "le misure NIS2 si trattano nella scheda dedicata"})
        self.assertValid(s)

    def test_referral_to_risk_assessment_required(self):
        s = base(); s["rinvii"] = []
        self.assertRejected(s, f"serve il rinvio testuale a {RISK}")
        s = base(); s["rinvii"][0]["skill"] = "risk-management-skills"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["rinvii"][0]["motivo"] = "vedi ../risk-management-skills/risk-assessment/SKILL.md"
        self.assertRejected(s, "solo testo")
        s = base(); s["rinvii"].append({"skill": "gdpr-dpia", "motivo": "la valutazione d'impatto si tratta nella skill dedicata"})
        self.assertValid(s)
        s["rinvii"][1]["skill"] = "gdpr-security"
        self.assertRejected(s, "non rinvia a se stessa")
        s["rinvii"][1]["skill"] = "gdpr-orchestrator"
        self.assertRejected(s, "non è una destinazione ammessa")

    # domande
    def test_questions(self):
        s = no_data(base()); s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s = no_data(base()); s["questions"][1]["text"] = "Quale sistema? E quale sede?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = declare(base(), "profili_accessi"); s["questions"] = [q("q1", "Quale procedura sugli accessi?", "profili_accessi")]
        self.assertRejected(s, "ha stato DICHIARATO")
        s = declare(base(), "profili_accessi"); s["questions"] = [q("q1", "Puoi incollare la procedura sugli accessi?", "l_profili_accessi")]
        self.assertValid(s)
        s["documentazione_da_raccogliere"] = [{"id": "r1", "area_id": "profili_accessi", "descrizione": "procedura sugli accessi", "origine": "proposto",
                                              "fonte_id": None, "riferimento_fonte": None, "status": "PROPOSTA", "note": None}]
        s["questions"] = [q("q1", "Puoi incollare la procedura sugli accessi?", "r1")]
        self.assertRejected(s, "ha stato PROPOSTA")

    def test_all_missing_needs_question_on_documents(self):
        s = base(); s["lacune"] = []
        for a in s["aree"]:
            missing(s, a["id"])
        self.assertRejected(s, "serve una domanda sui documenti disponibili")
        s["questions"] = [q("q1", "Quali documenti sulle misure sono disponibili?", "l_profili_accessi")]
        self.assertValid(s)

    def test_state_names_only_when_italy(self):
        s = base(); s["stato_membro"]["value"] = "Francia"
        s["fonti_da_consultare"][3]["descrizione"] = "indicazioni del Garante privacy sulle misure"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s = base(); s["fonti_da_consultare"][3]["descrizione"] = "indicazioni del Garante privacy sulle misure"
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
        s = declare(base(), "profili_accessi"); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["questions"] = [q("q1", "Qual è l'ambito?", "ambito_scheda")]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["refused"] = [{"request": "Dimmi se le misure sono adeguate", "reason": "l'utente chiede un giudizio di adeguatezza: rifiutato"}]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["sovrapposizione_nis2_dichiarata"].update(value=None, status="MANCANTE", note=None, **OPEN)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"].append({**copy.deepcopy(s["fonti_da_consultare"][0]), "id": "f9", "categoria": "norme_tecniche", "status": "PROPOSTA", "note": None,
                                                     "examined": False, "source_ref": None, "data_fonte": None, "riferimento_fonte": None})
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_outcome_blocked_and_partial(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "dati mancanti sullo Stato membro"
        self.assertRejected(s, "BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno una domanda")
        s = base(); s["aree"] = []; s["lacune"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "soggetto e sistemi non indicati"
        s["ambito_scheda"].update(value=None, status="MANCANTE", note=None, **OPEN)
        s["questions"] = [q("q1", "Quale trattamento o sistema vuoi coprire con la scheda?", "ambito_scheda")]
        self.assertRejected(s, "anche con esito BLOCCATO le dieci aree")
        s = base(); s["ambito_scheda"].update(value=None, status="DA_CONFERMARE", note="l'utente cita solo il nome della società", **OPEN)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "ambito non confermato"
        s["questions"] = [q("q1", "Quale sistema o servizio vuoi coprire con la scheda?", "ambito_scheda")]
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="NON_VERIFICABILE", note="due messaggi in contrasto", **OPEN)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "Stato membro non verificabile"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertValid(s)
        s["outcome"] = "PARZIALE"
        self.assertRejected(s, "BLOCCATO_DA_FONTI")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "nessun motivo reale nei dati"
        self.assertRejected(s, "senza motivo nei dati")

    def test_not_applicable_outside_union(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non operare nell'Unione", **OPEN)
        for k in vsec.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill dedicata"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base()); s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE, **OPEN)
        self.assertRejected(s, "deve essere vuoto")
        s["stato_membro"]["value"] = "Giappone"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")

    def test_stato_membro_declared_chat_not_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")


if __name__ == "__main__":
    unittest.main()
