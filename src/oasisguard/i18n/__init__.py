import json
from pathlib import Path
from typing import Any


class I18n:
    def __init__(self, default_lang: str = "en"):
        self.lang = default_lang
        self.translations: dict[str, dict[str, Any]] = {}
        self._load_all()

    def _load_all(self):
        root = Path(__file__).resolve().parent
        for lang in ["en", "ar"]:
            path = root / f"{lang}.json"
            if path.exists():
                with open(path, "r", encoding="utf-8") as f:
                    self.translations[lang] = json.load(f)

    def set_language(self, lang: str):
        if lang in self.translations:
            self.lang = lang

    def get_dict(self, lang: str | None = None) -> dict[str, Any]:
        return self.translations.get(lang or self.lang, {})

    def t(self, key: str, lang: str | None = None, **kwargs: Any) -> str:
        active_lang = lang or self.lang
        keys = key.split(".")
        val: Any = self.translations.get(active_lang, {})
        for k in keys:
            if isinstance(val, dict) and k in val:
                val = val[k]
            else:
                return key
        text = str(val)
        if kwargs:
            try:
                return text.format(**kwargs)
            except (KeyError, ValueError):
                return text
        return text


# Singleton instance
_i18n = I18n()


def set_lang(lang: str):
    _i18n.set_language(lang)


def t(key: str, lang: str | None = None, **kwargs: Any) -> str:
    return _i18n.t(key, lang=lang, **kwargs)


def get_translations(lang: str) -> dict[str, Any]:
    return _i18n.get_dict(lang)
