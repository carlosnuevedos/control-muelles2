import base64
import time
from datetime import datetime, date
import requests
import streamlit as st

# ==========================================
# 1. CONFIGURACIÓN GENERAL Y CONSTANTES
# ==========================================
st.set_page_config(
    page_title="Registro de Actividad - Azentis Persán La Red",
    page_icon="🚚",
    layout="wide",
)

APPS_SCRIPT_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbyP9cpZSNJdUfEWATW0gIfot-Mg_9_wDy_LZeYY52Ln-kkrWHlQ4PhbLg1iHRcJQncj5Q/exec"
)
DRIVE_FOLDER_ID = "1WfmYgcqOcO24mXuCNpOUOQS7mBMycNyf"

SECCIONES = [
    "lanzaderas",
    "cargas",
    "produccion",
    "reubicaciones",
    "prep_cargas",
    "archivos",
]

CARRETILLEROS_OPCIONES = [
    "Carretillero 1",
    "Carretillero 2",
    "Carretillero 3",
    "Carretillero 4",
    "Carretillero 5",
    "Carretillero 6",
]

TURNOS_OPCIONES = ["Mañana", "Tarde", "Noche"]
PALETS_PREDEFINIDOS = ["33", "24", "21", "26", "50", "Personalizado"]


# ==========================================
# 2. GESTIÓN DE ESTADO Y RESETEO TOTAL
# ==========================================
def inicializar_estado():
    for sec in SECCIONES:
        clave_reset = f"reset_{sec}"
        if clave_reset not in st.session_state:
            st.session_state[clave_reset] = 0
        clave_enviando = f"enviando_{sec}"
        if clave_enviando not in st.session_state:
            st.session_state[clave_enviando] = False


def resetear_seccion(seccion: str):
    """Incrementa el contador de la sección para recrear limpios todos sus widgets."""
    clave_reset = f"reset_{seccion}"
    st.session_state[clave_reset] = st.session_state.get(clave_reset, 0) + 1
    st.session_state[f"enviando_{seccion}"] = False


def enviar_a_apps_script(payload: dict, max_reintentos: int = 2, timeout_seg: int = 25) -> tuple[bool, str]:
    """Envía los datos a Google Apps Script con timeout y reintentos ante fallos temporales."""
    cuerpo = {
        **payload,
        "drive_folder_id": DRIVE_FOLDER_ID,
        "timestamp_cliente": datetime.now().isoformat(),
    }

    ultimo_error = "Error desconocido al conectar con Google Apps Script."
    for intento in range(1, max_reintentos + 2):
        try:
            resp = requests.post(APPS_SCRIPT_URL, json=cuerpo, timeout=timeout_seg)
            if resp.status_code == 200:
                try:
                    data = resp.json()
                    if isinstance(data, dict) and data.get("status") == "error":
                        return False, str(data.get("message", "Error devuelto por Apps Script."))
                except ValueError:
                    pass
                return True, "Registro guardado correctamente."
            ultimo_error = f"Respuesta HTTP {resp.status_code}: {resp.text[:200]}"
        except requests.Timeout:
            ultimo_error = "Tiempo de espera agotado al contactar con Google Apps Script."
        except requests.RequestException as exc:
            ultimo_error = f"Error de red: {exc}"

        if intento <= max_reintentos:
            time.sleep(1.0 * intento)

    return False, ultimo_error


def procesar_guardado(seccion: str, payload: dict):
    """Gestiona el envío, muestra feedback y resetea por completo la sección si todo va bien."""
    st.session_state[f"enviando_{seccion}"] = True
    with st.spinner("Guardando registro..."):
        ok, mensaje = enviar_a_apps_script(payload)

    if ok:
        st.session_state["ultimo_aviso_exito"] = f"{mensaje} ({seccion})"
        resetear_seccion(seccion)
        st.rerun()
    else:
        st.session_state[f"enviando_{seccion}"] = False
        st.error(f"No se pudo guardar: {mensaje}")


