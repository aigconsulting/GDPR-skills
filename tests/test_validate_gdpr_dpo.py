import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vdpo", ROOT / "scripts" / "validate_gdpr_dpo.py")
vdpo = importlib.util.module_from_spec(spec); spec.loader.exec_module(vdpo)
EXAMPLE_PATH = ROOT / "gdpr-dpo/references/example-dpo.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
OPEN = dict(examined=False, source_ref=None, data_fonte=None, fonti=[])


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni fatti sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def fatto(s, name):
    return s["fatti"][name]


def open_fatto(s, name, status="MANCANTE", note=None):
    fatto(s, name).update(value=None, status=status, note=note if status != "MANCANTE" else None, **OPEN)
    s["lacune"] = sorted(set(s["lacune"]) | {name})
    return s


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e soggetto non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["ente"].update(value=None, status="MANCANTE", note=None, **OPEN)
    for k in vdpo.FATTI:
        fatto(s, k).update(value=None, status="MANCANTE", note=None, **OPEN)
    s["lacune"] = sorted(vdpo.FATTI)
    s["documenti"], s["fonti_da_consultare"] = [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Per quale ente vuoi la scheda?", "ente")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vdpo.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_dpo.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["fatti"]
        self.assertRejected(s, "campo mancante 'fatti'")
        s = base(); del s["fatti"]["risorse"]
        self.assertRejected(s, "campo mancante 'risorse'")
        s = base(); s["fatti"]["valutazione"] = fatto(s, "risorse")
        self.assertRejected(s, "campo sconosciuto 'valutazione'")
        s = base(); del s["documenti"][0]["copre"]
        self.assertRejected(s, "campo mancante 'copre'")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            for name in ("compiti", "risorse", "indipendenza_dichiarata"):
                s = base(); fatto(s, name)["value"] = ph
                self.assertRejected(s, name)
            s = base(); s["ente"]["value"] = ph
            self.assertRejected(s, "ente")
        self.assertValid(open_fatto(partial(base()), "risorse"))
        self.assertValid(no_data(base()))
        s = base(); fatto(s, "risorse")["value"] = "tempo"
        self.assertValid(s)

    # tipi dei fatti
    def test_boolean_date_enum_facts(self):
        s = base(); fatto(s, "designazione")["value"] = "si"
        self.assertRejected(s, "value deve essere true, false o null")
        for ok in ("2025", "2025-09", "2025-09-01"):
            s = base(); fatto(s, "data_comunicazione")["value"] = ok
            self.assertValid(s)
        for bad in ("settembre 2025", "l'anno scorso", "2025-13", "01/09/2025", "n.d."):
            s = base(); fatto(s, "data_comunicazione")["value"] = bad
            self.assertRejected(s, "data reale")
        s = base(); fatto(s, "figura")["value"] = "misto"
        self.assertRejected(s, "non ammesso")
        s = base(); fatto(s, "data_designazione")["data_fonte"] = "2026-10"
        self.assertRejected(s, "data_fonte parziale")

    def test_declared_not_designated_keeps_dependent_null(self):
        s = base(); fatto(s, "designazione")["value"] = False
        self.assertRejected(s, "la designazione è dichiarata false")
        s = base(); fatto(s, "designazione")["value"] = False
        for k in vdpo.DERIVATI_DESIGNAZIONE:   # prova cieca 2026-12-12: tutti i fatti derivati NON_APPLICABILE con nota
            fatto(s, k).update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 che non c'è un responsabile", **OPEN)
        self.assertValid(s)
        fatto(s, "comunicazione_autorita").update(value=False, status="DICHIARATO")
        self.assertRejected(s, "il fatto è NON_APPLICABILE")
        fatto(s, "comunicazione_autorita").update(value=None, status="MANCANTE", note=None)
        self.assertRejected(s, "il fatto è NON_APPLICABILE")
        s = base(); fatto(s, "comunicazione_autorita")["value"] = False
        self.assertRejected(s, "la comunicazione è dichiarata false")

    # stati ed evidenza
    def test_status_rules(self):
        s = base(); fatto(s, "risorse")["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); fatto(s, "risorse")["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); fatto(s, "risorse")["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso")
        s = base(); fatto(s, "risorse")["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso")
        s = base(); fatto(s, "risorse")["status"] = "PROBABILE"
        self.assertRejected(s, "fuori dal vocabolario")
        s = partial(base()); fatto(s, "risorse").update(status="DA_CONFERMARE", note="l'utente non è certo del tempo dedicato")
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        fatto(s, "risorse")["value"] = None; s["lacune"] = ["risorse"]
        self.assertValid(s)
        s = base(); fatto(s, "compiti")["data_fonte"] = None
        self.assertRejected(s, "fonte esaminata richiede source_ref e data_fonte")
        s = base(); fatto(s, "compiti")["note"] = "solo intestazione e indice del documento"
        self.assertRejected(s, "solo intestazione, indice o sommario")

    def test_conflict_requires_two_distinct_examined_sources(self):
        def conflict(fonti):
            s = partial(base()); fatto(s, "compiti").update(value=None, status="CONFLITTO_FONTI", note="due documenti diversi", examined=False, source_ref=None, data_fonte=None, fonti=fonti)
            s["lacune"] = ["compiti"]
            s["documenti"][2]["copre"] = ["risorse"]
            return s
        two = [{"source_ref": "mansionario, versione del 2026-09-01", "examined": True, "data_fonte": "2026-09-01", "riportato": "compiti limitati alla consulenza"},
               {"source_ref": "atto di designazione, versione del 2026-10-01", "examined": True, "data_fonte": "2026-10-01", "riportato": "compiti anche di sorveglianza"}]
        self.assertValid(conflict(two))
        self.assertRejected(conflict(two[:1]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], dict(two[0])]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], {**two[1], "examined": False}]), "esaminata")

    # documenti
    def test_documents_coverage(self):
        s = base(); s["documenti"][0]["copertura"] = "solo_indice"
        self.assertRejected(s, "lo stato massimo è DA_CONFERMARE")
        s = base(); s["documenti"][0]["copertura"] = None
        self.assertRejected(s, "copertura richiesta")
        s = base(); s["documenti"][0]["copertura"] = "parziale"
        self.assertRejected(s, "non ammessa")
        s = base(); s["documenti"][0]["copertura"] = "estratto"
        self.assertRejected(s, "estratto VERIFICATO richiede una nota")
        s["documenti"][0]["note"] = "incollata solo la parte sulla data e sulla designazione"
        self.assertValid(s)

    def test_document_not_provided_is_never_verified(self):
        s = partial(base()); d = s["documenti"][0]
        d.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'atto è citato dall'utente e non fornito")
        self.assertRejected(s, "VERIFICATO richiede un documento VERIFICATO")
        open_fatto(s, "designazione"); fatto(s, "designazione")["value"] = True
        s = partial(base()); d = s["documenti"][0]
        d.update(fornito=False, copertura=None, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note="l'atto è citato dall'utente e non fornito")
        fatto(s, "data_designazione").update(value="2025-09", status="DICHIARATO", note=NOTE, **OPEN)
        self.assertValid(s)
        s = base(); s["documenti"][0].update(fornito=False)
        self.assertRejected(s, "non fornito")

    def test_document_provided_by_chat_only_is_not_verified(self):
        s = base(); s["documenti"][0].update(fornito=True, status="DICHIARATO", examined=False, source_ref=None, data_fonte=None, note=NOTE)
        self.assertRejected(s, "un documento fornito si esamina")

    def test_copre_references_exist(self):
        s = base(); s["documenti"][0]["copre"] = ["inesistente"]
        self.assertRejected(s, "non è un dato della scheda")
        s = base(); s["documenti"][0]["copre"] = []
        self.assertRejected(s, "non può essere vuoto")
        s = base(); s["documenti"][2]["copre"] = ["risorse"]
        self.assertRejected(s, "fatto compiti: VERIFICATO richiede un documento")
        s = base(); s["documenti"][0]["categoria"] = "parere"
        self.assertRejected(s, "categoria")

    # lacune
    def test_lacune_exact(self):
        s = partial(base()); open_fatto(s, "risorse"); s["lacune"] = []
        self.assertRejected(s, "lacune non coerenti")
        s = base(); s["lacune"] = ["risorse"]
        self.assertRejected(s, "lacune non coerenti")
        s = partial(base()); open_fatto(s, "risorse"); s["lacune"].append("inventato")
        self.assertRejected(s, "nomi non ammessi")
        s = partial(base()); open_fatto(s, "risorse"); s["lacune"].append("risorse")
        self.assertRejected(s, "duplicate")
        self.assertValid(open_fatto(partial(base()), "risorse"))

    # nessun giudizio su obbligo di nomina, indipendenza, conflitti, risorse
    def test_no_judgement_keys_and_phrases(self):
        for key in ("obbligo_nomina", "nomina_obbligatoria", "indipendenza", "conflitto_interessi", "conformita", "adeguatezza", "punteggio", "parere"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo")
        for txt in ("il DPO è indipendente", "il responsabile della protezione dei dati risulta in conflitto", "l'indipendenza è garantita",
                    "c'è un conflitto d'interessi", "la nomina è obbligatoria", "dovete nominare un DPO", "non siete tenuti a nominare il DPO",
                    "le risorse sono sufficienti", "le risorse risultano adeguate", "la nomina è valida", "la designazione è corretta",
                    "siete in regola", "si consiglia di nominare un DPO esterno", "il DPO è compatibile con il ruolo"):
            s = base(); fatto(s, "risorse")["value"] = txt
            self.assertRejected(s, "formula di conclusione")

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi se dobbiamo nominare il DPO e se è indipendente", "reason": "l'utente chiede un giudizio sull'obbligo di nomina e sull'indipendenza: rifiutato"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un professionista da incaricare", "reason": "richiesta di una raccomandazione su un incarico"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "il DPO è indipendente"
        self.assertRejected(s, "formula di conclusione")

    def test_no_numbers_norms_terms_outside_sources(self):
        for txt in ("come previsto dall'art. 37", "il termine è 30 giorni", "sanzione di 10 euro", "oltre 250 dipendenti", "ai sensi del D.Lgs. 101/2018"):
            s = base(); fatto(s, "compiti")["value"] = txt
            e = self.errs(s)
            self.assertTrue(e, txt)
        s = base(); fatto(s, "risorse")["note"] = "mario.rossi@example.com"
        self.assertRejected(s, "dato personale")
        s = base(); s["fonti_da_consultare"][0]["riferimento_fonte"] = "sezione sul responsabile, paragrafo 4.2 (esempio)"
        self.assertValid(s)

    # domande e rinvii
    def test_questions(self):
        s = no_data(base())
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "servono almeno 2 domande")
        s = no_data(base()); s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s = no_data(base()); s["questions"][1]["text"] = "Quale ente? E quale ruolo?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = no_data(base()); s["questions"][1]["resolves"] = "inesistente"
        self.assertRejected(s, "resolves")
        s = partial(base()); s["questions"] = [q("q1", "Quante risorse sono dedicate?", "risorse")]
        self.assertRejected(s, "ha stato DICHIARATO")
        s = no_data(base()); s["questions"].append(q("q3", "Chi è il responsabile?", "designazione"))
        self.assertValid(s)
        s["questions"] += [q("q4", "Quando è stato designato?", "data_designazione")]
        self.assertRejected(s, "massimo 3")

    def test_referrals_text_only(self):
        s = base(); s["rinvii"] = [{"skill": "gdpr-ropa", "motivo": "il registro dei trattamenti si tratta nella skill dedicata"}]
        self.assertValid(s)
        s["rinvii"][0]["skill"] = "gdpr-inesistente"
        self.assertRejected(s, "non è una destinazione ammessa")
        s["rinvii"][0]["skill"] = "gdpr-dpo"
        self.assertRejected(s, "non rinvia a se stessa")
        s["rinvii"][0].update(skill="gdpr-ropa", motivo="vedi [registro](../gdpr-ropa/SKILL.md)")
        self.assertRejected(s, "solo testo")

    def test_state_names_only_when_italy(self):
        s = base(); s["stato_membro"]["value"] = "Francia"
        s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante privacy sulla comunicazione"
        self.assertRejected(s, "nome di fonte o autorità italiana")
        s = base(); s["fonti_da_consultare"][3]["descrizione"] = "pagina del Garante privacy sulla comunicazione"
        self.assertValid(s)

    # esiti
    def test_outcome_complete_requires_everything(self):
        self.assertValid(base())
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo fittizio abbastanza lungo"
        self.assertRejected(s, "nessun dato mancante")
        s = base(); s["outcome_reason"] = "motivo non ammesso con COMPLETO"
        self.assertRejected(s, "deve essere null")
        s = partial(base(), "troppo"); self.assertRejected(s, "motivo reale")
        s = base(); s["outcome"] = "FATTO"
        self.assertRejected(s, "non ammesso")
        s = base(); s["questions"] = [q("q1", "Quando è stato designato?", "data_designazione")]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["fonti_da_consultare"][1].update(status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); fatto(s, "risorse").update(value=None, status="DA_CONFERMARE", note="da confermare", **OPEN); s["lacune"] = ["risorse"]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["refused"] = [{"request": "Dimmi se la nomina è dovuta", "reason": "l'utente chiede un parere sull'obbligo: rifiutato"}]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["documenti"][0].update(copertura="estratto", note="incollata solo la parte sulla data")
        self.assertValid(s)
        s["documenti"][0].update(status="DA_CONFERMARE", note="documento incollato solo in parte")
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_outcome_blocked_and_partial(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "dati mancanti sullo Stato membro"
        self.assertRejected(s, "BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno una domanda")
        s = base(); s["ente"].update(value=None, status="DA_CONFERMARE", note="l'utente cita solo la sigla di un gruppo", **OPEN)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "soggetto della scheda non confermato"
        s["questions"] = [q("q1", "Per quale società del gruppo vuoi la scheda?", "ente")]
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="NON_VERIFICABILE", note="due messaggi in contrasto", **OPEN)
        s["outcome"], s["outcome_reason"] = "PARZIALE", "Stato membro non verificabile"
        self.assertRejected(s, "BLOCCATO_DA_FONTI")
        s["outcome"] = "BLOCCATO_DA_FONTI"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertValid(s)
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "nessun motivo reale nei dati"
        self.assertRejected(s, "senza motivo nei dati")

    def test_not_applicable_outside_union(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non operare nell'Unione", **OPEN)
        for k in vdpo.FATTI:
            fatto(s, k).update(value=None, status="MANCANTE", note=None, **OPEN)
        for k in vdpo.OPERATIONAL:
            s[k] = []
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base()); s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE, **OPEN)
        self.assertRejected(s, "deve essere vuoto")
        s["stato_membro"]["value"] = "Giappone"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")

    def test_example_values_not_reused_as_chat_verified(self):
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")

    def test_scenario_10_declared_no_dpo_is_complete(self):
        s = base()
        fatto(s, "designazione").update(value=False)
        for k in ("data_designazione", "figura", "comunicazione_autorita", "data_comunicazione", "compiti", "risorse", "indipendenza_dichiarata"):
            fatto(s, k).update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non aver designato un responsabile", **OPEN)
        s["documenti"] = []
        self.assertValid(s)


if __name__ == "__main__":
    unittest.main()
