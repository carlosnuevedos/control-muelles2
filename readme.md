# Registro de Actividad — Azentis Persán La Red

Aplicación web desarrollada en **Streamlit** para el registro operativo diario de almacén y muelles conectado a **Google Sheets** y **Google Drive** mediante **Google Apps Script**, junto con una matriz privada de **Registro de Horas** en horas decimales por actividad y carretillero.

---

## 1. Arquitectura y Flujo General del Sistema

El sistema sigue un flujo de tres capas para capturar datos en el turno, persistirlos de forma centralizada y consultar horas consolidadas:

1. **Interfaz operativa (Streamlit — `app.py`)**: Formularios por sección, validaciones previas al envío, herencia de horas, gestión de listas de carretilleros y matrículas, caché de lectura (`@st.cache_data`) y control de estado con `st.session_state`.
2. **Backend de integración (Google Apps Script Web App)**: Recibe peticiones `POST` en JSON (`action`, `rows`, archivos codificados en Base64, etc.), lee las hojas correspondientes y escribe nuevos registros o enlaces de archivos.
3. **Almacenamiento (Google Sheets y Google Drive)**: Hojas dedicadas por actividad y carpeta/enlaces en Drive para archivos de turno.

---

## 2. Secciones Operativas de la Aplicación

La barra lateral presenta en su bloque principal las seis secciones operativas:

### 2.1. Control Lanzaderas
* **Datos generales**: Fecha del registro, selección múltiple de carretilleros (con opción de añadir nuevos en sesión) y matrícula del vehículo (seleccionable de registros previos o escrita manualmente).
* **Descarga**: Casilla opcional para registrar **Nº de Albarán**, pallets descargados (`33`, `26` u otra cantidad) y horas/minutos de **Llegada**, **Inicio** y **Fin** (con herencia de hora para facilitar la entrada rápida).
* **Carga**: Casilla opcional para registrar referencia de lanzadera (`P` o `M` con numeración automática diaria según prefijo y fecha `DDMMAA-N`, o `Albarán Personalizado`), pallets cargados y tiempos de llegada, inicio y fin. Si se marca descarga, la llegada de carga toma automáticamente la hora de fin de la descarga.
* **Turno e incidencias**: Cálculo automático del turno (`Mañana`, `Tarde`, `Noche`) a partir de la hora y minuto de inicio, campo de incidencias y envío mediante `action: "update"`.

### 2.2. Cargas de Cliente
* **Datos generales**: Fecha del registro, **Número de Transporte**, selección múltiple de carretilleros (con alta en sesión) y número de pallets (`33`, `24`, `21`, `26`, `50` u otra cantidad).
* **Horarios y control**: Selección de **Hora Picada**, **Hora Comienzo** y **Hora Fin**, indicador obligatorio de **¿Lleva etiquetas?** (`Sí` / `No`), incidencias y envío mediante `action: "update_cliente"`.

### 2.3. Producción
* **Datos generales**: Fecha del registro, carretillero y turno (`Mañana`, `Tarde`, `Noche`).
* **Pallets y tiempos**: Cantidades de **Pallets Maquilado** y **Pallets Chequeo**, junto con **Tiempo Maquilado** y **Tiempo Chequeo** (horas y minutos convertidos a minutos totales).
* **Validaciones y envío**: Impide guardar si todos los valores están a cero o si se indican pallets sin tiempo asociado; envía mediante `action: "update_produccion"`.

### 2.4. Reubicaciones, Compactaciones y NCT's
* **Datos generales**: Fecha del registro y turno.
* **1. Reubicaciones**: Activación mediante casilla, selección de carretilleros y **Nº de Pallets**.
* **2. Compactaciones**: Activación mediante casilla, selección de carretilleros, **Nº de Compactaciones** y tiempo en operación (horas y minutos en tramos de 15 minutos).
* **3. NCT's**: Activación mediante casilla con soporte dinámico para múltiples NCT (`Añadir nueva NCT` / `Quitar última NCT`), registrando **Nº de Pedido**, **Carretillero**, **Nº de Cajas** y tiempo en operación.
* **Envío**: Envía una o varias filas mediante `action: "update_reub"`.

### 2.5. Preparación Cargas
* **Datos generales**: Fecha del registro y turno.
* **Bloques independientes**:
  1. **Preparación Cargas Cliente**: Carretilleros, tiempo en operación, **Nº de Pallets** y selector de reenfardado/reetiquetado (`No` / `Sí` con número de pallets).
  2. **Preparación Mailing**: Carretilleros, tiempo en operación y **Nº de Pallets**.
  3. **Preparación Persán**: Carretilleros, tiempo en operación y **Nº de Pallets**.
* **Envío**: Envía mediante `action: "update_prep_cargas"`.

### 2.6. Archivos del Turno
* **Datos generales**: Fecha del registro y turno.
* **Adjuntos**:
  * **Excel Reubicaciones** (`.xlsx`, `.xls`).
  * **Archivo Compactación / NCT's** (`.jpg`, `.jpeg`, `.png`, `.webp`).
