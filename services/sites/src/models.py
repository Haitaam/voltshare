"""Modelos Pydantic del servicio Sites."""

from pydantic import BaseModel


class SiteCreate(BaseModel):
    """Cuerpo aceptado por POST /sites, según la especificación REST."""

    name: str
    location: str
    maxPowerKw: float


class PowerUpdate(BaseModel):
    """Cuerpo aceptado por PATCH /sites/{siteId}/power."""

    maxPowerKw: float


class ChargerCreate(BaseModel):
    """Cuerpo aceptado por POST /sites/{siteId}/chargers."""

    nominalPowerKw: float


class SiteResponse(BaseModel):
    """Respuesta devuelta por los endpoints de sitios."""

    id: int
    name: str
    location: str
    maxPowerKw: float


class ChargerResponse(BaseModel):
    """Respuesta devuelta por los endpoints de cargadores."""

    id: int
    siteId: int
    nominalPowerKw: float
    status: str
