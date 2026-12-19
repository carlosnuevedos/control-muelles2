import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime, timezone, timedelta
import pandas as pd
import requests
import time
import re
from PIL import Image
import io
import base64

# --- FUNCIÓN PARA CONVERTIR IMÁGENES A BASE64 (CACHEADA) ---
@st.cache_data(show_spinner=False)
def convertir_imagen_a_base64(ruta_imagen):
    try:
        with Image.open(ruta_imagen) as img:
            buffered = io.BytesIO()
            img.save(buffered, format="PNG")
            return base64.b64encode(buffered.getvalue()).decode()
    except Exception:
        return ""

# Cargar logo principal y los iconos en Base64
logo_base64 = convertir_imagen_a_base64("AZENTIS-SIN-FONDO.png")
icono_lanzadera_base64 = convertir_imagen_a_base64("Lanzadera.png")
icono_clientes_base64 = convertir_imagen_a_base64("Clientes.png")
icono_pallet_base64 = convertir_imagen_a_base64("Pallet.png")
icono_carretilla_base64 = convertir_imagen_a_base64("Carretilla.png")
icono_cargas_base64 = convertir_imagen_a_base64("Cargas.png")

# Configuración de la página web
st.set_page_config(
    page_title="Registro de Actividad - Azentis Persán La Red",
    page_icon="AZENTIS-SIN-FONDO.png" if logo_base64 else "🚛",
    layout="centered"
)

# --- SCROLL AUTOMÁTICO ARRIBA TRAS GUARDAR ---
if st.session_state.get("scroll_top", False):
    components.html(
        """
        <script>
            try {
                window.parent.scrollTo({top: 0, behavior: 'smooth'});
                var mainEl = window.parent.document.querySelector('section.main') || window.parent.document.querySelector('.main') || window.parent.document.documentElement;
                if (mainEl) mainEl.scrollTo({top: 0, behavior: 'smooth'});
            } catch(e) {}
        </script>
        """,
        height=0
    )
    st.session_state.scroll_top = False

# --- ESTILOS CSS PERSONALIZADOS ---
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif;
        }

        h1, h2, h3 {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 700;
        }

        .logo-icono {
            width: 75px;
            height: auto;
            pointer-events: none;
            user-select: none;
        }

        .seccion-icono {
            width: 32px;
            height: auto;
            vertical-align: middle;
            margin-right: 10px;
            pointer-events: none;
            user-select: none;
        }

        .btn-flotante-arriba {
            position: fixed;
            bottom: 85px;
            right: 25px;
            background-color: rgba(255, 255, 255, 0.85);
            color: #000000 !important;
            width: 48px;
            height: 48px;
            border-radius: 50%;
            text-align: center;
            box-shadow: 0px 6px 20px rgba(0, 0, 0, 0.25);
            z-index: 99999;
            text-decoration: none;
            font-weight: 700;
            font-size: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            backdrop-filter: blur(6px);
            border: 1px solid rgba(0, 0, 0, 0.08);
            transition: background-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
        }
        .btn-flotante-arriba:hover {
            background-color: rgba(255, 255, 255, 1);
            transform: scale(1.08);
            box-shadow: 0px 8px 25px rgba(0, 0, 0, 0.35);
            color: #000000 !important;
        }
    </style>
