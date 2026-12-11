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

zona_espana = timezone(timedelta(hours=1))
fecha_hoy_local = datetime.now(zona_espana).date()

# --- PETICIONES HTTP ROBUSTAS CON TIMEOUT Y REINTENTOS ---
def post_apps_script(payload, max_reintentos=2, timeout_seg=25, usar_nocache=False):
    url = f"{WEB_APP_URL}?nocache={time.time()}" if usar_nocache else WEB_APP_URL
    ultimo_error = None
    for intento in range(1, max_reintentos + 2):
        try:
            resp = requests.post(url, json=payload, timeout=timeout_seg)
            if resp.status_code == 200:
                return resp
            ultimo_error = requests.HTTPError(f"HTTP {resp.status_code}: {resp.text[:200]}", response=resp)
        except requests.RequestException as exc:
            ultimo_error = exc

        if intento <= max_reintentos:
            time.sleep(0.8 * intento)

    raise ultimo_error

# --- FUNCIONES DE LECTURA ROBUSTAS CON CACHÉ ---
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

@st.cache_data(ttl=120, show_spinner=False)
def leer_hoja_cacheada(action_name, cols_esperadas, version_token=0):
    try:
        response = post_apps_script({"action": action_name}, max_reintentos=1, timeout_seg=20, usar_nocache=True)
        if response.status_code == 200:
            return procesar_filas_hoja(response.json().get("rows", []), cols_esperadas)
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

if "df_registros" not in st.session_state: st.session_state.df_registros = None
if "df_clientes" not in st.session_state: st.session_state.df_clientes = None
if "df_produccion" not in st.session_state: st.session_state.df_produccion = None
if "df_reub" not in st.session_state: st.session_state.df_reub = None
if "df_prep_cargas" not in st.session_state: st.session_state.df_prep_cargas = None
if "df_archivos_turno" not in st.session_state: st.session_state.df_archivos_turno = None

for _sec_key in [
    "reset_counter_lanz",
    "reset_counter_cli",
    "reset_counter_prod",
    "reset_counter_reub",
    "reset_counter_prep",
    "reset_counter_archivos",
]:
    if _sec_key not in st.session_state:
        st.session_state[_sec_key] = 0

if "guardando_registro" not in st.session_state:
    st.session_state.guardando_registro = False

def calcular_turno(hora, minuto):
    total_minutos = (hora * 60) + minuto
    if 360 <= total_minutos <= 835: return "Mañana"
    elif 840 <= total_minutos <= 1315: return "Tarde"
    else: return "Noche"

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
    anterior = st.session_state.get(clave_memoria)
    if anterior != valor_origen:
        st.session_state[clave_memoria] = valor_origen
        for dest in claves_destino:
            st.session_state[dest] = valor_origen

lista_horas = list(range(0, 24))
lista_minutos = list(range(0, 60, 5))
lista_horas_prod = list(range(0, 9))
lista_minutos_15 = [0, 15, 30, 45]

st.markdown("<div id='top-section'></div>", unsafe_allow_html=True)

if "carretilleros_extra" not in st.session_state: st.session_state.carretilleros_extra = []

def _normalizar_nombre_carr(nombre):
    return re.sub(r"\s+", " ", str(nombre or "").strip())

def _separar_carretilleros(valor):
    if not valor:
        return []
    vistos = []
    claves_vistas = set()
    for c in str(valor).split(","):
        nombre = _normalizar_nombre_carr(c)
        clave = nombre.lower()
        if nombre and clave not in claves_vistas:
            claves_vistas.add(clave)
            vistos.append(nombre)
    return vistos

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
        (st.session_state.get("df_reub"), ["Carretillero R.", "Carretillero C.", "Carretillero NCT"]),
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

# ==============================================================================
# FUNCIONES PARA REGISTRO DE HORAS Y PALLETS POR TURNO
# ==============================================================================
MESES_ES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
]

def _parsear_fecha_segura(fecha_val):
    if fecha_val is None:
        return None
    if isinstance(fecha_val, datetime):
        dt = fecha_val
        if dt.tzinfo is not None:
            dt = dt.astimezone(zona_espana)
        return dt.date()
    s = str(fecha_val).strip()
    if not s:
        return None

    if "T" in s or (" " in s and ":" in s):
        try:
            s_iso = s.replace("Z", "+00:00")
            dt = datetime.fromisoformat(s_iso)
            if dt.tzinfo is not None:
                dt = dt.astimezone(zona_espana)
            return dt.date()
        except Exception:
            pass

    parte_fecha = s.split(" ")[0].split("T")[0].strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(parte_fecha, fmt).date()
        except Exception:
            continue
    return None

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
    if valor is None or valor == "":
        return 0.0
    try:
        s = str(valor).replace(",", ".").strip()
        return float(s) if s else 0.0
    except Exception:
        return 0.0

def _extraer_mes_anio(fecha_val):
    dt = _parsear_fecha_segura(fecha_val)
    if not dt:
        return ""
    return f"{MESES_ES[dt.month - 1]} {dt.year}"

def _obtener_semana_registro(row):
    sem_col = str(row.get("Semana", "") or "").strip()
    if sem_col:
        return sem_col
    dt = _parsear_fecha_segura(row.get("Fecha Registro", ""))
    return str(dt.isocalendar().week) if dt else ""

def _obtener_dia_registro(row):
    dt = _parsear_fecha_segura(row.get("Fecha Registro", ""))
    return dt.strftime("%Y-%m-%d") if dt else ""

def _sumar_a_matriz(matriz, actividad, carretilleros, cantidad, dividir_entre_carrs=False):
    if cantidad <= 0 or not carretilleros:
        return
    parte = (cantidad / len(carretilleros)) if dividir_entre_carrs else cantidad
    for carr in carretilleros:
        matriz.setdefault(actividad, {})
        matriz[actividad][carr] = matriz[actividad].get(carr, 0.0) + parte

