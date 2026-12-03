"""Errori Ollama: mappatura chiara per UI e agente (niente traceback al modello)."""


class OllamaError(Exception):
    """Base. `hint` = cosa può fare l'utente (es. passare in demo)."""


class ConnectionFailed(OllamaError):
    def __init__(self, endpoint):
        super().__init__("Ollama non raggiungibile su %s. Avvialo (app Ollama) "
                         "o usa la modalità demo." % endpoint)
        self.hint = "demo"


class ModelMissing(OllamaError):
    def __init__(self, model, have):
        super().__init__("Modello '%s' non installato. Installati: %s. "
                         "Es: `ollama pull <modello>` oppure cambia modello." %
                         (model, ", ".join(have) if have else "(nessuno)"))
        self.hint = "pull"


class RequestTimeout(OllamaError):
    def __init__(self, seconds):
        super().__init__("Ollama: timeout dopo %ds (CPU lenta o modello grande). "
                         "Riprova, alza il timeout o usa un modello minore." % seconds)
        self.hint = "retry"


class BadResponse(OllamaError):
    def __init__(self, detail):
        super().__init__("Ollama: risposta malformata (%s). Riprovo con richiesta "
                         "di riformulazione." % detail)
        self.hint = "retry"


class ContextFull(OllamaError):
    def __init__(self):
        super().__init__("Ollama: contesto pieno. Riduco i file inclusi e riprovo; "
                         "se persiste, scegli un modello con finestra maggiore.")
        self.hint = "shrink"
