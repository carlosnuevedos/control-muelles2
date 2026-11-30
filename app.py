import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime, timezone, timedelta
import pandas as pd
import requests
import time
from PIL import Image
import io
import base64

# --- FUNCIÓN PARA CONVERTIR IMÁGENES A BASE64 ---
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
icono_turnos_base64 = convertir_imagen_a_base64("Turnos.png")

# Configuración de la página web
st.set_page_config(
    page_title="Registro de Actividad - Azentis Persán La Red",
    page_icon="AZENTIS-SIN-FONDO.png" if logo_base64 else "🚛",
    layout="centered"
)

# --- SCROLL AUTOMÁTICO ARRIBA TRAS GUARDAR (ROBUSTO) ---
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
WEB_APP_URL = "https://script.google.com/macros/s/AKfycbyP9cpZSNJdUfEWATW0gIfot-Mg_9_wDy_LZeYY52Ln-kkrWHlQ4PhbLg1iHRcJQncj5Q/exec"

# LISTA BASE FIJA DE CARRETILLEROS
CARRETILLEROS_BASE = [
    "C. Alías", "C. Díaz", "M. José", "David", "Andreu",
    "Raúl", "Álvaro", "Daniel", "J. A. Lara", "J. A. Vega", "Sergio", "Samuel"
]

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
    "Pallets Maquilado", "Pallets Chequeo", "Tiempo Maquilado", "Tiempo Chequeo", "Turno"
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

# --- FUNCIONES DE LECTURA ROBUSTAS ---
def procesar_filas_hoja(raw_rows, cols_esperadas):
    if not raw_rows or len(raw_rows) <= 4:
        return pd.DataFrame(columns=cols_esperadas)
    datos_validos = []
    for r in raw_rows[4:]:
        if len(r) > 0 and str(r[0]).strip() != "":
            fila_normalizada = list(r) + [""] * (len(cols_esperadas) - len(r))
            datos_validos.append(fila_normalizada[:len(cols_esperadas)])
    if not datos_validos:
        return pd.DataFrame(columns=cols_esperadas)
    return pd.DataFrame(datos_validos, columns=cols_esperadas)

def cargar_registros_lanzaderas():
    try:
        url_fresca = f"{WEB_APP_URL}?nocache={time.time()}"
        response = requests.post(url_fresca, json={"action": "leer"})
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), COLS_NECESARIAS_LANZADERAS)
    except Exception:
        pass
    return pd.DataFrame(columns=COLS_NECESARIAS_LANZADERAS)

def cargar_registros_clientes():
    try:
        url_fresca = f"{WEB_APP_URL}?nocache={time.time()}"
        response = requests.post(url_fresca, json={"action": "leer_clientes"})
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), COLS_NECESARIAS_CLIENTES)
    except Exception:
        pass
    return pd.DataFrame(columns=COLS_NECESARIAS_CLIENTES)

def cargar_registros_produccion():
    try:
        url_fresca = f"{WEB_APP_URL}?nocache={time.time()}"
        response = requests.post(url_fresca, json={"action": "leer_produccion"})
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), COLS_NECESARIAS_PRODUCCION)
    except Exception:
        pass
    return pd.DataFrame(columns=COLS_NECESARIAS_PRODUCCION)

def cargar_registros_reub():
    try:
        url_fresca = f"{WEB_APP_URL}?nocache={time.time()}"
        response = requests.post(url_fresca, json={"action": "leer_reub"})
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), COLS_NECESARIAS_REUB)
    except Exception:
        pass
    return pd.DataFrame(columns=COLS_NECESARIAS_REUB)

def cargar_registros_prep_cargas():
    try:
        url_fresca = f"{WEB_APP_URL}?nocache={time.time()}"
        response = requests.post(url_fresca, json={"action": "leer_prep_cargas"})
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), COLS_NECESARIAS_PREP_CARGAS)
    except Exception:
        pass
    return pd.DataFrame(columns=COLS_NECESARIAS_PREP_CARGAS)

def cargar_registros_archivos_turno():
    try:
        url_fresca = f"{WEB_APP_URL}?nocache={time.time()}"
        response = requests.post(url_fresca, json={"action": "leer_archivos_turno"})
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), COLS_NECESARIAS_ARCHIVOS_TURNO)
    except Exception:
        pass
    return pd.DataFrame(columns=COLS_NECESARIAS_ARCHIVOS_TURNO)

# Cargar estados en memoria
if "df_registros" not in st.session_state: st.session_state.df_registros = cargar_registros_lanzaderas()
if "df_clientes" not in st.session_state: st.session_state.df_clientes = cargar_registros_clientes()
if "df_produccion" not in st.session_state: st.session_state.df_produccion = cargar_registros_produccion()
if "df_reub" not in st.session_state: st.session_state.df_reub = cargar_registros_reub()
if "df_prep_cargas" not in st.session_state: st.session_state.df_prep_cargas = cargar_registros_prep_cargas()
if "df_archivos_turno" not in st.session_state: st.session_state.df_archivos_turno = cargar_registros_archivos_turno()
if "reset_counter_archivos" not in st.session_state: st.session_state.reset_counter_archivos = 0

zona_espana = timezone(timedelta(hours=1))
fecha_hoy_local = datetime.now(zona_espana).date() if hasattr(datetime, 'now') else datetime.now().date()

def calcular_turno(hora, minuto):
    total_minutos = (hora * 60) + minuto
    if 360 <= total_minutos <= 835: return "Mañana"
    elif 840 <= total_minutos <= 1315: return "Tarde"
    else: return "Noche"

lista_horas = list(range(0, 24))
lista_minutos = list(range(0, 60, 5))
lista_horas_prod = list(range(0, 9))
lista_minutos_15 = [0, 15, 30, 45]

st.markdown("<div id='top-section'></div>", unsafe_allow_html=True)

# GESTIÓN DE CARRETILLEROS EXTRA
if "carretilleros_extra" not in st.session_state: st.session_state.carretilleros_extra = []

def obtener_lista_carretilleros():
    lista = list(CARRETILLEROS_BASE)
    for c in st.session_state.carretilleros_extra:
        if c not in lista: lista.append(c)
    return sorted(lista)

# --- NAVEGACIÓN PRINCIPAL ---
st.sidebar.title("Navegación")
modo_app = st.sidebar.radio(
    "Selecciona el apartado:",
    [
        "Control Lanzaderas",
        "Cargas de Cliente",
        "Producción",
        "Reubicaciones, Compactaciones y NCT's",
        "Preparación Cargas",
        "Archivos del Turno"
    ]
)


