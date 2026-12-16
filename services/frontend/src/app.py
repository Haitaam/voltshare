"""Interfaz Streamlit de VoltShare.

El panel consulta el endpoint /health de cada servicio a través del cliente API.
La interfaz cubre US-01 a US-08 sin duplicar reglas de negocio en el frontend.
"""

import streamlit as st

try:
    from . import api
except ImportError:  # ejecución directa: streamlit run src/app.py
    import api


def _show_table(
    result: api.ApiResult,
    columns: list[tuple[str, str]],
    empty_message: str,
    error_prefix: str,
) -> list[dict]:
    """Muestra una lista de dicts como tabla y devuelve los elementos."""
    if not result.ok:
        st.error(f"{error_prefix}: {result.error}")
        return []
    items = result.data or []
    if not isinstance(items, list):
        st.error(f"{error_prefix}: la respuesta no contiene una lista.")
        return []
    if not items:
        st.info(empty_message)
        return []
    valid_items = [item for item in items if isinstance(item, dict)]
    if not valid_items:
        st.error(f"{error_prefix}: formato de datos inesperado.")
        return []
    rows = [{label: item.get(key) for label, key in columns} for item in valid_items]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    return valid_items


def _load_sites() -> list[dict]:
    """Obtiene los sitios una sola vez por ciclo de renderizado."""
    result = api.list_sites()
    if not result.ok:
        st.error(f"No se pudo obtener la lista de sitios: {result.error}")
        return []
    return result.data or []


def _load_vehicles() -> list[dict]:
    """Obtiene los vehículos sin filtro para los selectores."""
    result = api.list_vehicles()
    if not result.ok:
        st.error(f"No se pudo obtener la lista de vehículos: {result.error}")
        return []
    return result.data or []


def _site_options(sites: list[dict]) -> dict[str, dict]:
    """Construye opciones de sitio a partir de los datos ya cargados."""
    return {f"{s.get('id')} — {s.get('name')}": s for s in sites}


def _vehicle_options(vehicles: list[dict]) -> dict[str, dict]:
    """Construye opciones de vehículo a partir de los datos ya cargados."""
    return {f"{v.get('id')} — {v.get('plate')}": v for v in vehicles}


def status_panel() -> None:
    """Muestra la disponibilidad de Sites y Charging con actualización manual."""
    st.subheader("Estado de los servicios")
    st.button("Actualizar estado", key="refresh_status")

    sites_column, charging_column = st.columns(2)
    for column, service, label in (
        (sites_column, "sites", "Sites Service"),
        (charging_column, "charging", "Charging Service"),
    ):
        with column:
            st.markdown(f"**{label}**")
            result = api.health(service)
            if result.ok:
                st.success("Disponible")
            else:
                st.error(f"No disponible: {result.error}")


def list_sites_section(sites: list[dict]) -> None:
    """US-01: listado de sitios con los datos ya cargados."""
    st.subheader("Listado de sitios")
    st.button("Actualizar lista", key="refresh_sites")
    if not sites:
        st.info("Todavía no hay sitios registrados.")
        return
    rows = [
        {
            "ID": site.get("id"),
            "Nombre": site.get("name"),
            "Ubicación": site.get("location"),
            "Potencia máxima (kW)": site.get("maxPowerKw"),
        }
        for site in sites
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)


def create_site_section() -> None:
    """US-01: creación de sitios."""
    st.subheader("Crear sitio")
    with st.form("create_site_form", clear_on_submit=True):
        name = st.text_input("Nombre del sitio", key="new_site_name")
        location = st.text_input("Ubicación", key="new_site_location")
        max_power = st.number_input(
            "Potencia máxima (kW)", min_value=0.0, step=0.5, key="new_site_power"
        )
        submitted = st.form_submit_button("Crear sitio")

    if not submitted:
        return
    if not name.strip() or not location.strip() or max_power <= 0:
        st.error("Indica nombre y ubicación, y una potencia mayor que 0.")
        return
    result = api.create_site(
        name=name.strip(),
        location=location.strip(),
        max_power_kw=float(max_power),
    )
    if not result.ok:
        st.error(f"No se pudo crear el sitio: {result.error}")
        return

    st.session_state["site_created_ok"] = True
    st.rerun()