""", unsafe_allow_html=True)

st.markdown('<a href="#top-section" class="btn-flotante-arriba" title="Volver arriba">↑</a>', unsafe_allow_html=True)

# Cabecera corporativa
col_logo, col_titulo = st.columns([0.16, 0.84])

with col_logo:
    if logo_base64:
        st.markdown(f'<img src="data:image/png;base64,{logo_base64}" class="logo-icono">', unsafe_allow_html=True)
    else:
        st.write("🚛")

with col_titulo:
    st.markdown("<h2 style='padding-top: 2px; margin-bottom: 0px;'>Registro de Actividad</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #555555; font-weight: 500; margin-top: 2px;'>Azentis Persán La Red • Conectado a Google Sheets</p>", unsafe_allow_html=True)

st.divider()

# --- CONFIGURACIÓN DE URL DE APPS SCRIPT ---
WEB_APP_URL = "https://script.google.com/macros/s/AKfycbzIsNHmVQ6XNPreKBNWmX61ygnu9k457FQ-dcrH6Fghr_0hYVft5ejwqpBQMfHRqdtH/exec"

# LISTA BASE FIJA DE CARRETILLEROS
CARRETILLEROS_BASE = [
    "C. Alías", "C. Díaz", "M. José", "David", "Andreu",
    "Raúl", "Álvaro", "Daniel", "J. A. Lara", "J. A. Vega", "Sergio", "Samuel"
]

MESES_ES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
]
MESES_ES_LOWER = {m.lower() for m in MESES_ES}

TURNOS_LISTA = ["Mañana", "Tarde", "Noche"]

# Días a restar en madrugada (00:00 - 05:59): 1 = noche del día anterior (ej. 05:30 del día 14 -> noche del 13)
DIAS_DESFASE_MADRUGADA = 1

# ESTRUCTURAS EXACTAS POR HOJA
COLS_NECESARIAS_LANZADERAS = [
    "Fecha Registro", "Mes", "Matrícula", "Albarán", "Operación",
    "Hora Llegada", "Hora Inicio", "Hora Fin",
    "Min. Espera", "Min. Operación", "Min. Totales",
    "Pallets", "Carretillero", "Turno", "Incidencias", "Semana", "Día"
]

COLS_NECESARIAS_CLIENTES = [
    "Fecha Registro", "Mes", "Nº Transporte", "H. Picada", "H. Comienzo",
    "Hora Fin", "Min. Operación", "Min. Espera totales", "Pallets",
    "Carretillero", "¿Etiquetas?", "Turno", "Incidencia", "Semana", "Día"
]

COLS_NECESARIAS_PRODUCCION = [
    "Fecha Registro", "Mes", "Día", "Semana", "Carretillero",
    "Pallets Producción", "Tiempo Producción", "Turno"
]

COLS_NECESARIAS_REUB = [
    "Fecha Registro", "Mes", "Turno", "Semana", "Día",
    "Carretillero R.", "Nº Pallets Reub.",
    "Carretillero C.", "Nº Compact.", "Tiempo Compact",
    "Carretillero NCT", "Nº Pedido", "Nº Cajas", "Tiempo NCT"
]

COLS_NECESARIAS_PREP_CARGAS = [
    "Fecha Registro", "Mes", "Semana", "Día", "Turno",
    "Nº Pts Cliente", "Carre Cliente", "Tiempo Prep. Clien", "Pts Reenf/Reet",
    "Nº Pts Mail", "Carre Mailing", "Tiempo Prep. Mail",
    "Nº Pts Persán", "Carre Persán", "Tiempo Prep. Persán"
]

COLS_NECESARIAS_ARCHIVOS_TURNO = [
    "Fecha Registro", "Mes", "Dia", "Semana", "Turno", "Archivo Reub.", "Archivo Comp."
]

COLS_NECESARIAS_INCIDENCIAS = [
    "Fecha Registro", "Mes", "Semana", "Día", "Turno", "Firmante", "Incidencia", "Enlace TXT"
]

zona_espana = timezone(timedelta(hours=1))
ahora_local = datetime.now(zona_espana)
fecha_hoy_local = ahora_local.date()

def calcular_turno(hora, minuto):
    total_minutos = (hora * 60) + minuto
    if 360 <= total_minutos <= 835:
        return "Mañana"
    elif 840 <= total_minutos <= 1315:
        return "Tarde"
    return "Noche"

def obtener_fecha_y_turno_operativo(dt_local=None):
    actual = dt_local or datetime.now(zona_espana)
    minutos_dia = (actual.hour * 60) + actual.minute
    turno = calcular_turno(actual.hour, actual.minute)
    if turno == "Noche" and minutos_dia < 360:
        fecha_op = (actual - timedelta(days=DIAS_DESFASE_MADRUGADA)).date()
    else:
        fecha_op = actual.date()
    return fecha_op, turno

fecha_operativa_defecto, turno_operativo_defecto = obtener_fecha_y_turno_operativo(ahora_local)
idx_turno_defecto = TURNOS_LISTA.index(turno_operativo_defecto) if turno_operativo_defecto in TURNOS_LISTA else 0

# --- PETICIONES HTTP ROBUSTAS CON TIMEOUT Y REINTENTOS ---
def post_apps_script(payload, max_reintentos=2, timeout_seg=25):
    ultimo_error = None
    for intento in range(1, max_reintentos + 2):
        try:
            resp = requests.post(WEB_APP_URL, json=payload, timeout=timeout_seg)
            if resp.status_code == 200:
                return resp
            ultimo_error = requests.HTTPError(f"HTTP {resp.status_code}: {resp.text[:200]}", response=resp)
        except requests.RequestException as exc:
            ultimo_error = exc

        if intento <= max_reintentos:
            time.sleep(0.8 * intento)

    raise ultimo_error

def render_estado_guardando(placeholder, texto="Guardando registro..."):
    placeholder.markdown(
        f"""
        <div style="
            display: inline-flex;
            align-items: center;
            gap: 10px;
            padding: 10px 16px;
            margin: 8px 0;
            border-radius: 10px;
            background-color: rgba(255, 193, 7, 0.14);
            border: 1px solid rgba(255, 193, 7, 0.45);
            font-weight: 600;
            font-size: 14px;
        ">
            <span style="
                width: 16px;
                height: 16px;
                border: 2.5px solid rgba(0, 0, 0, 0.18);
                border-top-color: #d97706;
                border-radius: 50%;
                display: inline-block;
                animation: spinGuardando 0.8s linear infinite;
            "></span>
            <span>{texto}</span>
        </div>
        <style>
            @keyframes spinGuardando {{
                to {{ transform: rotate(360deg); }}
            }}
        </style>
        """,
        unsafe_allow_html=True
    )

# --- FUNCIONES DE LECTURA ROBUSTAS CON CACHÉ ---
def procesar_filas_hoja(raw_rows, cols_esperadas):
    if not raw_rows or len(raw_rows) <= 4:
        return pd.DataFrame(columns=cols_esperadas)

    cabeceras_hoja = [str(h).strip() for h in raw_rows[3]] if len(raw_rows) >= 4 else []
    usar_cabeceras_reales = len(cabeceras_hoja) > 0 and any(h != "" for h in cabeceras_hoja)

    if usar_cabeceras_reales:
        cols_df = []
        vistos = {}
        for idx_c, h in enumerate(cabeceras_hoja):
            nombre_col = h if h else (cols_esperadas[idx_c] if idx_c < len(cols_esperadas) else f"Col_{idx_c+1}")
            if nombre_col in vistos:
                vistos[nombre_col] += 1
                nombre_col = f"{nombre_col}_{vistos[nombre_col]}"
            else:
                vistos[nombre_col] = 0
            cols_df.append(nombre_col)

        n_cols = len(cols_df)
        datos_validos = [
            (list(r) + [""] * (n_cols - len(r)))[:n_cols]
            for r in raw_rows[4:]
            if len(r) > 0 and str(r[0]).strip() != ""
        ]
        if not datos_validos:
            return pd.DataFrame(columns=cols_df)
        return pd.DataFrame(datos_validos, columns=cols_df)

    n_cols = len(cols_esperadas)
    datos_validos = [
        (list(r) + [""] * (n_cols - len(r)))[:n_cols]
        for r in raw_rows[4:]
        if len(r) > 0 and str(r[0]).strip() != ""
    ]
    if not datos_validos:
        return pd.DataFrame(columns=cols_esperadas)
    return pd.DataFrame(datos_validos, columns=cols_esperadas)

@st.cache_data(ttl=120, show_spinner=False)
def leer_hoja_cacheada(action_name, cols_esperadas, version_token=0):
    try:
        response = post_apps_script({"action": action_name}, max_reintentos=1, timeout_seg=20)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "success":
                return procesar_filas_hoja(data.get("rows", []), cols_esperadas)
    except Exception:
        pass
    return pd.DataFrame(columns=cols_esperadas)

if "cache_version_hojas" not in st.session_state:
    st.session_state.cache_version_hojas = {
        "leer": 0,
        "leer_clientes": 0,
        "leer_produccion": 0,
        "leer_reub": 0,
        "leer_prep_cargas": 0,
        "leer_archivos_turno": 0,
        "leer_incidencias": 0,
    }

def leer_hoja_segura(action_name, cols_esperadas, forzar_refresco=False):
    if forzar_refresco:
        st.session_state.cache_version_hojas[action_name] = st.session_state.cache_version_hojas.get(action_name, 0) + 1
    v_tok = st.session_state.cache_version_hojas.get(action_name, 0)
    return leer_hoja_cacheada(action_name, tuple(cols_esperadas), version_token=v_tok)

def cargar_registros_lanzaderas(forzar_refresco=False):
    return leer_hoja_segura("leer", COLS_NECESARIAS_LANZADERAS, forzar_refresco=forzar_refresco)

def cargar_registros_clientes(forzar_refresco=False):
    return leer_hoja_segura("leer_clientes", COLS_NECESARIAS_CLIENTES, forzar_refresco=forzar_refresco)

def cargar_registros_produccion(forzar_refresco=False):
    return leer_hoja_segura("leer_produccion", COLS_NECESARIAS_PRODUCCION, forzar_refresco=forzar_refresco)

def cargar_registros_reub(forzar_refresco=False):
    return leer_hoja_segura("leer_reub", COLS_NECESARIAS_REUB, forzar_refresco=forzar_refresco)

def cargar_registros_prep_cargas(forzar_refresco=False):
    return leer_hoja_segura("leer_prep_cargas", COLS_NECESARIAS_PREP_CARGAS, forzar_refresco=forzar_refresco)

def cargar_registros_archivos_turno(forzar_refresco=False):
    return leer_hoja_segura("leer_archivos_turno", COLS_NECESARIAS_ARCHIVOS_TURNO, forzar_refresco=forzar_refresco)

def cargar_registros_incidencias(forzar_refresco=False):
    return leer_hoja_segura("leer_incidencias", COLS_NECESARIAS_INCIDENCIAS, forzar_refresco=forzar_refresco)

for _df_key in [
    "df_registros", "df_clientes", "df_produccion", "df_reub",
    "df_prep_cargas", "df_archivos_turno", "df_incidencias"
]:
    if _df_key not in st.session_state:
        st.session_state[_df_key] = None

for _sec_key in [
    "reset_counter_lanz",
    "reset_counter_cli",
    "reset_counter_prod",
    "reset_counter_reub",
    "reset_counter_prep",
    "reset_counter_inc",
]:
    if _sec_key not in st.session_state:
        st.session_state[_sec_key] = 0

if "guardando_registro" not in st.session_state:
    st.session_state.guardando_registro = False

def _delta_min_reloj(h_ini, m_ini, h_fin, m_fin):
    t1 = (int(h_ini) * 60) + int(m_ini)
    t2 = (int(h_fin) * 60) + int(m_fin)
    diff = t2 - t1
    if diff < 0:
        diff += 24 * 60
    return diff

def _es_anterior_reloj(h_ini, m_ini, h_fin, m_fin, max_horas_avance=12):
    return _delta_min_reloj(h_ini, m_ini, h_fin, m_fin) > (max_horas_avance * 60)

def heredar_hora(valor_origen, claves_destino, clave_memoria):
    if st.session_state.get(clave_memoria) != valor_origen:
        st.session_state[clave_memoria] = valor_origen
        for dest in claves_destino:
            st.session_state[dest] = valor_origen

lista_horas = list(range(0, 24))
lista_minutos = list(range(0, 60, 5))
lista_horas_prod = list(range(0, 9))
lista_minutos_15 = [0, 15, 30, 45]

st.markdown("<div id='top-section'></div>", unsafe_allow_html=True)

if "carretilleros_extra" not in st.session_state:
    st.session_state.carretilleros_extra = []

def _normalizar_nombre_carr(nombre):
    s = str(nombre or "").strip()
    s = re.sub(r"^\[+|\]+$", "", s).strip()
    s = s.strip("'\"`").strip()
    return re.sub(r"\s+", " ", s)

def _separar_carretilleros(valor):
    if not valor:
        return []

    if isinstance(valor, (list, tuple, set)):
        elementos = []
        for item in valor:
            elementos.extend(_separar_carretilleros(item))
    else:
        texto = re.sub(r"^\[+|\]+$", "", str(valor).strip()).strip()
        elementos = texto.split(",")

    vistos = []
    claves_vistas = set()
    for c in elementos:
        nombre = _normalizar_nombre_carr(c)
        clave = nombre.lower()
        if nombre and clave not in claves_vistas:
            claves_vistas.add(clave)
            vistos.append(nombre)
    return vistos

def _es_vacio_o_nan(val):
    if val is None:
        return True
    try:
        if pd.isna(val):
            return True
    except Exception:
        pass
    s = str(val).strip().lower()
    return s in ("", "nan", "none", "<na>", "nat")

def _letra_col_a_idx(letra):
    s = str(letra or "").strip().upper()
    idx = 0
    for ch in s:
        if "A" <= ch <= "Z":
            idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1

def _obtener_valor_por_letra(row, letra, candidatos_alias=None, defecto=""):
    if row is None:
        return defecto

    idx = _letra_col_a_idx(letra)
    if 0 <= idx < len(row):
        val_pos = row.iloc[idx]
        if not _es_vacio_o_nan(val_pos):
            return val_pos

    if candidatos_alias:
        return _obtener_valor_alias(row, candidatos_alias, defecto)

    return defecto

def _obtener_valor_alias(row, candidatos, defecto=""):
    for col in candidatos:
        if col in row and not _es_vacio_o_nan(row.get(col)):
            return row.get(col)
    return defecto

def obtener_lista_carretilleros():
    combinados = {}

    def _agregar(nombre):
        limpio = _normalizar_nombre_carr(nombre)
        if limpio:
            clave = limpio.lower()
            if clave not in combinados:
                combinados[clave] = limpio

    for c in CARRETILLEROS_BASE:
        _agregar(c)

    for c in st.session_state.get("carretilleros_extra", []):
        _agregar(c)

    fuentes_columnas = [
        (st.session_state.get("df_registros"), ["Carretillero"]),
        (st.session_state.get("df_clientes"), ["Carretillero"]),
        (st.session_state.get("df_produccion"), ["Carretillero"]),
        (st.session_state.get("df_reub"), [
            "Carretillero R.", "Carretillero Reub.", "Carretillero Reub",
            "Carretillero C.", "Carretillero Comp.", "Carretillero Comp",
            "Carretillero NCT", "Carretillero NCT's", "Carretillero NCT."
        ]),
        (st.session_state.get("df_prep_cargas"), ["Carre Cliente", "Carre Mailing", "Carre Persán"]),
    ]

    for df_fuente, cols in fuentes_columnas:
        if df_fuente is not None and not df_fuente.empty:
            for col in cols:
                if col in df_fuente.columns:
                    for celda in df_fuente[col].dropna():
                        for nombre in _separar_carretilleros(celda):
                            _agregar(nombre)

    return sorted(combinados.values(), key=lambda x: x.lower())

def render_selector_carretilleros_multi(prefijo, reset_idx, carretilleros_actuales):
    clave_modo = f"modo_carr_{prefijo}"
    if clave_modo not in st.session_state:
        st.session_state[clave_modo] = "Seleccionar existente"

    st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero(s)</p>', unsafe_allow_html=True)
    clave_multi = f"multi_carr_{prefijo}_{reset_idx}"
    clave_pendiente = f"pendiente_carr_{prefijo}_{reset_idx}"

    if clave_pendiente in st.session_state:
        actuales_previos = list(st.session_state.get(clave_multi, []))
        for c_nuevo in st.session_state.pop(clave_pendiente):
            if c_nuevo not in actuales_previos:
                actuales_previos.append(c_nuevo)
        st.session_state[clave_multi] = actuales_previos

    seleccion = st.multiselect(
        f"Carretillero(s) ({prefijo})",
        carretilleros_actuales,
        placeholder="Selecciona uno o varios",
        label_visibility="collapsed",
        key=clave_multi
    )

    if st.session_state[clave_modo] == "➕ Añadir nuevo":
        col_nc1, col_nc2 = st.columns([0.75, 0.25])
        with col_nc1:
            nuevo_carr = _normalizar_nombre_carr(
                st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key=f"input_nuevo_carr_{prefijo}_{reset_idx}")
            )
        with col_nc2:
            btn_add = st.button("Añadir", key=f"btn_guardar_nuevo_carr_{prefijo}_{reset_idx}")
        if btn_add and nuevo_carr:
            if nuevo_carr not in st.session_state.carretilleros_extra:
                st.session_state.carretilleros_extra.append(nuevo_carr)
            st.session_state[clave_pendiente] = [nuevo_carr]
            st.session_state[clave_modo] = "Seleccionar existente"
            st.rerun()

    nuevo_modo = st.radio(
        f"Modo Carretillero ({prefijo})",
        ["Seleccionar existente", "➕ Añadir nuevo"],
        index=0 if st.session_state[clave_modo] == "Seleccionar existente" else 1,
        horizontal=True,
        label_visibility="collapsed",
        key=f"radio_modo_carr_{prefijo}_{reset_idx}"
    )
    if nuevo_modo != st.session_state[clave_modo]:
        st.session_state[clave_modo] = nuevo_modo
        st.rerun()

    return seleccion

def render_expander_nuevo_carr(prefijo, reset_idx):
    with st.expander("➕ ¿Necesitas añadir un carretillero nuevo a la lista?"):
        col_ex1, col_ex2 = st.columns([0.75, 0.25])
        with col_ex1:
            nuevo_carr = _normalizar_nombre_carr(
                st.text_input("Nombre del carretillero", placeholder="Ej: F. Gómez", key=f"inp_carr_{prefijo}_{reset_idx}")
            )
        with col_ex2:
            st.write("")
            btn_add = st.button("Añadir", key=f"btn_add_{prefijo}_{reset_idx}")
        if btn_add and nuevo_carr:
            if nuevo_carr not in st.session_state.carretilleros_extra:
                st.session_state.carretilleros_extra.append(nuevo_carr)
                st.success(f"¡'{nuevo_carr}' añadido a los desplegables!")
                st.rerun()

# ==============================================================================
# FUNCIONES PARA REGISTRO DE HORAS Y PALLETS POR TURNO
# ==============================================================================
@st.cache_data(show_spinner=False)
def _parsear_fecha_str_cacheada(s):
    if not s:
        return None
    if "T" in s or (" " in s and ":" in s):
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                dt = dt.astimezone(zona_espana)
            return dt.date()
        except Exception:
            pass

    parte_fecha = s.split(" ")[0].split("T")[0].strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            return datetime.strptime(parte_fecha, fmt).date()
        except Exception:
            continue
    return None

def _parsear_fecha_segura(fecha_val):
    if fecha_val is None:
        return None
    if isinstance(fecha_val, (datetime, pd.Timestamp)):
        dt = fecha_val.to_pydatetime() if isinstance(fecha_val, pd.Timestamp) else fecha_val
        if dt.tzinfo is not None:
            dt = dt.astimezone(zona_espana)
        return dt.date()
    return _parsear_fecha_str_cacheada(str(fecha_val).strip())

def _hora_a_min_operativos(texto_hora):
    if texto_hora is None:
        return None
    s = str(texto_hora).split("(")[0].strip()
    if not s:
        return None
    match = re.search(r"(\d{1,2}):(\d{2})", s)
    if not match:
        return None
    try:
        h = int(match.group(1))
        m = int(match.group(2))
        if not (0 <= h <= 23 and 0 <= m <= 59):
            return None
        mins = h * 60 + m
        if mins < 6 * 60:
            mins += 24 * 60
        return mins
    except Exception:
        return None

def _a_numero(valor):
    if _es_vacio_o_nan(valor):
        return 0.0
    try:
        s = str(valor).replace(",", ".").strip()
        return float(s) if s else 0.0
    except Exception:
        return 0.0

def _extraer_mes_anio(fecha_val):
    dt = _parsear_fecha_segura(fecha_val)
    return f"{MESES_ES[dt.month - 1]} {dt.year}" if dt else ""

def _obtener_semana_registro(row):
    sem_col = str(row.get("Semana", "") or "").strip()
    if sem_col:
        return sem_col
    dt = _parsear_fecha_segura(row.get("Fecha Registro", ""))
    return str(dt.isocalendar().week) if dt else ""

def _obtener_dia_registro(row):
    val = row.get("Fecha Registro", "")
    if _es_vacio_o_nan(val):
        return ""
    if isinstance(val, (datetime, pd.Timestamp)):
        dt = val.to_pydatetime() if isinstance(val, pd.Timestamp) else val
        if dt.tzinfo is not None:
            dt = dt.astimezone(zona_espana)
        return dt.date().strftime("%Y-%m-%d")

    s = str(val).strip()
    s_limpia = s.split(" ")[0].split("T")[0].strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            return datetime.strptime(s_limpia, fmt).date().strftime("%Y-%m-%d")
        except ValueError:
            continue

    dt = _parsear_fecha_segura(s)
    return dt.strftime("%Y-%m-%d") if dt else ""

def _sumar_a_matriz(matriz, actividad, carretilleros, cantidad, dividir_entre_carrs=False):
    if cantidad <= 0 or not carretilleros:
        return
    parte = (cantidad / len(carretilleros)) if dividir_entre_carrs else cantidad
    act_dict = matriz.setdefault(actividad, {})
    for carr in carretilleros:
        act_dict[carr] = act_dict.get(carr, 0.0) + parte

def _filtrar_df_periodo_turno(df, periodo_sel, turno_sel):
    if df is None or df.empty or "Fecha Registro" not in df.columns:
        return []
    turno_norm = str(turno_sel).strip().lower()
    filas_ok = []
    for idx, row in df.iterrows():
        if _extraer_mes_anio(row.get("Fecha Registro", "")) != periodo_sel:
            continue
        t_str = str(row.get("Turno", "") or "").strip()
        if turno_sel != "Todos" and t_str.lower() != turno_norm:
            continue
        filas_ok.append((idx, row, _obtener_semana_registro(row), _obtener_dia_registro(row)))
    return filas_ok

def _construir_tabla_pivote(actividades_orden, matriz, etiqueta_total, lista_base_carrs, decimales=2):
    todos_carrs = sorted(
        list(dict.fromkeys(list(lista_base_carrs) + [c for act_dict in matriz.values() for c in act_dict.keys()])),
        key=lambda x: x.lower()
    )

    filas_df = []
    for act in actividades_orden:
        act_vals = matriz.get(act, {})
        fila = {"Actividad": act}
        for c in todos_carrs:
            fila[c] = round(act_vals.get(c, 0.0), decimales)
        filas_df.append(fila)

    df_res = pd.DataFrame(filas_df)
    if not df_res.empty and todos_carrs:
        df_res = df_res[["Actividad"] + todos_carrs]
        df_res[etiqueta_total] = df_res.drop(columns=["Actividad"]).sum(axis=1).round(decimales)
        fila_totales = {"Actividad": etiqueta_total}
        for col in df_res.columns:
            if col != "Actividad":
                fila_totales[col] = round(df_res[col].sum(), decimales)
        df_res = pd.concat([df_res, pd.DataFrame([fila_totales])], ignore_index=True)

    return df_res

def calcular_matrices_mensuales(
    semana_sel,
    dia_sel,
    filas_lanz,
    filas_cli,
    filas_prod,
    filas_reub,
    filas_prep,
    lista_base_carrs
):
    actividades_horas = ["Muelles", "Producción", "Compactaciones", "NCT's", "Preparación Cargas"]
    actividades_pallets = [
        "Muelles (Lanzaderas y Clientes)",
        "Producción",
        "Reubicaciones",
        "Preparación Cargas (Cliente, Mailing y Persán)"
    ]

    matriz_horas = {act: {} for act in actividades_horas}
    matriz_pallets = {act: {} for act in actividades_pallets}
    sem_filtro = str(semana_sel).strip()
    dia_filtro = str(dia_sel).strip()

    def pasa_sem_dia(sem_reg, dia_reg):
        if semana_sel != "Todas" and sem_reg != sem_filtro:
            return False
        if dia_sel != "Todos" and dia_reg != dia_filtro:
            return False
        return True

    if filas_lanz:
        grupos = {}
        for idx, row, sem_reg, dia_reg in filas_lanz:
            if not pasa_sem_dia(sem_reg, dia_reg):
                continue
            t_str = str(row.get("Turno", "") or "").strip()
            mat = str(row.get("Matrícula", "") or "").strip().upper()
            op_norm = str(row.get("Operación", "") or "").strip().lower()
            carrs = _separar_carretilleros(row.get("Carretillero", ""))
            pallets = _a_numero(row.get("Pallets", 0))

            _sumar_a_matriz(matriz_pallets, "Muelles (Lanzaderas y Clientes)", carrs, pallets, dividir_entre_carrs=True)

            min_ini = _hora_a_min_operativos(row.get("Hora Inicio", ""))
            min_fin = _hora_a_min_operativos(row.get("Hora Fin", ""))
            if min_ini is not None and min_fin is not None and min_fin < min_ini:
                min_fin += 24 * 60

            clave = (dia_reg, t_str, mat)
            grupos.setdefault(clave, []).append({
                "orden_orig": idx,
                "op_norm": op_norm,
                "min_ini": min_ini,
                "min_fin": min_fin,
                "carrs": carrs
            })

        for lista_ev in grupos.values():
            lista_ev.sort(key=lambda x: (x["min_ini"] if x["min_ini"] is not None else 999999, x["orden_orig"]))
            usados = [False] * len(lista_ev)

            for i, ev in enumerate(lista_ev):
                if usados[i] or ev["min_ini"] is None or ev["min_fin"] is None:
                    continue

                if ev["op_norm"] == "descarga":
                    idx_carga_match = None
                    for j in range(i + 1, len(lista_ev)):
                        cand = lista_ev[j]
                        if not usados[j] and cand["op_norm"] == "carga" and cand["min_ini"] is not None and cand["min_fin"] is not None:
                            if 0 <= (cand["min_ini"] - ev["min_fin"]) <= 90:
                                idx_carga_match = j
                                break

                    if idx_carga_match is not None:
                        carga_ev = lista_ev[idx_carga_match]
                        usados[i] = True
                        usados[idx_carga_match] = True
                        dur_horas = max(0, carga_ev["min_fin"] - ev["min_ini"]) / 60.0
                        carrs_combinados = list(dict.fromkeys(ev["carrs"] + carga_ev["carrs"]))
                        _sumar_a_matriz(matriz_horas, "Muelles", carrs_combinados, dur_horas, dividir_entre_carrs=False)
                    else:
                        usados[i] = True
                        dur_horas = max(0, ev["min_fin"] - ev["min_ini"]) / 60.0
                        _sumar_a_matriz(matriz_horas, "Muelles", ev["carrs"], dur_horas, dividir_entre_carrs=False)

                elif ev["op_norm"] == "carga":
                    usados[i] = True
                    dur_horas = max(0, ev["min_fin"] - ev["min_ini"]) / 60.0
                    _sumar_a_matriz(matriz_horas, "Muelles", ev["carrs"], dur_horas, dividir_entre_carrs=False)

    for _, row, sem_reg, dia_reg in filas_cli:
        if not pasa_sem_dia(sem_reg, dia_reg):
            continue
        carrs = _separar_carretilleros(row.get("Carretillero", ""))
        _sumar_a_matriz(matriz_pallets, "Muelles (Lanzaderas y Clientes)", carrs, _a_numero(row.get("Pallets", 0)), dividir_entre_carrs=True)

        m_ini = _hora_a_min_operativos(row.get("H. Picada", ""))
        m_fin = _hora_a_min_operativos(row.get("Hora Fin", ""))
        if m_ini is not None and m_fin is not None:
            if m_fin < m_ini:
                m_fin += 24 * 60
            _sumar_a_matriz(matriz_horas, "Muelles", carrs, max(0, m_fin - m_ini) / 60.0, dividir_entre_carrs=False)

    for _, row, sem_reg, dia_reg in filas_prod:
        if not pasa_sem_dia(sem_reg, dia_reg):
            continue
        carrs = _separar_carretilleros(row.get("Carretillero", ""))
        _sumar_a_matriz(matriz_horas, "Producción", carrs, _a_numero(row.get("Tiempo Producción", 0)) / 60.0, dividir_entre_carrs=False)
        _sumar_a_matriz(matriz_pallets, "Producción", carrs, _a_numero(row.get("Pallets Producción", 0)), dividir_entre_carrs=True)

    for _, row, sem_reg, dia_reg in filas_reub:
        if not pasa_sem_dia(sem_reg, dia_reg):
            continue
        val_carr_r = _obtener_valor_alias(
            row,
            ["Carretillero R.", "Carretillero R", "Carretillero Reub.", "Carretillero Reub", "Carretillero Reubicaciones"],
            ""
        )
        val_pallets_r = _obtener_valor_alias(
            row,
            ["Nº Pallets Reub.", "Nº Pallets Reub", "N° Pallets Reub.", "Pallets Reub.", "Pallets Reubicados", "Nº Pallets"],
            0
        )
        val_carr_c = _obtener_valor_alias(
            row,
            ["Carretillero C.", "Carretillero C", "Carretillero Comp.", "Carretillero Comp", "Carretillero Compactaciones"],
            ""
        )
        val_tiempo_c = _obtener_valor_alias(
            row,
            ["Tiempo Compact", "Tiempo Compact.", "Tiempo Compactación", "Tiempo Comp."],
            0
        )
        val_carr_n = _obtener_valor_alias(
            row,
            ["Carretillero NCT", "Carretillero NCT's", "Carretillero NCT.", "Carretillero NCTs"],
            ""
        )
        val_tiempo_n = _obtener_valor_alias(
            row,
            ["Tiempo NCT", "Tiempo NCT.", "Tiempo NCT's", "Tiempo NCTs"],
            0
        )

        _sumar_a_matriz(matriz_pallets, "Reubicaciones", _separar_carretilleros(val_carr_r), _a_numero(val_pallets_r), dividir_entre_carrs=True)
        _sumar_a_matriz(matriz_horas, "Compactaciones", _separar_carretilleros(val_carr_c), _a_numero(val_tiempo_c) / 60.0, dividir_entre_carrs=False)
        _sumar_a_matriz(matriz_horas, "NCT's", _separar_carretilleros(val_carr_n), _a_numero(val_tiempo_n) / 60.0, dividir_entre_carrs=False)

    bloques_prep = [
        ("G", ["Carre Cliente"], "H", ["Tiempo Prep. Clien"], "F", ["Nº Pts Cliente"]),
        ("K", ["Carre Mailing"], "L", ["Tiempo Prep. Mail"], "J", ["Nº Pts Mail"]),
        ("N", ["Carre Persán"], "O", ["Tiempo Prep. Persán"], "M", ["Nº Pts Persán"]),
    ]
    for _, row, sem_reg, dia_reg in filas_prep:
        if not pasa_sem_dia(sem_reg, dia_reg):
            continue
        for letra_c, alias_c, letra_t, alias_t, letra_p, alias_p in bloques_prep:
            carrs_p = _separar_carretilleros(_obtener_valor_por_letra(row, letra_c, alias_c, ""))
            tiempo_p = _a_numero(_obtener_valor_por_letra(row, letra_t, alias_t, 0))
            pallets_p = _a_numero(_obtener_valor_por_letra(row, letra_p, alias_p, 0))

            _sumar_a_matriz(matriz_horas, "Preparación Cargas", carrs_p, tiempo_p / 60.0, dividir_entre_carrs=False)
            _sumar_a_matriz(matriz_pallets, "Preparación Cargas (Cliente, Mailing y Persán)", carrs_p, pallets_p, dividir_entre_carrs=True)

    df_horas = _construir_tabla_pivote(actividades_horas, matriz_horas, "Total Horas", lista_base_carrs, decimales=2)
    df_pallets = _construir_tabla_pivote(actividades_pallets, matriz_pallets, "Total Pallets", lista_base_carrs, decimales=2)
    return df_horas, df_pallets

# ==============================================================================
# FUNCIONES PARA RESUMEN DEL TURNO Y ENVÍO DE CORREO
# ==============================================================================
def _filtrar_df_fecha_turno(df, fecha_obj, turno_sel):
    if df is None or df.empty or "Fecha Registro" not in df.columns:
        return []
    fecha_objetivo_str = fecha_obj.strftime("%Y-%m-%d")
    turno_norm = str(turno_sel).strip().lower()
    filas = []
    for _, row in df.iterrows():
        if _obtener_dia_registro(row) != fecha_objetivo_str:
            continue
        t_str = str(row.get("Turno", "") or "").strip().lower()
        if t_str != turno_norm:
            continue
        filas.append(row)
    return filas

def _formatear_personas(conjunto_o_lista):
    limpios = []
    vistos = set()
    for n in conjunto_o_lista:
        nom = _normalizar_nombre_carr(n)
        if nom and nom.lower() not in vistos:
            vistos.add(nom.lower())
            limpios.append(nom)
    if not limpios:
        return "0"
    return f"{len(limpios)} ({', '.join(limpios)})"

def _a_entero_o_float_texto(num):
    if abs(num - round(num)) < 1e-9:
        return str(int(round(num)))
    return f"{num:.2f}".rstrip("0").rstrip(".")

def construir_cuerpo_correo_turno(fecha_obj, turno_sel, df_lanz, df_cli, df_prod, df_reub, df_prep):
    filas_l = _filtrar_df_fecha_turno(df_lanz, fecha_obj, turno_sel)
    filas_c = _filtrar_df_fecha_turno(df_cli, fecha_obj, turno_sel)
    filas_p = _filtrar_df_fecha_turno(df_prod, fecha_obj, turno_sel)
    filas_r = _filtrar_df_fecha_turno(df_reub, fecha_obj, turno_sel)
    filas_pr = _filtrar_df_fecha_turno(df_prep, fecha_obj, turno_sel)

    personas_muelles = []
    albaranes_cargados = []
    albaranes_descargados = []
    num_lanz_cargadas = 0
    num_lanz_descargadas = 0

    for row in filas_l:
        personas_muelles.extend(_separar_carretilleros(row.get("Carretillero", "")))
        op = str(row.get("Operación", "") or "").strip().lower()
        alb = str(row.get("Albarán", "") or "").strip()
        if op == "carga":
            num_lanz_cargadas += 1
            if alb:
                albaranes_cargados.append(alb)
        elif op == "descarga":
            num_lanz_descargadas += 1
            if alb:
                albaranes_descargados.append(alb)

    transportes_clientes = []
    for row in filas_c:
        personas_muelles.extend(_separar_carretilleros(row.get("Carretillero", "")))
        tr = str(row.get("Nº Transporte", "") or "").strip()
        if tr:
            transportes_clientes.append(tr)

    personas_ubicacion = []
    total_reubicaciones = 0.0
    personas_compactacion = []
    total_compactaciones = 0.0
    personas_nct = []
    ncts_detalle = []

    for row in filas_r:
        val_carr_r = _obtener_valor_alias(
            row,
            ["Carretillero R.", "Carretillero R", "Carretillero Reub.", "Carretillero Reub", "Carretillero Reubicaciones"],
            ""
        )
        val_pallets_r = _obtener_valor_alias(
            row,
            ["Nº Pallets Reub.", "Nº Pallets Reub", "N° Pallets Reub.", "Pallets Reub.", "Pallets Reubicados", "Nº Pallets"],
            0
        )

        val_carr_c = _obtener_valor_alias(
            row,
            ["Carretillero C.", "Carretillero C", "Carretillero Comp.", "Carretillero Comp", "Carretillero Compactaciones"],
            ""
        )
        val_num_c = _obtener_valor_alias(
            row,
            ["Nº Compact.", "Nº Compact", "N° Compact.", "Nº Compactaciones", "Compactaciones"],
            0
        )

        val_carr_n = _obtener_valor_alias(
            row,
            ["Carretillero NCT", "Carretillero NCT's", "Carretillero NCT.", "Carretillero NCTs"],
            ""
        )
        val_pedido_n = _obtener_valor_alias(
            row,
            ["Nº Pedido", "Nº de Pedido", "N° Pedido", "Pedido", "Nº Pedido NCT"],
            ""
        )
        val_cajas_n = _obtener_valor_alias(
            row,
            ["Nº Cajas", "Nº de Cajas", "N° Cajas", "Cajas", "Nº Cajas NCT"],
            0
        )

        carrs_r = _separar_carretilleros(val_carr_r)
        personas_ubicacion.extend(carrs_r)
        total_reubicaciones += _a_numero(val_pallets_r)

        carrs_c = _separar_carretilleros(val_carr_c)
        personas_compactacion.extend(carrs_c)
        total_compactaciones += _a_numero(val_num_c)

        pedido = str(val_pedido_n or "").strip()
        cajas_val = _a_numero(val_cajas_n)
        carrs_n = _separar_carretilleros(val_carr_n)
        if pedido or cajas_val > 0 or carrs_n:
            personas_nct.extend(carrs_n)
            texto_cajas = _a_entero_o_float_texto(cajas_val)
            ncts_detalle.append(f"{pedido or 'Sin nº pedido'} ({texto_cajas} cajas)")

    personas_prod = []
    total_pallets_prod = 0.0
    for row in filas_p:
        personas_prod.extend(_separar_carretilleros(row.get("Carretillero", "")))
        total_pallets_prod += _a_numero(row.get("Pallets Producción", 0))

    personas_prep = []
    total_pallets_prep = 0.0
    total_pallets_reenfardados = 0.0
    for row in filas_pr:
        personas_prep.extend(_separar_carretilleros(_obtener_valor_alias(row, ["Carre Cliente", "Carre Clientes", "Carretillero Cliente"], "")))
        personas_prep.extend(_separar_carretilleros(_obtener_valor_alias(row, ["Carre Mailing", "Carre Mail", "Carretillero Mailing"], "")))
        personas_prep.extend(_separar_carretilleros(_obtener_valor_alias(row, ["Carre Persán", "Carre Persan", "Carretillero Persán", "Carretillero Persan"], "")))

        val_col_f = _obtener_valor_por_letra(
            row, "F",
            ["Nº Pts Cliente", "Nº Pts Clientes", "N° Pts Cliente", "Nº Pallets Cliente", "Pallets Cliente"],
            0
        )
        val_col_i = _obtener_valor_por_letra(
            row, "I",
            ["Pts Reenf/Reet", "Nº Pts Reenf/Reet", "Pallets Reenfardados", "Reenfardados"],
            0
        )
        val_col_j = _obtener_valor_por_letra(
            row, "J",
            ["Nº Pts Mail", "Nº Pts Mailing", "N° Pts Mail", "N° Pts Mailing", "Nº Pallets Mailing", "Pallets Mailing"],
            0
        )
        val_col_m = _obtener_valor_por_letra(
            row, "M",
            ["Nº Pts Persán", "Nº Pts Persan", "N° Pts Persán", "N° Pts Persan", "Nº Pallets Persán", "Pallets Persán"],
            0
        )

        total_pallets_prep += _a_numero(val_col_f)
        total_pallets_reenfardados += _a_numero(val_col_i)
        total_pallets_prep += _a_numero(val_col_j)
        total_pallets_prep += _a_numero(val_col_m)

    todas_personas_turno = (
        personas_muelles
        + personas_ubicacion
        + personas_prod
        + personas_compactacion
        + personas_nct
        + personas_prep
    )

    txt_lanz_carg = f"{num_lanz_cargadas}" + (f" ({', '.join(albaranes_cargados)})" if albaranes_cargados else "")
    txt_lanz_desc = f"{num_lanz_descargadas}" + (f" ({', '.join(albaranes_descargados)})" if albaranes_descargados else "")
    txt_cli_carg = f"{len(filas_c)}" + (f" ({', '.join(transportes_clientes)})" if transportes_clientes else "")
    txt_ncts = f"{len(ncts_detalle)}" + (f" ({', '.join(ncts_detalle)})" if ncts_detalle else "")

    datos_resumen = [
        f"Nº Personas Muelles: {_formatear_personas(personas_muelles)}",
        f"Lanzaderas cargadas: {txt_lanz_carg}",
        f"Lanzaderas descargadas: {txt_lanz_desc}",
        f"Clientes cargados: {txt_cli_carg}",
        f"Nº Personas Ubicación: {_formatear_personas(personas_ubicacion)}",
        f"Ubicaciones: {_a_entero_o_float_texto(total_reubicaciones)}",
        f"Nº Personas Línea Producción: {_formatear_personas(personas_prod)}",
        f"Movimientos Línea Producción: {_a_entero_o_float_texto(total_pallets_prod)}",
        f"Nº Personas Compactación: {_formatear_personas(personas_compactacion)}",
        f"Pallets Compactados: {_a_entero_o_float_texto(total_compactaciones)}",
        f"Nº Personas NCT's: {_formatear_personas(personas_nct)}",
        f"Nº NCT's: {txt_ncts}",
        f"Nº Personas Preparación de Pedido: {_formatear_personas(personas_prep)}",
        f"Nº Pallets: {_a_entero_o_float_texto(total_pallets_prep)}",
        f"Nº Pallets reenfardados: {_a_entero_o_float_texto(total_pallets_reenfardados)}",
        f"Nº Personas en turno: {_formatear_personas(todas_personas_turno)}",
    ]
    cuerpo_datos = "\n\n".join(datos_resumen)
    return f"Resumen del Turno - {fecha_obj.strftime('%d/%m/%Y')} ({turno_sel})\n\n{cuerpo_datos}"

def _extraer_drive_id_de_url(url_o_id):
    s = str(url_o_id or "").strip()
    if not s or _es_vacio_o_nan(s):
        return ""
    for patron in (r"/d/([a-zA-Z0-9_-]{15,})", r"[?&]id=([a-zA-Z0-9_-]{15,})"):
        m = re.search(patron, s)
        if m:
            return m.group(1)
    if re.fullmatch(r"[a-zA-Z0-9_-]{20,}", s):
        return s
    return ""

def obtener_archivos_turno_para_correo(df_archivos, fecha_obj, turno_sel):
    filas_arch = _filtrar_df_fecha_turno(df_archivos, fecha_obj, turno_sel)
    adjuntos = []
    urls_vistas = set()

    for row in filas_arch:
        url_reub = str(_obtener_valor_por_letra(
            row, "F", ["Archivo Reub.", "Archivo Reub", "Excel Reubicaciones"], ""
        ) or "").strip()
        if url_reub and not _es_vacio_o_nan(url_reub) and url_reub not in urls_vistas:
            urls_vistas.add(url_reub)
            adjuntos.append({
                "tipo": "Excel Reubicaciones",
                "url": url_reub,
                "file_id": _extraer_drive_id_de_url(url_reub)
            })

        url_comp = str(_obtener_valor_por_letra(
            row, "G", ["Archivo Comp.", "Archivo Comp", "Foto Compactación", "Archivo Compactación"], ""
        ) or "").strip()
        if url_comp and not _es_vacio_o_nan(url_comp) and url_comp not in urls_vistas:
            urls_vistas.add(url_comp)
            adjuntos.append({
                "tipo": "Foto Compactación / NCT's",
                "url": url_comp,
                "file_id": _extraer_drive_id_de_url(url_comp)
            })

    return adjuntos


# --- NAVEGACIÓN PRINCIPAL ---
SECCIONES_OPERATIVAS = [
    "Control Lanzaderas",
    "Cargas de Cliente",
    "Producción",
    "Reubicaciones, Compactaciones y NCT's",
    "Preparación Cargas",
    "Enviar correo"
]

if "modo_app" not in st.session_state:
    st.session_state.modo_app = SECCIONES_OPERATIVAS[0]
if "prev_operativa" not in st.session_state:
    st.session_state.prev_operativa = st.session_state.modo_app if st.session_state.modo_app in SECCIONES_OPERATIVAS else SECCIONES_OPERATIVAS[0]
if "privada_select_version" not in st.session_state:
    st.session_state.privada_select_version = 0

st.sidebar.title("Navegación")
idx_op = SECCIONES_OPERATIVAS.index(st.session_state.prev_operativa) if st.session_state.prev_operativa in SECCIONES_OPERATIVAS else 0
seccion_op_elegida = st.sidebar.radio(
    "Selecciona el apartado:",
    SECCIONES_OPERATIVAS,
    index=idx_op,
    key="nav_operativa_radio"
)

if seccion_op_elegida != st.session_state.prev_operativa:
    st.session_state.prev_operativa = seccion_op_elegida
    if st.session_state.modo_app == "Registro de Horas":
        st.session_state.acceso_horas_ok = False
        st.session_state.expira_horas_en = None
    st.session_state.modo_app = seccion_op_elegida
    st.session_state.privada_select_version += 1
    st.rerun()

st.sidebar.divider()
st.sidebar.markdown("<p style='font-size: 13px; font-weight: 700; color: #555555; margin-bottom: 6px;'>Incidencias</p>", unsafe_allow_html=True)
es_modo_inc = (st.session_state.modo_app == "Incidencias")
if st.sidebar.button(
    "🚨 Incidencias" + (" (Activa)" if es_modo_inc else ""),
    use_container_width=True,
    type="primary" if es_modo_inc else "secondary",
    key="btn_sidebar_incidencias"
):
    if st.session_state.modo_app == "Registro de Horas":
        st.session_state.acceso_horas_ok = False
        st.session_state.expira_horas_en = None
    st.session_state.modo_app = "Incidencias"
    st.session_state.privada_select_version += 1
    st.rerun()

st.sidebar.divider()
st.sidebar.markdown("<p style='font-size: 13px; font-weight: 700; color: #555555; margin-bottom: 4px;'>Área privada</p>", unsafe_allow_html=True)

clave_priv_select = f"nav_privada_select_{st.session_state.privada_select_version}"
priv_elegida = st.sidebar.selectbox(
    "Área privada",
    ["— Seleccionar —", "Registro de Horas"],
    index=1 if st.session_state.modo_app == "Registro de Horas" else 0,
    label_visibility="collapsed",
    key=clave_priv_select
)

if priv_elegida == "Registro de Horas" and st.session_state.modo_app != "Registro de Horas":
    st.session_state.modo_app = "Registro de Horas"
    st.rerun()
elif priv_elegida == "— Seleccionar —" and st.session_state.modo_app == "Registro de Horas":
    st.session_state.acceso_horas_ok = False
    st.session_state.expira_horas_en = None
    st.session_state.modo_app = st.session_state.prev_operativa
    st.rerun()

modo_app = st.session_state.modo_app


# ==============================================================================
# SECCIÓN 1: CONTROL DE LANZADERAS
# ==============================================================================
if modo_app == "Control Lanzaderas":
    if st.session_state.df_registros is None:
        with st.spinner("Cargando registros de Lanzaderas..."):
            st.session_state.df_registros = cargar_registros_lanzaderas()

    r_lanz = st.session_state.reset_counter_lanz

    if icono_lanzadera_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_lanzadera_base64}' class='seccion-icono'> Nuevo Registro de Vehículo (Lanzaderas)</h3>", unsafe_allow_html=True)
    else:
        st.subheader("🚛 Nuevo Registro de Vehículo (Lanzaderas)")

    if "modo_mat" not in st.session_state:
        st.session_state.modo_mat = "Seleccionar existente"

    carretilleros_actuales = obtener_lista_carretilleros()
    matriculas_guardadas = []
    if not st.session_state.df_registros.empty and "Matrícula" in st.session_state.df_registros.columns:
        matriculas_guardadas = sorted([
            m for m in st.session_state.df_registros["Matrícula"].dropna().astype(str).str.strip().unique().tolist()
            if m and m != "Matrícula" and m.lower() not in MESES_ES_LOWER
        ])

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fecha_registro = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_lanz_{r_lanz}")
    with col_f2:
        carretilleros_lanz_sel = render_selector_carretilleros_multi("lanz", r_lanz, carretilleros_actuales)

    with col_f1:
        st.markdown("##### Matrícula del Vehículo")
        if st.session_state.modo_mat == "Seleccionar existente":
            matricula = st.selectbox("Matrícula", matriculas_guardadas if matriculas_guardadas else [""], label_visibility="collapsed", key=f"select_mat_existente_lanz_{r_lanz}")
        else:
            matricula = st.text_input("Nueva matrícula", placeholder="Ej: 1234ABC", label_visibility="collapsed", key=f"input_nueva_mat_lanz_{r_lanz}").strip().upper()

        nuevo_modo_mat = st.radio("Modo Matrícula", ["Seleccionar existente", "Escribir nueva"], index=0 if st.session_state.modo_mat == "Seleccionar existente" else 1, horizontal=True, label_visibility="collapsed", key=f"radio_modo_mat_lanz_{r_lanz}")
        if nuevo_modo_mat != st.session_state.modo_mat:
            st.session_state.modo_mat = nuevo_modo_mat
            st.rerun()

    st.divider()
    activar_descarga = st.checkbox("📥 Registrar DESCARGA de mercancía", key=f"chk_descarga_{r_lanz}")
    albaran_descarga = ""
    pallets_descarga = 33
    d_llegada_h = d_llegada_m = d_inicio_h = d_inicio_m = d_fin_h = d_fin_m = 8
    t_lleg_d = t_ini_d = t_fin_d = 0

    if activar_descarga:
        st.markdown("#### Tiempos de Descarga")
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            albaran_descarga = st.text_input("Nº de Albarán (Descarga)", key=f"alb_desc_{r_lanz}")
        with col_d2:
            opcion_pallets_d = st.selectbox("Pallets Descargados", ["33", "26", "Otra cantidad"], key=f"opt_p_desc_{r_lanz}")
            pallets_descarga = st.number_input("Especifica cantidad", min_value=1, max_value=200, value=33, key=f"p_desc_otro_{r_lanz}") if opcion_pallets_d == "Otra cantidad" else int(opcion_pallets_d)

        clave_dl_h = f"dl_h_{r_lanz}"
        clave_di_h = f"di_h_{r_lanz}"
        clave_df_h = f"df_h_{r_lanz}"
        if clave_dl_h not in st.session_state: st.session_state[clave_dl_h] = 8
        if clave_di_h not in st.session_state: st.session_state[clave_di_h] = 8
        if clave_df_h not in st.session_state: st.session_state[clave_df_h] = 9

        heredar_hora(st.session_state[clave_dl_h], [clave_di_h, clave_df_h], f"prev_dl_h_{r_lanz}")

        c_lh, c_lm = st.columns(2)
        with c_lh: d_llegada_h = st.selectbox("Hora Llegada", lista_horas, key=clave_dl_h)
        with c_lm: d_llegada_m = st.selectbox("Minutos Llegada", lista_minutos, index=0, key=f"dl_m_{r_lanz}")
        c_ih, c_im = st.columns(2)
        with c_ih: d_inicio_h = st.selectbox("Hora Inicio", lista_horas, key=clave_di_h)
        with c_im: d_inicio_m = st.selectbox("Minutos Inicio", lista_minutos, index=0, key=f"di_m_{r_lanz}")
        c_fh, c_fm = st.columns(2)
        with c_fh: d_fin_h = st.selectbox("Hora Fin", lista_horas, key=clave_df_h)
        with c_fm: d_fin_m = st.selectbox("Minutos Fin", lista_minutos, index=0, key=f"df_m_{r_lanz}")

        t_lleg_d = (d_llegada_h * 60) + d_llegada_m
        t_ini_d = (d_inicio_h * 60) + d_inicio_m
        t_fin_d = (d_fin_h * 60) + d_fin_m

    st.divider()
    activar_carga = st.checkbox("📤 Registrar CARGA de mercancía", key=f"chk_carga_{r_lanz}")
    albaran_carga = ""
    pallets_carga = 33
    c_llegada_h = c_inicio_h = 9
    c_llegada_m = c_inicio_m = 0
    c_fin_h = 10
    c_fin_m = 0
    t_lleg_c = t_ini_c = t_fin_c = 0

    if activar_carga:
        st.markdown("#### Tiempos y Referencia de Carga")
        col_tc1, col_tc2, col_tc3 = st.columns(3)
        with col_tc1:
            tipo_lanzadera = st.selectbox("Tipo de Referencia", ["P (Lanzadera)", "M (Lanzadera)", "Albarán Personalizado"], key=f"tipo_lanz_{r_lanz}")

        str_fecha_ddmmaa = fecha_registro.strftime("%d%m%y")
        clave_alb_lanz = f"input_albaran_lanz_{r_lanz}"
        if tipo_lanzadera in ["P (Lanzadera)", "M (Lanzadera)"]:
            letra_prefijo = "P" if tipo_lanzadera.startswith("P") else "M"
            siguiente_num = 1
            if not st.session_state.df_registros.empty and "Albarán" in st.session_state.df_registros.columns:
                prefijo_buscado = f"{letra_prefijo}{str_fecha_ddmmaa}-".upper()
                siguiente_num = sum(1 for alb in st.session_state.df_registros["Albarán"] if str(alb).strip().upper().startswith(prefijo_buscado)) + 1
            st.session_state[clave_alb_lanz] = f"{letra_prefijo}{str_fecha_ddmmaa}-{siguiente_num}"
            with col_tc2:
                albaran_carga = st.text_input("Nº Albarán", key=clave_alb_lanz)
        else:
            with col_tc2:
                albaran_carga = st.text_input("Nº Albarán", placeholder="Ej: ALB-12345", key=f"input_albaran_custom_{r_lanz}")

        with col_tc3:
            opcion_pallets_c = st.selectbox("Pallets Cargados", ["33", "26", "Otra cantidad"], key=f"opt_p_carg_{r_lanz}")
            pallets_carga = st.number_input("Especifica pallets", min_value=1, max_value=200, value=33, key=f"p_carg_otro_{r_lanz}") if opcion_pallets_c == "Otra cantidad" else int(opcion_pallets_c)

        clave_cl_h = f"cl_h_{r_lanz}"
        clave_ci_h = f"ci_h_{r_lanz}"
        clave_cf_h = f"cf_h_{r_lanz}"

        if activar_descarga:
            c_llegada_h, c_llegada_m = d_fin_h, d_fin_m
            if clave_ci_h not in st.session_state: st.session_state[clave_ci_h] = c_llegada_h
            if clave_cf_h not in st.session_state: st.session_state[clave_cf_h] = st.session_state[clave_ci_h]
        else:
            if clave_cl_h not in st.session_state: st.session_state[clave_cl_h] = 9
            if clave_ci_h not in st.session_state: st.session_state[clave_ci_h] = st.session_state[clave_cl_h]
            if clave_cf_h not in st.session_state: st.session_state[clave_cf_h] = st.session_state[clave_ci_h]

            heredar_hora(st.session_state[clave_cl_h], [clave_ci_h, clave_cf_h], f"prev_cl_h_{r_lanz}")

            cl_lh, cl_lm = st.columns(2)
            with cl_lh: c_llegada_h = st.selectbox("Hora Llegada (Carga)", lista_horas, key=clave_cl_h)
            with cl_lm: c_llegada_m = st.selectbox("Minutos Llegada (Carga)", lista_minutos, index=0, key=f"cl_m_{r_lanz}")

        heredar_hora(st.session_state[clave_ci_h], [clave_cf_h], f"prev_ci_h_{r_lanz}")

        ci_h, ci_im = st.columns(2)
        with ci_h: c_inicio_h = st.selectbox("Hora Inicio (Carga)", lista_horas, key=clave_ci_h)
        with ci_im: c_inicio_m = st.selectbox("Minutos Inicio (Carga)", lista_minutos, index=0, key=f"ci_im_{r_lanz}")
        cf_h, cf_fm = st.columns(2)
        with cf_h: c_fin_h = st.selectbox("Hora Fin (Carga)", lista_horas, key=clave_cf_h)
        with cf_fm: c_fin_m = st.selectbox("Minutos Fin (Carga)", lista_minutos, index=0, key=f"cf_fm_{r_lanz}")

        t_lleg_c = (c_llegada_h * 60) + c_llegada_m
        t_ini_c = (c_inicio_h * 60) + c_inicio_m
        t_fin_c = (c_fin_h * 60) + c_fin_m

    incidencias = st.text_area("Incidencias Generales (opcional)", key=f"incidencias_input_lanz_{r_lanz}")
    submitted_lanz = st.button("Guardar Registros (Lanzaderas)", disabled=st.session_state.guardando_registro, key=f"btn_sub_lanz_{r_lanz}")
    estado_guardando_lanz = st.empty()

    if submitted_lanz:
        str_carrs_lanz = ", ".join(_separar_carretilleros(carretilleros_lanz_sel)).strip()
        errores_lanz = []
        if not str_carrs_lanz:
            errores_lanz.append("No se ha seleccionado ningún carretillero.")
        if not matricula or not matricula.strip():
            errores_lanz.append("No se ha rellenado ni seleccionado la matrícula del vehículo.")
        if not activar_descarga and not activar_carga:
            errores_lanz.append("No se ha marcado Descarga ni Carga.")

        if activar_descarga:
            if not albaran_descarga.strip():
                errores_lanz.append("No se ha rellenado el Nº de Albarán de Descarga.")
            if int(pallets_descarga) <= 0:
                errores_lanz.append("El número de pallets descargados debe ser mayor que 0.")
            if t_lleg_d == t_ini_d == t_fin_d:
                errores_lanz.append("En Descarga, la Hora de Llegada, Hora de Inicio y Hora de Fin no pueden ser iguales.")
            else:
                if _es_anterior_reloj(d_llegada_h, d_llegada_m, d_inicio_h, d_inicio_m):
                    errores_lanz.append("En Descarga, la Hora de Inicio no puede ser anterior a la Hora de Llegada.")
                if _es_anterior_reloj(d_inicio_h, d_inicio_m, d_fin_h, d_fin_m):
                    errores_lanz.append("En Descarga, la Hora de Fin no puede ser anterior a la Hora de Inicio.")

        if activar_carga:
            if not albaran_carga.strip():
                errores_lanz.append("No se ha rellenado el Nº de Albarán / número de lanzadera de Carga.")
            if int(pallets_carga) <= 0:
                errores_lanz.append("El número de pallets cargados debe ser mayor que 0.")
            if t_lleg_c == t_ini_c == t_fin_c:
                errores_lanz.append("En Carga, la Hora de Llegada, Hora de Inicio y Hora de Fin no pueden ser iguales.")
            else:
                if activar_descarga:
                    if _es_anterior_reloj(d_fin_h, d_fin_m, c_inicio_h, c_inicio_m):
                        errores_lanz.append("En Carga, la Hora de Inicio no puede ser anterior a la Hora de Fin de Descarga.")
                else:
                    if _es_anterior_reloj(c_llegada_h, c_llegada_m, c_inicio_h, c_inicio_m):
                        errores_lanz.append("En Carga, la Hora de Inicio no puede ser anterior a la Hora de Llegada.")
                if _es_anterior_reloj(c_inicio_h, c_inicio_m, c_fin_h, c_fin_m):
                    errores_lanz.append("En Carga, la Hora de Fin no puede ser anterior a la Hora de Inicio.")

        if errores_lanz:
            for err in errores_lanz:
                st.error(f"❌ {err}")
        else:
            st.session_state.guardando_registro = True
            render_estado_guardando(estado_guardando_lanz, "Guardando registro de lanzadera...")
            try:
                nuevos_datos = []
                min_esp_d = _delta_min_reloj(d_llegada_h, d_llegada_m, d_inicio_h, d_inicio_m) if activar_descarga else 0
                min_op_d = _delta_min_reloj(d_inicio_h, d_inicio_m, d_fin_h, d_fin_m) if activar_descarga else 0
                min_tot_d = min_esp_d + min_op_d

                if activar_descarga:
                    nuevos_datos.append([
                        fecha_registro.strftime("%Y-%m-%d"), matricula.upper(),
                        albaran_descarga.strip(), "Descarga",
                        f"{d_llegada_h:02d}:{d_llegada_m:02d}", f"{d_inicio_h:02d}:{d_inicio_m:02d}", f"{d_fin_h:02d}:{d_fin_m:02d}",
                        int(min_esp_d), int(min_op_d), "" if activar_carga else int(min_tot_d),
                        int(pallets_descarga), str_carrs_lanz, calcular_turno(d_inicio_h, d_inicio_m), incidencias.strip()
                    ])
                if activar_carga:
                    min_esp_c = 0 if activar_descarga else _delta_min_reloj(c_llegada_h, c_llegada_m, c_inicio_h, c_inicio_m)
                    min_op_c = _delta_min_reloj(c_inicio_h, c_inicio_m, c_fin_h, c_fin_m)
                    if activar_descarga:
                        min_esp_entre_ops = _delta_min_reloj(d_fin_h, d_fin_m, c_inicio_h, c_inicio_m)
                        min_tot_c = min_tot_d + min_esp_entre_ops + min_op_c
                    else:
                        min_tot_c = min_esp_c + min_op_c

                    nuevos_datos.append([
                        fecha_registro.strftime("%Y-%m-%d"), matricula.upper(),
                        albaran_carga.strip(), "Carga",
                        f"{d_fin_h:02d}:{d_fin_m:02d} (Post-Descarga)" if activar_descarga else f"{c_llegada_h:02d}:{c_llegada_m:02d}",
                        f"{c_inicio_h:02d}:{c_inicio_m:02d}", f"{c_fin_h:02d}:{c_fin_m:02d}",
                        int(min_esp_c), int(min_op_c), int(min_tot_c),
                        int(pallets_carga), str_carrs_lanz, calcular_turno(c_inicio_h, c_inicio_m), incidencias.strip()
                    ])

                response = post_apps_script({"action": "update", "rows": nuevos_datos})
                if response.status_code == 200:
                    data_r = response.json()
                    if data_r.get("status") == "success":
                        estado_guardando_lanz.empty()
                        st.success(f"✅ ¡Guardado en Google Sheets para **{matricula.upper()}**!")
                        st.session_state.modo_mat = "Seleccionar existente"
                        st.session_state.modo_carr_lanz = "Seleccionar existente"
                        st.session_state.reset_counter_lanz += 1
                        st.session_state.df_registros = cargar_registros_lanzaderas(forzar_refresco=True)
                        st.session_state.scroll_top = True
                        st.session_state.guardando_registro = False
                        st.rerun()
                    else:
                        estado_guardando_lanz.empty()
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error en Apps Script: {data_r.get('message', response.text)}")
                else:
                    estado_guardando_lanz.empty()
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
                estado_guardando_lanz.empty()
                st.session_state.guardando_registro = False
                st.error(f"❌ Error: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Lanzaderas)")
    if not st.session_state.df_registros.empty:
        st.dataframe(st.session_state.df_registros.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros.")


# ==============================================================================
# SECCIÓN 2: CARGAS DE CLIENTE
# ==============================================================================
elif modo_app == "Cargas de Cliente":
    if st.session_state.df_clientes is None:
        with st.spinner("Cargando registros de Cargas de Cliente..."):
            st.session_state.df_clientes = cargar_registros_clientes()

    r_cli = st.session_state.reset_counter_cli

    if icono_clientes_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_clientes_base64}' class='seccion-icono'> Nuevo Registro de Carga de Cliente</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📦 Nuevo Registro de Carga de Cliente")

    carretilleros_actuales = obtener_lista_carretilleros()

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        fecha_cliente = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_cli_{r_cli}")
        transporte = st.text_input("Número de Transporte", placeholder="Ej: TR-98765", key=f"num_transporte_{r_cli}")

    with col_c2:
        carretilleros_cli_sel = render_selector_carretilleros_multi("cli", r_cli, carretilleros_actuales)

        opcion_pallets_cli = st.selectbox(
            "Número de Pallets",
            ["33", "24", "21", "26", "50", "Otra cantidad"],
            key=f"opt_pallets_cli_{r_cli}"
        )
        if opcion_pallets_cli == "Otra cantidad":
            num_pallets_cli = st.number_input("Especifica número de pallets", min_value=1, max_value=500, value=33, key=f"num_p_cli_otra_{r_cli}")
        else:
            num_pallets_cli = int(opcion_pallets_cli)

    st.markdown("#### Horarios y Control")
    clave_ph_h = f"ph_h_{r_cli}"
    clave_ci_cli_h = f"ci_cli_h_{r_cli}"
    clave_cf_cli_h = f"cf_cli_h_{r_cli}"
    if clave_ph_h not in st.session_state: st.session_state[clave_ph_h] = 8
    if clave_ci_cli_h not in st.session_state: st.session_state[clave_ci_cli_h] = 8
    if clave_cf_cli_h not in st.session_state: st.session_state[clave_cf_cli_h] = 9

    heredar_hora(st.session_state[clave_ph_h], [clave_ci_cli_h, clave_cf_cli_h], f"prev_ph_h_{r_cli}")

    c_ph1, c_ph2 = st.columns(2)
    with c_ph1: ph_h = st.selectbox("Hora Picada", lista_horas, key=clave_ph_h)
    with c_ph2: ph_m = st.selectbox("Minutos Picada", lista_minutos, index=0, key=f"ph_m_{r_cli}")

    c_ci1, c_ci2 = st.columns(2)
    with c_ci1: ci_h = st.selectbox("Hora Comienzo", lista_horas, key=clave_ci_cli_h)
    with c_ci2: ci_m = st.selectbox("Minutos Comienzo", lista_minutos, index=0, key=f"ci_cli_m_{r_cli}")

    c_cf1, c_cf2 = st.columns(2)
    with c_cf1: cf_h = st.selectbox("Hora Fin", lista_horas, key=clave_cf_cli_h)
    with c_cf2: cf_m = st.selectbox("Minutos Fin", lista_minutos, index=0, key=f"cf_cli_m_{r_cli}")

    opcion_etiquetas = st.selectbox("¿Lleva etiquetas?", ["", "Sí", "No"], key=f"opt_etiquetas_{r_cli}")
    incidencias_cli = st.text_area("Incidencias (opcional)", key=f"inc_cli_{r_cli}")
    submitted_cli = st.button("Guardar Carga de Cliente", disabled=st.session_state.guardando_registro, key=f"btn_sub_cli_{r_cli}")
    estado_guardando_cli = st.empty()

    if submitted_cli:
        str_carrs_cli = ", ".join(_separar_carretilleros(carretilleros_cli_sel)).strip()
        t_picada, t_comienzo, t_fin = (ph_h * 60) + ph_m, (ci_h * 60) + ci_m, (cf_h * 60) + cf_m

        errores_cli = []
        if not transporte.strip():
            errores_cli.append("No se ha rellenado el Número de Transporte.")
        if not str_carrs_cli:
            errores_cli.append("No se ha seleccionado ningún carretillero.")
        if int(num_pallets_cli) <= 0:
            errores_cli.append("El número de pallets debe ser mayor que 0.")
        if not opcion_etiquetas:
            errores_cli.append("No se ha indicado si lleva etiquetas.")
        if t_picada == t_comienzo == t_fin:
            errores_cli.append("La Hora de Picada, Hora de Comienzo y Hora de Fin no pueden ser iguales.")
        else:
            if _es_anterior_reloj(ph_h, ph_m, ci_h, ci_m):
                errores_cli.append("La Hora de Comienzo no puede ser anterior a la Hora de Picada.")
            if _es_anterior_reloj(ci_h, ci_m, cf_h, cf_m):
                errores_cli.append("La Hora de Fin no puede ser anterior a la Hora de Comienzo.")

        if errores_cli:
            for err in errores_cli:
                st.error(f"❌ {err}")
        else:
            st.session_state.guardando_registro = True
            render_estado_guardando(estado_guardando_cli, "Guardando carga de cliente...")
            try:
                min_op_cli = _delta_min_reloj(ci_h, ci_m, cf_h, cf_m)
                min_esp_tot_cli = _delta_min_reloj(ph_h, ph_m, ci_h, ci_m) + min_op_cli
                fila_cliente = [[
                    fecha_cliente.strftime("%Y-%m-%d"), transporte.strip().upper(),
                    f"{ph_h:02d}:{ph_m:02d}", f"{ci_h:02d}:{ci_m:02d}", f"{cf_h:02d}:{cf_m:02d}",
                    int(min_op_cli), int(min_esp_tot_cli), int(num_pallets_cli),
                    str_carrs_cli, opcion_etiquetas, calcular_turno(ci_h, ci_m), incidencias_cli.strip()
                ]]
                response = post_apps_script({"action": "update_cliente", "rows": fila_cliente})
                if response.status_code == 200:
                    data_r = response.json()
                    if data_r.get("status") == "success":
                        estado_guardando_cli.empty()
                        st.success(f"✅ ¡Carga de cliente **{transporte.upper()}** guardada!")
                        st.session_state.modo_carr_cli = "Seleccionar existente"
                        st.session_state.reset_counter_cli += 1
                        st.session_state.df_clientes = cargar_registros_clientes(forzar_refresco=True)
                        st.session_state.scroll_top = True
                        st.session_state.guardando_registro = False
                        st.rerun()
                    else:
                        estado_guardando_cli.empty()
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error en Apps Script: {data_r.get('message', response.text)}")
                else:
                    estado_guardando_cli.empty()
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
                estado_guardando_cli.empty()
                st.session_state.guardando_registro = False
                st.error(f"❌ Error: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Cargas de Cliente)")
    if not st.session_state.df_clientes.empty:
        st.dataframe(st.session_state.df_clientes.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros de cliente.")


# ==============================================================================
# SECCIÓN 3: PRODUCCIÓN (UNIFICADA)
# ==============================================================================
elif modo_app == "Producción":
    if st.session_state.df_produccion is None:
        with st.spinner("Cargando registros de Producción..."):
            st.session_state.df_produccion = cargar_registros_produccion()

    r_prod = st.session_state.reset_counter_prod

    if icono_pallet_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_pallet_base64}' class='seccion-icono'> Nuevo registro de Producción</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📦 Nuevo registro de Producción")

    if "modo_carr_prod" not in st.session_state:
        st.session_state.modo_carr_prod = "Seleccionar existente"
    carretilleros_actuales = obtener_lista_carretilleros()
    clave_sel_prod = f"sel_carr_prod_{r_prod}"

    col_p1, col_p2 = st.columns(2)
    with col_p1:
        fecha_prod = st.date_input("Fecha del Registro", value=fecha_operativa_defecto, key=f"f_prod_{r_prod}")
    with col_p2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero</p>', unsafe_allow_html=True)
        if st.session_state.modo_carr_prod == "Seleccionar existente":
            carretillero_prod = st.selectbox("Carretillero (Prod)", carretilleros_actuales, label_visibility="collapsed", key=clave_sel_prod)
        else:
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1:
                nuevo_carr_prod = _normalizar_nombre_carr(st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key=f"input_nuevo_carr_prod_{r_prod}"))
            with col_nc2:
                btn_add_carr_prod = st.button("Añadir", key=f"btn_guardar_nuevo_carr_prod_{r_prod}")
            if btn_add_carr_prod and nuevo_carr_prod:
                if nuevo_carr_prod not in st.session_state.carretilleros_extra:
                    st.session_state.carretilleros_extra.append(nuevo_carr_prod)
                st.session_state[clave_sel_prod] = nuevo_carr_prod
                st.session_state.modo_carr_prod = "Seleccionar existente"
                st.rerun()
            carretillero_prod = nuevo_carr_prod if nuevo_carr_prod else (carretilleros_actuales[0] if carretilleros_actuales else "")

        nuevo_modo_carr_prod = st.radio("Modo Carretillero (Prod)", ["Seleccionar existente", "➕ Añadir nuevo"], index=0 if st.session_state.modo_carr_prod == "Seleccionar existente" else 1, horizontal=True, label_visibility="collapsed", key=f"radio_modo_carr_prod_{r_prod}")
        if nuevo_modo_carr_prod != st.session_state.modo_carr_prod:
            st.session_state.modo_carr_prod = nuevo_modo_carr_prod
            st.rerun()

    turno_prod = st.selectbox("Turno", TURNOS_LISTA, index=idx_turno_defecto, key=f"sel_turno_prod_{r_prod}")

    st.markdown("#### Pallets Producción")
    pallets_produccion = st.number_input("Pallets Producción", min_value=0, max_value=1000, value=0, key=f"num_p_produccion_{r_prod}")

    st.markdown("#### Tiempo Producción")
    col_tp1, col_tp2 = st.columns(2)
    with col_tp1: tp_h = st.selectbox("Horas Producción", lista_horas_prod, index=0, key=f"tp_h_{r_prod}")
    with col_tp2: tp_m = st.selectbox("Minutos Producción", lista_minutos, index=0, key=f"tp_m_{r_prod}")

    minutos_produccion_totales = (tp_h * 60) + tp_m

    submitted_prod = st.button("Guardar Registro de Producción", disabled=st.session_state.guardando_registro, key=f"btn_sub_prod_{r_prod}")
    estado_guardando_prod = st.empty()

    if submitted_prod:
        carr_limpio = _normalizar_nombre_carr(carretillero_prod)
        hay_datos_prod = int(pallets_produccion) > 0 or minutos_produccion_totales > 0
        errores_prod = []
        if not carr_limpio:
            errores_prod.append("No se ha seleccionado ningún carretillero.")
        if not hay_datos_prod:
            errores_prod.append("No se han introducido Pallets Producción ni Tiempo Producción (ambos están en 0).")
        if int(pallets_produccion) > 0 and minutos_produccion_totales == 0:
            errores_prod.append("Se han indicado Pallets Producción, pero el Tiempo Producción está en 0.")

        if errores_prod:
            for err in errores_prod:
                st.error(f"❌ {err}")
        else:
            st.session_state.guardando_registro = True
            render_estado_guardando(estado_guardando_prod, "Guardando registro de producción...")
            try:
                fila_produccion = [[
                    fecha_prod.strftime("%Y-%m-%d"),
                    carr_limpio,
                    int(pallets_produccion),
                    int(minutos_produccion_totales),
                    turno_prod
                ]]

                response = post_apps_script({"action": "update_produccion", "rows": fila_produccion})
                if response.status_code == 200:
                    data_r = response.json()
                    if data_r.get("status") == "success":
                        estado_guardando_prod.empty()
                        st.success("✅ ¡Registro de Producción guardado correctamente!")
                        st.session_state.modo_carr_prod = "Seleccionar existente"
                        st.session_state.reset_counter_prod += 1
                        st.session_state.df_produccion = cargar_registros_produccion(forzar_refresco=True)
                        st.session_state.scroll_top = True
                        st.session_state.guardando_registro = False
                        st.rerun()
                    else:
                        estado_guardando_prod.empty()
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error en Apps Script: {data_r.get('message', response.text)}")
                else:
                    estado_guardando_prod.empty()
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
                estado_guardando_prod.empty()
                st.session_state.guardando_registro = False
                st.error(f"❌ Error al procesar: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Producción)")
    if not st.session_state.df_produccion.empty:
        st.dataframe(st.session_state.df_produccion.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros en Producción.")


# ==============================================================================
# SECCIÓN 4: REUBICACIONES, COMPACTACIONES, NCT'S Y ARCHIVOS DEL TURNO
# ==============================================================================
elif modo_app == "Reubicaciones, Compactaciones y NCT's":
    if st.session_state.df_reub is None:
        with st.spinner("Cargando registros de Reubicaciones, Compactaciones y NCT's..."):
            st.session_state.df_reub = cargar_registros_reub()

    r_reub = st.session_state.reset_counter_reub

    if icono_carretilla_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_carretilla_base64}' class='seccion-icono'> Reubicaciones, Compactaciones y NCT's</h3>", unsafe_allow_html=True)
    else:
        st.subheader("🔄 Reubicaciones, Compactaciones y NCT's")

    carretilleros_actuales = obtener_lista_carretilleros()

    st.markdown("#### Datos Generales")
    col_gen1, col_gen2 = st.columns(2)
    with col_gen1: fecha_reub = st.date_input("Fecha del Registro", value=fecha_operativa_defecto, key=f"f_reub_{r_reub}")
    with col_gen2: turno_reub = st.selectbox("Turno", TURNOS_LISTA, index=idx_turno_defecto, key=f"sel_turno_reub_{r_reub}")

    st.divider()

    activar_reub = st.checkbox("🔄 Registrar Reubicaciones", key=f"chk_reub_{r_reub}")
    carrs_reub = []
    num_pallets_reub = 0

    if activar_reub:
        st.markdown("#### 1. Reubicaciones")
        col_r1, col_r2 = st.columns(2)
        with col_r1:
            carrs_reub = st.multiselect("Carretillero(s) Reubicaciones", carretilleros_actuales, placeholder="Selecciona uno o varios", key=f"multi_carr_reub_{r_reub}")
        with col_r2:
            num_pallets_reub = st.number_input("Nº de Pallets", min_value=0, max_value=1000, value=0, key=f"num_p_reub_{r_reub}")

    st.divider()

    activar_comp = st.checkbox("⚙️ Registrar Compactaciones", key=f"chk_comp_{r_reub}")
    carrs_comp = []
    num_compactaciones = 0
    minutos_compact_totales = 0

    if activar_comp:
        st.markdown("#### 2. Compactaciones")
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            carrs_comp = st.multiselect("Carretillero(s) Compactaciones", carretilleros_actuales, placeholder="Selecciona uno o varios", key=f"multi_carr_comp_{r_reub}")
        with col_c2:
            num_compactaciones = st.number_input("Nº de Compactaciones", min_value=0, max_value=1000, value=0, key=f"num_comp_{r_reub}")

        st.write("**Tiempo en Operación (Compactaciones):**")
        col_tc_h, col_tc_m = st.columns(2)
        with col_tc_h: comp_h = st.selectbox("Horas (Compact.)", lista_horas_prod, index=0, key=f"comp_h_{r_reub}")
        with col_tc_m: comp_m = st.selectbox("Minutos (Compact.)", lista_minutos_15, index=0, key=f"comp_m_{r_reub}")
        minutos_compact_totales = (comp_h * 60) + comp_m

    st.divider()

    activar_nct = st.checkbox("📋 Registrar NCT's", key=f"chk_nct_{r_reub}")
    datos_ncts = []

    if activar_nct:
        st.markdown("#### 3. NCT's")
        if "num_ncts" not in st.session_state:
            st.session_state.num_ncts = 1

        for i in range(st.session_state.num_ncts):
            if st.session_state.num_ncts > 1:
                st.markdown(f"**NCT #{i + 1}**")

            col_n1, col_n2, col_n3 = st.columns(3)
            with col_n1: pedido_nct = st.text_input("Nº de Pedido", placeholder="Ej: PED-1234", key=f"ped_nct_{r_reub}_{i}")
            with col_n2: carr_nct = st.selectbox("Carretillero", [""] + carretilleros_actuales, key=f"carr_nct_{r_reub}_{i}")
            with col_n3: cajas_nct = st.number_input("Nº de Cajas", min_value=0, max_value=5000, value=0, key=f"cajas_nct_{r_reub}_{i}")

            col_nh, col_nm = st.columns(2)
            with col_nh: nct_h = st.selectbox("Horas Operación (NCT)", lista_horas_prod, index=0, key=f"nct_h_{r_reub}_{i}")
            with col_nm: nct_m = st.selectbox("Minutos Operación (NCT)", lista_minutos_15, index=0, key=f"nct_m_{r_reub}_{i}")

            datos_ncts.append({
                "indice": i + 1,
                "pedido": pedido_nct.strip(),
                "carretillero": _normalizar_nombre_carr(carr_nct),
                "cajas": int(cajas_nct),
                "tiempo": int((nct_h * 60) + nct_m)
            })

            if i < st.session_state.num_ncts - 1:
                st.markdown("---")

        col_btn_nct1, col_btn_nct2 = st.columns([0.4, 0.6])
        with col_btn_nct1:
            if st.button("➕ Añadir nueva NCT", key=f"btn_add_nct_{r_reub}"):
                st.session_state.num_ncts += 1
                st.rerun()
        with col_btn_nct2:
            if st.session_state.num_ncts > 1:
                if st.button("➖ Quitar última NCT", key=f"btn_del_nct_{r_reub}"):
                    st.session_state.num_ncts -= 1
                    st.rerun()

    st.divider()

    st.markdown("#### 4. Archivos del Turno (opcionales)")
    activar_subir_reub = st.checkbox("📊 Subir archivo Reubicaciones", key=f"chk_subir_reub_{r_reub}")
    archivo_reub_subido = None
    if activar_subir_reub:
        archivo_reub_subido = st.file_uploader(
            "Adjunta el archivo Excel de Reubicaciones (.xlsx, .xls)",
            type=["xlsx", "xls"],
            key=f"uploader_excel_reub_{r_reub}"
        )

    activar_subir_comp = st.checkbox("📸 Subir Archivo Compactaciones y NCT's", key=f"chk_subir_comp_{r_reub}")
    archivo_comp_subido = None
    if activar_subir_comp:
        archivo_comp_subido = st.file_uploader(
            "Adjunta la imagen de Compactación / NCT's (.jpg, .jpeg, .png, .webp)",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"uploader_foto_comp_{r_reub}"
        )

    st.divider()
    render_expander_nuevo_carr("reub", r_reub)

    st.divider()
    submitted_reub = st.button("Guardar Registro (Reub, Comp, NCT's y Archivos)", disabled=st.session_state.guardando_registro, key=f"btn_sub_reub_{r_reub}")
    estado_guardando_reub = st.empty()

    if submitted_reub:
        tiene_archivos_marcados = activar_subir_reub or activar_subir_comp
        if not activar_reub and not activar_comp and not activar_nct and not tiene_archivos_marcados:
            st.warning("⚠️ Marca al menos uno de los apartados antes de guardar.")
        else:
            comp_tiene_datos = activar_comp and (bool(carrs_comp) or int(num_compactaciones) > 0 or minutos_compact_totales > 0)
            ncts_validas = []
            errores_reub = []

            if activar_reub:
                if not carrs_reub:
                    errores_reub.append("En Reubicaciones no se ha seleccionado ningún carretillero.")
                if int(num_pallets_reub) <= 0:
                    errores_reub.append("En Reubicaciones no se ha indicado el Nº de Pallets (debe ser mayor que 0).")

            if activar_comp and comp_tiene_datos:
                if not carrs_comp:
                    errores_reub.append("En Compactaciones no se ha seleccionado ningún carretillero.")
                if int(num_compactaciones) <= 0:
                    errores_reub.append("En Compactaciones no se ha indicado el Nº de Compactaciones (está en 0).")
                if minutos_compact_totales <= 0:
                    errores_reub.append("En Compactaciones no se ha indicado el tiempo en operación (está en 0).")

            if activar_nct:
                for nct in datos_ncts:
                    nct_tocada = bool(nct["pedido"] or nct["carretillero"] or nct["cajas"] > 0 or nct["tiempo"] > 0)
                    if nct_tocada:
                        prefijo_nct = f"NCT #{nct['indice']}: " if len(datos_ncts) > 1 else "NCT: "
                        if not nct["pedido"]:
                            errores_reub.append(f"{prefijo_nct}no se ha rellenado el Nº de Pedido.")
                        if not nct["carretillero"]:
                            errores_reub.append(f"{prefijo_nct}no se ha seleccionado carretillero.")
                        if nct["cajas"] <= 0:
                            errores_reub.append(f"{prefijo_nct}no se ha indicado el Nº de Cajas (está en 0).")
                        if not errores_reub and nct["pedido"] and nct["carretillero"] and nct["cajas"] > 0:
                            ncts_validas.append(nct)

            if activar_subir_reub and archivo_reub_subido is None:
                errores_reub.append("No se ha adjuntado ningún archivo para 'Subir archivo Reubicaciones'.")
            if activar_subir_comp and archivo_comp_subido is None:
                errores_reub.append("No se ha adjuntado ningún archivo para 'Subir Archivo Compactaciones y NCT's'.")

            tiene_datos_reub_sheet = bool(activar_reub or comp_tiene_datos or ncts_validas)
            tiene_archivos_listos = bool(
                (activar_subir_reub and archivo_reub_subido is not None)
                or (activar_subir_comp and archivo_comp_subido is not None)
            )

            if errores_reub:
                for err in errores_reub:
                    st.error(f"❌ {err}")
            elif not tiene_datos_reub_sheet and not tiene_archivos_listos:
                st.warning("⚠️ Has marcado uno o más apartados pero no se han rellenado datos ni adjuntado archivos; no se enviará nada a Google Sheets.")
            else:
                st.session_state.guardando_registro = True
                render_estado_guardando(estado_guardando_reub, "Guardando en Google Sheets y subiendo archivos...")
                try:
                    fecha_str = fecha_reub.strftime("%Y-%m-%d")
                    mensajes_ok = []

                    if tiene_datos_reub_sheet:
                        str_carrs_reub = ", ".join(_separar_carretilleros(carrs_reub)) if activar_reub else ""
                        str_carrs_comp = ", ".join(_separar_carretilleros(carrs_comp)) if comp_tiene_datos else ""
                        primera_nct = ncts_validas[0] if ncts_validas else None

                        filas_a_enviar = [[
                            fecha_str,
                            turno_reub,
                            str_carrs_reub,
                            int(num_pallets_reub) if activar_reub else "",
                            str_carrs_comp,
                            int(num_compactaciones) if comp_tiene_datos else "",
                            int(minutos_compact_totales) if comp_tiene_datos else "",
                            primera_nct["carretillero"] if primera_nct else "",
                            primera_nct["pedido"] if primera_nct else "",
                            primera_nct["cajas"] if primera_nct else "",
                            primera_nct["tiempo"] if primera_nct else ""
                        ]]

                        for extra_nct in ncts_validas[1:]:
                            filas_a_enviar.append([
                                fecha_str, turno_reub, "", "", "", "", "",
                                extra_nct["carretillero"], extra_nct["pedido"], extra_nct["cajas"], extra_nct["tiempo"]
                            ])

                        response_reub = post_apps_script({"action": "update_reub", "rows": filas_a_enviar})
                        if response_reub.status_code != 200:
                            raise RuntimeError(f"Error al conectar con Google Sheets: {response_reub.text}")
                        res_reub_json = response_reub.json()
                        if res_reub_json.get("status") != "success":
                            raise RuntimeError(f"Error en Apps Script: {res_reub_json.get('message')}")
                        mensajes_ok.append("registro guardado correctamente en Google Sheets")
                        st.session_state.df_reub = cargar_registros_reub(forzar_refresco=True)

                    if tiene_archivos_listos:
                        with st.spinner("Subiendo archivos a Google Drive y registrando enlaces..."):
                            payload_archivos = {
                                "action": "update_archivos_turno",
                                "fecha": fecha_str,
                                "turno": turno_reub,
                                "archivo_reub": None,
                                "archivo_comp": None
                            }

                            if activar_subir_reub and archivo_reub_subido is not None:
                                payload_archivos["archivo_reub"] = {
                                    "name": archivo_reub_subido.name,
                                    "mime": archivo_reub_subido.type or "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                    "data": base64.b64encode(archivo_reub_subido.getvalue()).decode("utf-8")
                                }

                            if activar_subir_comp and archivo_comp_subido is not None:
                                payload_archivos["archivo_comp"] = {
                                    "name": archivo_comp_subido.name,
                                    "mime": archivo_comp_subido.type or "image/jpeg",
                                    "data": base64.b64encode(archivo_comp_subido.getvalue()).decode("utf-8")
                                }

                            response_arch = post_apps_script(payload_archivos, timeout_seg=40)
                            if response_arch.status_code != 200:
                                raise RuntimeError(f"Error de conexión con Google Sheets al subir archivos: {response_arch.text}")
                            res_json = response_arch.json()
                            if res_json.get("status") != "success":
                                raise RuntimeError(f"Error en Apps Script al subir archivos: {res_json.get('message')}")
                            mensajes_ok.append("archivos subidos a Google Drive y registrados en 'Archivos Turno'")
                            st.session_state.df_archivos_turno = cargar_registros_archivos_turno(forzar_refresco=True)

                    estado_guardando_reub.empty()
                    st.success("✅ ¡" + " y ".join(mensajes_ok).capitalize() + "!")
                    st.session_state.num_ncts = 1
                    st.session_state.reset_counter_reub += 1
                    st.session_state.scroll_top = True
                    st.session_state.guardando_registro = False
                    st.rerun()
                except Exception as e:
                    estado_guardando_reub.empty()
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al procesar: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Reub, Comp y NCT's)")
    if not st.session_state.df_reub.empty:
        st.dataframe(st.session_state.df_reub.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros en este apartado.")


# ==============================================================================
# SECCIÓN 5: PREPARACIÓN CARGAS
# ==============================================================================
elif modo_app == "Preparación Cargas":
    if st.session_state.df_prep_cargas is None:
        with st.spinner("Cargando registros de Preparación Cargas..."):
            st.session_state.df_prep_cargas = cargar_registros_prep_cargas()

    r_prep = st.session_state.reset_counter_prep

    if icono_cargas_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_cargas_base64}' class='seccion-icono'> Preparación Cargas</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📦 Preparación Cargas")

    carretilleros_actuales = obtener_lista_carretilleros()

    st.markdown("#### Datos Generales")
    col_g1, col_g2 = st.columns(2)
    with col_g1: fecha_prep = st.date_input("Fecha del Registro", value=fecha_operativa_defecto, key=f"f_prep_cargas_{r_prep}")
    with col_g2: turno_prep = st.selectbox("Turno", TURNOS_LISTA, index=idx_turno_defecto, key=f"turno_prep_cargas_{r_prep}")

    st.divider()

    activar_prep_cli = st.checkbox("📦 Registrar Preparación Cargas Cliente", key=f"chk_prep_cli_{r_prep}")
    carrs_cli_prep = []
    tiempo_prep_cli_totales = 0
    num_p_cli_prep = 0
    num_p_reenf = 0
    reenfardar = "No"

    if activar_prep_cli:
        st.markdown("#### 1. Preparación Cargas Cliente")
        carrs_cli_prep = st.multiselect("Carretillero(s) - Cargas Cliente", carretilleros_actuales, placeholder="Selecciona uno o varios", key=f"multi_carr_prep_cli_{r_prep}")

        col_tc_h, col_tc_m = st.columns(2)
        with col_tc_h: h_prep_cli = st.selectbox("Horas en Operación (Cargas Cliente)", lista_horas_prod, index=0, key=f"h_prep_cli_{r_prep}")
        with col_tc_m: m_prep_cli = st.selectbox("Minutos en Operación (Cargas Cliente)", lista_minutos_15, index=0, key=f"m_prep_cli_{r_prep}")
        tiempo_prep_cli_totales = (h_prep_cli * 60) + m_prep_cli

        num_p_cli_prep = st.number_input("Nº de Pallets (Cargas Cliente)", min_value=0, max_value=500, value=0, key=f"num_p_prep_cli_val_{r_prep}")

        reenfardar = st.selectbox("¿Se reenfardan/reetiquetan pallets?", ["No", "Sí"], key=f"sel_reenfardar_{r_prep}")
        if reenfardar == "Sí":
            num_p_reenf = st.number_input("Nº de pallets reenfardados/reetiquetados", min_value=1, max_value=500, value=1, key=f"num_p_reenf_val_{r_prep}")

    st.divider()

    activar_prep_mail = st.checkbox("✉️ Registrar Preparación Mailing", key=f"chk_prep_mail_{r_prep}")
    carrs_mail_prep = []
    tiempo_prep_mail_totales = 0
    num_p_mail_prep = 0

    if activar_prep_mail:
        st.markdown("#### 2. Preparación Mailing")
        carrs_mail_prep = st.multiselect("Carretillero(s) - Mailing", carretilleros_actuales, placeholder="Selecciona uno o varios", key=f"multi_carr_prep_mail_{r_prep}")

        col_tm_h, col_tm_m = st.columns(2)
        with col_tm_h: h_prep_mail = st.selectbox("Horas en Operación (Mailing)", lista_horas_prod, index=0, key=f"h_prep_mail_{r_prep}")
        with col_tm_m: m_prep_mail = st.selectbox("Minutos en Operación (Mailing)", lista_minutos_15, index=0, key=f"m_prep_mail_{r_prep}")
        tiempo_prep_mail_totales = (h_prep_mail * 60) + m_prep_mail

        num_p_mail_prep = st.number_input("Nº de Pallets (Mailing)", min_value=0, max_value=500, value=0, key=f"num_p_prep_mail_val_{r_prep}")

    st.divider()

    activar_prep_persan = st.checkbox("🏭 Registrar Preparación Persán", key=f"chk_prep_persan_{r_prep}")
    carrs_persan_prep = []
    tiempo_prep_persan_totales = 0
    num_p_persan_prep = 0

    if activar_prep_persan:
        st.markdown("#### 3. Preparación Persán")
        carrs_persan_prep = st.multiselect("Carretillero(s) - Persán", carretilleros_actuales, placeholder="Selecciona uno o varios", key=f"multi_carr_prep_persan_{r_prep}")

        col_tp_h, col_tp_m = st.columns(2)
        with col_tp_h: h_prep_persan = st.selectbox("Horas en Operación (Persán)", lista_horas_prod, index=0, key=f"h_prep_persan_{r_prep}")
        with col_tp_m: m_prep_persan = st.selectbox("Minutos en Operación (Persán)", lista_minutos_15, index=0, key=f"m_prep_persan_{r_prep}")
        tiempo_prep_persan_totales = (h_prep_persan * 60) + m_prep_persan

        num_p_persan_prep = st.number_input("Nº de Pallets (Persán)", min_value=0, max_value=500, value=0, key=f"num_p_prep_persan_val_{r_prep}")

    st.divider()

    render_expander_nuevo_carr("prep", r_prep)

    submitted_prep_cargas = st.button("Guardar Registro de Preparación de Cargas", disabled=st.session_state.guardando_registro, key=f"btn_sub_prep_{r_prep}")
    estado_guardando_prep = st.empty()

    if submitted_prep_cargas:
        if not activar_prep_cli and not activar_prep_mail and not activar_prep_persan:
            st.warning("⚠️ Marca al menos uno de los tres apartados antes de guardar.")
        else:
            prep_cli_tiene_datos = activar_prep_cli and (
                bool(carrs_cli_prep) or int(num_p_cli_prep) > 0 or tiempo_prep_cli_totales > 0 or (reenfardar == "Sí" and int(num_p_reenf) > 0)
            )
            prep_mail_tiene_datos = activar_prep_mail and (
                bool(carrs_mail_prep) or int(num_p_mail_prep) > 0 or tiempo_prep_mail_totales > 0
            )
            prep_persan_tiene_datos = activar_prep_persan and (
                bool(carrs_persan_prep) or int(num_p_persan_prep) > 0 or tiempo_prep_persan_totales > 0
            )

            errores_prep = []

            if activar_prep_cli and prep_cli_tiene_datos:
                if not carrs_cli_prep:
                    errores_prep.append("En Preparación Cargas Cliente no se ha seleccionado ningún carretillero.")
                if int(num_p_cli_prep) <= 0:
                    errores_prep.append("En Preparación Cargas Cliente no se ha indicado el Nº de Pallets (está en 0).")
                if tiempo_prep_cli_totales <= 0:
                    errores_prep.append("En Preparación Cargas Cliente no se ha indicado el tiempo en operación (está en 0).")

            if activar_prep_mail and prep_mail_tiene_datos:
                if not carrs_mail_prep:
                    errores_prep.append("En Preparación Mailing no se ha seleccionado ningún carretillero.")
                if int(num_p_mail_prep) <= 0:
                    errores_prep.append("En Preparación Mailing no se ha indicado el Nº de Pallets (está en 0).")
                if tiempo_prep_mail_totales <= 0:
                    errores_prep.append("En Preparación Mailing no se ha indicado el tiempo en operación (está en 0).")

            if activar_prep_persan and prep_persan_tiene_datos:
                if not carrs_persan_prep:
                    errores_prep.append("En Preparación Persán no se ha seleccionado ningún carretillero.")
                if int(num_p_persan_prep) <= 0:
                    errores_prep.append("En Preparación Persán no se ha indicado el Nº de Pallets (está en 0).")
                if tiempo_prep_persan_totales <= 0:
                    errores_prep.append("En Preparación Persán no se ha indicado el tiempo en operación (está en 0).")

            if not prep_cli_tiene_datos and not prep_mail_tiene_datos and not prep_persan_tiene_datos:
                st.warning("⚠️ Has marcado uno o más apartados pero no se han rellenado datos ni cantidades mayores que 0; no se enviará nada a Google Sheets.")
            elif errores_prep:
                for err in errores_prep:
                    st.error(f"❌ {err}")
            else:
                st.session_state.guardando_registro = True
                render_estado_guardando(estado_guardando_prep, "Guardando preparación de cargas...")
                try:
                    fila_prep = [[
                        fecha_prep.strftime("%Y-%m-%d"),
                        "", "", turno_prep,
                        int(num_p_cli_prep) if prep_cli_tiene_datos else "",
                        ", ".join(_separar_carretilleros(carrs_cli_prep)) if prep_cli_tiene_datos else "",
                        int(tiempo_prep_cli_totales) if prep_cli_tiene_datos else "",
                        int(num_p_reenf) if (prep_cli_tiene_datos and reenfardar == "Sí" and int(num_p_reenf) > 0) else "",
                        int(num_p_mail_prep) if prep_mail_tiene_datos else "",
                        ", ".join(_separar_carretilleros(carrs_mail_prep)) if prep_mail_tiene_datos else "",
                        int(tiempo_prep_mail_totales) if prep_mail_tiene_datos else "",
                        int(num_p_persan_prep) if prep_persan_tiene_datos else "",
                        ", ".join(_separar_carretilleros(carrs_persan_prep)) if prep_persan_tiene_datos else "",
                        int(tiempo_prep_persan_totales) if prep_persan_tiene_datos else ""
                    ]]

                    response = post_apps_script({"action": "update_prep_cargas", "rows": fila_prep})
                    if response.status_code == 200:
                        data_r = response.json()
                        if data_r.get("status") == "success":
                            estado_guardando_prep.empty()
                            st.success("✅ ¡Registro de Preparación de Cargas guardado correctamente!")
                            st.session_state.reset_counter_prep += 1
                            st.session_state.df_prep_cargas = cargar_registros_prep_cargas(forzar_refresco=True)
                            st.session_state.scroll_top = True
                            st.session_state.guardando_registro = False
                            st.rerun()
                        else:
                            estado_guardando_prep.empty()
                            st.session_state.guardando_registro = False
                            st.error(f"❌ Error en Apps Script: {data_r.get('message', response.text)}")
                    else:
                        estado_guardando_prep.empty()
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
                except Exception as e:
                    estado_guardando_prep.empty()
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al procesar: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Preparación Cargas)")
    if not st.session_state.df_prep_cargas.empty:
        st.dataframe(st.session_state.df_prep_cargas.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros en este apartado.")


# ==============================================================================
# SECCIÓN 6: ENVIAR CORREO
# ==============================================================================
elif modo_app == "Enviar correo":
    st.subheader("✉️ Enviar correo")
    st.caption("Remitente configurado en Apps Script: **azentislared@gmail.com**")

    col_ref_btn, _ = st.columns([0.45, 0.55])
    with col_ref_btn:
        forzar_datos_correo = st.button("🔄 Actualizar datos desde Sheets")

    with st.spinner("Cargando datos del turno..."):
        if st.session_state.df_registros is None or forzar_datos_correo:
            st.session_state.df_registros = cargar_registros_lanzaderas(forzar_refresco=forzar_datos_correo)
        if st.session_state.df_clientes is None or forzar_datos_correo:
            st.session_state.df_clientes = cargar_registros_clientes(forzar_refresco=forzar_datos_correo)
        if st.session_state.df_produccion is None or forzar_datos_correo:
            st.session_state.df_produccion = cargar_registros_produccion(forzar_refresco=forzar_datos_correo)
        if st.session_state.df_reub is None or forzar_datos_correo:
            st.session_state.df_reub = cargar_registros_reub(forzar_refresco=forzar_datos_correo)
        if st.session_state.df_prep_cargas is None or forzar_datos_correo:
            st.session_state.df_prep_cargas = cargar_registros_prep_cargas(forzar_refresco=forzar_datos_correo)
        if st.session_state.df_archivos_turno is None or forzar_datos_correo:
            st.session_state.df_archivos_turno = cargar_registros_archivos_turno(forzar_refresco=forzar_datos_correo)

    col_ec1, col_ec2 = st.columns(2)
    with col_ec1:
        fecha_correo = st.date_input("Fecha del Turno", value=fecha_operativa_defecto, key="fecha_resumen_correo")
    with col_ec2:
        turno_correo = st.selectbox("Turno", TURNOS_LISTA, index=idx_turno_defecto, key="turno_resumen_correo")

    destinatarios_defecto = list(dict.fromkeys([
        "tpinilla@persan.es",
        "famodeo@persan.es",
        "amorales@persan.es",
        "cmoreno@persan.es",
        "jretamero@persan.es",
        "carlos.alias@azentis.es",
        "carlos.diaz@azentis.es",
        "mjose.cabeza@azentis.es",
        "patrick.blondeau@azentis.es",
    ]))
    destinatarios_input = st.text_input(
        "Destinatarios (separados por coma)",
        value=", ".join(destinatarios_defecto),
        key="destinatarios_resumen_correo"
    )

    cc_input = st.text_input(
        "CC / Con copia (separados por coma)",
        value="azentislogistica.persanlared@azentis.es",
        key="cc_resumen_correo"
    )

    archivos_turno_correo = obtener_archivos_turno_para_correo(
        st.session_state.df_archivos_turno,
        fecha_correo,
        turno_correo
    )

    adjuntar_archivos_drive = False
    if archivos_turno_correo:
        adjuntar_archivos_drive = st.checkbox(
            f"📎 Adjuntar archivos del turno desde Google Drive ({len(archivos_turno_correo)} encontrado(s))",
            value=True,
            key="chk_adjuntar_drive_correo"
        )
        for idx_adj, item_adj in enumerate(archivos_turno_correo, start=1):
            st.markdown(f"- **{item_adj['tipo']}** (#{idx_adj}): [Ver en Google Drive]({item_adj['url']})")
    else:
        st.info("No hay archivos subidos para esta fecha y turno.")

    cuerpo_resumen = construir_cuerpo_correo_turno(
        fecha_correo,
        turno_correo,
        st.session_state.df_registros,
        st.session_state.df_clientes,
        st.session_state.df_produccion,
        st.session_state.df_reub,
        st.session_state.df_prep_cargas
    )
    asunto_correo = f"Resumen Turno {turno_correo} - {fecha_correo.strftime('%d/%m/%Y')} (Azentis Persán La Red)"

    firma_seleccion = f"{fecha_correo.strftime('%Y-%m-%d')}|{turno_correo}|{forzar_datos_correo}|{hash(cuerpo_resumen)}"
    if st.session_state.get("ultima_firma_correo") != firma_seleccion:
        st.session_state["ultima_firma_correo"] = firma_seleccion
        st.session_state["preview_cuerpo_correo"] = cuerpo_resumen

    st.markdown("#### Vista previa del correo")
    st.text_area("Contenido que se enviará", height=520, key="preview_cuerpo_correo")

    enviar_btn = st.button(
        "📤 Enviar resumen por correo",
        disabled=st.session_state.guardando_registro,
        key="btn_enviar_resumen_correo"
    )
    estado_guardando_correo = st.empty()

    if enviar_btn:
        lista_dest = [d.strip() for d in str(destinatarios_input).split(",") if d.strip()]
        lista_cc = [c.strip() for c in str(cc_input).split(",") if c.strip()]
        if not lista_dest:
            st.error("❌ Introduce al menos una dirección de correo válida.")
        else:
            st.session_state.guardando_registro = True
            render_estado_guardando(estado_guardando_correo, "Enviando resumen por correo...")
            try:
                texto_a_enviar = st.session_state.get("preview_cuerpo_correo", cuerpo_resumen)
                adjuntos_payload = archivos_turno_correo if adjuntar_archivos_drive else []
                with st.spinner("Enviando correo..."):
                    resp = post_apps_script({
                        "action": "enviar_resumen_turno",
                        "to": ", ".join(lista_dest),
                        "cc": ", ".join(lista_cc),
                        "subject": asunto_correo,
                        "body": texto_a_enviar,
                        "attachments": adjuntos_payload,
                        "drive_file_ids": [a["file_id"] for a in adjuntos_payload if a.get("file_id")]
                    }, timeout_seg=40)

                if resp.status_code == 200:
                    data_resp = resp.json()
                    if data_resp.get("status") == "success":
                        estado_guardando_correo.empty()
                        msg_cc = f" (CC: {', '.join(lista_cc)})" if lista_cc else ""
                        st.success(f"✅ Correo enviado a **{', '.join(lista_dest)}**{msg_cc}.")
                    else:
                        estado_guardando_correo.empty()
                        st.error(f"❌ Error al enviar el correo: {data_resp.get('message', resp.text)}")
                else:
                    estado_guardando_correo.empty()
                    st.error(f"❌ Error de conexión con Apps Script: {resp.text}")
            except Exception as e:
                estado_guardando_correo.empty()
                st.error(f"❌ Error al enviar el correo: {e}")
            finally:
                estado_guardando_correo.empty()
                st.session_state.guardando_registro = False


# ==============================================================================
# SECCIÓN 7: INCIDENCIAS
# ==============================================================================
elif modo_app == "Incidencias":
    if st.session_state.df_incidencias is None:
        with st.spinner("Cargando historial de Incidencias..."):
            st.session_state.df_incidencias = cargar_registros_incidencias()

    r_inc = st.session_state.reset_counter_inc
    fecha_auto_inc, turno_auto_inc = obtener_fecha_y_turno_operativo(datetime.now(zona_espana))
    idx_turno_auto = TURNOS_LISTA.index(turno_auto_inc) if turno_auto_inc in TURNOS_LISTA else 0
    carretilleros_actuales = obtener_lista_carretilleros()

    st.subheader("🚨 Registro de Incidencias")
    st.caption(
        "Se genera un bloc de notas (.txt) en Google Drive con los archivos/fotos adjuntos al final, "
        "se guarda el enlace en la hoja 'Incidencias' y se envía directamente a los destinatarios configurados."
    )

    tab_fecha, tab_turno, tab_firma, tab_incidencia = st.tabs([
        "📅 Fecha",
        "🕒 Turno",
        "Nombre de quién la firma",
        "📝 Incidencia y adjuntos"
    ])

    with tab_fecha:
        st.info(f"Detección automática de fecha: **{fecha_auto_inc.strftime('%d/%m/%Y')}** (Turno detectado: **{turno_auto_inc}**)")
        fecha_inc = st.date_input("Fecha", value=fecha_auto_inc, key=f"f_inc_{r_inc}")

    with tab_turno:
        st.info(f"Detección automática de turno según hora actual: **{turno_auto_inc}**")
        turno_inc = st.selectbox("Turno", TURNOS_LISTA, index=idx_turno_auto, key=f"t_inc_{r_inc}")

    with tab_firma:
        st.markdown("#### Nombre de quién la firma")
        modo_firma = st.radio(
            "¿Cómo deseas indicar el nombre de quién la firma?",
            ["Seleccionar de la lista", "Escribir nombre manualmente"],
            horizontal=True,
            key=f"modo_firma_inc_{r_inc}"
        )
        if modo_firma == "Seleccionar de la lista":
            firmante_inc = st.selectbox(
                "Nombre de quién la firma",
                [""] + carretilleros_actuales,
                key=f"sel_firma_inc_{r_inc}"
            )
        else:
            firmante_inc = st.text_input(
                "Nombre de quién la firma",
                placeholder="Ej: Carlos Alías",
                key=f"txt_firma_inc_{r_inc}"
            ).strip()

    with tab_incidencia:
        texto_inc = st.text_area(
            "Incidencia",
            height=220,
            placeholder="Escribe aquí el detalle completo de la incidencia...",
            key=f"area_inc_{r_inc}"
        )
        archivos_inc = st.file_uploader(
            "Adjuntar archivos o fotos",
            accept_multiple_files=True,
            key=f"up_archivos_inc_{r_inc}"
        )

    st.divider()
    enviar_inc_btn = st.button(
        "💾 Guardar Incidencia y Enviar",
        disabled=st.session_state.guardando_registro,
        key=f"btn_guardar_inc_{r_inc}"
    )
    estado_guardando_inc = st.empty()

    if enviar_inc_btn:
        firmante_limpio = _normalizar_nombre_carr(firmante_inc)
        errores_inc = []
        if not firmante_limpio:
            errores_inc.append("Debes indicar el 'Nombre de quién la firma'.")
        if not texto_inc or not texto_inc.strip():
            errores_inc.append("Debes escribir el texto de la incidencia.")

        if errores_inc:
            for err in errores_inc:
                st.error(f"❌ {err}")
        else:
            st.session_state.guardando_registro = True
            render_estado_guardando(estado_guardando_inc, "Guardando incidencia, generando .txt y enviando correo...")
            try:
                adjuntos_payload = []
                for f_adj in (archivos_inc or []):
                    adjuntos_payload.append({
                        "name": f_adj.name,
                        "mime": f_adj.type or "application/octet-stream",
                        "data": base64.b64encode(f_adj.getvalue()).decode("utf-8")
                    })

                destinatarios_inc = [
                    "carlos.alias@azentis.es",
                    "patrick.blondeau@azentis.es",
                    "mariajose.cabeza@azentis.es",
                    "carlos.diaz@azentis.es"
                ]

                with st.spinner("Generando bloc de notas en Google Drive, guardando en 'Incidencias' y enviando correo..."):
                    resp_inc = post_apps_script({
                        "action": "registrar_incidencia",
                        "fecha": fecha_inc.strftime("%Y-%m-%d"),
                        "turno": turno_inc,
                        "firmante": firmante_limpio,
                        "incidencia": texto_inc.strip(),
                        "adjuntos": adjuntos_payload,
                        "to": ", ".join(destinatarios_inc)
                    }, timeout_seg=45)

                if resp_inc.status_code == 200:
                    data_inc = resp_inc.json()
                    if data_inc.get("status") == "success":
                        estado_guardando_inc.empty()
                        st.success("✅ Incidencia registrada, bloc de notas alojado en Drive y correo enviado.")
                        st.session_state.reset_counter_inc += 1
                        st.session_state.df_incidencias = cargar_registros_incidencias(forzar_refresco=True)
                        st.session_state.scroll_top = True
                        st.session_state.guardando_registro = False
                        st.rerun()
                    else:
                        estado_guardando_inc.empty()
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error en Apps Script: {data_inc.get('message', resp_inc.text)}")
                else:
                    estado_guardando_inc.empty()
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error HTTP al guardar la incidencia: {resp_inc.text}")
            except Exception as e:
                estado_guardando_inc.empty()
                st.session_state.guardando_registro = False
                st.error(f"❌ Error al procesar la incidencia: {e}")

    st.divider()
    st.subheader("📊 Últimas 5 Incidencias")
    if st.session_state.df_incidencias is not None and not st.session_state.df_incidencias.empty:
        st.dataframe(st.session_state.df_incidencias.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay incidencias registradas.")


# ==============================================================================
# SECCIÓN PRIVADA: REGISTRO DE HORAS Y PALLETS
# ==============================================================================
elif modo_app == "Registro de Horas":
    st.subheader("🔐 Registro de Horas y Pallets")

    DURACION_SESION_SEG = 5 * 60  # 5 minutos

    if "acceso_horas_ok" not in st.session_state:
        st.session_state.acceso_horas_ok = False
    if "expira_horas_en" not in st.session_state:
        st.session_state.expira_horas_en = None

    if st.session_state.acceso_horas_ok and st.session_state.expira_horas_en is not None:
        if time.time() > st.session_state.expira_horas_en:
            st.session_state.acceso_horas_ok = False
            st.session_state.expira_horas_en = None
            st.warning("⏱️ La sesión de **Registro de Horas** ha caducado tras 5 minutos. Vuelve a introducir la contraseña.")

    clave_correcta = st.secrets.get("CLAVE_MENSUAL_CARRETILLEROS", "admin123")

    if not st.session_state.acceso_horas_ok:
        with st.form("form_login_registro_horas"):
            st.write("Introduce la contraseña para ver el cuadro de horas y pallets:")
            clave_ingresada = st.text_input("Contraseña", type="password", placeholder="Escribe tu contraseña...")
            entrar_btn = st.form_submit_button("Desbloquear")
            if entrar_btn:
                if clave_ingresada == clave_correcta:
                    st.session_state.acceso_horas_ok = True
                    st.session_state.expira_horas_en = time.time() + DURACION_SESION_SEG
                    st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta.")
    else:
        segundos_restantes = max(0, int(st.session_state.expira_horas_en - time.time()))
        mins_rest = segundos_restantes // 60
        segs_rest = segundos_restantes % 60

        col_info, col_lock = st.columns([0.78, 0.22])
        with col_info:
            st.caption(f"🔓 Sesión activa • Bloqueo automático en **{mins_rest}:{segs_rest:02d}**")
        with col_lock:
            if st.button("🔒 Bloquear"):
                st.session_state.acceso_horas_ok = False
                st.session_state.expira_horas_en = None
                st.rerun()

        with st.spinner("Cargando datos para el registro de horas y pallets..."):
            if st.session_state.df_registros is None:
                st.session_state.df_registros = cargar_registros_lanzaderas()
            if st.session_state.df_clientes is None:
                st.session_state.df_clientes = cargar_registros_clientes()
            if st.session_state.df_produccion is None:
                st.session_state.df_produccion = cargar_registros_produccion()
            if st.session_state.df_reub is None:
                st.session_state.df_reub = cargar_registros_reub()
            if st.session_state.df_prep_cargas is None:
                st.session_state.df_prep_cargas = cargar_registros_prep_cargas()

        dfs_fuente = [
            st.session_state.df_registros,
            st.session_state.df_clientes,
            st.session_state.df_produccion,
            st.session_state.df_reub,
            st.session_state.df_prep_cargas
        ]

        lista_completa_carrs = obtener_lista_carretilleros()

        periodos_set = {
            p for df_tmp in dfs_fuente
            if df_tmp is not None and not df_tmp.empty and "Fecha Registro" in df_tmp.columns
            for f_val in df_tmp["Fecha Registro"].dropna()
            for p in [_extraer_mes_anio(f_val)] if p
        }

        periodo_actual_defecto = f"{MESES_ES[fecha_operativa_defecto.month - 1]} {fecha_operativa_defecto.year}"
        periodos_lista = sorted(list(periodos_set))
        if periodo_actual_defecto not in periodos_lista:
            periodos_lista.insert(0, periodo_actual_defecto)

        col_f1, col_f2 = st.columns(2)
        with col_f1:
            idx_def = periodos_lista.index(periodo_actual_defecto) if periodo_actual_defecto in periodos_lista else 0
            periodo_sel = st.selectbox("Mes", periodos_lista, index=idx_def)
        with col_f2:
            turno_sel = st.selectbox("Turno", ["Todos"] + TURNOS_LISTA)

        filas_lanz_pt = _filtrar_df_periodo_turno(st.session_state.df_registros, periodo_sel, turno_sel)
        filas_cli_pt = _filtrar_df_periodo_turno(st.session_state.df_clientes, periodo_sel, turno_sel)
        filas_prod_pt = _filtrar_df_periodo_turno(st.session_state.df_produccion, periodo_sel, turno_sel)
        filas_reub_pt = _filtrar_df_periodo_turno(st.session_state.df_reub, periodo_sel, turno_sel)
        filas_prep_pt = _filtrar_df_periodo_turno(st.session_state.df_prep_cargas, periodo_sel, turno_sel)
        todas_filas_pt = filas_lanz_pt + filas_cli_pt + filas_prod_pt + filas_reub_pt + filas_prep_pt

        semanas_set = {sem_v for _, _, sem_v, _ in todas_filas_pt if sem_v}
        semanas_lista = ["Todas"] + sorted(list(semanas_set), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x))

        col_f3, col_f4 = st.columns(2)
        with col_f3:
            semana_sel = st.selectbox("Semana", semanas_lista)

        sem_filtro = str(semana_sel).strip()
        dias_filtrados_set = {
            dia_v for _, _, sem_v, dia_v in todas_filas_pt
            if (semana_sel == "Todas" or sem_v == sem_filtro) and dia_v
        }
        dias_lista = ["Todos"] + sorted(list(dias_filtrados_set))
        with col_f4:
            dia_sel = st.selectbox("Día", dias_lista)

        df_matriz_horas, df_matriz_pallets = calcular_matrices_mensuales(
            semana_sel,
            dia_sel,
            filas_lanz_pt,
            filas_cli_pt,
            filas_prod_pt,
            filas_reub_pt,
            filas_prep_pt,
            lista_completa_carrs
        )

        st.markdown("#### ⏱️ Horas Registradas (horas decimales)")
        st.caption("Ej. `1.5` = 1h 30m. Se incluyen todos los carretilleros detectados en la lista y en los registros.")
        if not df_matriz_horas.empty and len(df_matriz_horas.columns) > 1:
            st.dataframe(df_matriz_horas.set_index("Actividad"), use_container_width=True)
        else:
            st.info(f"No hay horas registradas para **{periodo_sel}** | Turno: **{turno_sel}** | Semana: **{semana_sel}** | Día: **{dia_sel}**.")

        st.divider()

        st.markdown("#### 📦 Pallets Movidos por Carretillero")
        st.caption("Cuando una operación se comparte entre varios carretilleros, los pallets se dividen a partes iguales entre ellos.")
        if not df_matriz_pallets.empty and len(df_matriz_pallets.columns) > 1:
            st.dataframe(df_matriz_pallets.set_index("Actividad"), use_container_width=True)
        else:
            st.info(f"No hay pallets registrados para **{periodo_sel}** | Turno: **{turno_sel}** | Semana: **{semana_sel}** | Día: **{dia_sel}**.")
