import gui
import globalVars
import ui
import wx

from . import config as soundtub_config


class SoundTubSettingsPanel(gui.settingsDialogs.SettingsPanel):
    """SoundTub preferences shown in NVDA Settings."""

    title = _("SoundTub")

    def makeSettings(self, settingsSizer):
        helper = gui.guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
        self.shortcut = helper.addLabeledControl(
            _("Atalho para abrir o SoundTub (ex.: NVDA+Alt+S):"),
            wx.TextCtrl,
        )
        self.shortcut.SetValue(soundtub_config.get_shortcut()[3:])
        helper.addItem(wx.StaticText(
            self,
            label=_(
                "Digite os modificadores e a tecla separados por +. "
                "O novo atalho será aplicado imediatamente."
            ),
        ))

    def onSave(self):
        try:
            shortcut = soundtub_config.set_shortcut(self.shortcut.GetValue())
        except ValueError as error:
            ui.message(str(error))
            return
        plugin = getattr(globalVars, "soundtubGlobalPlugin", None)
        if plugin:
            plugin.applyShortcut(shortcut)
