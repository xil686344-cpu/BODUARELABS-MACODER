"""UI desktop PySide6: chat, piano, diff, git, impostazioni.

Resta volutamente semplice (MVP): niente editor completo, niente colori magici.
Ogni azione distruttiva o esterna chiede conferma con QMessageBox.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QMainWindow, QMessageBox, QPlainTextEdit,
                               QPushButton, QTabWidget, QTextEdit,
                               QVBoxLayout, QWidget)

from app.security import keychain
from app.security.secrets import redact_text


def _mono(widget):
    f = QFont("Menlo")
    f.setStyleHint(QFont.StyleHint.Monospace)
    widget.setFont(f)
    return widget


class MainWindow(QMainWindow):
    def __init__(self, orch_factory, cfg: dict, db, demo: bool = False):
        super().__init__()
        self.orch_factory = orch_factory  # (repo_path) -> Orchestrator
        self.cfg = cfg
        self.db = db
        self.orch = None
        self.demo = demo
        self.setWindowTitle("Agente locale" + (" [DEMO — nessun modello]" if demo else ""))
        self.resize(1024, 720)
        self._build()
        if cfg.get("repo_path"):
            self.open_repo(cfg["repo_path"])
        if demo:
            self.status("Modalità demo: nessun modello, nessuna rete. Repo esempio integrata.")

    # -- costruzione -----------------------------------------------------
    def _build(self):
        tabs = QTabWidget()
        self.setCentralWidget(tabs)
        self.statusBar().showMessage("BoduareLabs © · 100% locale, niente cloud")
        tabs.addTab(self._chat_tab(), "Chat")
        tabs.addTab(self._plan_tab(), "Piano")
        tabs.addTab(self._diff_tab(), "Diff")
        tabs.addTab(self._git_tab(), "Git")
        tabs.addTab(self._settings_tab(), "Impostazioni")

    def _chat_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        top = QHBoxLayout()
        self.repoEdit = QLineEdit()
        self.repoEdit.setPlaceholderText("cartella repository…")
        browse = QPushButton("Sfoglia…")
        browse.clicked.connect(self.browse_repo)
        top.addWidget(QLabel("Repo:"))
        top.addWidget(self.repoEdit, 1)
        top.addWidget(browse)
        lay.addLayout(top)
        self.chatLog = QTextEdit()
        self.chatLog.setReadOnly(True)
        lay.addWidget(self.chatLog, 1)
        row = QHBoxLayout()
        self.chatInput = QLineEdit()
        self.chatInput.setPlaceholderText("Descrivi la modifica… (Invio per proporre il piano)")
        self.chatInput.returnPressed.connect(self.on_plan)
        send = QPushButton("Proponi piano")
        send.clicked.connect(self.on_plan)
        row.addWidget(self.chatInput, 1)
        row.addWidget(send)
        lay.addLayout(row)
        return w

    def _plan_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.planView = QTextEdit()
        self.planView.setReadOnly(True)
        lay.addWidget(self.planView, 1)
        row = QHBoxLayout()
        approve = QPushButton("Approva piano e richiedi patch")
        approve.clicked.connect(self.on_request_changes)
        row.addWidget(approve)
        row.addStretch(1)
        lay.addLayout(row)
        return w

    def _diff_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        self.diffView = _mono(QPlainTextEdit())
        self.diffView.setReadOnly(True)
        lay.addWidget(self.diffView, 1)
        row = QHBoxLayout()
        apply = QPushButton("Crea checkpoint e applica")
        apply.clicked.connect(self.on_apply)
        rollback = QPushButton("Rollback checkpoint")
        rollback.clicked.connect(self.on_rollback)
        row.addWidget(apply)
        row.addWidget(rollback)
        row.addStretch(1)
        lay.addLayout(row)
        return w

    def _git_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        refresh = QPushButton("Aggiorna stato")
        refresh.clicked.connect(self.on_git_status)
        self.testCombo = QComboBox()
        run_test = QPushButton("Esegui test selezionato")
        run_test.clicked.connect(self.on_run_test)
        row.addWidget(refresh)
        row.addWidget(QLabel("Test:"))
        row.addWidget(self.testCombo, 1)
        row.addWidget(run_test)
        lay.addLayout(row)
        self.gitView = _mono(QPlainTextEdit())
        self.gitView.setReadOnly(True)
        lay.addWidget(self.gitView, 1)
        form = QFormLayout()
        self.commitMsg = QLineEdit()
        self.commitMsg.setPlaceholderText("Messaggio commit (es. agent: guardia divisione per zero)")
        form.addRow("Messaggio:", self.commitMsg)
        lay.addLayout(form)
        row2 = QHBoxLayout()
        commit = QPushButton("Commit su branch di lavoro")
        commit.clicked.connect(self.on_commit)
        push = QPushButton("Push verso remote autorizzato")
        push.clicked.connect(self.on_push)
        self.confirmDefault = QCheckBox("Confermo push su branch predefinito")
        row2.addWidget(commit)
        row2.addWidget(push)
        row2.addWidget(self.confirmDefault)
        row2.addStretch(1)
        lay.addLayout(row2)
        return w

    def _settings_tab(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.endpointEdit = QLineEdit(self.cfg.get("endpoint", ""))
        self.modelCombo = QComboBox()
        self.modelCombo.setEditable(True)
        self.modelCombo.addItem(self.cfg.get("model", ""))
        form.addRow("Endpoint Ollama:", self.endpointEdit)
        form.addRow("Modello:", self.modelCombo)
        lay.addLayout(form)
        row = QHBoxLayout()
        refresh_models = QPushButton("Elenca modelli installati")
        refresh_models.clicked.connect(self.on_list_models)
        verify = QPushButton("Verifica connessione + modello")
        verify.clicked.connect(self.on_verify_llm)
        row.addWidget(refresh_models)
        row.addWidget(verify)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(QLabel("<b>Consulente configurazione (questo Mac + catene modelli)</b>"))
        row3 = QHBoxLayout()
        advisor_btn = QPushButton("Analizza Mac e consiglia catena")
        advisor_btn.clicked.connect(self.on_advisor)
        row3.addWidget(advisor_btn)
        row3.addStretch(1)
        lay.addLayout(row3)
        lay.addWidget(QLabel("<b>Token GitHub (solo Keychain macOS, mai in chiaro nei file)</b>"))
        row2 = QHBoxLayout()
        self.tokenEdit = QLineEdit()
        self.tokenEdit.setEchoMode(QLineEdit.EchoMode.Password)
        self.tokenEdit.setPlaceholderText("Incolla qui il fine-grained PAT (resta nel Keychain)")
        save_tok = QPushButton("Salva nel Keychain")
        save_tok.clicked.connect(self.on_save_token)
        verify_tok = QPushButton("Verifica")
        verify_tok.clicked.connect(self.on_verify_token)
        del_tok = QPushButton("Cancella dal Keychain")
        del_tok.clicked.connect(self.on_delete_token)
        row2.addWidget(self.tokenEdit, 1)
        row2.addWidget(save_tok)
        row2.addWidget(verify_tok)
        row2.addWidget(del_tok)
        lay.addLayout(row2)
        lay.addStretch(1)
        return w

    # -- helpers ---------------------------------------------------------
    def status(self, msg: str):
        self.chatLog.append(redact_text(msg))

    def need_orch(self) -> bool:
        if self.orch is None:
            QMessageBox.warning(self, "Repo", "Apri prima un repository (tab Chat).")
            return False
        return True

    # -- repo ------------------------------------------------------------
    def browse_repo(self):
        d = QFileDialog.getExistingDirectory(self, "Apri repository")
        if d:
            self.open_repo(d)

    def open_repo(self, path: str):
        try:
            self.orch = self.orch_factory(path)
        except Exception as exc:
            QMessageBox.critical(self, "Repo", "Apertura fallita: %s" % redact_text(str(exc)))
            return
        self.repoEdit.setText(path)
        self.testCombo.clear()
        self.testCombo.addItems(sorted(self.cfg.get("allowed_tests", {}).keys()))
        self.status("Repo aperto: %s" % path)
        self.on_git_status()

    # -- piano/patch -----------------------------------------------------
    def on_plan(self):
        if not self.need_orch():
            return
        req = self.chatInput.text().strip()
        if not req:
            return
        self.status("<b>Tu:</b> " + redact_text(req))
        self.status("<i>Elaborazione…</i>")
        QApplication.processEvents()
        try:
            plan = self.orch.propose_plan(req)
            txt = "<b>Piano:</b> %s<br>" % redact_text(plan.summary)
            for i, s in enumerate(plan.steps, 1):
                txt += "%d. <b>%s</b> %s<br>" % (i, redact_text(s.title), redact_text(s.detail))
            if plan.tests:
                txt += "Test previsti: %s<br>" % redact_text(", ".join(plan.tests))
            if plan.notes:
                txt += "<i>%s</i>" % redact_text(plan.notes)
            self.planView.setHtml(txt)
            self.status("Piano pronto (tab Piano). Approvalo per richiedere le patch.")
        except Exception as exc:
            self.status("<b>Errore piano:</b> " + redact_text(str(exc)))

    def on_request_changes(self):
        if not self.need_orch():
            return
        if self.orch.pending_plan is None:
            QMessageBox.warning(self, "Piano", "Proponi prima un piano dalla Chat.")
            return
        if QMessageBox.question(self, "Patch", "Richiedere le patch al modello?") != QMessageBox.StandardButton.Yes:
            return
        try:
            changes = self.orch.request_changes("genera le patch per il piano approvato")
            out = "\n\n".join("### %s\n%s" % (c.path, c.diff) for c in changes)
            self.diffView.setPlainText(out)
            self.status("Patch ricevute (tab Diff). Rivedi il diff, poi applica.")
        except Exception as exc:
            self.status("<b>Errore patch:</b> " + redact_text(str(exc)))

    def on_apply(self):
        if not self.need_orch():
            return
        if QMessageBox.question(
                self, "Applica",
                "Creare checkpoint e applicare le patch mostrate?") != QMessageBox.StandardButton.Yes:
            return
        try:
            reps = self.orch.apply_pending()
            self.status("Applicate: " + ", ".join("%s (%s)" % (r.path, r.result) for r in reps))
            self.on_git_status()
        except Exception as exc:
            QMessageBox.critical(self, "Applica", redact_text(str(exc)))

    def on_rollback(self):
        if not self.need_orch():
            return
        try:
            restored = self.orch.rollback()
            self.status("Rollback: ripristinati %s" % ", ".join(restored))
            self.on_git_status()
        except Exception as exc:
            QMessageBox.critical(self, "Rollback", redact_text(str(exc)))

    # -- git/test --------------------------------------------------------
    def on_git_status(self):
        if not self.need_orch():
            return
        try:
            from app.tools import gitops
            st = gitops.status(self.orch.repo)
            br = gitops.current_branch(self.orch.repo)
            rem = gitops.remote_url(self.orch.repo)
            lines = ["branch: %s" % br, "remote: %s" % (rem or "(nessuno)"), ""]
            lines += ["%s %s" % (x, p) for x, p in st] or ["(pulito)"]
            self.gitView.setPlainText("\n".join(lines))
        except Exception as exc:
            self.gitView.setPlainText("errore: " + redact_text(str(exc)))

    def on_run_test(self):
        if not self.need_orch():
            return
        name = self.testCombo.currentText().strip()
        if not name:
            return
        if QMessageBox.question(self, "Test", "Eseguire '%s' nella repo?" % name) != QMessageBox.StandardButton.Yes:
            return
        try:
            r = self.orch.run_test(name)
            self.status("<b>Test %s: %s</b> (rc=%d)<br><pre>%s</pre>" % (
                redact_text(name), "OK" if r["ok"] else "FALLITO",
                r["returncode"], redact_text(r["output"][-4000:])))
        except Exception as exc:
            QMessageBox.critical(self, "Test", redact_text(str(exc)))

    def on_commit(self):
        if not self.need_orch():
            return
        from app.tools import gitops
        msg = self.commitMsg.text().strip()
        st = gitops.status(self.orch.repo)
        files = [p for _, p in st]
        if not files:
            QMessageBox.information(self, "Commit", "Niente da committare.")
            return
        detail = "File:\n- %s\n\nTest: usare tab Git prima del commit.\n\nMessaggio: %s" % (
            "\n- ".join(files), msg)
        if QMessageBox.question(self, "Commit", "Committare?\n\n" + detail) != QMessageBox.StandardButton.Yes:
            return
        try:
            sha = self.orch.commit(files, msg)
            self.status("Commit creato: %s" % sha[:12])
            self.on_git_status()
        except Exception as exc:
            QMessageBox.critical(self, "Commit", redact_text(str(exc)))

    def on_push(self):
        if not self.need_orch():
            return
        from app.tools import gitops
        try:
            br = gitops.current_branch(self.orch.repo)
            rem = gitops.remote_url(self.orch.repo)
        except Exception as exc:
            QMessageBox.critical(self, "Push", redact_text(str(exc)))
            return
        if not rem:
            QMessageBox.warning(self, "Push", "Nessun remote 'origin' configurato.")
            return
        warn_pub = ""
        if self.confirmDefault.isChecked():
            warn_pub = "\n\nSTAI PER PUSHARTI SU BRANCH PREDEFINITO."
        if QMessageBox.question(
                self, "Push", "Push di '%s' verso il remote?\n%s%s" % (br, rem, warn_pub)
                ) != QMessageBox.StandardButton.Yes:
            return
        try:
            rc, out = self.orch.push(rem, br, self.confirmDefault.isChecked())
            if rc == 0:
                self.status("<b>Push riuscito.</b> %s" % redact_text(out[-1000:]))
            else:
                QMessageBox.critical(self, "Push", "Push fallito (rc=%d):\n%s" % (rc, redact_text(out[-2000:])))
        except Exception as exc:
            QMessageBox.critical(self, "Push", redact_text(str(exc)))

    # -- consulente ------------------------------------------------------
    def on_advisor(self):
        from app import advisor as adv
        try:
            p = adv.probe(self.endpointEdit.text().strip() or "http://127.0.0.1:11434")
            rec = adv.recommend(p)
            report = adv.render_report(p, rec)
        except Exception as exc:
            QMessageBox.critical(self, "Consulente", redact_text(str(exc)))
            return
        from PySide6.QtWidgets import QDialog
        dlg = QDialog(self)
        dlg.setWindowTitle("Consulente configurazione")
        dlg.resize(760, 560)
        lay = QVBoxLayout(dlg)
        view = _mono(QPlainTextEdit())
        view.setReadOnly(True)
        view.setPlainText(report)
        lay.addWidget(view, 1)
        row = QHBoxLayout()
        copy_btn = QPushButton("Copia config suggerita (profilo default)")
        def _copy():
            if not rec["default"]:
                return
            prof = next(x for x in rec["profiles"] if x["name"] == rec["default"])
            QApplication.clipboard().setText(adv.suggested_toml(p["endpoint"], prof))
        copy_btn.clicked.connect(_copy)
        close_btn = QPushButton("Chiudi")
        close_btn.clicked.connect(dlg.accept)
        row.addWidget(copy_btn)
        row.addStretch(1)
        row.addWidget(close_btn)
        lay.addLayout(row)
        dlg.exec()
        self.status("Consulente: profilo consigliato '%s'. Incolla la config copiata in config.toml." % rec["default"])

    # -- impostazioni ollama/token ----------------------------------------
    def on_list_models(self):
        from app.llm import ollama_client
        try:
            names = ollama_client.list_models(self.endpointEdit.text().strip())
            self.modelCombo.clear()
            self.modelCombo.addItems(names or ["(nessun modello installato)"])
            self.status("Modelli: %s" % (", ".join(names) if names else "(nessuno)"))
        except Exception as exc:
            QMessageBox.critical(self, "Ollama", redact_text(str(exc)))

    def on_verify_llm(self):
        from app.llm import ollama_client
        try:
            ok, msg = ollama_client.check_model(self.endpointEdit.text().strip(),
                                                self.modelCombo.currentText().strip())
            QMessageBox.information(self, "Ollama", msg)
        except Exception as exc:
            QMessageBox.critical(self, "Ollama", redact_text(str(exc)))

    def on_save_token(self):
        tok = self.tokenEdit.text()
        self.tokenEdit.clear()  # mai lasciare il token nel widget
        try:
            keychain.save_token(tok)
            QMessageBox.information(self, "Token", "Token salvato nel Keychain.")
        except Exception as exc:
            QMessageBox.critical(self, "Token", "Salvataggio fallito: %s" % redact_text(str(exc)))

    def on_verify_token(self):
        try:
            tok = keychain.load_token()
            if not tok:
                QMessageBox.warning(self, "Token", "Nessun token nel Keychain.")
                return
            ok, msg = keychain.verify_token(tok)
            QMessageBox.information(self, "Token", msg)
        except Exception as exc:
            QMessageBox.critical(self, "Token", redact_text(str(exc)))

    def on_delete_token(self):
        if QMessageBox.question(self, "Token", "Cancellare il token dal Keychain?") != QMessageBox.StandardButton.Yes:
            return
        keychain.delete_token()
        QMessageBox.information(self, "Token", "Token cancellato (se presente).")