# ==========================================
# 3. INTERFAZ PRINCIPAL
# ==========================================
inicializar_estado()

st.title("Registro de Actividad - Azentis Persán La Red")
st.caption("Control operativo de muelle, lanzaderas, cargas, producción y turno")

if "ultimo_aviso_exito" in st.session_state:
    st.success(st.session_state.pop("ultimo_aviso_exito"))

col_top1, col_top2, col_top3 = st.columns([2, 2, 1])
with col_top1:
    fecha_operativa = st.date_input("Fecha operativa", value=date.today(), key="fecha_global")
with col_top2:
    turno_global = st.selectbox("Turno", options=TURNOS_OPCIONES, key="turno_global")
with col_top3:
    st.write("")
    st.write("")
    if st.button("Resetear todo", use_container_width=True):
        for sec in SECCIONES:
            resetear_seccion(sec)
        st.rerun()

st.divider()

# ------------------------------------------
# SECCIÓN 1: CONTROL LANZADERAS
# ------------------------------------------
r_lanz = st.session_state.reset_lanzaderas
with st.expander("1. Control Lanzaderas", expanded=True):
    c1, c2 = st.columns(2)
    with c1:
        lanz_carretilleros = st.multiselect(
            "Carretilleros",
            options=CARRETILLEROS_OPCIONES,
            default=[],
            key=f"lanz_carretilleros_{r_lanz}",
        )
        lanz_matricula = st.text_input(
            "Matrícula / Código lanzadera",
            value="",
            key=f"lanz_matricula_{r_lanz}",
        )
        lanz_muelle = st.text_input(
            "Muelle / Ubicación",
            value="",
            key=f"lanz_muelle_{r_lanz}",
        )
    with c2:
        lanz_carga = st.checkbox("Carga", value=False, key=f"lanz_carga_{r_lanz}")
        lanz_descarga = st.checkbox("Descarga", value=False, key=f"lanz_descarga_{r_lanz}")
        lanz_palets = st.number_input(
            "Nº de palets",
            min_value=0,
            step=1,
            value=0,
            key=f"lanz_palets_{r_lanz}",
        )

    lanz_obs = st.text_area(
        "Observaciones de lanzadera",
        value="",
        height=75,
        key=f"lanz_obs_{r_lanz}",
    )

    if st.button(
        "Guardar Control Lanzaderas",
        type="primary",
        disabled=st.session_state.enviando_lanzaderas,
        key=f"btn_lanz_{r_lanz}",
    ):
        procesar_guardado(
            "lanzaderas",
            {
                "accion": "guardar_lanzadera",
                "fecha": str(fecha_operativa),
                "turno": turno_global,
                "carretilleros": lanz_carretilleros,
                "matricula": lanz_matricula.strip(),
                "muelle": lanz_muelle.strip(),
                "carga": lanz_carga,
                "descarga": lanz_descarga,
                "palets": int(lanz_palets),
                "observaciones": lanz_obs.strip(),
            },
        )

