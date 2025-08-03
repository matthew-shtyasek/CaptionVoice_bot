from functools import lru_cache
import logging

from app_settings import get_config_value


@lru_cache(maxsize=1)
def get_lang_name_map() -> dict[str, str]:
    allowed_langs = dict()

    for lang_prefix, translate in get_config_value('translates').items():
        for key, val in translate.items():
            if 'lang_' in key:
                allowed_langs[val] = lang_prefix
        allowed_langs[lang_prefix] = lang_prefix
    return allowed_langs


def get_langs() -> list[str]:
    return list(get_config_value('translates').keys())


def t(key: str, lang: str, *args):
    translates = get_config_value(f'translates.{lang}') or get_config_value('translates.en')
    text = translates.get(key, key)
    return text.format(*args) if args else text
