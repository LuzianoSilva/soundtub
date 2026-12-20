import wx
import ui

from . import config as soundtub_config
from .i18n import LANGUAGES, gesture_display, tr as _


def _key_is_down(key):
    try:
        return wx.GetKeyState(key)
    except Exception:
        return False


def _gesture_conflict(gesture):
    """Best-effort check of NVDA's current user and locale gesture maps."""
    try:
        import inputCore
        for gesture_map in (inputCore.manager.userGestureMap, inputCore.manager.localeGestureMap):
            script = gesture_map.getScript(gesture)
            if script and "soundtub" not in repr(script).casefold():
                return True
    except Exception:
        return False
    return False


class ShortcutCaptureDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("Alterar atalho"), style=wx.DEFAULT_DIALOG_STYLE)
        self.gesture = None
        panel = wx.Panel(self)
        root = wx.BoxSizer(wx.VERTICAL)
        self.instruction = wx.StaticText(
            panel,
            label=_(
                "Digite a combinação de teclas no campo abaixo, no formato NVDA+Alt+T. "
                "Pressione Enter para confirmar ou Escape para cancelar."
            ),
            name=_("Pressione uma combinação de teclas."),
        )
        root.Add(self.instruction, 0, wx.ALL | wx.EXPAND, 12)
        self.capture = wx.TextCtrl(
            panel,
            value="",
            style=wx.TE_PROCESS_ENTER,
            name=_("Área para capturar o novo atalho"),
        )
        root.Add(self.capture, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        buttons = wx.StdDialogButtonSizer()
        confirm = wx.Button(panel, wx.ID_OK, label=_("Confirmar atalho"))
        buttons.AddButton(confirm)
        cancel = wx.Button(panel, wx.ID_CANCEL, label=_('&Cancelar'))
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self.CentreOnParent()
        self.Bind(wx.EVT_BUTTON, self._onCancel, cancel)
        self.Bind(wx.EVT_BUTTON, self._confirmTyped, confirm)
        self.capture.Bind(wx.EVT_TEXT_ENTER, self._confirmTyped)
        self.Bind(wx.EVT_CHAR_HOOK, self._onCharHook)
        self.capture.SetFocus()

    def _onCancel(self, event):
        self.EndModal(wx.ID_CANCEL)

    def _onCharHook(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.EndModal(wx.ID_CANCEL)
            return
        event.Skip()

    def _confirmTyped(self, event):
        gesture = soundtub_config.normalize_shortcut(self.capture.Value)
        if not gesture:
            ui.message(_("Atalho inválido. Use o formato NVDA+Alt+T e pelo menos um modificador."))
            self.capture.SetFocus()
            return
        self.gesture = gesture
        self._captured = True
        self.capture.Value = gesture_display(gesture)
        self.EndModal(wx.ID_OK)


class RestartPromptDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("SoundTub"), style=wx.DEFAULT_DIALOG_STYLE)
        panel = wx.Panel(self)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(
            panel,
            label=_(
                "Antes que as alterações tenham efeito, é necessário reiniciar o NVDA. "
                "Deseja reiniciá-lo agora?"
            ),
        ), 0, wx.ALL | wx.EXPAND, 12)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.restart = wx.Button(panel, label=_("Sim, quero reiniciar"))
        self.defer = wx.Button(panel, label=_("Não, vou reiniciar depois manualmente"))
        buttons.Add(self.restart, 0, wx.RIGHT, 8)
        buttons.Add(self.defer, 0)
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self.CentreOnParent()
        self.restart.Bind(wx.EVT_BUTTON, lambda event: self.EndModal(wx.ID_YES))
        self.defer.Bind(wx.EVT_BUTTON, lambda event: self.EndModal(wx.ID_NO))
        self.Bind(wx.EVT_CHAR_HOOK, self._onKey)
        self.defer.SetFocus()

    def _onKey(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.EndModal(wx.ID_NO)
            return
        event.Skip()


class SoundTubSettingsDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title=_("Configurações do SoundTub"), style=wx.DEFAULT_DIALOG_STYLE)
        self._saved_shortcut = soundtub_config.get_shortcut()
        self._saved_language = soundtub_config.get_language()
        self._buildUi()
        self.Bind(wx.EVT_CLOSE, self._onClose)
        self.SetMinSize((560, 300))
        self.Fit()
        self.CentreOnParent()
        self.shortcut_value.SetFocus()

    def _buildUi(self):
        panel = wx.Panel(self)
        root = wx.BoxSizer(wx.VERTICAL)
        shortcut_box = wx.StaticBoxSizer(wx.VERTICAL, panel, label=_("Atalho de teclado"))
        shortcut_row = wx.BoxSizer(wx.HORIZONTAL)
        self.shortcut_value = wx.TextCtrl(
            panel, value=gesture_display(self._saved_shortcut), style=wx.TE_READONLY,
            name=_("Atalho atualmente configurado:"),
        )
        shortcut_row.Add(self.shortcut_value, 1, wx.RIGHT, 8)
        self.change_shortcut = wx.Button(panel, label=_("Alterar atalho"))
        self.change_shortcut.Bind(wx.EVT_BUTTON, self._changeShortcut)
        shortcut_row.Add(self.change_shortcut, 0)
        self.current_shortcut_label = wx.StaticText(
            panel,
            label=self._shortcut_label(self._saved_shortcut),
            name=_("Atalho atualmente configurado:"),
        )
        shortcut_box.Add(self.current_shortcut_label, 0, wx.BOTTOM, 4)
        self.pending_shortcut_label = wx.StaticText(
            panel,
            label=_("Nenhum novo atalho selecionado. O atalho atual será mantido."),
            name=_("Estado da alteração do atalho"),
        )
        shortcut_box.Add(self.pending_shortcut_label, 0, wx.BOTTOM, 4)
        shortcut_box.Add(shortcut_row, 0, wx.EXPAND | wx.BOTTOM, 8)
        self.restore_shortcut = wx.Button(panel, label=_("Restaurar atalho padrão"))
        self.restore_shortcut.Bind(wx.EVT_BUTTON, self._restoreShortcut)
        shortcut_box.Add(self.restore_shortcut, 0)
        root.Add(shortcut_box, 0, wx.EXPAND | wx.ALL, 8)

        language_box = wx.StaticBoxSizer(wx.VERTICAL, panel, label=_("Idioma do SoundTub"))
        language_row = wx.BoxSizer(wx.HORIZONTAL)
        language_row.Add(wx.StaticText(panel, label=_("Idioma:")), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.language = wx.Choice(panel, choices=[LANGUAGES[key] for key in ("pt_BR", "en", "es")], name=_("Idioma:"))
        self.language.SetSelection(("pt_BR", "en", "es").index(self._saved_language))
        language_row.Add(self.language, 1)
        language_box.Add(language_row, 0, wx.EXPAND)
        root.Add(language_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        buttons = wx.StdDialogButtonSizer()
        save = wx.Button(panel, wx.ID_SAVE, label=_("Salvar"))
        cancel = wx.Button(panel, wx.ID_CANCEL, label=_("Cancelar"))
        buttons.AddButton(save)
        buttons.AddButton(cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(root)
        self.Bind(wx.EVT_BUTTON, self._save, save)
        self.Bind(wx.EVT_BUTTON, self._cancel, cancel)

    def _shortcut_label(self, shortcut):
        return _("Atalho atual: %(shortcut)s") % {
            "shortcut": gesture_display(shortcut),
        }

    def _updateShortcutDisplay(self, shortcut):
        self.shortcut_value.Value = gesture_display(shortcut)
        self.current_shortcut_label.Label = self._shortcut_label(shortcut)
        self.pending_shortcut_label.Label = _("Novo atalho selecionado (ainda não salvo): %(shortcut)s") % {
            "shortcut": gesture_display(shortcut),
        }

    def _changeShortcut(self, event):
        ui.message(_(
            "Pressione a combinação de teclas que deseja utilizar para abrir o SoundTub. "
            "Pressione Escape para cancelar."
        ))
        dialog = ShortcutCaptureDialog(self)
        try:
            if dialog.ShowModal() == wx.ID_OK and dialog.gesture:
                if _gesture_conflict(dialog.gesture) and dialog.gesture != self._saved_shortcut:
                    ui.message(_(
                        "Esse atalho já está associado a outro comando do NVDA ou de um complemento. "
                        "Escolha outra combinação."
                    ))
                    return
                previous = gesture_display(self._saved_shortcut)
                self._saved_shortcut = dialog.gesture
                current = gesture_display(dialog.gesture)
                self._updateShortcutDisplay(dialog.gesture)
                ui.message(_("Atalho capturado: %(shortcut)s.") % {"shortcut": current})
                ui.message(_(
                    "Atalho alterado de %(previous)s para %(current)s. "
                    "Clique em Salvar para gravar a alteração."
                ) % {"previous": previous, "current": current})
        finally:
            dialog.Destroy()

    def _restoreShortcut(self, event):
        previous = gesture_display(self._saved_shortcut)
        self._saved_shortcut = soundtub_config.DEFAULT_SHORTCUT
        current = gesture_display(self._saved_shortcut)
        self._updateShortcutDisplay(self._saved_shortcut)
        ui.message(_(
            "Atalho alterado de %(previous)s para %(current)s. "
            "Clique em Salvar para gravar a alteração."
        ) % {"previous": previous, "current": current})

    def _save(self, event):
        language = ("pt_BR", "en", "es")[self.language.Selection]
        shortcut = soundtub_config.normalize_shortcut(self._saved_shortcut)
        if not shortcut:
            ui.message(_("Atalho inválido. Use pelo menos um modificador e uma tecla."))
            return
        current_shortcut = soundtub_config.get_shortcut()
        current_language = soundtub_config.get_language()
        shortcut_changed = shortcut != current_shortcut
        language_changed = language != current_language
        changed = shortcut_changed or language_changed
        if not changed:
            ui.message(_("Nenhuma alteração foi feita. Nada foi salvo."))
            self.EndModal(wx.ID_CANCEL)
            return
        if shortcut_changed:
            summary = _(
                "Confirme a alteração do atalho antes de salvar.\n\n"
                "Atalho atual: %(previous)s\n"
                "Novo atalho: %(current)s\n\n"
                "O novo atalho só funcionará depois que o NVDA for reiniciado.\n"
                "Deseja salvar essa alteração?"
            ) % {
                "previous": gesture_display(current_shortcut),
                "current": gesture_display(shortcut),
            }
            if wx.MessageBox(summary, _("Confirmar alteração"), wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
                return
        soundtub_config.set_shortcut(shortcut)
        soundtub_config.set_language(language)
        ui.message(_(
            "Novo atalho salvo: %(shortcut)s. Ele será ativado após reiniciar o NVDA."
        ) % {"shortcut": gesture_display(shortcut)})
        self.EndModal(wx.ID_OK)
        prompt = RestartPromptDialog(self.GetParent())
        try:
            restart = prompt.ShowModal() == wx.ID_YES
        finally:
            prompt.Destroy()
        if restart:
            try:
                import core
                core.restart()
            except Exception:
                ui.message(_("Não foi possível reiniciar o NVDA automaticamente. Reinicie-o manualmente."))

    def _cancel(self, event):
        self.EndModal(wx.ID_CANCEL)

    def _onClose(self, event):
        self.EndModal(wx.ID_CANCEL)