def _filtrar_df_periodo_turno(df, periodo_sel, turno_sel):
    if df is None or df.empty or "Fecha Registro" not in df.columns:
        return []
    filas_ok = []
    for idx, row in df.iterrows():
        f_val = row.get("Fecha Registro", "")
        if _extraer_mes_anio(f_val) != periodo_sel:
            continue
        t_str = str(row.get("Turno", "") or "").strip()
        if turno_sel != "Todos" and t_str.lower() != str(turno_sel).strip().lower():
            continue
        filas_ok.append((idx, row))
    return filas_ok

def _construir_tabla_pivote(actividades_orden, matriz, etiqueta_total, lista_base_carrs, decimales=2):
    todos_carrs = sorted(list(dict.fromkeys(
        list(lista_base_carrs) + [
            c for act_dict in matriz.values() for c in act_dict.keys()
        ]
    )), key=lambda x: x.lower())

    filas_df = []
    for act in actividades_orden:
        fila = {"Actividad": act}
        for c in todos_carrs:
            val = matriz.get(act, {}).get(c, 0.0)
            fila[c] = round(val, decimales) if decimales > 0 else int(round(val))
        filas_df.append(fila)

    df_res = pd.DataFrame(filas_df)
    if not df_res.empty and todos_carrs:
        df_res = df_res[["Actividad"] + todos_carrs]
        if decimales > 0:
            df_res[etiqueta_total] = df_res.drop(columns=["Actividad"]).sum(axis=1).round(decimales)
            fila_totales = {"Actividad": etiqueta_total}
            for col in df_res.columns:
                if col != "Actividad":
                    fila_totales[col] = round(df_res[col].sum(), decimales)
        else:
            df_res[etiqueta_total] = df_res.drop(columns=["Actividad"]).sum(axis=1).round().astype(int)
            fila_totales = {"Actividad": etiqueta_total}
            for col in df_res.columns:
                if col != "Actividad":
                    fila_totales[col] = int(round(df_res[col].sum()))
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
    actividades_horas = [
        "Muelles",
        "Producción",
        "Compactaciones",
        "NCT's",
        "Preparación Cargas"
    ]
    actividades_pallets = [
        "Muelles (Lanzaderas y Clientes)",
        "Producción",
        "Reubicaciones",
        "Preparación Cargas (Cliente, Mailing y Persán)"
    ]

    matriz_horas = {act: {} for act in actividades_horas}
    matriz_pallets = {act: {} for act in actividades_pallets}

    def pasa_sem_dia(row):
        if semana_sel != "Todas" and _obtener_semana_registro(row) != str(semana_sel).strip():
            return False
        if dia_sel != "Todos" and _obtener_dia_registro(row) != str(dia_sel).strip():
            return False
        return True

    # 1. Lanzaderas (Horas + Pallets divididos entre carretilleros de la operación)
    if filas_lanz:
        eventos_lanz = []
        for idx, row in filas_lanz:
            if not pasa_sem_dia(row):
                continue
            f_str = _obtener_dia_registro(row)
            t_str = str(row.get("Turno", "") or "").strip()
            mat = str(row.get("Matrícula", "") or "").strip().upper()
            op_norm = str(row.get("Operación", "") or "").strip().lower()
            h_ini = str(row.get("Hora Inicio", "") or "").strip()
            h_fin = str(row.get("Hora Fin", "") or "").strip()
            carrs = _separar_carretilleros(row.get("Carretillero", ""))
            pallets = _a_numero(row.get("Pallets", 0))

            _sumar_a_matriz(matriz_pallets, "Muelles (Lanzaderas y Clientes)", carrs, pallets, dividir_entre_carrs=True)

            min_ini = _hora_a_min_operativos(h_ini)
            min_fin = _hora_a_min_operativos(h_fin)
            if min_ini is not None and min_fin is not None and min_fin < min_ini:
                min_fin += 24 * 60
            eventos_lanz.append({
                "orden_orig": idx,
                "fecha": f_str,
                "turno": t_str,
                "matricula": mat,
                "op_norm": op_norm,
                "min_ini": min_ini,
                "min_fin": min_fin,
                "carrs": carrs
            })

        grupos = {}
        for ev in eventos_lanz:
            clave = (ev["fecha"], ev["turno"], ev["matricula"])
            grupos.setdefault(clave, []).append(ev)

        for _, lista_ev in grupos.items():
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

    # 2. Clientes (Horas + Pallets divididos entre carretilleros)
    for _, row in filas_cli:
        if not pasa_sem_dia(row):
            continue
        carrs = _separar_carretilleros(row.get("Carretillero", ""))
        pallets_cli = _a_numero(row.get("Pallets", 0))
        _sumar_a_matriz(matriz_pallets, "Muelles (Lanzaderas y Clientes)", carrs, pallets_cli, dividir_entre_carrs=True)

        m_ini = _hora_a_min_operativos(row.get("H. Picada", ""))
        m_fin = _hora_a_min_operativos(row.get("Hora Fin", ""))
        if m_ini is not None and m_fin is not None:
            if m_fin < m_ini:
                m_fin += 24 * 60
            dur_horas = max(0, m_fin - m_ini) / 60.0
            _sumar_a_matriz(matriz_horas, "Muelles", carrs, dur_horas, dividir_entre_carrs=False)

    # 3. Producción unificada (Pallets Producción + Tiempo Producción)
    for _, row in filas_prod:
        if not pasa_sem_dia(row):
            continue
        carrs = _separar_carretilleros(row.get("Carretillero", ""))
        t_prod = _a_numero(row.get("Tiempo Producción", 0))
        _sumar_a_matriz(matriz_horas, "Producción", carrs, t_prod / 60.0, dividir_entre_carrs=False)

        p_prod = _a_numero(row.get("Pallets Producción", 0))
        _sumar_a_matriz(matriz_pallets, "Producción", carrs, p_prod, dividir_entre_carrs=True)

    # 4. Reubicaciones, Compactaciones y NCT's
    for _, row in filas_reub:
        if not pasa_sem_dia(row):
            continue
        carrs_reub = _separar_carretilleros(row.get("Carretillero R.", ""))
        p_reub = _a_numero(row.get("Nº Pallets Reub.", 0))
        _sumar_a_matriz(matriz_pallets, "Reubicaciones", carrs_reub, p_reub, dividir_entre_carrs=True)

        t_comp = _a_numero(row.get("Tiempo Compact", 0))
        carrs_comp = _separar_carretilleros(row.get("Carretillero C.", ""))
        _sumar_a_matriz(matriz_horas, "Compactaciones", carrs_comp, t_comp / 60.0, dividir_entre_carrs=False)

        t_nct = _a_numero(row.get("Tiempo NCT", 0))
        carrs_nct = _separar_carretilleros(row.get("Carretillero NCT", ""))
        _sumar_a_matriz(matriz_horas, "NCT's", carrs_nct, t_nct / 60.0, dividir_entre_carrs=False)

    # 5. Preparación Cargas (Horas + Pallets de Cliente, Mailing y Persán divididos entre carretilleros)
    for _, row in filas_prep:
        if not pasa_sem_dia(row):
            continue
        carrs_cli_p = _separar_carretilleros(row.get("Carre Cliente", ""))
        t_p_cli = _a_numero(row.get("Tiempo Prep. Clien", 0))
        p_p_cli = _a_numero(row.get("Nº Pts Cliente", 0))
        _sumar_a_matriz(matriz_horas, "Preparación Cargas", carrs_cli_p, t_p_cli / 60.0, dividir_entre_carrs=False)
        _sumar_a_matriz(matriz_pallets, "Preparación Cargas (Cliente, Mailing y Persán)", carrs_cli_p, p_p_cli, dividir_entre_carrs=True)

        carrs_mail_p = _separar_carretilleros(row.get("Carre Mailing", ""))
        t_p_mail = _a_numero(row.get("Tiempo Prep. Mail", 0))
        p_p_mail = _a_numero(row.get("Nº Pts Mail", 0))
        _sumar_a_matriz(matriz_horas, "Preparación Cargas", carrs_mail_p, t_p_mail / 60.0, dividir_entre_carrs=False)
        _sumar_a_matriz(matriz_pallets, "Preparación Cargas (Cliente, Mailing y Persán)", carrs_mail_p, p_p_mail, dividir_entre_carrs=True)

        carrs_pers_p = _separar_carretilleros(row.get("Carre Persán", ""))
        t_p_pers = _a_numero(row.get("Tiempo Prep. Persán", 0))
        p_p_pers = _a_numero(row.get("Nº Pts Persán", 0))
        _sumar_a_matriz(matriz_horas, "Preparación Cargas", carrs_pers_p, t_p_pers / 60.0, dividir_entre_carrs=False)
        _sumar_a_matriz(matriz_pallets, "Preparación Cargas (Cliente, Mailing y Persán)", carrs_pers_p, p_p_pers, dividir_entre_carrs=True)

    df_horas = _construir_tabla_pivote(actividades_horas, matriz_horas, "Total Horas", lista_base_carrs, decimales=2)
    df_pallets = _construir_tabla_pivote(actividades_pallets, matriz_pallets, "Total Pallets", lista_base_carrs, decimales=2)
    return df_horas, df_pallets