# ==============================================================================
# SECCIÓN 1: CONTROL DE LANZADERAS
# ==============================================================================
if modo_app == "Control Lanzaderas":
    if icono_lanzadera_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_lanzadera_base64}' class='seccion-icono'> Nuevo Registro de Vehículo (Lanzaderas)</h3>", unsafe_allow_html=True)
    else:
        st.subheader("🚛 Nuevo Registro de Vehículo (Lanzaderas)")

    if "modo_mat" not in st.session_state: st.session_state.modo_mat = "Seleccionar existente"
    if "modo_carr_lanz" not in st.session_state: st.session_state.modo_carr_lanz = "Seleccionar existente"

    carretilleros_actuales = obtener_lista_carretilleros()
    matriculas_guardadas = []
    if not st.session_state.df_registros.empty and "Matrícula" in st.session_state.df_registros.columns:
        matriculas_guardadas = sorted([
            m for m in st.session_state.df_registros["Matrícula"].dropna().astype(str).str.strip().unique().tolist()
            if m and m != "Matrícula" and m.lower() not in ["noviembre", "octubre", "diciembre", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre"]
        ])

    col_f1, col_f2 = st.columns(2)
    with col_f1: fecha_registro = st.date_input("Fecha del Registro", value=fecha_hoy_local, key="f_lanz")
    with col_f2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero(s)</p>', unsafe_allow_html=True)
        carretilleros_lanz_sel = st.multiselect(
            "Carretillero(s)",
            carretilleros_actuales,
            placeholder="Selecciona uno o varios",
            label_visibility="collapsed",
            key="multi_carretilleros_lanz"
        )
        if st.session_state.modo_carr_lanz == "➕ Añadir nuevo":
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1: nuevo_carr = st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key="input_nuevo_carr_lanz").strip()
            with col_nc2: btn_add_carr = st.button("Añadir", key="btn_guardar_nuevo_carr_lanz")
            if btn_add_carr and nuevo_carr:
                if nuevo_carr not in st.session_state.carretilleros_extra:
                    st.session_state.carretilleros_extra.append(nuevo_carr)
                actuales = list(st.session_state.get("multi_carretilleros_lanz", []))
                if nuevo_carr not in actuales:
                    actuales.append(nuevo_carr)
                st.session_state["multi_carretilleros_lanz"] = actuales
                st.session_state.modo_carr_lanz = "Seleccionar existente"
                st.rerun()

        nuevo_modo_carr = st.radio(
            "Modo Carretillero",
            ["Seleccionar existente", "➕ Añadir nuevo"],
            index=0 if st.session_state.modo_carr_lanz == "Seleccionar existente" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key="radio_modo_carr_lanz"
        )
        if nuevo_modo_carr != st.session_state.modo_carr_lanz:
            st.session_state.modo_carr_lanz = nuevo_modo_carr
            st.rerun()

    with col_f1:
        st.markdown("##### Matrícula del Vehículo")
        if st.session_state.modo_mat == "Seleccionar existente":
            matricula = st.selectbox("Matrícula", matriculas_guardadas if matriculas_guardadas else [""], label_visibility="collapsed", key="select_mat_existente_lanz")
        else:
            matricula = st.text_input("Nueva matrícula", placeholder="Ej: 1234ABC", label_visibility="collapsed", key="input_nueva_mat_lanz").strip().upper()

        nuevo_modo_mat = st.radio("Modo Matrícula", ["Seleccionar existente", "Escribir nueva"], index=0 if st.session_state.modo_mat == "Seleccionar existente" else 1, horizontal=True, label_visibility="collapsed", key="radio_modo_mat_lanz")
        if nuevo_modo_mat != st.session_state.modo_mat:
            st.session_state.modo_mat = nuevo_modo_mat
            st.rerun()

    st.divider()
    activar_descarga = st.checkbox("📥 Registrar DESCARGA de mercancía", key="chk_descarga")
    albaran_descarga = ""
    pallets_descarga = 33
    d_llegada_h = d_llegada_m = d_inicio_h = d_inicio_m = d_fin_h = d_fin_m = 8
    t_lleg_d = t_ini_d = t_fin_d = 0

    if activar_descarga:
        st.markdown("#### Tiempos de Descarga")
        col_d1, col_d2 = st.columns(2)
        with col_d1: albaran_descarga = st.text_input("Nº de Albarán (Descarga)", key="alb_desc")
        with col_d2:
            opcion_pallets_d = st.selectbox("Pallets Descargados", ["33", "26", "Otra cantidad"], key="opt_p_desc")
            pallets_descarga = st.number_input("Especifica cantidad", min_value=1, max_value=200, value=33, key="p_desc_otro") if opcion_pallets_d == "Otra cantidad" else int(opcion_pallets_d)

        c_lh, c_lm = st.columns(2)
        with c_lh: d_llegada_h = st.selectbox("Hora Llegada", lista_horas, index=8, key="dl_h")
        with c_lm: d_llegada_m = st.selectbox("Minutos Llegada", lista_minutos, index=0, key="dl_m")
        c_ih, c_im = st.columns(2)
        with c_ih: d_inicio_h = st.selectbox("Hora Inicio", lista_horas, index=8, key="di_h")
        with c_im: d_inicio_m = st.selectbox("Minutos Inicio", lista_minutos, index=0, key="di_m")
        c_fh, c_fm = st.columns(2)
        with c_fh: d_fin_h = st.selectbox("Hora Fin", lista_horas, index=9, key="df_h")
        with c_fm: d_fin_m = st.selectbox("Minutos Fin", lista_minutos, index=0, key="df_m")

        t_lleg_d = (d_llegada_h * 60) + d_llegada_m
        t_ini_d = (d_inicio_h * 60) + d_inicio_m
        t_fin_d = (d_fin_h * 60) + d_fin_m

    st.divider()
    activar_carga = st.checkbox("📤 Registrar CARGA de mercancía", key="chk_carga")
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
        with col_tc1: tipo_lanzadera = st.selectbox("Tipo de Referencia", ["P (Lanzadera)", "M (Lanzadera)", "Albarán Personalizado"], key="tipo_lanz")

        str_fecha_ddmmaa = fecha_registro.strftime("%d%m%y")
        if tipo_lanzadera in ["P (Lanzadera)", "M (Lanzadera)"]:
            letra_prefijo = "P" if tipo_lanzadera.startswith("P") else "M"
            siguiente_num = 1
            if not st.session_state.df_registros.empty and "Albarán" in st.session_state.df_registros.columns:
                prefijo_buscado = f"{letra_prefijo}{str_fecha_ddmmaa}-".upper()
                siguiente_num = sum(1 for alb in st.session_state.df_registros["Albarán"] if str(alb).strip().upper().startswith(prefijo_buscado)) + 1
            st.session_state["input_albaran_lanz"] = f"{letra_prefijo}{str_fecha_ddmmaa}-{siguiente_num}"
            with col_tc2: albaran_carga = st.text_input("Nº Albarán", key="input_albaran_lanz")
        else:
            with col_tc2: albaran_carga = st.text_input("Nº Albarán", placeholder="Ej: ALB-12345", key="input_albaran_custom")

        with col_tc3:
            opcion_pallets_c = st.selectbox("Pallets Cargados", ["33", "26", "Otra cantidad"], key="opt_p_carg")
            pallets_carga = st.number_input("Especifica pallets", min_value=1, max_value=200, value=33, key="p_carg_otro") if opcion_pallets_c == "Otra cantidad" else int(opcion_pallets_c)

        if activar_descarga:
            c_llegada_h, c_llegada_m = d_fin_h, d_fin_m
        else:
            cl_lh, cl_lm = st.columns(2)
            with cl_lh: c_llegada_h = st.selectbox("Hora Llegada (Carga)", lista_horas, index=9, key="cl_h")
            with cl_lm: c_llegada_m = st.selectbox("Minutos Llegada (Carga)", lista_minutos, index=0, key="cl_m")

        ci_h, ci_im = st.columns(2)
        with ci_h: c_inicio_h = st.selectbox("Hora Inicio (Carga)", lista_horas, index=c_llegada_h, key="ci_h")
        with ci_im: c_inicio_m = st.selectbox("Minutos Inicio (Carga)", lista_minutos, index=0, key="ci_im")
        cf_h, cf_fm = st.columns(2)
        with cf_h: c_fin_h = st.selectbox("Hora Fin (Carga)", lista_horas, index=9, key="cf_h")
        with cf_fm: c_fin_m = st.selectbox("Minutos Fin (Carga)", lista_minutos, index=0, key="cf_fm")

        t_lleg_c = (c_llegada_h * 60) + c_llegada_m
        t_ini_c = (c_inicio_h * 60) + c_inicio_m
        t_fin_c = (c_fin_h * 60) + c_fin_m

    incidencias = st.text_area("Incidencias Generales (opcional)", key="incidencias_input_lanz")
    submitted_lanz = st.button("Guardar Registros (Lanzaderas)")

    if submitted_lanz:
        str_carrs_lanz = ", ".join(carretilleros_lanz_sel).strip()
        if not matricula: st.error("Introduce o selecciona una matrícula.")
        elif not str_carrs_lanz: st.error("Selecciona al menos un carretillero.")
        elif not activar_descarga and not activar_carga: st.warning("Marca al menos Descarga o Carga.")
        else:
            try:
                nuevos_datos = []
                if activar_descarga:
                    nuevos_datos.append([
                        fecha_registro.strftime("%Y-%m-%d"), matricula.upper(),
                        albaran_descarga if albaran_descarga else "S/A", "Descarga",
                        f"{d_llegada_h:02d}:{d_llegada_m:02d}", f"{d_inicio_h:02d}:{d_inicio_m:02d}", f"{d_fin_h:02d}:{d_fin_m:02d}",
                        int(t_ini_d - t_lleg_d), int(t_fin_d - t_ini_d), "" if activar_carga else int(t_fin_d - t_lleg_d),
                        int(pallets_descarga), str_carrs_lanz, calcular_turno(d_inicio_h, d_inicio_m), incidencias.strip()
                    ])
                if activar_carga:
                    nuevos_datos.append([
                        fecha_registro.strftime("%Y-%m-%d"), matricula.upper(),
                        albaran_carga if albaran_carga else "S/A", "Carga",
                        f"{d_fin_h:02d}:{d_fin_m:02d} (Post-Descarga)" if activar_descarga else f"{c_llegada_h:02d}:{c_llegada_m:02d}",
                        f"{c_inicio_h:02d}:{c_inicio_m:02d}", f"{c_fin_h:02d}:{c_fin_m:02d}",
                        0 if activar_descarga else int(t_ini_c - t_lleg_c), int(t_fin_c - c_inicio_h * 60 - c_inicio_m),
                        int(t_fin_c - t_lleg_d) if activar_descarga else int(t_fin_c - t_lleg_c),
                        int(pallets_carga), str_carrs_lanz, calcular_turno(c_inicio_h, c_inicio_m), incidencias.strip()
                    ])

                response = requests.post(WEB_APP_URL, json={"action": "update", "rows": nuevos_datos})
                if response.status_code == 200:
                    st.success(f"✅ ¡Guardado en Google Sheets para **{matricula.upper()}**!")
                    st.balloons()

                    claves_lanz = [
                        "f_lanz", "multi_carretilleros_lanz", "input_nuevo_carr_lanz", "radio_modo_carr_lanz",
                        "select_mat_existente_lanz", "input_nueva_mat_lanz", "radio_modo_mat_lanz", "chk_descarga",
                        "alb_desc", "opt_p_desc", "p_desc_otro", "dl_h", "dl_m", "di_h", "di_m", "df_h", "df_m",
                        "chk_carga", "tipo_lanz", "input_albaran_lanz", "input_albaran_custom", "opt_p_carg", "p_carg_otro",
                        "cl_h", "cl_m", "ci_h", "ci_m", "cf_h", "cf_m", "incidencias_input_lanz", "modo_mat", "modo_carr_lanz"
                    ]
                    for c in claves_lanz:
                        if c in st.session_state: del st.session_state[c]

                    st.session_state.df_registros = cargar_registros_lanzaderas()
                    st.session_state.scroll_top = True
                    st.query_params["recarga"] = str(time.time())
                    time.sleep(0.5)
                    st.rerun()
            except Exception as e:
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
    if icono_clientes_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_clientes_base64}' class='seccion-icono'> Nuevo Registro de Carga de Cliente</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📦 Nuevo Registro de Carga de Cliente")

    if "modo_carr_cli" not in st.session_state: st.session_state.modo_carr_cli = "Seleccionar existente"
    carretilleros_actuales = obtener_lista_carretilleros()

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        fecha_cliente = st.date_input("Fecha del Registro", value=fecha_hoy_local, key="f_cli")
        transporte = st.text_input("Número de Transporte", placeholder="Ej: TR-98765", key="num_transporte")

    with col_c2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero(s)</p>', unsafe_allow_html=True)
        carretilleros_cli_sel = st.multiselect(
            "Carretillero(s) (Cliente)",
            carretilleros_actuales,
            placeholder="Selecciona uno o varios",
            label_visibility="collapsed",
            key="multi_carr_cli"
        )
        if st.session_state.modo_carr_cli == "➕ Añadir nuevo":
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1: nuevo_carr_cli = st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key="input_nuevo_carr_cli").strip()
            with col_nc2: btn_add_carr_cli = st.button("Añadir", key="btn_guardar_nuevo_carr_cli")
            if btn_add_carr_cli and nuevo_carr_cli:
                if nuevo_carr_cli not in st.session_state.carretilleros_extra:
                    st.session_state.carretilleros_extra.append(nuevo_carr_cli)
                actuales_cli = list(st.session_state.get("multi_carr_cli", []))
                if nuevo_carr_cli not in actuales_cli:
                    actuales_cli.append(nuevo_carr_cli)
                st.session_state["multi_carr_cli"] = actuales_cli
                st.session_state.modo_carr_cli = "Seleccionar existente"
                st.rerun()

        nuevo_modo_carr_cli = st.radio(
            "Modo Carretillero (Cliente)",
            ["Seleccionar existente", "➕ Añadir nuevo"],
            index=0 if st.session_state.modo_carr_cli == "Seleccionar existente" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key="radio_modo_carr_cli"
        )
        if nuevo_modo_carr_cli != st.session_state.modo_carr_cli:
            st.session_state.modo_carr_cli = nuevo_modo_carr_cli
            st.rerun()

        opcion_pallets_cli = st.selectbox(
            "Número de Pallets",
            ["33", "24", "21", "26", "50", "Otra cantidad"],
            key="opt_pallets_cli"
        )
        if opcion_pallets_cli == "Otra cantidad":
            num_pallets_cli = st.number_input("Especifica número de pallets", min_value=1, max_value=500, value=33, key="num_p_cli_otra")
        else:
            num_pallets_cli = int(opcion_pallets_cli)

    st.markdown("#### Horarios y Control")
    c_ph1, c_ph2 = st.columns(2)
    with c_ph1: ph_h = st.selectbox("Hora Picada", lista_horas, index=8, key="ph_h")
    with c_ph2: ph_m = st.selectbox("Minutos Picada", lista_minutos, index=0, key="ph_m")

    c_ci1, c_ci2 = st.columns(2)
    with c_ci1: ci_h = st.selectbox("Hora Comienzo", lista_horas, index=8, key="ci_cli_h")
    with c_ci2: ci_m = st.selectbox("Minutos Comienzo", lista_minutos, index=0, key="ci_cli_m")

    c_cf1, c_cf2 = st.columns(2)
    with c_cf1: cf_h = st.selectbox("Hora Fin", lista_horas, index=9, key="cf_cli_h")
    with c_cf2: cf_m = st.selectbox("Minutos Fin", lista_minutos, index=0, key="cf_cli_m")

    opcion_etiquetas = st.selectbox("¿Lleva etiquetas?", ["", "Sí", "No"], key="opt_etiquetas")
    incidencias_cli = st.text_area("Incidencias (opcional)", key="inc_cli")
    submitted_cli = st.button("Guardar Carga de Cliente")

    if submitted_cli:
        str_carrs_cli = ", ".join(carretilleros_cli_sel).strip()
        if not transporte: st.error("Introduce el número de transporte.")
        elif not str_carrs_cli: st.error("Selecciona al menos un carretillero.")
        else:
            try:
                t_picada, t_comienzo, t_fin = (ph_h * 60) + ph_m, (ci_h * 60) + ci_m, (cf_h * 60) + cf_m
                fila_cliente = [[
                    fecha_cliente.strftime("%Y-%m-%d"), transporte.strip().upper(),
                    f"{ph_h:02d}:{ph_m:02d}", f"{ci_h:02d}:{ci_m:02d}", f"{cf_h:02d}:{cf_m:02d}",
                    int(t_fin - t_comienzo), int(t_fin - t_picada), int(num_pallets_cli),
                    str_carrs_cli, opcion_etiquetas, calcular_turno(ci_h, ci_m), incidencias_cli.strip()
                ]]
                response = requests.post(WEB_APP_URL, json={"action": "update_cliente", "rows": fila_cliente})
                if response.status_code == 200:
                    st.success(f"✅ ¡Carga de cliente **{transporte.upper()}** guardada!")
                    st.balloons()

                    claves_cli = [
                        "f_cli", "num_transporte", "multi_carr_cli", "input_nuevo_carr_cli", "radio_modo_carr_cli",
                        "opt_pallets_cli", "num_p_cli_otra", "ph_h", "ph_m", "ci_cli_h", "ci_cli_m", "cf_cli_h", "cf_cli_m",
                        "opt_etiquetas", "inc_cli", "modo_carr_cli"
                    ]
                    for c in claves_cli:
                        if c in st.session_state: del st.session_state[c]

                    st.session_state.df_clientes = cargar_registros_clientes()
                    st.session_state.scroll_top = True
                    st.query_params["recarga"] = str(time.time())
                    time.sleep(0.5)
                    st.rerun()
            except Exception as e:
                st.error(f"❌ Error: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Cargas de Cliente)")
    if not st.session_state.df_clientes.empty:
        st.dataframe(st.session_state.df_clientes.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros de cliente.")


# ==============================================================================
# SECCIÓN 3: PRODUCCIÓN
# ==============================================================================
elif modo_app == "Producción":
    if icono_pallet_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_pallet_base64}' class='seccion-icono'> Nuevo registro de Producción</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📦 Nuevo registro de Producción")

    if "modo_carr_prod" not in st.session_state: st.session_state.modo_carr_prod = "Seleccionar existente"
    carretilleros_actuales = obtener_lista_carretilleros()

    col_p1, col_p2 = st.columns(2)
    with col_p1: fecha_prod = st.date_input("Fecha del Registro", value=fecha_hoy_local, key="f_prod")
    with col_p2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero</p>', unsafe_allow_html=True)
        if st.session_state.modo_carr_prod == "Seleccionar existente":
            carretillero_prod = st.selectbox("Carretillero (Prod)", carretilleros_actuales, label_visibility="collapsed", key="sel_carr_prod")
        else:
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1: nuevo_carr_prod = st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key="input_nuevo_carr_prod").strip()
            with col_nc2: btn_add_carr_prod = st.button("Añadir", key="btn_guardar_nuevo_carr_prod")
            if btn_add_carr_prod and nuevo_carr_prod:
                if nuevo_carr_prod not in st.session_state.carretilleros_extra: st.session_state.carretilleros_extra.append(nuevo_carr_prod)
                st.success(f"¡'{nuevo_carr_prod}' añadido!")
                st.session_state["sel_carr_prod"] = nuevo_carr_prod
                st.session_state.modo_carr_prod = "Seleccionar existente"
                st.rerun()
            carretillero_prod = nuevo_carr_prod if nuevo_carr_prod else (carretilleros_actuales[0] if carretilleros_actuales else "")

        nuevo_modo_carr_prod = st.radio("Modo Carretillero (Prod)", ["Seleccionar existente", "➕ Añadir nuevo"], index=0 if st.session_state.modo_carr_prod == "Seleccionar existente" else 1, horizontal=True, label_visibility="collapsed", key="radio_modo_carr_prod")
        if nuevo_modo_carr_prod != st.session_state.modo_carr_prod:
            st.session_state.modo_carr_prod = nuevo_modo_carr_prod
            st.rerun()

    turno_prod = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key="sel_turno_prod")

    st.markdown("#### Número de pallets")
    col_pal1, col_pal2 = st.columns(2)
    with col_pal1: pallets_maquilado = st.number_input("Pallets Maquilado", min_value=0, max_value=1000, value=0, key="num_p_maquilado")
    with col_pal2: pallets_chequeo = st.number_input("Pallets Chequeo", min_value=0, max_value=1000, value=0, key="num_p_chequeo")

    st.markdown("#### Tiempo Empleado")
    st.write("**Tiempo Maquilado:**")
    col_tm1, col_tm2 = st.columns(2)
    with col_tm1: tm_h = st.selectbox("Horas Maquilado", lista_horas_prod, index=0, key="tm_h")
    with col_tm2: tm_m = st.selectbox("Minutos Maquilado", lista_minutos, index=0, key="tm_m")

    st.write("**Tiempo Chequeo:**")
    col_tc1, col_tc2 = st.columns(2)
    with col_tc1: tc_h = st.selectbox("Horas Chequeo", lista_horas_prod, index=0, key="tc_h")
    with col_tc2: tc_m = st.selectbox("Minutos Chequeo", lista_minutos, index=0, key="tc_m")

    minutos_maquilado_totales = (tm_h * 60) + tm_m
    minutos_chequeo_totales = (tc_h * 60) + tc_m

    submitted_prod = st.button("Guardar Registro de Producción")

    if submitted_prod:
        try:
            fila_produccion = [[
                fecha_prod.strftime("%Y-%m-%d"),
                carretillero_prod,
                int(pallets_maquilado),
                int(pallets_chequeo),
                int(minutos_maquilado_totales),
                int(minutos_chequeo_totales),
                turno_prod
            ]]

            response = requests.post(WEB_APP_URL, json={"action": "update_produccion", "rows": fila_produccion})
            if response.status_code == 200:
                st.success("✅ ¡Registro de Producción guardado correctamente!")
                st.balloons()

                claves_prod = [
                    "f_prod", "sel_carr_prod", "input_nuevo_carr_prod", "radio_modo_carr_prod",
                    "sel_turno_prod", "num_p_maquilado", "num_p_chequeo", "tm_h", "tm_m", "tc_h", "tc_m", "modo_carr_prod"
                ]
                for c in claves_prod:
                    if c in st.session_state: del st.session_state[c]

                st.session_state.df_produccion = cargar_registros_produccion()
                st.session_state.scroll_top = True
                st.query_params["recarga"] = str(time.time())
                time.sleep(0.5)
                st.rerun()
            else:
                st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
        except Exception as e:
            st.error(f"❌ Error al procesar: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Producción)")
    if not st.session_state.df_produccion.empty:
        st.dataframe(st.session_state.df_produccion.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros en Producción.")


# ==============================================================================
# SECCIÓN 4: REUBICACIONES, COMPACTACIONES Y NCT'S
# ==============================================================================
elif modo_app == "Reubicaciones, Compactaciones y NCT's":
    if icono_carretilla_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_carretilla_base64}' class='seccion-icono'> Reubicaciones, Compactaciones y NCT's</h3>", unsafe_allow_html=True)
    else:
        st.subheader("🔄 Reubicaciones, Compactaciones y NCT's")

    carretilleros_actuales = obtener_lista_carretilleros()

    st.markdown("#### Datos Generales")
    col_gen1, col_gen2 = st.columns(2)
    with col_gen1: fecha_reub = st.date_input("Fecha del Registro", value=fecha_hoy_local, key="f_reub")
    with col_gen2: turno_reub = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key="sel_turno_reub")

    st.divider()

    activar_reub = st.checkbox("🔄 Registrar Reubicaciones", key="chk_reub")
    carrs_reub = []
    num_pallets_reub = 0

    if activar_reub:
        st.markdown("#### 1. Reubicaciones")
        col_r1, col_r2 = st.columns(2)
        with col_r1:
            carrs_reub = st.multiselect("Carretillero(s) Reubicaciones", carretilleros_actuales, placeholder="Selecciona uno o varios", key="multi_carr_reub")
        with col_r2:
            num_pallets_reub = st.number_input("Nº de Pallets", min_value=0, max_value=1000, value=0, key="num_p_reub")

    st.divider()

    activar_comp = st.checkbox("⚙️ Registrar Compactaciones", key="chk_comp")
    carrs_comp = []
    num_compactaciones = 0
    minutos_compact_totales = 0

    if activar_comp:
        st.markdown("#### 2. Compactaciones")
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            carrs_comp = st.multiselect("Carretillero(s) Compactaciones", carretilleros_actuales, placeholder="Selecciona uno o varios", key="multi_carr_comp")
        with col_c2:
            num_compactaciones = st.number_input("Nº de Compactaciones", min_value=0, max_value=1000, value=0, key="num_comp")

        st.write("**Tiempo en Operación (Compactaciones):**")
        col_tc_h, col_tc_m = st.columns(2)
        with col_tc_h: comp_h = st.selectbox("Horas (Compact.)", lista_horas_prod, index=0, key="comp_h")
        with col_tc_m: comp_m = st.selectbox("Minutos (Compact.)", lista_minutos_15, index=0, key="comp_m")
        minutos_compact_totales = (comp_h * 60) + comp_m

    st.divider()

    activar_nct = st.checkbox("📋 Registrar NCT's", key="chk_nct")
    datos_ncts = []

    if activar_nct:
        st.markdown("#### 3. NCT's")
        if "num_ncts" not in st.session_state: st.session_state.num_ncts = 1

        for i in range(st.session_state.num_ncts):
            if st.session_state.num_ncts > 1: st.markdown(f"**NCT #{i + 1}**")

            col_n1, col_n2, col_n3 = st.columns(3)
            with col_n1: pedido_nct = st.text_input("Nº de Pedido", placeholder="Ej: PED-1234", key=f"ped_nct_{i}")
            with col_n2: carr_nct = st.selectbox("Carretillero", [""] + carretilleros_actuales, key=f"carr_nct_{i}")
            with col_n3: cajas_nct = st.number_input("Nº de Cajas", min_value=0, max_value=5000, value=0, key=f"cajas_nct_{i}")

            col_nh, col_nm = st.columns(2)
            with col_nh: nct_h = st.selectbox("Horas Operación (NCT)", lista_horas_prod, index=0, key=f"nct_h_{i}")
            with col_nm: nct_m = st.selectbox("Minutos Operación (NCT)", lista_minutos_15, index=0, key=f"nct_m_{i}")

            minutos_nct_totales = (nct_h * 60) + nct_m
            datos_ncts.append({
                "pedido": pedido_nct.strip(),
                "carretillero": carr_nct,
                "cajas": int(cajas_nct),
                "tiempo": int(minutos_nct_totales)
            })

            if i < st.session_state.num_ncts - 1: st.markdown("---")

        col_btn_nct1, col_btn_nct2 = st.columns([0.4, 0.6])
        with col_btn_nct1:
            if st.button("➕ Añadir nueva NCT", key="btn_add_nct"):
                st.session_state.num_ncts += 1
                st.rerun()
        with col_btn_nct2:
            if st.session_state.num_ncts > 1:
                if st.button("➖ Quitar última NCT", key="btn_del_nct"):
                    st.session_state.num_ncts -= 1
                    st.rerun()

    with st.expander("➕ ¿Necesitas añadir un carretillero nuevo a la lista?"):
        col_ex1, col_ex2 = st.columns([0.75, 0.25])
        with col_ex1: nuevo_carr_general = st.text_input("Nombre del carretillero", placeholder="Ej: F. Gómez", key="input_nuevo_carr_gen").strip()
        with col_ex2:
            st.write("")
            btn_add_gen = st.button("Añadir", key="btn_guardar_nuevo_gen")
        if btn_add_gen and nuevo_carr_general:
            if nuevo_carr_general not in st.session_state.carretilleros_extra:
                st.session_state.carretilleros_extra.append(nuevo_carr_general)
                st.success(f"¡'{nuevo_carr_general}' añadido a los desplegables!")
                st.rerun()

    st.divider()
    submitted_reub = st.button("Guardar Registro (Reub, Comp y NCT's)")

    if submitted_reub:
        if not activar_reub and not activar_comp and not activar_nct:
            st.warning("⚠️ Marca al menos uno de los tres apartados antes de guardar.")
        else:
            try:
                str_carrs_reub = ", ".join(carrs_reub) if activar_reub else ""
                str_carrs_comp = ", ".join(carrs_comp) if activar_comp else ""
                fecha_str = fecha_reub.strftime("%Y-%m-%d")
                filas_a_enviar = []

                primera_nct = datos_ncts[0] if (activar_nct and datos_ncts) else {"pedido": "", "carretillero": "", "cajas": 0, "tiempo": 0}
                tiene_nct_0 = bool(primera_nct["pedido"] or primera_nct["carretillero"] or primera_nct["cajas"] > 0 or primera_nct["tiempo"] > 0)

                filas_a_enviar.append([
                    fecha_str,
                    turno_reub,
                    str_carrs_reub,
                    int(num_pallets_reub) if (activar_reub and num_pallets_reub > 0) else "",
                    str_carrs_comp,
                    int(num_compactaciones) if (activar_comp and num_compactaciones > 0) else "",
                    int(minutos_compact_totales) if (activar_comp and minutos_compact_totales > 0) else "",
                    primera_nct["carretillero"] if tiene_nct_0 else "",
                    primera_nct["pedido"] if tiene_nct_0 else "",
                    primera_nct["cajas"] if tiene_nct_0 else "",
                    primera_nct["tiempo"] if tiene_nct_0 else ""
                ])

                if activar_nct:
                    for extra_nct in datos_ncts[1:]:
                        if extra_nct["pedido"] or extra_nct["carretillero"] or extra_nct["cajas"] > 0 or extra_nct["tiempo"] > 0:
                            filas_a_enviar.append([
                                fecha_str, turno_reub, "", "", "", "", "",
                                extra_nct["carretillero"], extra_nct["pedido"], extra_nct["cajas"], extra_nct["tiempo"]
                            ])

                response = requests.post(WEB_APP_URL, json={"action": "update_reub", "rows": filas_a_enviar})
                if response.status_code == 200:
                    st.success("✅ ¡Registro guardado correctamente en Google Sheets!")
                    st.balloons()

                    claves_limpiar = [
                        "f_reub", "sel_turno_reub", "chk_reub", "multi_carr_reub", "num_p_reub",
                        "chk_comp", "multi_carr_comp", "num_comp", "comp_h", "comp_m", "chk_nct",
                        "input_nuevo_carr_gen"
                    ]
                    max_ncts = max(st.session_state.get("num_ncts", 1), 20)
                    for i in range(max_ncts):
                        claves_limpiar.extend([f"ped_nct_{i}", f"carr_nct_{i}", f"cajas_nct_{i}", f"nct_h_{i}", f"nct_m_{i}"])
                    st.session_state.num_ncts = 1

                    for c in claves_limpiar:
                        if c in st.session_state: del st.session_state[c]

                    st.session_state.df_reub = cargar_registros_reub()
                    st.session_state.scroll_top = True
                    st.query_params["recarga"] = str(time.time())
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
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
    if icono_cargas_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_cargas_base64}' class='seccion-icono'> Preparación Cargas</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📦 Preparación Cargas")

    carretilleros_actuales = obtener_lista_carretilleros()

    st.markdown("#### Datos Generales")
    col_g1, col_g2 = st.columns(2)
    with col_g1: fecha_prep = st.date_input("Fecha del Registro", value=fecha_hoy_local, key="f_prep_cargas")
    with col_g2: turno_prep = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key="turno_prep_cargas")

    st.divider()

    activar_prep_cli = st.checkbox("📦 Registrar Preparación Cargas Cliente", key="chk_prep_cli")
    carrs_cli_prep = []
    tiempo_prep_cli_totales = 0
    num_p_cli_prep = 0
    num_p_reenf = 0

    if activar_prep_cli:
        st.markdown("#### 1. Preparación Cargas Cliente")
        carrs_cli_prep = st.multiselect("Carretillero(s) - Cargas Cliente", carretilleros_actuales, placeholder="Selecciona uno o varios", key="multi_carr_prep_cli")

        col_tc_h, col_tc_m = st.columns(2)
        with col_tc_h: h_prep_cli = st.selectbox("Horas en Operación (Cargas Cliente)", lista_horas_prod, index=0, key="h_prep_cli")
        with col_tc_m: m_prep_cli = st.selectbox("Minutos en Operación (Cargas Cliente)", lista_minutos_15, index=0, key="m_prep_cli")
        tiempo_prep_cli_totales = (h_prep_cli * 60) + m_prep_cli

        num_p_cli_prep = st.number_input("Nº de Pallets (Cargas Cliente)", min_value=0, max_value=500, value=0, key="num_p_prep_cli_val")

        reenfardar = st.selectbox("¿Se reenfardan/reetiquetan pallets?", ["No", "Sí"], key="sel_reenfardar")
        if reenfardar == "Sí":
            num_p_reenf = st.number_input("Nº de pallets reenfardados/reetiquetados", min_value=1, max_value=500, value=1, key="num_p_reenf_val")

    st.divider()

    activar_prep_mail = st.checkbox("✉️ Registrar Preparación Mailing", key="chk_prep_mail")
    carrs_mail_prep = []
    tiempo_prep_mail_totales = 0
    num_p_mail_prep = 0

    if activar_prep_mail:
        st.markdown("#### 2. Preparación Mailing")
        carrs_mail_prep = st.multiselect("Carretillero(s) - Mailing", carretilleros_actuales, placeholder="Selecciona uno o varios", key="multi_carr_prep_mail")

        col_tm_h, col_tm_m = st.columns(2)
        with col_tm_h: h_prep_mail = st.selectbox("Horas en Operación (Mailing)", lista_horas_prod, index=0, key="h_prep_mail")
        with col_tm_m: m_prep_mail = st.selectbox("Minutos en Operación (Mailing)", lista_minutos_15, index=0, key="m_prep_mail")
        tiempo_prep_mail_totales = (h_prep_mail * 60) + m_prep_mail

        num_p_mail_prep = st.number_input("Nº de Pallets (Mailing)", min_value=0, max_value=500, value=0, key="num_p_prep_mail_val")

    st.divider()

    activar_prep_persan = st.checkbox("🏭 Registrar Preparación Persán", key="chk_prep_persan")
    carrs_persan_prep = []
    tiempo_prep_persan_totales = 0
    num_p_persan_prep = 0

    if activar_prep_persan:
        st.markdown("#### 3. Preparación Persán")
        carrs_persan_prep = st.multiselect("Carretillero(s) - Persán", carretilleros_actuales, placeholder="Selecciona uno o varios", key="multi_carr_prep_persan")

        col_tp_h, col_tp_m = st.columns(2)
        with col_tp_h: h_prep_persan = st.selectbox("Horas en Operación (Persán)", lista_horas_prod, index=0, key="h_prep_persan")
        with col_tp_m: m_prep_persan = st.selectbox("Minutos en Operación (Persán)", lista_minutos_15, index=0, key="m_prep_persan")
        tiempo_prep_persan_totales = (h_prep_persan * 60) + m_prep_persan

        num_p_persan_prep = st.number_input("Nº de Pallets (Persán)", min_value=0, max_value=500, value=0, key="num_p_prep_persan_val")

    st.divider()

    with st.expander("➕ ¿Necesitas añadir un carretillero nuevo a la lista?"):
        col_ex1, col_ex2 = st.columns([0.75, 0.25])
        with col_ex1: nuevo_carr_gen = st.text_input("Nombre del carretillero", placeholder="Ej: F. Gómez", key="inp_carr_prep_gen").strip()
        with col_ex2:
            st.write("")
            btn_add_gen = st.button("Añadir", key="btn_add_prep_gen")
        if btn_add_gen and nuevo_carr_gen:
            if nuevo_carr_gen not in st.session_state.carretilleros_extra:
                st.session_state.carretilleros_extra.append(nuevo_carr_gen)
                st.success(f"¡'{nuevo_carr_gen}' añadido a los desplegables!")
                st.rerun()

    submitted_prep_cargas = st.button("Guardar Registro de Preparación de Cargas")

    if submitted_prep_cargas:
        if not activar_prep_cli and not activar_prep_mail and not activar_prep_persan:
            st.warning("⚠️ Marca al menos uno de los tres apartados antes de guardar.")
        else:
            try:
                fila_prep = [[
                    fecha_prep.strftime("%Y-%m-%d"),
                    "", "", turno_prep,
                    int(num_p_cli_prep) if activar_prep_cli else "",
                    ", ".join(carrs_cli_prep) if activar_prep_cli else "",
                    int(tiempo_prep_cli_totales) if activar_prep_cli else "",
                    int(num_p_reenf) if (activar_prep_cli and num_p_reenf > 0) else "",
                    int(num_p_mail_prep) if activar_prep_mail else "",
                    ", ".join(carrs_mail_prep) if activar_prep_mail else "",
                    int(tiempo_prep_mail_totales) if activar_prep_mail else "",
                    int(num_p_persan_prep) if activar_prep_persan else "",
                    ", ".join(carrs_persan_prep) if activar_prep_persan else "",
                    int(tiempo_prep_persan_totales) if activar_prep_persan else ""
                ]]

                response = requests.post(WEB_APP_URL, json={"action": "update_prep_cargas", "rows": fila_prep})
                if response.status_code == 200:
                    st.success("✅ ¡Registro de Preparación de Cargas guardado correctamente!")
                    st.balloons()

                    claves_limpiar = [
                        "f_prep_cargas", "turno_prep_cargas",
                        "chk_prep_cli", "multi_carr_prep_cli", "h_prep_cli", "m_prep_cli", "num_p_prep_cli_val", "sel_reenfardar", "num_p_reenf_val",
                        "chk_prep_mail", "multi_carr_prep_mail", "h_prep_mail", "m_prep_mail", "num_p_prep_mail_val",
                        "chk_prep_persan", "multi_carr_prep_persan", "h_prep_persan", "m_prep_persan", "num_p_prep_persan_val",
                        "inp_carr_prep_gen"
                    ]
                    for c in claves_limpiar:
                        if c in st.session_state: del st.session_state[c]

                    st.session_state.df_prep_cargas = cargar_registros_prep_cargas()
                    st.session_state.scroll_top = True
                    st.query_params["recarga"] = str(time.time())
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
                st.error(f"❌ Error al procesar: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Preparación Cargas)")
    if not st.session_state.df_prep_cargas.empty:
        st.dataframe(st.session_state.df_prep_cargas.tail(5), use_container_width=True)
    else:
        st.info("Aún no hay registros en este apartado.")


