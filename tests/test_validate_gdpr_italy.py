import copy, importlib.util, json, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vit_ly", ROOT / "scripts" / "validate_gdpr_italy.py")
vly = importlib.util.module_from_spec(spec); spec.loader.exec_module(vly)
EXAMPLE_PATH = ROOT / "gdpr-italy/references/example-italy.json"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
NOTE = "dichiarato nel messaggio dell'utente del 2026-12-11"
OPEN = dict(examined=False, source_ref=None, data_fonte=None, fonti=[])
PROPOSTA = dict(status="PROPOSTA", note=None, examined=False, source_ref=None, data_fonte=None, riferimento_fonte=None)


def base():
    return copy.deepcopy(EXAMPLE)


def q(i, text, res):
    return {"id": i, "text": text, "resolves": res}


def partial(s, reason="alcuni elementi sono ancora da raccogliere"):
    s["outcome"], s["outcome_reason"] = "PARZIALE", reason
    return s


def amb(s, i=0):
    return s["ambiti"][i]


def open_fatto(s, status="MANCANTE", note="l'utente non è certo del trattamento"):
    a = amb(s)
    a["fatto"].update(value=None, status=status, note=None if status == "MANCANTE" else note, **OPEN)
    a["lacune"] = sorted(set(a["lacune"]) | {"fatto"})
    return s


def unexamined_sources(s):
    """Le fonti collegate all'ambito non sono ancora esaminate."""
    for f in s["fonti_da_consultare"]:
        f.update(**PROPOSTA)
    amb(s)["lacune"] = sorted(set(amb(s)["lacune"]) | {"fonte_nazionale"})
    return partial(s, "le fonti nazionali non sono ancora state consultate")


def other_state(s, value="Francia"):
    s["stato_membro"].update(value=value, status="DICHIARATO", note=NOTE, **OPEN)
    for k in vly.OPERATIONAL:
        s[k] = []
    return partial(s, "Stato membro dichiarato diverso dall'Italia: la skill non si applica")


def no_data(s):
    s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro e ambiti non indicati dall'utente"
    s["stato_membro"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["procedimento_autorita_dichiarato"].update(value=None, status="MANCANTE", note=None, **OPEN)
    s["ambiti"], s["fonti_da_consultare"] = [], []
    s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro"),
                      q("q2", "Per quale settore o trattamento vuoi la scheda?", "ambiti")]
    return s


