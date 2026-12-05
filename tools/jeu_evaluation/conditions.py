"""[Plan G2, 2.5] Les conditions figées d'une mesure : le jour, l'horloge et la météo.

Avant le 02/12/2026, le lanceur, les capacités et le juge prenaient `date.today()`, et la météo venait d'Open-Meteo en
direct : deux rejeux à des jours différents ne voyaient ni le même jour ni le même ciel, alors que les attendus
supposent la fin novembre (RAPPORT_AUDIT §1.7). Pendant une mesure, ce module :

- **fige l'horloge** au `JOUR_FIGE`, 9 h à Paris : `date.today()`, `datetime.now()` et `datetime.utcnow()` rendent ce
  jour-là dans le code de l'application (`app`, `utils`, `llm`, `database`) et dans l'outil de mesure. L'heure avance
  ensuite au rythme réel, pour que les durées (expirations, latences) restent justes ;
- **fige la météo** : les appels à Open-Meteo (prévision et archive) sont servis par
  `tests/corpus/meteo_figee_evaluation.json`, une météo écrite à la main en jours relatifs au jour figé, puis lue par le
  vrai code d'analyse (`utils.meteo`). Aucun appel réseau.

Pourquoi pas une bibliothèque (freezegun, time-machine) : aucune n'est dans les dépendances du projet ; le principe est
le même (remplacer `date` et `datetime` dans les modules chargés), limité à ce qui sert la mesure.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parents[2]

#: Le jour de toute mesure : les attendus du jeu supposent la fin novembre (mesure de référence du 27/11/2026).
JOUR_FIGE = _dt.date(2026, 11, 27)
HEURE_FIGEE = _dt.time(9, 0)
FUSEAU = ZoneInfo("Europe/Paris")
METEO_FIGEE = RACINE / "tests" / "corpus" / "meteo_figee_evaluation.json"

#: Les modules dont `date` et `datetime` sont remplacés pendant la mesure.
PREFIXES = ("app.", "utils.", "llm.", "database.", "tools.")

_DATE_REELLE = _dt.date
_DATETIME_REELLE = _dt.datetime


# ═════════════════════════════════════════════════════════════════════════════
# L'horloge
# ═════════════════════════════════════════════════════════════════════════════
class _Horloge:
    """L'instant figé (UTC), qui avance au rythme réel depuis l'entrée dans la mesure."""

    def __init__(self, jour: _dt.date, heure: _dt.time):
        self.depart = _DATETIME_REELLE.combine(jour, heure, tzinfo=FUSEAU).astimezone(_dt.timezone.utc)
        self.top = time.monotonic()

    def utc(self) -> _dt.datetime:
        return self.depart + _dt.timedelta(seconds=time.monotonic() - self.top)


_HORLOGE: Optional[_Horloge] = None


class _MetaDate(type):
    """`isinstance(une_vraie_date, date)` reste vrai quand `date` est la version figée."""

    def __instancecheck__(cls, obj):
        return isinstance(obj, _DATE_REELLE)

    def __subclasscheck__(cls, sous):
        return issubclass(sous, _DATE_REELLE)


class _MetaDateTime(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, _DATETIME_REELLE)

    def __subclasscheck__(cls, sous):
        return issubclass(sous, _DATETIME_REELLE)


class DateFigee(_DATE_REELLE, metaclass=_MetaDate):
    """`date` pendant la mesure. Construire une date rend une vraie `date` : rien de figé ne circule."""

    def __new__(cls, *args, **kwargs):
        return _DATE_REELLE(*args, **kwargs)

    @classmethod
    def today(cls):
        if _HORLOGE is None:
            return _DATE_REELLE.today()
        return _HORLOGE.utc().astimezone(FUSEAU).date()


class DateTimeFigee(_DATETIME_REELLE, metaclass=_MetaDateTime):
    """`datetime` pendant la mesure ; `now()` sans fuseau rend l'heure de Paris, comme le serveur."""

    def __new__(cls, *args, **kwargs):
        return _DATETIME_REELLE(*args, **kwargs)

    @classmethod
    def now(cls, tz=None):
        if _HORLOGE is None:
            return _DATETIME_REELLE.now(tz)
        instant = _HORLOGE.utc()
        return instant.astimezone(tz) if tz is not None else instant.astimezone(FUSEAU).replace(tzinfo=None)

    @classmethod
    def utcnow(cls):
        if _HORLOGE is None:
            return _DATETIME_REELLE.utcnow()
        return _HORLOGE.utc().replace(tzinfo=None)

    @classmethod
    def today(cls):
        return cls.now()