def update_power_section(sites: list[dict]) -> None:
    """US-01 y US-06: cambio y visualización del límite de potencia."""
    st.subheader("Actualizar potencia máxima")
    options = _site_options(sites)
    if not options:
        st.info("Registra un sitio antes de cambiar su potencia.")
        return
    site = options[
        st.selectbox(
            "Sitio", options=list(options), key="operator_power_site_select"
        )
    ]
    st.metric("Potencia máxima actual", f"{site.get('maxPowerKw')} kW")

    new_power = st.number_input(
        "Nueva potencia máxima (kW)",
        min_value=0.0,
        step=0.5,
        key="update_power",
    )
    if not st.button("Actualizar potencia", key="update_power_button"):
        return
    if new_power <= 0:
        st.error("La potencia debe ser mayor que 0.")
        return
    response = api.update_site_power(int(site["id"]), float(new_power))
    if not response.ok:
        st.error(f"No se pudo actualizar la potencia: {response.error}")
        return
    st.session_state["power_updated_ok"] = True
    st.rerun()


def chargers_section(sites: list[dict]) -> None:
    """US-02: consulta y registro de cargadores de un sitio."""
    st.subheader("Cargadores del sitio")
    options = _site_options(sites)
    if not options:
        st.info("Registra un sitio antes de gestionar cargadores.")
        return
    site_id = int(
        options[
            st.selectbox(
                "Sitio", options=list(options), key="operator_chargers_site_select"
            )
        ]["id"]
    )

    st.markdown("**Listado de cargadores**")
    st.button("Actualizar lista", key="refresh_chargers")
    _show_table(
        api.list_chargers(site_id),
        [
            ("ID", "id"),
            ("Site ID", "siteId"),
            ("Potencia nominal (kW)", "nominalPowerKw"),
            ("Estado", "status"),
        ],
        "Este sitio todavía no tiene cargadores registrados.",
        "No se pudo obtener la lista de cargadores",
    )

    st.markdown("**Registrar cargador**")
    with st.form("register_charger_form", clear_on_submit=True):
        power = st.number_input(
            "Potencia nominal (kW)",
            min_value=0.0,
            step=0.5,
            key="new_charger_power",
        )
        submitted = st.form_submit_button("Registrar cargador")
    if not submitted:
        return
    if power <= 0:
        st.error("La potencia nominal debe ser mayor que 0.")
        return
    response = api.register_charger(site_id, float(power))
    if not response.ok:
        st.error(f"No se pudo registrar el cargador: {response.error}")
        return
    st.session_state["charger_registered_ok"] = True
    st.rerun()


def schedules_section(sites: list[dict]) -> None:
    """US-05 y US-06: generación y consulta del horario de un sitio."""
    st.subheader("Horarios de recarga")
    options = _site_options(sites)
    if not options:
        st.info("Registra un sitio antes de generar horarios.")
        return
    site = options[
        st.selectbox(
            "Sitio", options=list(options), key="operator_schedule_site_select"
        )
    ]
    site_id = int(site["id"])
    st.metric("Capacidad del sitio (kW)", site.get("maxPowerKw"))

    if st.button("Generar horario", key="generate_schedule_button"):
        with st.spinner("Generando horario..."):
            response = api.generate_schedule(site_id)
        if not response.ok:
            st.error(f"No se pudo generar el horario: {response.error}")
        else:
            st.session_state["schedule_generated_ok"] = True
            st.rerun()

    st.markdown("**Último horario generado**")
    st.button("Actualizar horario", key="refresh_schedule")
    schedule = api.get_schedule(site_id)
    if schedule.ok:
        st.markdown("Asignaciones")
        _show_table(
            api.ApiResult(True, (schedule.data or {}).get("assignments", [])),
            [
                ("Solicitud", "requestId"),
                ("Cargador", "chargerId"),
                ("Inicio", "startTime"),
                ("Fin", "endTime"),
                ("Potencia (kW)", "powerKw"),
                ("Estado", "status"),
            ],
            "El horario no tiene asignaciones.",
            "No se pudo mostrar el horario",
        )
        st.markdown("No asignadas")
        _show_table(
            api.ApiResult(True, (schedule.data or {}).get("unassigned", [])),
            [
                ("Solicitud", "requestId"),
                ("Estado", "status"),
                ("Motivo", "reason"),
            ],
            "Todas las solicitudes fueron asignadas.",
            "No se pudo mostrar el horario",
        )
    else:
        st.error(f"No se pudo consultar el horario: {schedule.error}")