# ==============================================================================
# SECCIÓN 6: ARCHIVOS DEL TURNO
# ==============================================================================
elif modo_app == "Archivos del Turno":
    if icono_turnos_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_turnos_base64}' class='seccion-icono'> Archivos del Turno</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📂 Archivos del Turno")

    reset_idx = st.session_state.reset_counter_archivos

    st.markdown("#### Datos Generales")
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        fecha_arch = st.date_input("Fecha del Registro", value=fecha_hoy_local, key="f_archivos_turno")
    with col_t2:
        turno_arch = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key="turno_archivos_turno")

    st.divider()

    # --- SUBAPARTADO 1: SUBIR EXCEL REUBICACIONES ---
    activar_subir_reub = st.checkbox("📊 Subir Excel Reubicaciones", key="chk_subir_reub")
    archivo_reub_subido = None
    if activar_subir_reub:
        st.markdown("#### 1. Excel de Reubicaciones")
        archivo_reub_subido = st.file_uploader(
            "Adjunta el archivo Excel de Reubicaciones (.xlsx, .xls)",
            type=["xlsx", "xls"],
            key=f"uploader_excel_reub_{reset_idx}"
        )

    st.divider()

    # --- SUBAPARTADO 2: SUBIR ARCHIVO COMPACTACIÓN/NCT'S ---
    activar_subir_comp = st.checkbox("📸 Subir Archivo Compactación/NCT's", key="chk_subir_comp")
    archivo_comp_subido = None
    if activar_subir_comp:
        st.markdown("#### 2. Foto Compactación / NCT's")
        archivo_comp_subido = st.file_uploader(
            "Adjunta la imagen de Compactación / NCT's (.jpg, .jpeg, .png, .webp)",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"uploader_foto_comp_{reset_idx}"
        )

    st.divider()
    submitted_archivos = st.button("Guardar Archivos del Turno")

    if submitted_archivos:
        if not activar_subir_reub and not activar_subir_comp:
            st.warning("⚠️ Marca al menos uno de los dos subapartados antes de guardar.")
        elif activar_subir_reub and archivo_reub_subido is None:
            st.error("Has marcado 'Subir Excel Reubicaciones', pero no has adjuntado ningún archivo.")
        elif activar_subir_comp and archivo_comp_subido is None:
            st.error("Has marcado 'Subir Archivo Compactación/NCT's', pero no has adjuntado ninguna foto.")
        else:
            try:
                with st.spinner("Subiendo archivos a Google Drive y registrando enlaces..."):
                    payload_archivos = {
                        "action": "update_archivos_turno",
                        "fecha": fecha_arch.strftime("%Y-%m-%d"),
                        "turno": turno_arch,
                        "archivo_reub": None,
                        "archivo_comp": None
                    }

                    if activar_subir_reub and archivo_reub_subido is not None:
                        bytes_reub = archivo_reub_subido.getvalue()
                        payload_archivos["archivo_reub"] = {
                            "name": archivo_reub_subido.name,
                            "mime": archivo_reub_subido.type or "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            "data": base64.b64encode(bytes_reub).decode("utf-8")
                        }

                    if activar_subir_comp and archivo_comp_subido is not None:
                        bytes_comp = archivo_comp_subido.getvalue()
                        payload_archivos["archivo_comp"] = {
                            "name": archivo_comp_subido.name,
                            "mime": archivo_comp_subido.type or "image/jpeg",
                            "data": base64.b64encode(bytes_comp).decode("utf-8")
                        }

                    response = requests.post(WEB_APP_URL, json=payload_archivos)
                    if response.status_code == 200:
                        res_json = response.json()
                        if res_json.get("status") == "success":
                            st.success("✅ ¡Archivos subidos a Google Drive y enlaces registrados en 'Archivos Turno'!")
                            st.balloons()

                            claves_arch = [
                                "f_archivos_turno", "turno_archivos_turno",
                                "chk_subir_reub", f"uploader_excel_reub_{reset_idx}",
                                "chk_subir_comp", f"uploader_foto_comp_{reset_idx}"
                            ]
                            for c in claves_arch:
                                if c in st.session_state:
                                    del st.session_state[c]
                            st.session_state.reset_counter_archivos += 1

                            st.session_state.df_archivos_turno = cargar_registros_archivos_turno()
                            st.session_state.scroll_top = True
                            st.query_params["recarga"] = str(time.time())
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error(f"❌ Error en Apps Script: {res_json.get('message')}")
                    else:
                        st.error(f"❌ Error de conexión con Google Sheets: {response.text}")
            except Exception as e:
                st.error(f"❌ Error al procesar los archivos: {e}")

    st.divider()
    st.subheader("📊 Últimos 5 Registros (Archivos Turno)")
    if not st.session_state.df_archivos_turno.empty:
        st.dataframe(
            st.session_state.df_archivos_turno.tail(5),
            use_container_width=True,
            column_config={
                "Archivo Reub.": st.column_config.LinkColumn("Archivo Reub.", display_text="Abrir Excel"),
                "Archivo Comp.": st.column_config.LinkColumn("Archivo Comp.", display_text="Abrir Foto")
            }
        )
    else:
        st.info("Aún no hay archivos registrados en este apartado.")