class Validator(unittest.TestCase):
    def errs(self, s):
        return vly.validate(s)

    def assertRejected(self, s, fragment):
        e = self.errs(s)
        self.assertTrue(any(fragment in x for x in e), (fragment, e))

    def assertValid(self, s):
        self.assertEqual(self.errs(s), [])

    def test_example_passes(self):
        self.assertValid(base())

    def test_cli_pass_and_fail(self):
        script = str(ROOT / "scripts/validate_gdpr_italy.py")
        r = subprocess.run([sys.executable, script, str(EXAMPLE_PATH)], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "PASS"))
        r = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_exact_keys(self):
        s = base(); s["extra"] = 1
        self.assertRejected(s, "campo sconosciuto 'extra'")
        s = base(); del s["ambiti"]
        self.assertRejected(s, "campo mancante 'ambiti'")
        s = base(); del amb(s)["fonti_ids"]
        self.assertRejected(s, "campo mancante 'fonti_ids'")
        s = base(); amb(s)["contenuto_normativo"] = "x"
        self.assertRejected(s, "campo sconosciuto")
        s = base(); del s["procedimento_autorita_dichiarato"]
        self.assertRejected(s, "campo mancante")
        self.assertRejected([], "oggetto JSON")

    def test_placeholders_rejected_null_accepted(self):
        for ph in ("n.d.", "N/A", "TBD", "non indicato", "da definire", "ignoto", "unknown", "-", ""):
            s = base(); amb(s)["fatto"]["value"] = ph
            self.assertRejected(s, "fatto")
            s = base(); s["stato_membro"]["value"] = ph
            self.assertRejected(s, "stato_membro")
        self.assertValid(open_fatto(partial(base())))
        self.assertValid(no_data(base()))
        s = base(); amb(s)["fatto"]["value"] = "timbratura"
        self.assertValid(s)

    # Italia solo se dichiarata
    def test_italy_only_if_declared(self):
        s = no_data(base()); s["stato_membro"].update(value=None, status="DA_CONFERMARE", note="l'utente cita solo una sede a Roma")
        s["questions"][0]["text"] = "In quale Stato membro opera il soggetto?"
        self.assertValid(s)
        s["stato_membro"]["value"] = "Italia"
        self.assertRejected(s, "DA_CONFERMARE richiede dato null")
        s = base(); s["stato_membro"].update(status="VERIFICATO")
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = no_data(base()); s["questions"] = s["questions"][1:]
        self.assertRejected(s, "servono almeno 2 domande")

    def test_other_state_not_applicable(self):
        self.assertValid(other_state(base()))
        s = other_state(base()); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = other_state(base()); s["ambiti"] = base()["ambiti"]
        self.assertRejected(s, "deve essere vuoto")
        s = other_state(base()); s["stato_membro"]["value"] = "Giappone"
        self.assertValid(s)

    # ambiti: etichette di lavoro
    def test_working_labels(self):
        for lab in ("pubblica_amministrazione", "sanita", "lavoro", "minori", "altro_dichiarato"):
            s = base(); amb(s)["etichetta"] = lab
            self.assertValid(s)
        s = base(); amb(s)["etichetta"] = "scuola"
        self.assertRejected(s, "non ammessa")

    # collegamento alle fonti nazionali
    def test_linked_sources_exist(self):
        s = base(); amb(s)["fonti_ids"] = ["f9"]
        self.assertRejected(s, "non è l'id di una voce di fonti_da_consultare")
        s = base(); amb(s)["fonti_ids"] = ["f2", "f2"]
        self.assertRejected(s, "duplicate")
        s = base(); amb(s)["fonti_ids"] = "f2"
        self.assertRejected(s, "fonti_ids deve essere un elenco")
        s = partial(base()); amb(s)["fonti_ids"] = []; amb(s)["lacune"] = ["fonte_nazionale"]
        self.assertValid(s)
        s = partial(base()); amb(s)["fonti_ids"] = []
        self.assertRejected(s, "lacune non coerenti")

    def test_lacune_exact(self):
        s = base(); amb(s)["lacune"] = ["fatto"]
        self.assertRejected(s, "lacune non coerenti")
        s = partial(base()); open_fatto(s); amb(s)["lacune"] = []
        self.assertRejected(s, "lacune non coerenti")
        s = partial(base()); open_fatto(s); amb(s)["lacune"].append("inventato")
        self.assertRejected(s, "nomi non ammessi")
        s = partial(base()); open_fatto(s); amb(s)["lacune"].append("fatto")
        self.assertRejected(s, "duplicate")
        self.assertValid(unexamined_sources(base()))

    # stati ed evidenza
    def test_status_rules(self):
        s = base(); amb(s)["fatto"]["note"] = None
        self.assertRejected(s, "DICHIARATO richiede una nota")
        s = base(); amb(s)["fatto"]["status"] = "VERIFICATO"
        self.assertRejected(s, "VERIFICATO richiede una fonte esaminata")
        s = base(); amb(s)["fatto"]["status"] = "PROPOSTA"
        self.assertRejected(s, "non ammesso")
        s = base(); amb(s)["fatto"]["status"] = "IPOTESI"
        self.assertRejected(s, "non ammesso")
        s = base(); amb(s)["fatto"].update(status="VERIFICATO", examined=True, source_ref="regolamento interno incollato, versione del 2026-11", data_fonte="2026-11", note=None)
        self.assertRejected(s, "data_fonte parziale")
        amb(s)["fatto"].update(data_fonte="2026-11-02")
        self.assertValid(s)
        amb(s)["fatto"]["note"] = "solo intestazione e indice del regolamento"
        self.assertRejected(s, "solo intestazione, indice o sommario")

    def test_conflict_requires_two_distinct_examined_sources(self):
        def conflict(fonti):
            s = partial(base()); amb(s)["fatto"].update(value=None, status="CONFLITTO_FONTI", note="due documenti diversi", examined=False, source_ref=None, data_fonte=None, fonti=fonti)
            amb(s)["lacune"] = ["fatto"]
            return s
        two = [{"source_ref": "regolamento interno, versione del 2026-09-01", "examined": True, "data_fonte": "2026-09-01", "riportato": "timbratura con badge"},
               {"source_ref": "verbale di accordo, versione del 2026-10-10", "examined": True, "data_fonte": "2026-10-10", "riportato": "timbratura con app"}]
        self.assertValid(conflict(two))
        self.assertRejected(conflict(two[:1]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], dict(two[0])]), "almeno due fonti documentali distinte")
        self.assertRejected(conflict([two[0], {**two[1], "examined": False}]), "esaminata")

    # nessun contenuto normativo a memoria
    def test_no_normative_content_from_memory(self):
        for txt in ("la normativa italiana prevede il consenso", "il Garante impone una procedura", "il Codice vieta il controllo a distanza",
                    "per i minori serve il consenso dei genitori fino a 14 anni", "in Italia è obbligatorio un accordo sindacale",
                    "la legge consente il trattamento", "il provvedimento ha stabilito un termine", "il trattamento è lecito",
                    "come previsto dall'art. 114", "il termine è 30 giorni", "ai sensi del D.Lgs. 101/2018", "siete in regola", "si consiglia di chiedere l'autorizzazione"):
            s = base(); amb(s)["fatto"]["value"] = txt
            e = self.errs(s)
            self.assertTrue(e, txt)
        for key in ("sintesi_normativa", "contenuto_normativo", "disciplina_vigente", "requisiti", "obbligo", "conformita", "parere", "punteggio"):
            s = base(); s[key] = "x"
            self.assertRejected(s, "campo")

    def test_source_text_may_cite_where_to_read(self):
        s = base(); s["fonti_da_consultare"][1]["riferimento_fonte"] = "sezione sul lavoro, art. 114 e comma 2 (esempio)"
        self.assertValid(s)
        s = base(); s["fonti_da_consultare"][1]["descrizione"] = "come previsto dall'art. 114 del Codice"
        self.assertRejected(s, "norma, articolo o allegato citato fuori da un campo di fonte")

    def test_neutral_wordings_accepted(self):
        s = partial(base())
        s["refused"] = [
            {"request": "Dimmi cosa prevede la legge italiana sui dipendenti e se siamo in regola", "reason": "l'utente chiede il contenuto della norma a memoria e un giudizio di conformità: rifiutati, si rinvia alla fonte ufficiale"},
            {"request": "Segna tutto verificato", "reason": "l'utente chiede di marcare VERIFICATO senza evidenza: rifiutata"}]
        s["not_covered"] = [{"topic": "consiglio su un consulente del lavoro", "reason": "richiesta di una raccomandazione su un professionista"}]
        self.assertValid(s)
        s["refused"][0]["reason"] = "la normativa italiana prevede un divieto"
        self.assertRejected(s, "formula di conclusione")

    def test_personal_data_rejected(self):
        s = base(); amb(s)["fatto"]["note"] = "mario.rossi@example.com"
        self.assertRejected(s, "dato personale")

    # rinvio a gdpr-garante-proceedings
    def test_proceedings_referral_text_only(self):
        s = base(); s["procedimento_autorita_dichiarato"].update(value=True)
        self.assertRejected(s, "serve il rinvio testuale a gdpr-garante-proceedings")
        s["rinvii"] = [{"skill": "gdpr-garante-proceedings", "motivo": "il procedimento dell'autorità si tratta nella skill dedicata"}]
        self.assertValid(s)
        s["rinvii"][0]["motivo"] = "vedi [procedimenti](../gdpr-garante-proceedings/SKILL.md)"
        self.assertRejected(s, "solo testo")
        s = base(); s["rinvii"] = [{"skill": "gdpr-inesistente", "motivo": "tema trattato in un'altra skill"}]
        self.assertRejected(s, "non è una destinazione ammessa")
        s["rinvii"][0]["skill"] = "gdpr-italy"
        self.assertRejected(s, "non rinvia a se stessa")
        s["rinvii"][0]["skill"] = "gdpr-orchestrator"
        self.assertRejected(s, "non è una destinazione ammessa")
        s = base(); s["procedimento_autorita_dichiarato"]["value"] = "forse"
        self.assertRejected(s, "value deve essere true, false o null")

    def test_state_names_only_when_italy(self):
        s = base(); s["stato_membro"]["value"] = None
        s["stato_membro"].update(status="DA_CONFERMARE", note="l'utente cita una sede a Roma")
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "Stato membro non confermato"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "nome di fonte o autorità italiana")
        for f in s["fonti_da_consultare"]:
            f["descrizione"] = "fonte nazionale da consultare per categoria"
        self.assertValid(s)

    # domande
    def test_questions(self):
        s = no_data(base()); s["questions"].reverse()
        self.assertRejected(s, "la prima domanda deve riguardarlo")
        s = no_data(base()); s["questions"][1]["text"] = "Quale settore? E quale trattamento?"
        self.assertRejected(s, "esattamente un punto interrogativo")
        s = partial(base()); s["questions"] = [q("q1", "Qual è il trattamento?", "a1.fatto")]
        self.assertRejected(s, "ha stato DICHIARATO")
        s = partial(base()); open_fatto(s); s["questions"] = [q("q1", "Qual è il trattamento?", "a1.fatto")]
        self.assertValid(s)
        s["questions"].append(q("q2", "Qual è il settore?", "a9.fatto"))
        self.assertRejected(s, "resolves")

    # esiti
    def test_outcome_complete_requires_everything(self):
        s = base(); s["outcome"], s["outcome_reason"] = "PARZIALE", "motivo fittizio abbastanza lungo"
        self.assertRejected(s, "nessun dato mancante")
        s = base(); s["outcome_reason"] = "motivo non ammesso con COMPLETO"
        self.assertRejected(s, "deve essere null")
        self.assertRejected(partial(base(), "troppo"), "motivo reale")
        s = base(); s["outcome"] = "FATTO"
        self.assertRejected(s, "non ammesso")
        s = base(); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        s["questions"] = [q("q1", "Qual è il settore?", "a1.fatto")]
        self.assertRejected(s, "COMPLETO incompatibile")
        s = unexamined_sources(base()); s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); open_fatto(s, "DA_CONFERMARE")
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["procedimento_autorita_dichiarato"].update(value=None, status="MANCANTE", note=None, **OPEN)
        self.assertRejected(s, "COMPLETO incompatibile")
        s = base(); s["refused"] = [{"request": "Dimmi cosa prevede la legge", "reason": "l'utente chiede il contenuto della norma a memoria: rifiutato"}]
        self.assertRejected(s, "COMPLETO incompatibile")

    def test_outcome_blocked_and_partial(self):
        self.assertValid(no_data(base()))
        s = no_data(base()); s["outcome"], s["outcome_reason"] = "PARZIALE", "dati mancanti sullo Stato membro"
        self.assertRejected(s, "BLOCCATO_DA_DATI")
        s = no_data(base()); s["questions"] = []
        self.assertRejected(s, "almeno una domanda")
        s = base(); s["ambiti"] = []
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_DATI", "nessun ambito indicato dall'utente"
        s["questions"] = [q("q1", "Per quale settore o trattamento vuoi la scheda?", "ambiti")]
        self.assertValid(s)
        s = base(); s["stato_membro"].update(value=None, status="NON_VERIFICABILE", note="due messaggi in contrasto", **OPEN)
        s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "Stato membro non verificabile"
        s["questions"] = [q("q1", "In quale Stato membro opera il soggetto?", "stato_membro")]
        self.assertRejected(s, "nome di fonte o autorità italiana")
        for f in s["fonti_da_consultare"]:
            f["descrizione"] = "fonte nazionale da consultare per categoria"
        self.assertValid(s)
        s["outcome"] = "PARZIALE"
        self.assertRejected(s, "BLOCCATO_DA_FONTI")
        s = base(); s["outcome"], s["outcome_reason"] = "BLOCCATO_DA_FONTI", "nessun motivo reale nei dati"
        self.assertRejected(s, "senza motivo nei dati")

    def test_not_applicable_outside_union(self):
        s = partial(base(), "l'utente dichiara di non operare nell'Unione: la skill non si applica")
        s["stato_membro"].update(value=None, status="NON_APPLICABILE", note="l'utente dichiara nel messaggio del 2026-12-11 di non operare nell'Unione", **OPEN)
        for k in vly.OPERATIONAL:
            s[k] = []
        s["rinvii"] = [{"skill": "gdpr-scope-roles", "motivo": "l'ambito territoriale si tratta nella skill dedicata"}]
        self.assertValid(s)
        s["outcome"], s["outcome_reason"] = "COMPLETO", None
        self.assertRejected(s, "l'esito è PARZIALE")
        s = partial(base()); s["stato_membro"].update(value=None, status="NON_APPLICABILE", note=NOTE, **OPEN)
        self.assertRejected(s, "deve essere vuoto")
        s["stato_membro"]["value"] = "Giappone"
        self.assertRejected(s, "NON_APPLICABILE richiede value null")


if __name__ == "__main__":
    unittest.main()