def summary_section(sites: list[dict]) -> None:
    """US-08: resumen de uso del sitio."""
    st.subheader("Resumen de uso del sitio")
    options = _site_options(sites)
    if not options:
        st.info("Registra un sitio antes de consultar su resumen.")
        return
    site_id = int(
        options[
            st.selectbox(
                "Sitio", options=list(options), key="operator_summary_site_select"
            )
        ]["id"]
    )

    st.button("Actualizar resumen", key="refresh_summary")
    with st.spinner("Consultando resumen..."):
        summary = api.get_site_summary(site_id)
    if not summary.ok:
        st.error(f"No se pudo consultar el resumen: {summary.error}")
        return
    data = summary.data or {}
    _show_table(
        api.ApiResult(True, data.get("slots", [])),
        [
            ("Inicio", "startTime"),
            ("Potencia usada (kW)", "usedPowerKw"),
            ("Potencia libre (kW)", "freePowerKw"),
        ],
        "No hay franjas calculadas todavía.",
        "No se pudo mostrar el resumen",
    )
    busy = data.get("busyChargers", [])
    st.write(f"Cargadores ocupados: {', '.join(map(str, busy)) or 'ninguno'}.")


def operator_view(sites: list[dict]) -> None:
    """Vista del operador: US-01, US-02, US-05, US-06 y US-08."""
    flags = {
        "site_created_ok": "Sitio creado correctamente.",
        "power_updated_ok": "Potencia máxima actualizada correctamente.",
        "charger_registered_ok": "Cargador registrado correctamente.",
        "schedule_generated_ok": "Horario generado correctamente.",
    }
    for key, message in flags.items():
        if st.session_state.pop(key, False):
            st.success(message)

    list_sites_section(sites)
    st.markdown("---")
    create_site_section()
    st.markdown("---")
    update_power_section(sites)
    st.markdown("---")
    chargers_section(sites)
    st.markdown("---")
    schedules_section(sites)
    st.markdown("---")
    summary_section(sites)


def vehicles_section(vehicles: list[dict]) -> None:
    """US-03: registro y consulta de vehículos."""
    st.subheader("Vehículos")
    st.text_input("Filtrar por conductor", key="vehicle_driver_filter")
    st.button("Actualizar lista", key="refresh_vehicles")
    driver = st.session_state.get("vehicle_driver_filter", "")
    result = (
        api.ApiResult(True, vehicles)
        if not driver
        else api.list_vehicles(driver)
    )
    _show_table(
        result,
        [
            ("ID", "id"),
            ("Matrícula", "plate"),
            ("Modelo", "model"),
            ("Batería (kWh)", "batteryCapacityKwh"),
            ("Conductor", "driverId"),
        ],
        "No hay vehículos registrados.",
        "No se pudo obtener la lista de vehículos",
    )

    st.markdown("**Registrar vehículo**")
    with st.form("register_vehicle_form", clear_on_submit=True):
        plate = st.text_input("Matrícula", key="new_vehicle_plate")
        model = st.text_input("Modelo", key="new_vehicle_model")
        capacity = st.number_input(
            "Capacidad de batería (kWh)",
            min_value=0.0,
            step=1.0,
            key="new_vehicle_capacity",
        )
        driver_id = st.text_input("Conductor", key="new_vehicle_driver")
        submitted = st.form_submit_button("Registrar vehículo")
    if not submitted:
        return
    if not plate.strip() or not model.strip() or not driver_id.strip():
        st.error("Indica matrícula, modelo y conductor.")
        return
    if capacity <= 0:
        st.error("La capacidad de batería debe ser mayor que 0.")
        return
    result = api.register_vehicle(
        plate=plate.strip(),
        model=model.strip(),
        battery_capacity_kwh=float(capacity),
        driver_id=driver_id.strip(),
    )
    if not result.ok:
        st.error(f"No se pudo registrar el vehículo: {result.error}")
        return
    st.session_state["vehicle_registered_ok"] = True
    st.rerun()


