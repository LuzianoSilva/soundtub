import addonHandler
import globalPluginHandler
import gui as nvdaGui
import globalVars
import wx
from scriptHandler import script

addonHandler.initTranslation()

from .gui import SoundTubDialog
from .settings import SoundTubSettingsPanel
from . import config as soundtub_config


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    _dialog = None

    def __init__(self):
        super().__init__()
        soundtub_config.initialize()
        self._shortcut = soundtub_config.get_shortcut()
        self.applyShortcut(self._shortcut)
        globalVars.soundtubGlobalPlugin = self
        if not globalVars.appArgs.secure:
            nvdaGui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(
                SoundTubSettingsPanel
            )

    def applyShortcut(self, shortcut):
        """Replace the current gesture binding with the configured one."""
        shortcut = soundtub_config.normalize_shortcut(shortcut)
        if not shortcut:
            return
        default = soundtub_config.DEFAULT_SHORTCUT
        for gesture in {default, getattr(self, "_shortcut", default), shortcut}:
            try:
                self.removeGestureBinding(gesture)
            except (AttributeError, LookupError, ValueError):
                pass
        self.bindGesture(shortcut, "openSoundTub")
        self._shortcut = shortcut

    @script(
        description=_("Abrir o SoundTub"),
        category=_("SoundTub"),
        gesture="kb:NVDA+alt+y",
    )
    def script_openSoundTub(self, gesture):
        wx.CallAfter(self._showDialog)

    def _showDialog(self):
        if self._dialog:
            self._dialog.Raise()
            self._dialog.SetFocus()
            return
        nvdaGui.mainFrame.prePopup()
        self._dialog = SoundTubDialog(nvdaGui.mainFrame, self._onDialogClosed)
        self._dialog.Show()

    def _onDialogClosed(self):
        self._dialog = None
        nvdaGui.mainFrame.postPopup()

    def terminate(self):
        if self._dialog:
            self._dialog.closeForNvdaExit()
            self._dialog = None
        if not globalVars.appArgs.secure:
            try:
                nvdaGui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(
                    SoundTubSettingsPanel
                )
            except ValueError:
                pass
        if getattr(globalVars, "soundtubGlobalPlugin", None) is self:
            del globalVars.soundtubGlobalPlugin
        super().terminate()