* **Envío**: Codifica los archivos en Base64 y los envía a Apps Script (`action: "update_archivos_turno"`) para almacenarlos en Drive y registrar los enlaces en la hoja correspondiente, mostrándolos en la tabla inferior con `LinkColumn`.

---

## 3. Área Privada: Registro de Horas y Reglas de Cálculo

Debajo de un separador en la barra lateral se encuentra el bloque **Área privada** con un desplegable para acceder a **Registro de Horas**.

### 3.1. Seguridad y Auto-bloqueo
* **Contraseña**: Validada contra `st.secrets["CLAVE_MENSUAL_CARRETILLEROS"]` (con valor de respaldo si no está definida).
* **Bloqueo al recargar**: Al actualizar la página (`F5` o recarga del navegador), el estado de sesión se reinicia y la sección vuelve a quedar bloqueada.
* **Bloqueo al cambiar de sección**: Si el usuario navega a cualquiera de las secciones operativas o devuelve el desplegable de **Área privada** a su estado inicial, se revoca el acceso y se limpia la expiración.
* **Caducidad a los 5 minutos**: Al desbloquear se fija una marca de expiración a `300` segundos (`5 * 60`). Si supera ese tiempo, el acceso se bloquea automáticamente. También incluye un botón **🔒 Bloquear** manual.

### 3.2. Filtros Disponibles
Una vez desbloqueada la vista, permite filtrar la matriz por:
* **Mes** (`Mes Año`, por defecto el mes y año actual).
* **Turno** (`Todos`, `Mañana`, `Tarde`, `Noche`).
* **Semana** (`Todas` o semanas disponibles para el mes/turno seleccionado, leyendo la columna `Semana` o calculando la semana ISO de `Fecha Registro`).
* **Día** (`Todos` o fechas `YYYY-MM-DD` disponibles según los filtros anteriores).

### 3.3. Reglas de Negocio para el Cálculo de Horas
Los tiempos se convierten a **horas decimales** (`minutos / 60.0`, redondeadas a 2 decimales) con filas por actividad (`Muelles`, `Producción`, `Compactaciones`, `NCT's`, `Preparación Cargas`), columnas por carretillero y fila/columna de **Total Horas**:

* **Día operativo**: Las horas anteriores a las `06:00` se desplazan `+24` horas en el eje operativo (`06:00` a `05:59` del día siguiente) para tratar correctamente los turnos de noche.
* **Muelles — Lanzaderas**: Agrupa eventos por `(Fecha Registro, Turno, Matrícula)` ordenados cronológicamente. Si una `Descarga` va seguida de una `Carga` con una diferencia de inicio de carga respecto al fin de descarga de entre `0` y `90` minutos, se fusiona el intervalo desde el inicio de la descarga hasta el fin de la carga y se combinan los carretilleros participantes; en caso contrario, cada evento se calcula individualmente de `Hora Inicio` a `Hora Fin`.
* **Muelles — Cargas de Cliente**: Calcula la duración desde `H. Picada` hasta `Hora Fin`.
* **Producción**: Suma `Tiempo Maquilado + Tiempo Chequeo` por fila.
* **Reubicaciones, Compactaciones y NCT's**: Las **reubicaciones quedan excluidas** del cálculo de horas; se contabilizan `Tiempo Compact` (asignado a `Carretillero C.`) y `Tiempo NCT` (asignado a `Carretillero NCT`).
* **Preparación Cargas**: Suma `Tiempo Prep. Clien` (`Carre Cliente`), `Tiempo Prep. Mail` (`Carre Mailing`) y `Tiempo Prep. Persán` (`Carre Persán`) en la actividad `Preparación Cargas`.
* **Tiempo completo por carretillero y plantilla visible**: Cada minuto válido de una fila se acredita completo a cada carretillero listado en esa fila (separado por comas), y se muestran todos los carretilleros configurados/presentes aunque acumulen `0.0` horas en el filtro activo.

---

## 4. Gestión de Carretilleros y Assets Locales

* **Lista de carretilleros**: Parte de `CARRETILLEROS_BASE` en `app.py`, admite altas temporales en sesión (`st.session_state.carretilleros_extra`) y detecta automáticamente nombres presentes en los datos leídos de Google Sheets al construir la matriz de horas. Para incorporar carretilleros de forma permanente en todos los desplegables y matrices desde el inicio, añádelos a `CARRETILLEROS_BASE`.
* **Imágenes esperadas en el directorio**:
  * `AZENTIS-SIN-FONDO.png`
  * `Lanzadera.png`
  * `Clientes.png`
  * `Pallet.png`
  * `Carretilla.png`
  * `Cargas.png`
  * `Turnos.png`

---

## 5. Despliegue y Configuración

1. **Dependencias**: Asegúrate de incluir en `requirements.txt` al menos `streamlit`, `pandas`, `requests` y `Pillow`.
2. **Secretos en Streamlit (`.streamlit/secrets.toml` o Streamlit Cloud Secrets)**:
   ```toml
   CLAVE_MENSUAL_CARRETILLEROS = "tu_contraseña_segura"
   ```
3. **Ejecución local**:
   ```bash
   streamlit run app.py
   ```