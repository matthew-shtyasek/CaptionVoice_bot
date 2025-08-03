import yaml
from pathlib import Path
from typing import Any
import json

CONFIG: dict[str, Any] = {}


def load_langs(translate_paths: list[str]) -> dict:
    translates = dict()
    for translate_path in translate_paths:
        with open(translate_path, 'r') as f:
            translate = yaml.safe_load(f)
        translate_prefix = translate_path.rsplit('/', maxsplit=1)[1].rsplit('.', maxsplit=1)[0]
        
        translates[translate_prefix] = translate
    
    return translates


def load_config(path: str | Path = "app_config/app_config.yaml") -> None:
    """
    Загружает YAML-конфиг в глобальную переменную CONFIG.
    
    :param path: Путь до конфигурационного файла.
    """
    global CONFIG
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        CONFIG = yaml.safe_load(f)

    CONFIG['translates'] = load_langs(CONFIG['translate_paths'])


def get_config_value(key_path: str, default: Any = None) -> Any:
    """
    Получает значение из CONFIG по пути вида "section.sub.key".

    :param key_path: Строка ключей через точку.
    :param default: Значение по умолчанию, если путь не найден.
    :return: Значение из конфига или default.
    """
    value = CONFIG
    for key in key_path.split("."):
        if isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return default
    return value


load_config()