def _modules_a_figer() -> list:
    return [m for nom, m in list(sys.modules.items())
            if m is not None and (nom.startswith(PREFIXES) or nom == "__main__")]


@contextmanager
def horloge_figee(jour: _dt.date = JOUR_FIGE, heure: _dt.time = HEURE_FIGEE) -> Iterator[None]:
    """Fige `date.today()` / `datetime.now()` au jour donné, dans les modules du projet déjà chargés et dans ceux
    qui importeront `datetime` pendant la mesure."""
    global _HORLOGE
    remplaces: list[tuple[object, str, object]] = []
    for module in _modules_a_figer():
        for nom, reel, fige in (("date", _DATE_REELLE, DateFigee), ("datetime", _DATETIME_REELLE, DateTimeFigee)):
            if getattr(module, nom, None) is reel:
                remplaces.append((module, nom, reel))
                setattr(module, nom, fige)
    remplaces += [(_dt, "date", _DATE_REELLE), (_dt, "datetime", _DATETIME_REELLE)]
    _dt.date, _dt.datetime = DateFigee, DateTimeFigee  # les imports faits dans une fonction pendant la mesure
    _HORLOGE = _Horloge(jour, heure)
    try:
        yield
    finally:
        _HORLOGE = None
        for module, nom, reel in reversed(remplaces):
            setattr(module, nom, reel)


# ═════════════════════════════════════════════════════════════════════════════
# La météo
# ═════════════════════════════════════════════════════════════════════════════
class MeteoFigeeError(LookupError):
    """La météo figée ne couvre pas un jour demandé : la mesure s'arrête plutôt que d'inventer un temps."""


def charger_meteo(chemin: Path = METEO_FIGEE) -> dict:
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


def empreinte(chemin: Path) -> str:
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()[:12]


class _Reponse:
    def __init__(self, corps):
        self._corps = corps

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self._corps