# ------------------------------------------
# SECCIÓN 2: CARGAS DE CLIENTE
# ------------------------------------------
r_cargas = st.session_state.reset_cargas
with st.expander("2. Cargas de Cliente", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        cargas_carretilleros = st.multiselect(
            "Carretilleros",
            options=CARRETILLEROS_OPCIONES,
            default=[],
            key=f"cargas_carretilleros_{r_cargas}",
        )
        cargas_cliente = st.text_input(
            "Cliente / Referencia pedido",
            value="",
            key=f"cargas_cliente_{r_cargas}",
        )
        cargas_matricula = st.text_input(
            "Matrícula camión",
            value="",
            key=f"cargas_matricula_{r_cargas}",
        )
    with c2:
        cargas_tipo_palets = st.selectbox(
            "Palets predefinidos",
            options=PALETS_PREDEFINIDOS,
            index=0,
            key=f"cargas_tipo_palets_{r_cargas}",
        )
        if cargas_tipo_palets == "Personalizado":
            cargas_palets_final = st.number_input(
                "Cantidad de palets personalizada",
                min_value=1,
                step=1,
                value=1,
                key=f"cargas_palets_custom_{r_cargas}",
            )
        else:
            cargas_palets_final = int(cargas_tipo_palets)
            st.info(f"Palets seleccionados: {cargas_palets_final}")

        cargas_completada = st.checkbox(
            "Carga completada",
            value=False,
            key=f"cargas_completada_{r_cargas}",
        )
        cargas_incidencia = st.checkbox(
            "Incidencia en carga",
            value=False,
            key=f"cargas_incidencia_{r_cargas}",
        )

    cargas_obs = st.text_area(
        "Observaciones de carga",
        value="",
        height=75,
        key=f"cargas_obs_{r_cargas}",
    )

    if st.button(
        "Guardar Carga de Cliente",
        type="primary",
        disabled=st.session_state.enviando_cargas,
        key=f"btn_cargas_{r_cargas}",
    ):
        procesar_guardado(
            "cargas",
            {
                "accion": "guardar_carga_cliente",
                "fecha": str(fecha_operativa),
                "turno": turno_global,
                "carretilleros": cargas_carretilleros,
                "cliente": cargas_cliente.strip(),
                "matricula": cargas_matricula.strip(),
                "palets": int(cargas_palets_final),
                "completada": cargas_completada,
                "incidencia": cargas_incidencia,
                "observaciones": cargas_obs.strip(),
            },
        )

# ------------------------------------------
# SECCIÓN 3: PRODUCCIÓN
# ------------------------------------------
r_prod = st.session_state.reset_produccion
with st.expander("3. Producción", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        prod_carretilleros = st.multiselect(
            "Carretilleros asignados",
            options=CARRETILLEROS_OPCIONES,
            default=[],
            key=f"prod_carretilleros_{r_prod}",
        )
        prod_linea = st.text_input(
            "Línea / Zona de producción",
            value="",
            key=f"prod_linea_{r_prod}",
        )
    with c2:
        prod_palets = st.number_input(
            "Palets retirados / alimentados",
            min_value=0,
            step=1,
            value=0,
            key=f"prod_palets_{r_prod}",
        )
        prod_sin_novedad = st.checkbox(
            "Sin novedades en línea",
            value=False,
            key=f"prod_sin_novedad_{r_prod}",
        )

    prod_obs = st.text_area(
        "Observaciones de producción",
        value="",
        height=75,
        key=f"prod_obs_{r_prod}",
    )

    if st.button(
        "Guardar Producción",
        type="primary",
        disabled=st.session_state.enviando_produccion,
        key=f"btn_prod_{r_prod}",
    ):
        procesar_guardado(
            "produccion",
            {
                "accion": "guardar_produccion",
                "fecha": str(fecha_operativa),
                "turno": turno_global,
                "carretilleros": prod_carretilleros,
                "linea": prod_linea.strip(),
                "palets": int(prod_palets),
                "sin_novedad": prod_sin_novedad,
                "observaciones": prod_obs.strip(),
            },
        )

# ------------------------------------------
# SECCIÓN 4: REUBICACIONES, COMPACTACIONES Y NCT'S
# ------------------------------------------
r_reub = st.session_state.reset_reubicaciones
with st.expander("4. Reubicaciones, Compactaciones y NCT's", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        reub_carretilleros = st.multiselect(
            "Carretilleros",
            options=CARRETILLEROS_OPCIONES,
            default=[],
            key=f"reub_carretilleros_{r_reub}",
        )
        reub_tipo = st.selectbox(
            "Tipo de movimiento",
            options=["Reubicación", "Compactación", "NCT"],
            index=0,
            key=f"reub_tipo_{r_reub}",
        )
    with c2:
        reub_palets = st.number_input(
            "Cantidad de palets",
            min_value=0,
            step=1,
            value=0,
            key=f"reub_palets_{r_reub}",
        )
        reub_origen = st.text_input("Origen", value="", key=f"reub_origen_{r_reub}")
        reub_destino = st.text_input("Destino", value="", key=f"reub_destino_{r_reub}")

    reub_obs = st.text_area(
        "Detalles / Motivo NCT",
        value="",
        height=75,
        key=f"reub_obs_{r_reub}",
    )

    if st.button(
        "Guardar Reubicación / Compactación / NCT",
        type="primary",
        disabled=st.session_state.enviando_reubicaciones,
        key=f"btn_reub_{r_reub}",
    ):
        procesar_guardado(
            "reubicaciones",
            {
                "accion": "guardar_reubicacion",
                "fecha": str(fecha_operativa),
                "turno": turno_global,
                "carretilleros": reub_carretilleros,
                "tipo": reub_tipo,
                "palets": int(reub_palets),
                "origen": reub_origen.strip(),
                "destino": reub_destino.strip(),
                "observaciones": reub_obs.strip(),
            },
        )

# ------------------------------------------
# SECCIÓN 5: PREPARACIÓN CARGAS
# ------------------------------------------
r_prep = st.session_state.reset_prep_cargas
with st.expander("5. Preparación Cargas", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        prep_carretilleros = st.multiselect(
            "Carretilleros",
            options=CARRETILLEROS_OPCIONES,
            default=[],
            key=f"prep_carretilleros_{r_prep}",
        )
        prep_referencia = st.text_input(
            "Pedido / Ruta / Albarán",
            value="",
            key=f"prep_referencia_{r_prep}",
        )
    with c2:
        prep_palets = st.number_input(
            "Palets preparados",
            min_value=0,
            step=1,
            value=0,
            key=f"prep_palets_{r_prep}",
        )
        prep_lista = st.checkbox(
            "Carga lista para expedir",
            value=False,
            key=f"prep_lista_{r_prep}",
        )

    prep_obs = st.text_area(
        "Observaciones de preparación",
        value="",
        height=75,
        key=f"prep_obs_{r_prep}",
    )

    if st.button(
        "Guardar Preparación de Carga",
        type="primary",
        disabled=st.session_state.enviando_prep_cargas,
        key=f"btn_prep_{r_prep}",
    ):
        procesar_guardado(
            "prep_cargas",
            {
                "accion": "guardar_preparacion",
                "fecha": str(fecha_operativa),
                "turno": turno_global,
                "carretilleros": prep_carretilleros,
                "referencia": prep_referencia.strip(),
                "palets": int(prep_palets),
                "lista_expedir": prep_lista,
                "observaciones": prep_obs.strip(),
            },
        )

# ------------------------------------------
# SECCIÓN 6: ARCHIVOS DEL TURNO
# ------------------------------------------
r_arch = st.session_state.reset_archivos
with st.expander("6. Archivos del Turno", expanded=False):
    arch_descripcion = st.text_input(
        "Descripción del archivo o parte",
        value="",
        key=f"arch_descripcion_{r_arch}",
    )
    arch_subido = st.file_uploader(
        "Seleccionar archivo para subir a Google Drive",
        key=f"arch_file_{r_arch}",
    )

    if st.button(
        "Subir Archivo del Turno",
        type="primary",
        disabled=st.session_state.enviando_archivos or arch_subido is None,
        key=f"btn_arch_{r_arch}",
    ):
        contenido_b64 = base64.b64encode(arch_subido.getvalue()).decode("utf-8")
        procesar_guardado(
            "archivos",
            {
                "accion": "subir_archivo_turno",
                "fecha": str(fecha_operativa),
                "turno": turno_global,
                "descripcion": arch_descripcion.strip(),
                "nombre_archivo": arch_subido.name,
                "mime_type": arch_subido.type or "application/octet-stream",
                "archivo_base64": contenido_b64,
            },
        )