# --- NAVEGACIÓN PRINCIPAL ---
SECCIONES_OPERATIVAS = [
    "Control Lanzaderas",
    "Cargas de Cliente",
    "Producción",
    "Reubicaciones, Compactaciones y NCT's",
    "Preparación Cargas",
    "Archivos del Turno"
]

SECCIONES_PRIVADAS = [
    "Registro de Horas",
    "Hoja de Registros"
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
    if st.session_state.modo_app in SECCIONES_PRIVADAS:
        st.session_state.acceso_horas_ok = False
        st.session_state.expira_horas_en = None
        st.session_state.acceso_hoja_ok = False
        st.session_state.expira_hoja_en = None
    st.session_state.modo_app = seccion_op_elegida
    st.session_state.privada_select_version += 1
    st.rerun()

st.sidebar.divider()
st.sidebar.markdown("<p style='font-size: 13px; font-weight: 700; color: #555555; margin-bottom: 4px;'>Área privada</p>", unsafe_allow_html=True)

opciones_privadas_ui = ["— Seleccionar —"] + SECCIONES_PRIVADAS
idx_priv = opciones_privadas_ui.index(st.session_state.modo_app) if st.session_state.modo_app in SECCIONES_PRIVADAS else 0
clave_priv_select = f"nav_privada_select_{st.session_state.privada_select_version}"
priv_elegida = st.sidebar.selectbox(
    "Área privada",
    opciones_privadas_ui,
    index=idx_priv,
    label_visibility="collapsed",
    key=clave_priv_select
)

if priv_elegida in SECCIONES_PRIVADAS and st.session_state.modo_app != priv_elegida:
    st.session_state.modo_app = priv_elegida
    st.rerun()
elif priv_elegida == "— Seleccionar —" and st.session_state.modo_app in SECCIONES_PRIVADAS:
    st.session_state.acceso_horas_ok = False
    st.session_state.expira_horas_en = None
    st.session_state.acceso_hoja_ok = False
    st.session_state.expira_hoja_en = None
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
    with col_f1: fecha_registro = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_lanz_{r_lanz}")
    with col_f2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero(s)</p>', unsafe_allow_html=True)
        clave_multi_lanz = f"multi_carretilleros_lanz_{r_lanz}"
        clave_pendiente_lanz = f"pendiente_carr_lanz_{r_lanz}"

        if clave_pendiente_lanz in st.session_state:
            actuales_previos = list(st.session_state.get(clave_multi_lanz, []))
            for c_nuevo in st.session_state.pop(clave_pendiente_lanz):
                if c_nuevo not in actuales_previos:
                    actuales_previos.append(c_nuevo)
            st.session_state[clave_multi_lanz] = actuales_previos

        carretilleros_lanz_sel = st.multiselect(
            "Carretillero(s)",
            carretilleros_actuales,
            placeholder="Selecciona uno o varios",
            label_visibility="collapsed",
            key=clave_multi_lanz
        )
        if st.session_state.modo_carr_lanz == "➕ Añadir nuevo":
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1: nuevo_carr = _normalizar_nombre_carr(st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key=f"input_nuevo_carr_lanz_{r_lanz}"))
            with col_nc2: btn_add_carr = st.button("Añadir", key=f"btn_guardar_nuevo_carr_lanz_{r_lanz}")
            if btn_add_carr and nuevo_carr:
                if nuevo_carr not in st.session_state.carretilleros_extra:
                    st.session_state.carretilleros_extra.append(nuevo_carr)
                st.session_state[clave_pendiente_lanz] = [nuevo_carr]
                st.session_state.modo_carr_lanz = "Seleccionar existente"
                st.rerun()

        nuevo_modo_carr = st.radio(
            "Modo Carretillero",
            ["Seleccionar existente", "➕ Añadir nuevo"],
            index=0 if st.session_state.modo_carr_lanz == "Seleccionar existente" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key=f"radio_modo_carr_lanz_{r_lanz}"
        )
        if nuevo_modo_carr != st.session_state.modo_carr_lanz:
            st.session_state.modo_carr_lanz = nuevo_modo_carr
            st.rerun()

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
        with col_d1: albaran_descarga = st.text_input("Nº de Albarán (Descarga)", key=f"alb_desc_{r_lanz}")
        with col_d2:
            opcion_pallets_d = st.selectbox("Pallets Descargados", ["33", "26", "Otra cantidad"], key=f"opt_p_desc_{r_lanz}")
            pallets_descarga = st.number_input("Especifica cantidad", min_value=1, max_value=200, value=33, key=f"p_desc_otro_{r_lanz}") if opcion_pallets_d == "Otra cantidad" else int(opcion_pallets_d)

        clave_dl_h = f"dl_h_{r_lanz}"
        clave_di_h = f"di_h_{r_lanz}"
        clave_df_h = f"df_h_{r_lanz}"
        if clave_dl_h not in st.session_state: st.session_state[clave_dl_h] = 8
        if clave_di_h not in st.session_state: st.session_state[clave_di_h] = 8
        if clave_df_h not in st.session_state: st.session_state[clave_df_h] = 9

        heredar_hora(
            st.session_state[clave_dl_h],
            [clave_di_h, clave_df_h],
            f"prev_dl_h_{r_lanz}"
        )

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
        with col_tc1: tipo_lanzadera = st.selectbox("Tipo de Referencia", ["P (Lanzadera)", "M (Lanzadera)", "Albarán Personalizado"], key=f"tipo_lanz_{r_lanz}")

        str_fecha_ddmmaa = fecha_registro.strftime("%d%m%y")
        clave_alb_lanz = f"input_albaran_lanz_{r_lanz}"
        if tipo_lanzadera in ["P (Lanzadera)", "M (Lanzadera)"]:
            letra_prefijo = "P" if tipo_lanzadera.startswith("P") else "M"
            siguiente_num = 1
            if not st.session_state.df_registros.empty and "Albarán" in st.session_state.df_registros.columns:
                prefijo_buscado = f"{letra_prefijo}{str_fecha_ddmmaa}-".upper()
                siguiente_num = sum(1 for alb in st.session_state.df_registros["Albarán"] if str(alb).strip().upper().startswith(prefijo_buscado)) + 1
            st.session_state[clave_alb_lanz] = f"{letra_prefijo}{str_fecha_ddmmaa}-{siguiente_num}"
            with col_tc2: albaran_carga = st.text_input("Nº Albarán", key=clave_alb_lanz)
        else:
            with col_tc2: albaran_carga = st.text_input("Nº Albarán", placeholder="Ej: ALB-12345", key=f"input_albaran_custom_{r_lanz}")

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

            heredar_hora(
                st.session_state[clave_cl_h],
                [clave_ci_h, clave_cf_h],
                f"prev_cl_h_{r_lanz}"
            )

            cl_lh, cl_lm = st.columns(2)
            with cl_lh: c_llegada_h = st.selectbox("Hora Llegada (Carga)", lista_horas, key=clave_cl_h)
            with cl_lm: c_llegada_m = st.selectbox("Minutos Llegada (Carga)", lista_minutos, index=0, key=f"cl_m_{r_lanz}")

        heredar_hora(
            st.session_state[clave_ci_h],
            [clave_cf_h],
            f"prev_ci_h_{r_lanz}"
        )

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
                    st.success(f"✅ ¡Guardado en Google Sheets para **{matricula.upper()}**!")
                    st.balloons()

                    st.session_state.modo_mat = "Seleccionar existente"
                    st.session_state.modo_carr_lanz = "Seleccionar existente"
                    st.session_state.reset_counter_lanz += 1

                    st.session_state.df_registros = cargar_registros_lanzaderas(forzar_refresco=True)
                    st.session_state.scroll_top = True
                    st.session_state.guardando_registro = False
                    st.rerun()
                else:
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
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

    if "modo_carr_cli" not in st.session_state: st.session_state.modo_carr_cli = "Seleccionar existente"
    carretilleros_actuales = obtener_lista_carretilleros()

    col_c1, col_c2 = st.columns(2)
    with col_c1:
        fecha_cliente = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_cli_{r_cli}")
        transporte = st.text_input("Número de Transporte", placeholder="Ej: TR-98765", key=f"num_transporte_{r_cli}")

    with col_c2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero(s)</p>', unsafe_allow_html=True)
        clave_multi_cli = f"multi_carr_cli_{r_cli}"
        clave_pendiente_cli = f"pendiente_carr_cli_{r_cli}"

        if clave_pendiente_cli in st.session_state:
            actuales_cli_previos = list(st.session_state.get(clave_multi_cli, []))
            for c_nuevo in st.session_state.pop(clave_pendiente_cli):
                if c_nuevo not in actuales_cli_previos:
                    actuales_cli_previos.append(c_nuevo)
            st.session_state[clave_multi_cli] = actuales_cli_previos

        carretilleros_cli_sel = st.multiselect(
            "Carretillero(s) (Cliente)",
            carretilleros_actuales,
            placeholder="Selecciona uno o varios",
            label_visibility="collapsed",
            key=clave_multi_cli
        )
        if st.session_state.modo_carr_cli == "➕ Añadir nuevo":
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1: nuevo_carr_cli = _normalizar_nombre_carr(st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key=f"input_nuevo_carr_cli_{r_cli}"))
            with col_nc2: btn_add_carr_cli = st.button("Añadir", key=f"btn_guardar_nuevo_carr_cli_{r_cli}")
            if btn_add_carr_cli and nuevo_carr_cli:
                if nuevo_carr_cli not in st.session_state.carretilleros_extra:
                    st.session_state.carretilleros_extra.append(nuevo_carr_cli)
                st.session_state[clave_pendiente_cli] = [nuevo_carr_cli]
                st.session_state.modo_carr_cli = "Seleccionar existente"
                st.rerun()

        nuevo_modo_carr_cli = st.radio(
            "Modo Carretillero (Cliente)",
            ["Seleccionar existente", "➕ Añadir nuevo"],
            index=0 if st.session_state.modo_carr_cli == "Seleccionar existente" else 1,
            horizontal=True,
            label_visibility="collapsed",
            key=f"radio_modo_carr_cli_{r_cli}"
        )
        if nuevo_modo_carr_cli != st.session_state.modo_carr_cli:
            st.session_state.modo_carr_cli = nuevo_modo_carr_cli
            st.rerun()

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

    heredar_hora(
        st.session_state[clave_ph_h],
        [clave_ci_cli_h, clave_cf_cli_h],
        f"prev_ph_h_{r_cli}"
    )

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
                    st.success(f"✅ ¡Carga de cliente **{transporte.upper()}** guardada!")
                    st.balloons()

                    st.session_state.modo_carr_cli = "Seleccionar existente"
                    st.session_state.reset_counter_cli += 1

                    st.session_state.df_clientes = cargar_registros_clientes(forzar_refresco=True)
                    st.session_state.scroll_top = True
                    st.session_state.guardando_registro = False
                    st.rerun()
                else:
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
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

    if "modo_carr_prod" not in st.session_state: st.session_state.modo_carr_prod = "Seleccionar existente"
    carretilleros_actuales = obtener_lista_carretilleros()
    clave_sel_prod = f"sel_carr_prod_{r_prod}"

    col_p1, col_p2 = st.columns(2)
    with col_p1: fecha_prod = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_prod_{r_prod}")
    with col_p2:
        st.markdown('<p style="font-size: 14px; font-weight: 600; margin-bottom: 6px; color: inherit;">Carretillero</p>', unsafe_allow_html=True)
        if st.session_state.modo_carr_prod == "Seleccionar existente":
            carretillero_prod = st.selectbox("Carretillero (Prod)", carretilleros_actuales, label_visibility="collapsed", key=clave_sel_prod)
        else:
            col_nc1, col_nc2 = st.columns([0.75, 0.25])
            with col_nc1: nuevo_carr_prod = _normalizar_nombre_carr(st.text_input("Nombre", placeholder="Ej: J. Pérez", label_visibility="collapsed", key=f"input_nuevo_carr_prod_{r_prod}"))
            with col_nc2: btn_add_carr_prod = st.button("Añadir", key=f"btn_guardar_nuevo_carr_prod_{r_prod}")
            if btn_add_carr_prod and nuevo_carr_prod:
                if nuevo_carr_prod not in st.session_state.carretilleros_extra:
                    st.session_state.carretilleros_extra.append(nuevo_carr_prod)
                st.success(f"¡'{nuevo_carr_prod}' añadido!")
                st.session_state[clave_sel_prod] = nuevo_carr_prod
                st.session_state.modo_carr_prod = "Seleccionar existente"
                st.rerun()
            carretillero_prod = nuevo_carr_prod if nuevo_carr_prod else (carretilleros_actuales[0] if carretilleros_actuales else "")

        nuevo_modo_carr_prod = st.radio("Modo Carretillero (Prod)", ["Seleccionar existente", "➕ Añadir nuevo"], index=0 if st.session_state.modo_carr_prod == "Seleccionar existente" else 1, horizontal=True, label_visibility="collapsed", key=f"radio_modo_carr_prod_{r_prod}")
        if nuevo_modo_carr_prod != st.session_state.modo_carr_prod:
            st.session_state.modo_carr_prod = nuevo_modo_carr_prod
            st.rerun()

    turno_prod = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key=f"sel_turno_prod_{r_prod}")

    st.markdown("#### Pallets Producción")
    pallets_produccion = st.number_input("Pallets Producción", min_value=0, max_value=1000, value=0, key=f"num_p_produccion_{r_prod}")

    st.markdown("#### Tiempo Producción")
    col_tp1, col_tp2 = st.columns(2)
    with col_tp1: tp_h = st.selectbox("Horas Producción", lista_horas_prod, index=0, key=f"tp_h_{r_prod}")
    with col_tp2: tp_m = st.selectbox("Minutos Producción", lista_minutos, index=0, key=f"tp_m_{r_prod}")

    minutos_produccion_totales = (tp_h * 60) + tp_m

    submitted_prod = st.button("Guardar Registro de Producción", disabled=st.session_state.guardando_registro, key=f"btn_sub_prod_{r_prod}")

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
                    st.success("✅ ¡Registro de Producción guardado correctamente!")
                    st.balloons()

                    st.session_state.modo_carr_prod = "Seleccionar existente"
                    st.session_state.reset_counter_prod += 1

                    st.session_state.df_produccion = cargar_registros_produccion(forzar_refresco=True)
                    st.session_state.scroll_top = True
                    st.session_state.guardando_registro = False
                    st.rerun()
                else:
                    st.session_state.guardando_registro = False
                    st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
            except Exception as e:
                st.session_state.guardando_registro = False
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
    with col_gen1: fecha_reub = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_reub_{r_reub}")
    with col_gen2: turno_reub = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key=f"sel_turno_reub_{r_reub}")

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
        if "num_ncts" not in st.session_state: st.session_state.num_ncts = 1

        for i in range(st.session_state.num_ncts):
            if st.session_state.num_ncts > 1: st.markdown(f"**NCT #{i + 1}**")

            col_n1, col_n2, col_n3 = st.columns(3)
            with col_n1: pedido_nct = st.text_input("Nº de Pedido", placeholder="Ej: PED-1234", key=f"ped_nct_{r_reub}_{i}")
            with col_n2: carr_nct = st.selectbox("Carretillero", [""] + carretilleros_actuales, key=f"carr_nct_{r_reub}_{i}")
            with col_n3: cajas_nct = st.number_input("Nº de Cajas", min_value=0, max_value=5000, value=0, key=f"cajas_nct_{r_reub}_{i}")

            col_nh, col_nm = st.columns(2)
            with col_nh: nct_h = st.selectbox("Horas Operación (NCT)", lista_horas_prod, index=0, key=f"nct_h_{r_reub}_{i}")
            with col_nm: nct_m = st.selectbox("Minutos Operación (NCT)", lista_minutos_15, index=0, key=f"nct_m_{r_reub}_{i}")

            minutos_nct_totales = (nct_h * 60) + nct_m
            datos_ncts.append({
                "indice": i + 1,
                "pedido": pedido_nct.strip(),
                "carretillero": _normalizar_nombre_carr(carr_nct),
                "cajas": int(cajas_nct),
                "tiempo": int(minutos_nct_totales)
            })

            if i < st.session_state.num_ncts - 1: st.markdown("---")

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

    with st.expander("➕ ¿Necesitas añadir un carretillero nuevo a la lista?"):
        col_ex1, col_ex2 = st.columns([0.75, 0.25])
        with col_ex1: nuevo_carr_general = _normalizar_nombre_carr(st.text_input("Nombre del carretillero", placeholder="Ej: F. Gómez", key=f"input_nuevo_carr_gen_{r_reub}"))
        with col_ex2:
            st.write("")
            btn_add_gen = st.button("Añadir", key=f"btn_guardar_nuevo_gen_{r_reub}")
        if btn_add_gen and nuevo_carr_general:
            if nuevo_carr_general not in st.session_state.carretilleros_extra:
                st.session_state.carretilleros_extra.append(nuevo_carr_general)
                st.success(f"¡'{nuevo_carr_general}' añadido a los desplegables!")
                st.rerun()

    st.divider()
    submitted_reub = st.button("Guardar Registro (Reub, Comp y NCT's)", disabled=st.session_state.guardando_registro, key=f"btn_sub_reub_{r_reub}")

    if submitted_reub:
        if not activar_reub and not activar_comp and not activar_nct:
            st.warning("⚠️ Marca al menos uno de los tres apartados antes de guardar.")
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

            if errores_reub:
                for err in errores_reub:
                    st.error(f"❌ {err}")
            elif not activar_reub and not comp_tiene_datos and not ncts_validas:
                st.warning("⚠️ Has marcado uno o más apartados pero no se han rellenado datos ni cantidades mayores que 0; no se enviará nada a Google Sheets.")
            else:
                st.session_state.guardando_registro = True
                try:
                    str_carrs_reub = ", ".join(_separar_carretilleros(carrs_reub)) if activar_reub else ""
                    str_carrs_comp = ", ".join(_separar_carretilleros(carrs_comp)) if comp_tiene_datos else ""
                    fecha_str = fecha_reub.strftime("%Y-%m-%d")
                    filas_a_enviar = []

                    primera_nct = ncts_validas[0] if ncts_validas else None

                    filas_a_enviar.append([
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
                    ])

                    for extra_nct in ncts_validas[1:]:
                        filas_a_enviar.append([
                            fecha_str, turno_reub, "", "", "", "", "",
                            extra_nct["carretillero"], extra_nct["pedido"], extra_nct["cajas"], extra_nct["tiempo"]
                        ])

                    response = post_apps_script({"action": "update_reub", "rows": filas_a_enviar})
                    if response.status_code == 200:
                        st.success("✅ ¡Registro guardado correctamente en Google Sheets!")
                        st.balloons()

                        st.session_state.num_ncts = 1
                        st.session_state.reset_counter_reub += 1

                        st.session_state.df_reub = cargar_registros_reub(forzar_refresco=True)
                        st.session_state.scroll_top = True
                        st.session_state.guardando_registro = False
                        st.rerun()
                    else:
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
                except Exception as e:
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
    with col_g1: fecha_prep = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_prep_cargas_{r_prep}")
    with col_g2: turno_prep = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key=f"turno_prep_cargas_{r_prep}")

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

    with st.expander("➕ ¿Necesitas añadir un carretillero nuevo a la lista?"):
        col_ex1, col_ex2 = st.columns([0.75, 0.25])
        with col_ex1: nuevo_carr_gen = _normalizar_nombre_carr(st.text_input("Nombre del carretillero", placeholder="Ej: F. Gómez", key=f"inp_carr_prep_gen_{r_prep}"))
        with col_ex2:
            st.write("")
            btn_add_gen = st.button("Añadir", key=f"btn_add_prep_gen_{r_prep}")
        if btn_add_gen and nuevo_carr_gen:
            if nuevo_carr_gen not in st.session_state.carretilleros_extra:
                st.session_state.carretilleros_extra.append(nuevo_carr_gen)
                st.success(f"¡'{nuevo_carr_gen}' añadido a los desplegables!")
                st.rerun()

    submitted_prep_cargas = st.button("Guardar Registro de Preparación de Cargas", disabled=st.session_state.guardando_registro, key=f"btn_sub_prep_{r_prep}")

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
                        st.success("✅ ¡Registro de Preparación de Cargas guardado correctamente!")
                        st.balloons()

                        st.session_state.reset_counter_prep += 1

                        st.session_state.df_prep_cargas = cargar_registros_prep_cargas(forzar_refresco=True)
                        st.session_state.scroll_top = True
                        st.session_state.guardando_registro = False
                        st.rerun()
                    else:
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error al conectar con Google Sheets: {response.text}")
                except Exception as e:
                    st.session_state.guardando_registro = False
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
    if st.session_state.df_archivos_turno is None:
        with st.spinner("Cargando registros de Archivos del Turno..."):
            st.session_state.df_archivos_turno = cargar_registros_archivos_turno()

    if icono_turnos_base64:
        st.markdown(f"<h3 style='display: flex; align-items: center;'><img src='data:image/png;base64,{icono_turnos_base64}' class='seccion-icono'> Archivos del Turno</h3>", unsafe_allow_html=True)
    else:
        st.subheader("📂 Archivos del Turno")

    reset_idx = st.session_state.reset_counter_archivos

    st.markdown("#### Datos Generales")
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        fecha_arch = st.date_input("Fecha del Registro", value=fecha_hoy_local, key=f"f_archivos_turno_{reset_idx}")
    with col_t2:
        turno_arch = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key=f"turno_archivos_turno_{reset_idx}")

    st.divider()

    activar_subir_reub = st.checkbox("📊 Subir Excel Reubicaciones", key=f"chk_subir_reub_{reset_idx}")
    archivo_reub_subido = None
    if activar_subir_reub:
        st.markdown("#### 1. Excel de Reubicaciones")
        archivo_reub_subido = st.file_uploader(
            "Adjunta el archivo Excel de Reubicaciones (.xlsx, .xls)",
            type=["xlsx", "xls"],
            key=f"uploader_excel_reub_{reset_idx}"
        )

    st.divider()

    activar_subir_comp = st.checkbox("📸 Subir Archivo Compactación/NCT's", key=f"chk_subir_comp_{reset_idx}")
    archivo_comp_subido = None
    if activar_subir_comp:
        st.markdown("#### 2. Foto Compactación / NCT's")
        archivo_comp_subido = st.file_uploader(
            "Adjunta la imagen de Compactación / NCT's (.jpg, .jpeg, .png, .webp)",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"uploader_foto_comp_{reset_idx}"
        )

    st.divider()
    submitted_archivos = st.button("Guardar Archivos del Turno", disabled=st.session_state.guardando_registro, key=f"btn_sub_arch_{reset_idx}")

    if submitted_archivos:
        if not activar_subir_reub and not activar_subir_comp:
            st.warning("⚠️ Marca al menos uno de los dos subapartados antes de guardar.")
        elif activar_subir_reub and archivo_reub_subido is None:
            st.error("❌ No se ha adjuntado ningún archivo para 'Subir Excel Reubicaciones'.")
        elif activar_subir_comp and archivo_comp_subido is None:
            st.error("❌ No se ha adjuntado ninguna foto para 'Subir Archivo Compactación/NCT's'.")
        else:
            st.session_state.guardando_registro = True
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

                    response = post_apps_script(payload_archivos, timeout_seg=40)
                    if response.status_code == 200:
                        res_json = response.json()
                        if res_json.get("status") == "success":
                            st.success("✅ ¡Archivos subidos a Google Drive y enlaces registrados en 'Archivos Turno'!")
                            st.balloons()

                            st.session_state.reset_counter_archivos += 1

                            st.session_state.df_archivos_turno = cargar_registros_archivos_turno(forzar_refresco=True)
                            st.session_state.scroll_top = True
                            st.session_state.guardando_registro = False
                            st.rerun()
                        else:
                            st.session_state.guardando_registro = False
                            st.error(f"❌ Error en Apps Script: {res_json.get('message')}")
                    else:
                        st.session_state.guardando_registro = False
                        st.error(f"❌ Error de conexión con Google Sheets: {response.text}")
            except Exception as e:
                st.session_state.guardando_registro = False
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