class OpenMeteoFige:
    """Remplace `requests` dans `utils.meteo` : rend la réponse qu'Open-Meteo aurait donnée, tirée de la météo figée."""

    def __init__(self, meteo: dict, jour: _dt.date):
        import requests

        self.RequestException = requests.RequestException
        self.jour = jour
        self.par_decalage = {int(j["j"]): j for j in meteo["jours"]}
        self.actuel = meteo.get("actuel") or {}
        self.soleil = meteo.get("soleil") or {"lever": "08:20", "coucher": "17:00"}
        self.appels = 0

    def _jour(self, quand: _dt.date) -> dict:
        decalage = (quand - self.jour).days
        if decalage not in self.par_decalage:
            raise MeteoFigeeError(f"météo figée : rien pour J{decalage:+d} ({quand.isoformat()})")
        return self.par_decalage[decalage]

    def _prevision(self, params: dict) -> dict:
        jours = [self.jour + _dt.timedelta(days=i) for i in range(int(params.get("forecast_days") or 15))]
        donnees = [self._jour(j) for j in jours]
        heures, temperatures, probas = [], [], []
        for j, d in zip(jours, donnees):
            for h in range(24):
                heures.append(f"{j.isoformat()}T{h:02d}:00")
                # Minimum à 6 h, maximum à 15 h : assez pour les lectures de 8 h et de 14 h.
                part = max(0.0, 1 - abs(h - 15) / 9) if h >= 6 else 0.0
                temperatures.append(round(d["tmin"] + (d["tmax"] - d["tmin"]) * part, 1))
                probas.append(d.get("proba", 0))
        jour_0 = donnees[0]
        return {
            "daily": {
                "time": [j.isoformat() for j in jours],
                "weathercode": [d["wmo"] for d in donnees],
                "temperature_2m_max": [d["tmax"] for d in donnees],
                "temperature_2m_min": [d["tmin"] for d in donnees],
                "precipitation_sum": [d["pluie"] for d in donnees],
                "precipitation_probability_max": [d.get("proba", 0) for d in donnees],
                "windspeed_10m_max": [d.get("vent", 10) for d in donnees],
                "sunrise": [f"{j.isoformat()}T{self.soleil['lever']}" for j in jours],
                "sunset": [f"{j.isoformat()}T{self.soleil['coucher']}" for j in jours],
            },
            "hourly": {"time": heures, "temperature_2m": temperatures, "precipitation_probability": probas},
            "current": {
                "temperature_2m": self.actuel.get("temperature", jour_0["tmin"]),
                "apparent_temperature": self.actuel.get("ressenti", jour_0["tmin"]),
                "relative_humidity_2m": self.actuel.get("humidite", 85),
                "wind_speed_10m": self.actuel.get("vent", jour_0.get("vent", 10)),
                "weather_code": jour_0["wmo"],
            },
        }

    def _archive(self, params: dict) -> dict:
        debut = _dt.date.fromisoformat(str(params["start_date"]))
        fin = _dt.date.fromisoformat(str(params["end_date"]))
        jours = [debut + _dt.timedelta(days=i) for i in range((fin - debut).days + 1)]
        donnees = [self._jour(j) for j in jours]
        return {"daily": {
            "time": [j.isoformat() for j in jours],
            "temperature_2m_max": [d["tmax"] for d in donnees],
            "temperature_2m_min": [d["tmin"] for d in donnees],
            "precipitation_sum": [d["pluie"] for d in donnees],
            "weathercode": [d["wmo"] for d in donnees],
        }}

    def get(self, url: str, params: Optional[dict] = None, timeout=None):
        from utils import meteo as utils_meteo

        params = params or {}
        self.appels += 1
        if url == utils_meteo.OPEN_METEO_ARCHIVE_URL:
            return _Reponse(self._archive(params))
        if url == utils_meteo.OPEN_METEO_URL:
            n = len(str(params.get("latitude", "")).split(","))
            corps = self._prevision(params)
            return _Reponse(corps if n == 1 else [corps] * n)  # même ciel pour tous les potagers mesurés
        raise MeteoFigeeError(f"météo figée : adresse inattendue {url}")


@contextmanager
def meteo_figee(jour: _dt.date = JOUR_FIGE, chemin: Path = METEO_FIGEE) -> Iterator[OpenMeteoFige]:
    """Sert la météo figée à `utils.meteo` et vide le cache des prévisions, à l'entrée comme à la sortie."""
    from app.services import previsions_meteo
    from utils import meteo as utils_meteo

    faux = OpenMeteoFige(charger_meteo(chemin), jour)
    vrai = utils_meteo.requests
    previsions_meteo.vider_cache()
    utils_meteo.requests = faux
    try:
        yield faux
    finally:
        utils_meteo.requests = vrai
        previsions_meteo.vider_cache()


# ═════════════════════════════════════════════════════════════════════════════
# Les deux ensemble
# ═════════════════════════════════════════════════════════════════════════════
def decrire(jour: _dt.date = JOUR_FIGE, chemin: Path = METEO_FIGEE) -> dict:
    """Ce que la mesure garde de ses conditions, pour qu'un rejeu ou un rejugement les retrouve."""
    try:
        nom = str(Path(chemin).resolve().relative_to(RACINE)).replace("\\", "/")
    except ValueError:
        nom = str(chemin)
    return {"jour": jour.isoformat(), "heure": HEURE_FIGEE.isoformat(timespec="minutes"), "fuseau": str(FUSEAU),
            "meteo": nom, "meteo_empreinte": empreinte(chemin)}


@contextmanager
def figees(jour: _dt.date = JOUR_FIGE, chemin: Path = METEO_FIGEE) -> Iterator[dict]:
    """Le jour, l'horloge et la météo de la mesure, figés ensemble."""
    import app.services.previsions_meteo  # noqa: F401 — chargés avant le gel, pour que leur `datetime` soit remplacé
    import utils.meteo  # noqa: F401

    with meteo_figee(jour, chemin), horloge_figee(jour):
        yield decrire(jour, chemin)
