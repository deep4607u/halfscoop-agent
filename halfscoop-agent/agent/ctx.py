from dataclasses import dataclass
from typing import Any


@dataclass
class Ctx:
    woo: Any
    wp: Any
    notion: Any
    reader: Any
    stats: Any
    apply: bool = False
    manual_llm: bool = False