# ==============================================================================
# SECCIÓN PRIVADA 1: REGISTRO DE HORAS Y PALLETS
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

        periodos_set = set()
        for df_tmp in dfs_fuente:
            if df_tmp is not None and not df_tmp.empty and "Fecha Registro" in df_tmp.columns:
                for f_val in df_tmp["Fecha Registro"].dropna():
                    p = _extraer_mes_anio(f_val)
                    if p:
                        periodos_set.add(p)

        periodo_actual_defecto = f"{MESES_ES[fecha_hoy_local.month - 1]} {fecha_hoy_local.year}"
        periodos_lista = sorted(list(periodos_set))
        if periodo_actual_defecto not in periodos_lista:
            periodos_lista.insert(0, periodo_actual_defecto)

        col_f1, col_f2 = st.columns(2)
        with col_f1:
            idx_def = periodos_lista.index(periodo_actual_defecto) if periodo_actual_defecto in periodos_lista else 0
            periodo_sel = st.selectbox("Mes", periodos_lista, index=idx_def)
        with col_f2:
            turno_sel = st.selectbox("Turno", ["Todos", "Mañana", "Tarde", "Noche"])

        filas_lanz_pt = _filtrar_df_periodo_turno(st.session_state.df_registros, periodo_sel, turno_sel)
        filas_cli_pt = _filtrar_df_periodo_turno(st.session_state.df_clientes, periodo_sel, turno_sel)
        filas_prod_pt = _filtrar_df_periodo_turno(st.session_state.df_produccion, periodo_sel, turno_sel)
        filas_reub_pt = _filtrar_df_periodo_turno(st.session_state.df_reub, periodo_sel, turno_sel)
        filas_prep_pt = _filtrar_df_periodo_turno(st.session_state.df_prep_cargas, periodo_sel, turno_sel)
        todas_filas_pt = filas_lanz_pt + filas_cli_pt + filas_prod_pt + filas_reub_pt + filas_prep_pt

        semanas_set = {
            sem_v for _, row in todas_filas_pt
            for sem_v in [_obtener_semana_registro(row)] if sem_v
        }
        semanas_lista = ["Todas"] + sorted(list(semanas_set), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x))

        col_f3, col_f4 = st.columns(2)
        with col_f3:
            semana_sel = st.selectbox("Semana", semanas_lista)

        dias_filtrados_set = {
            dia_v for _, row in todas_filas_pt
            if semana_sel == "Todas" or _obtener_semana_registro(row) == str(semana_sel).strip()
            for dia_v in [_obtener_dia_registro(row)] if dia_v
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


# ==============================================================================
# SECCIÓN PRIVADA 2: HOJA DE REGISTROS (VISTA TIPO EXCEL / GOOGLE SHEETS)
# ==============================================================================
elif modo_app == "Hoja de Registros":
    st.subheader("🔐 Hoja de Registros")

    DURACION_HOJA_SEG = 5 * 60  # 5 minutos

    if "acceso_hoja_ok" not in st.session_state:
        st.session_state.acceso_hoja_ok = False
    if "expira_hoja_en" not in st.session_state:
        st.session_state.expira_hoja_en = None

    if st.session_state.acceso_hoja_ok and st.session_state.expira_hoja_en is not None:
        if time.time() > st.session_state.expira_hoja_en:
            st.session_state.acceso_hoja_ok = False
            st.session_state.expira_hoja_en = None
            st.warning("⏱️ La sesión de **Hoja de Registros** ha caducado tras 5 minutos. Vuelve a introducir la contraseña.")

    clave_hoja_correcta = st.secrets.get("CLAVE_HOJA_REGISTROS", "AzentisLared2027")

    if not st.session_state.acceso_hoja_ok:
        with st.form("form_login_hoja_registros"):
            st.write("Introduce la contraseña para acceder a la **Hoja de Registros**:")
            clave_hoja_ingresada = st.text_input("Contraseña", type="password", placeholder="Escribe la contraseña...")
            entrar_hoja_btn = st.form_submit_button("Desbloquear")
            if entrar_hoja_btn:
                if clave_hoja_ingresada == clave_hoja_correcta:
                    st.session_state.acceso_hoja_ok = True
                    st.session_state.expira_hoja_en = time.time() + DURACION_HOJA_SEG
                    st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta.")
    else:
        segundos_rest = max(0, int(st.session_state.expira_hoja_en - time.time()))
        mins_r = segundos_rest // 60
        segs_r = segundos_rest % 60

        col_h_info, col_h_ref, col_h_lock = st.columns([0.56, 0.24, 0.20])
        with col_h_info:
            st.caption(f"🔓 Sesión activa • Bloqueo automático en **{mins_r}:{segs_r:02d}**")
        with col_h_ref:
            forzar_reload = st.button("🔄 Actualizar", key="btn_reload_hoja_registros")
        with col_h_lock:
            if st.button("🔒 Bloquear", key="btn_lock_hoja_registros"):
                st.session_state.acceso_hoja_ok = False
                st.session_state.expira_hoja_en = None
                st.rerun()

        catalogo_hojas = {
            "Control Lanzaderas": ("df_registros", cargar_registros_lanzaderas),
            "Cargas de Cliente": ("df_clientes", cargar_registros_clientes),
            "Producción": ("df_produccion", cargar_registros_produccion),
            "Reubicaciones, Compactaciones y NCT's": ("df_reub", cargar_registros_reub),
            "Preparación Cargas": ("df_prep_cargas", cargar_registros_prep_cargas),
            "Archivos del Turno": ("df_archivos_turno", cargar_registros_archivos_turno),
        }

        hoja_elegida = st.selectbox(
            "Selecciona la pestaña / tabla a visualizar:",
            list(catalogo_hojas.keys()),
            key="sel_hoja_registros_tabla"
        )

        clave_state, fn_cargar = catalogo_hojas[hoja_elegida]
        if forzar_reload or st.session_state.get(clave_state) is None:
            with st.spinner(f"Cargando datos de {hoja_elegida}..."):
                st.session_state[clave_state] = fn_cargar(forzar_refresco=forzar_reload)

        df_hoja = st.session_state.get(clave_state)
        if df_hoja is None:
            df_hoja = pd.DataFrame()

        if df_hoja.empty:
            st.info(f"No hay registros cargados en **{hoja_elegida}**.")
        else:
            col_busq, col_modo_ed = st.columns([0.65, 0.35])
            with col_busq:
                texto_filtro = st.text_input(
                    "Buscar en cualquier columna",
                    placeholder="Ej: matrícula, carretillero, fecha, albarán...",
                    key="txt_filtro_hoja_registros"
                ).strip()
            with col_modo_ed:
                modo_edicion = st.toggle("Modo edición tipo hoja", value=True, key="toggle_edicion_hoja_registros")

            df_filtrado = df_hoja.copy()
            if texto_filtro:
                mascara = df_filtrado.apply(
                    lambda col: col.astype(str).str.contains(texto_filtro, case=False, na=False)
                ).any(axis=1)
                df_filtrado = df_filtrado[mascara]

            m1, m2, m3 = st.columns(3)
            m1.metric("Filas mostradas", len(df_filtrado))
            m2.metric("Total en hoja", len(df_hoja))
            m3.metric("Columnas", len(df_filtrado.columns))

            st.caption("Consejo: puedes ordenar por columna haciendo clic en su encabezado, editar celdas directamente o añadir/borrar filas si activas el modo edición.")

            if modo_edicion:
                df_editado = st.data_editor(
                    df_filtrado,
                    use_container_width=True,
                    num_rows="dynamic",
                    hide_index=False,
                    key=f"editor_hoja_{hoja_elegida}"
                )
            else:
                df_editado = df_filtrado
                st.dataframe(df_filtrado, use_container_width=True)

            st.divider()
            col_exp1, col_exp2 = st.columns(2)
            with col_exp1:
                csv_bytes = df_editado.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    label="⬇️ Descargar vista actual en CSV (Excel)",
                    data=csv_bytes,
                    file_name=f"{hoja_elegida.lower().replace(' ', '_')}_{fecha_hoy_local}.csv",
                    mime="text/csv",
                    key="btn_descargar_csv_hoja"
                )
            with col_exp2:
                st.info("💡 Los cambios en el editor de tabla son locales en esta vista; para persistirlos en MongoDB/Sheets conectaremos el endpoint de guardado cuando quieras.")
```[cite: 3]

Si quieres que en **"Hoja de Registros"** también se incluya la pestaña **"Resumen del Turno"** o que el botón de guardado escriba directo en MongoDB Atlas, dime cómo lo prefieres y lo ajustamos.