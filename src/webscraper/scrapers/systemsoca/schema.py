import re
import unicodedata
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class ExtractType:
    INPUT = "input"
    TEXT_REGEX = "text_regex"
    COMPUTED = "computed"
    COMMENT = "comment"
    SALDO = "saldo"
    FECHA_CREACION = "fecha_creacion"


@dataclass
class FieldSpec:
    name: str
    required: bool = False
    fetch: bool = True
    expected: bool = False
    extract_type: str = ExtractType.INPUT
    placeholder: str = ""
    index: int = 0
    pattern: str = ""
    js: str = ""
    saldo_label: str = ""
    saldo_part: str = ""


class BaseTenant(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def base_url(self) -> str: ...

    @property
    @abstractmethod
    def email(self) -> str: ...

    @property
    @abstractmethod
    def password(self) -> str: ...

    @property
    @abstractmethod
    def estados(self) -> list[str]: ...

    @property
    @abstractmethod
    def sedes(self) -> list[str]: ...

    @property
    @abstractmethod
    def default_sede(self) -> str: ...

    @property
    @abstractmethod
    def fecha_inicial(self) -> str: ...

    @property
    @abstractmethod
    def fecha_final(self) -> str: ...

    @property
    def selectors(self) -> dict[str, str]:
        return {
            "email": 'input[type="email"], input#email',
            "password": 'input[type="password"], input#password',
            "submit": 'button[type="submit"], input[type="submit"]',
            "sede": "select#bus_sede",
            "fecha_inicial": "input#bus_f1",
            "fecha_final": "input#bus_f2",
            "estado": "select#bus_estado",
            "buscar": 'button[onclick*="buscarXcs"]',
            "contrato_link": 'a[href*="/vercontrato/"]',
        }

    @property
    @abstractmethod
    def fields(self) -> list[FieldSpec]: ...

    @property
    def output_subdir(self) -> str:
        return self.name

    def required_fields(self) -> list[str]:
        return [f.name for f in self.fields if f.required]

    def fetchable_fields(self) -> list[str]:
        return [f.name for f in self.fields if f.fetch]

    def expected_fields(self) -> list[str]:
        return [f.name for f in self.fields if f.expected]

    def is_valid(self, data: dict[str, Any]) -> bool:
        return all(bool(data.get(f)) for f in self.required_fields())

    @staticmethod
    def _normalize_text(value: str) -> str:
        if not value:
            return ""
        text = str(value).strip().upper()
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        text = re.sub(r"\s+", " ", text)
        return text

    @abstractmethod
    def normalize_estado(self, estado: str) -> str: ...

    @abstractmethod
    def normalize_sede(self, sede: str) -> str: ...