def requests_section(sites: list[dict], vehicles: list[dict]) -> None:
    """US-04: creación y listado independiente de solicitudes."""
    st.subheader("Solicitudes de recarga")
    site_options = _site_options(sites)
    vehicle_options = _vehicle_options(vehicles)

    if not site_options or not vehicle_options:
        st.info("Registra un sitio y un vehículo antes de crear solicitudes.")
    else:
        with st.form("create_request_form", clear_on_submit=True):
            vehicle_label = st.selectbox(
                "Vehículo", options=list(vehicle_options), key="request_vehicle"
            )
            site_label = st.selectbox(
                "Sitio", options=list(site_options), key="request_site"
            )
            start_time = st.text_input(
                "Inicio ISO 8601 (p. ej. 2026-12-01T09:00:00)",
                placeholder="2026-12-01T09:00:00",
                key="request_start",
            )
            duration = st.number_input(
                "Duración (minutos)", min_value=15, step=15, key="request_duration"
            )
            submitted = st.form_submit_button("Crear solicitud")
        if submitted:
            if not start_time.strip():
                st.error("Indica la hora de inicio en formato ISO 8601.")
            elif not api.is_iso_datetime(start_time.strip()):
                st.error(
                    "Formato de fecha no válido. Usa por ejemplo "
                    "2026-12-01T09:00:00."
                )
            else:
                result = api.create_request(
                    vehicle_id=int(vehicle_options[vehicle_label]["id"]),
                    site_id=int(site_options[site_label]["id"]),
                    start_time=start_time.strip(),
                    duration_min=int(duration),
                )
                if not result.ok:
                    st.error(f"No se pudo crear la solicitud: {result.error}")
                else:
                    st.session_state["request_created_ok"] = True
                    st.rerun()

    st.markdown("**Listado de solicitudes**")
    st.text_input("Filtrar por conductor", key="request_driver_filter")
    st.button("Actualizar lista", key="refresh_requests")
    driver = st.session_state.get("request_driver_filter", "")
    _show_table(
        api.list_requests(driver or None),
        [
            ("ID", "id"),
            ("Vehículo", "vehicleId"),
            ("Sitio", "siteId"),
            ("Inicio", "startTime"),
            ("Duración (min)", "durationMin"),
            ("Estado", "status"),
        ],
        "No hay solicitudes registradas.",
        "No se pudo obtener la lista de solicitudes",
    )


def sessions_section(sites: list[dict]) -> None:
    """US-07: consulta de sesiones con filtros y cancelación permitida."""
    st.subheader("Sesiones")
    st.text_input("Filtrar por conductor", key="session_driver_filter")
    site_options = _site_options(sites)
    site_labels = ["Todos los sitios", *site_options]
    choice = st.selectbox("Filtrar por sitio", options=site_labels, key="session_site")
    site_id = int(site_options[choice]["id"]) if choice in site_options else None
    st.button("Actualizar lista", key="refresh_sessions")

    driver = st.session_state.get("session_driver_filter", "")
    sessions = _show_table(
        api.list_sessions(driver or None, site_id),
        [
            ("ID", "id"),
            ("Solicitud", "requestId"),
            ("Sitio", "siteId"),
            ("Cargador", "chargerId"),
            ("Inicio", "startTime"),
            ("Fin", "endTime"),
            ("Estado", "status"),
        ],
        "No hay sesiones registradas.",
        "No se pudo obtener la lista de sesiones",
    )

    st.caption(
        "Solo se pueden cancelar sesiones con estado «programada», "
        "según la regla del backend."
    )
    cancellable = [s for s in sessions if s.get("status") == "programada"]
    if not cancellable:
        st.info("No hay sesiones programadas que se puedan cancelar.")
        return
    labels = {f"{s.get('id')} — solicitud {s.get('requestId')}": s for s in cancellable}
    label = st.selectbox(
        "Sesión a cancelar", options=list(labels), key="driver_cancel_session_select"
    )
    if not st.button("Cancelar sesión", key="cancel_session_button"):
        return
    response = api.cancel_session(int(labels[label]["id"]))
    if not response.ok:
        st.error(f"No se pudo cancelar la sesión: {response.error}")
        return
    st.session_state["session_cancelled_ok"] = True
    st.rerun()


def driver_view(sites: list[dict], vehicles: list[dict]) -> None:
    """Vista del conductor: US-03, US-04 y US-07."""
    flags = {
        "vehicle_registered_ok": "Vehículo registrado correctamente.",
        "request_created_ok": "Solicitud creada correctamente.",
        "session_cancelled_ok": "Sesión cancelada correctamente.",
    }
    for key, message in flags.items():
        if st.session_state.pop(key, False):
            st.success(message)

    vehicles_section(vehicles)
    st.markdown("---")
    requests_section(sites, vehicles)
    st.markdown("---")
    sessions_section(sites)


def main() -> None:
    """Dibuja la interfaz principal."""
    st.set_page_config(page_title="VoltShare", page_icon="⚡", layout="wide")

    st.title("VoltShare ⚡")
    st.caption("Gestión compartida de recarga de vehículos eléctricos.")
    st.write(
        "Los operadores administran sitios, cargadores y horarios; los "
        "conductores registran vehículos y solicitan sesiones de recarga."
    )
    st.markdown("---")

    status_panel()
    st.markdown("---")

    sites = _load_sites()
    vehicles = _load_vehicles()

    operator_tab, driver_tab = st.tabs(["Operador", "Conductor"])
    with operator_tab:
        operator_view(sites)
    with driver_tab:
        driver_view(sites, vehicles)


if __name__ == "__main__":
    main()
