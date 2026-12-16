"""Modelos Pydantic del servicio Charging."""

from pydantic import BaseModel


class VehicleCreate(BaseModel):
    """Cuerpo aceptado por POST /vehicles, según la especificación REST."""

    plate: str
    model: str
    batteryCapacityKwh: float
    driverId: str


class VehicleResponse(BaseModel):
    """Respuesta devuelta por los endpoints de vehículos."""

    id: int
    plate: str
    model: str
    batteryCapacityKwh: float
    driverId: str


class ChargingRequestCreate(BaseModel):
    """Cuerpo aceptado por POST /requests."""

    vehicleId: int
    siteId: int
    startTime: str
    durationMin: int


class RequestResponse(BaseModel):
    """Respuesta devuelta por los endpoints de solicitudes."""

    id: int
    vehicleId: int
    siteId: int
    startTime: str
    durationMin: int
    status: str


class ScheduleGenerateRequest(BaseModel):
    """Cuerpo aceptado por POST /schedules/generate."""

    siteId: int


class AssignmentResponse(BaseModel):
    """Asignación de una solicitud a un cargador."""

    requestId: int
    chargerId: int
    startTime: str
    endTime: str
    powerKw: float
    status: str


class UnassignedResponse(BaseModel):
    """Solicitud que no ha podido asignarse."""

    requestId: int
    status: str
    reason: str


class ScheduleResponse(BaseModel):
    """Horario generado para un sitio, según el contrato REST."""

    siteId: int
    assignments: list[AssignmentResponse]
    unassigned: list[UnassignedResponse]


class SessionResponse(BaseModel):
    """Sesión programada, derivada de una asignación del horario."""

    id: int
    requestId: int
    siteId: int
    chargerId: int
    startTime: str
    endTime: str
    status: str


class CancellationResponse(BaseModel):
    """Respuesta de DELETE /sessions/{sessionId}."""

    id: int
    status: str


class PowerSlot(BaseModel):
    """Potencia usada y libre en una franja del resumen del sitio."""

    startTime: str
    usedPowerKw: float
    freePowerKw: float


class SiteSummaryResponse(BaseModel):
    """Resumen de uso de un sitio, según el contrato REST (C9)."""

    siteId: int
    slots: list[PowerSlot]
    busyChargers: list[int]
