from pathlib import Path

import config

SECTION = "soundtub"
DEFAULT_SHORTCUT = "kb:NVDA+alt+y"

_MODIFIER_ALIASES = {
    "ctrl": "control",
    "control": "control",
    "alt": "alt",
    "shift": "shift",
    "nvda": "NVDA",
    "windows": "windows",
    "win": "windows",
}


def normalize_shortcut(value):
    """Return an NVDA keyboard gesture name or None for invalid input.

    The settings field accepts either ``NVDA+Alt+Y`` or the complete
    ``kb:NVDA+alt+y`` form used by NVDA's gesture system.
    """
    value = (value or "").strip()
    if value.lower().startswith("kb:"):
        value = value[3:].strip()
    parts = [part.strip() for part in value.split("+") if part.strip()]
    if len(parts) < 2 or any(" " in part for part in parts):
        return None
    normalized = []
    for index, part in enumerate(parts):
        lower = part.casefold()
        if index < len(parts) - 1:
            part = _MODIFIER_ALIASES.get(lower)
            if part is None:
                return None
        elif lower in _MODIFIER_ALIASES:
            return None
        else:
            part = part.lower()
        normalized.append(part)
    return "kb:" + "+".join(normalized)


def initialize():
    config.conf.spec[SECTION] = {
        "downloadFolder": "string(default='')",
        "defaultFormat": "option('MP3', 'MP4', default='MP3')",
        "shortcut": "string(default='%s')" % DEFAULT_SHORTCUT,
        "language": "option('pt_BR', 'en', 'es', default='pt_BR')",
    }


def default_download_folder():
    folder = Path.home() / "Downloads"
    return str(folder if folder.is_dir() else Path.home())


def get_download_folder():
    initialize()
    value = config.conf[SECTION]["downloadFolder"]
    return value or default_download_folder()


def set_download_folder(folder):
    initialize()
    config.conf[SECTION]["downloadFolder"] = folder
    config.conf.save()


def get_default_format():
    initialize()
    return config.conf[SECTION]["defaultFormat"]


def get_shortcut():
    initialize()
    value = config.conf[SECTION]["shortcut"]
    return normalize_shortcut(value) or DEFAULT_SHORTCUT


def set_shortcut(shortcut):
    normalized = normalize_shortcut(shortcut)
    if normalized is None:
        from .i18n import tr
        raise ValueError(tr("Informe um atalho válido, como NVDA+Alt+S."))
    initialize()
    config.conf[SECTION]["shortcut"] = normalized
    config.conf.save()
    return normalized


def get_language():
    initialize()
    value = config.conf[SECTION]["language"]
    return value if value in ("pt_BR", "en", "es") else "pt_BR"


def set_language(language):
    if language not in ("pt_BR", "en", "es"):
        language = "pt_BR"
    initialize()
    config.conf[SECTION]["language"] = language
    config.conf.save()
    return language

