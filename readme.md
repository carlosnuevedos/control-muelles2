# Registro de Actividad — Azentis Persán La Red

Aplicación web desarrollada en **Streamlit** y conectada a **Google Sheets** y **Google Drive** mediante un web app de **Google Apps Script** para registrar la operativa diaria de almacén y muelles por turno, generar resúmenes por correo y consultar matrices de horas y pallets movidos por carretillero.

---

## Características principales

* **Gestión operativa por turno:** Registro de vehículos lanzadera, cargas de cliente, movimientos y tiempos de producción, reubicaciones, compactaciones, NCT's y preparación de cargas.
* **Detección automática de fecha y turno operativo (`Europe/Madrid` / `UTC+1`):**
  * **Mañana:** `06:00` – `13:55` (`360` – `835` min).
  * **Tarde:** `14:00` – `21:55` (`840` – `1315` min).
  * **Noche:** resto del día; en la franja de madrugada (`00:00` – `05:59`) se asigna automáticamente a la fecha operativa del día anterior (`DIAS_DESFASE_MADRUGADA = 1`).
* **Gestión dinámica de carretilleros:** Lista base configurable (`CARRETILLEROS_BASE`), autocompletado a partir de registros existentes y alta rápida de nuevos carretilleros durante la sesión (`st.session_state.carretilleros_extra`).
* **Subida de archivos del turno integrada:** Checkboxes opcionales al final de *Reubicaciones, Compactaciones y NCT's* para adjuntar el Excel de reubicaciones y la foto/archivo de compactación o NCT's, enviándolos a Google Drive y registrando sus enlaces.
* **Resumen de turno por correo:** Vista previa editable del parte del turno (personas por área, albaranes, transportes, pallets, compactaciones, NCT's y totales) con opción de adjuntar archivos del turno desde Google Drive.
* **Área privada — Registro de Horas:** Acceso protegido por contraseña (`st.secrets["CLAVE_MENSUAL_CARRETILLEROS"]`) con caducidad de sesión de 5 minutos, filtros por **Mes**, **Turno**, **Semana** y **Día**, y tablas pivotadas de **horas decimales** y **pallets movidos** por carretillero.
* **Resiliencia y rendimiento:** Lectura cacheada con `st.cache_data` (`ttl=120s`) y refresco forzado tras guardar o actualizar, además de reintentos con *backoff* en las peticiones `POST` a Apps Script.

---

## Secciones de la aplicación

### 1. Control Lanzaderas
* Registro de **Descarga** y/o **Carga** de vehículos de lanzadera.
* Selección o alta de matrícula, asignación de uno o varios carretilleros, número de albarán (con autogeneración secuencial `Pddmmaa-N` o `Mddmmaa-N` para lanzaderas), cantidad de pallets (`33`, `26` u otra), tramos horarios (llegada, inicio, fin) e incidencias.
* Cálculo automático de minutos de espera, operación y totales, además del turno según la hora de inicio.
* Muestra los últimos 5 registros de la hoja de lanzaderas.

### 2. Cargas de Cliente
* Registro de cargas de cliente con fecha, número de transporte, selección múltiple de carretilleros y cantidad de pallets (`33`, `24`, `21`, `26`, `50` u otra).
* Control de **Hora Picada**, **Hora Comienzo** y **Hora Fin** (con herencia horaria para agilizar la carga), indicador de etiquetas (`Sí`/`No`) e incidencias.
* Cálculo de minutos de operación y espera total, y vista de los últimos 5 registros.

### 3. Producción
* Registro unificado de actividad en línea de producción por fecha, carretillero y turno.
* Permite registrar **Pallets Producción** y **Tiempo Producción** (horas y minutos en intervalos de 5 minutos).
* Muestra los últimos 5 registros de producción.

### 4. Reubicaciones, Compactaciones y NCT's (incluye Archivos del Turno)
* **Reubicaciones:** Selección de carretillero(s) y número de pallets reubicados.
* **Compactaciones:** Selección de carretillero(s), número de compactaciones y tiempo en operación (horas y minutos en tramos de 15 minutos).
* **NCT's:** Alta dinámica de una o varias NCT's (`Nº de Pedido`, `Carretillero`, `Nº de Cajas` y tiempo de operación).
* **Archivos del Turno (al final de la sección):**
  * **Subir archivo Reubicaciones:** Adjunta archivos `.xlsx` o `.xls`.
  * **Subir Archivo Compactaciones y NCT's:** Adjunta imágenes `.jpg`, `.jpeg`, `.png` o `.webp`.
* Permite guardar datos operativos, archivos o ambos en la misma acción, y muestra los últimos 5 registros de reubicaciones/compactaciones/NCT's.

### 5. Preparación Cargas
* **Preparación Cargas Cliente:** Carretillero(s), tiempo en operación (tramos de 15 min), número de pallets y opción de indicar si se reenfardan/reetiquetan pallets (`Nº de pallets reenfardados/reetiquetados`).
* **Preparación Mailing:** Carretillero(s), tiempo en operación y número de pallets.
* **Preparación Persán:** Carretillero(s), tiempo en operación y número de pallets.
* Muestra los últimos 5 registros de preparación de cargas.

### 6. Enviar correo
* Selección de **Fecha del Turno**, **Turno** y **Destinatarios** (separados por coma).
* Detección automática de archivos del turno vinculados a esa fecha y turno para adjuntarlos desde Google Drive.
* Generación y vista previa editable del resumen del turno antes de enviarlo vía Apps Script.

### 7. Área privada — Registro de Horas
* Bloqueo mediante contraseña (`CLAVE_MENSUAL_CARRETILLEROS`) y cierre automático tras 5 minutos (o manual con **Bloquear**).
* Filtros encadenados por **Mes**, **Turno**, **Semana** y **Día**.
* **Matriz de Horas Registradas (horas decimales):**
  * *Muelles* (lanzaderas —emparejando descarga + carga cuando aplica— y clientes), *Producción*, *Compactaciones*, *NCT's* y *Preparación Cargas* (columnas `G/H`, `K/L` y `N/O` o cabeceras equivalentes), con fila y columna de **Total Horas**.
* **Matriz de Pallets Movidos por Carretillero:**
  * *Muelles (Lanzaderas y Clientes)*, *Producción*, *Reubicaciones* y *Preparación Cargas (Cliente, Mailing y Persán)* (columnas `F`, `J` y `M` o cabeceras equivalentes), dividiendo los pallets a partes iguales cuando participan varios carretilleros en la misma operación, con fila y columna de **Total Pallets**.

---

## Estructura de archivos del proyecto

```text
.
├── app.py                     # Aplicación principal de Streamlit
├── AZENTIS-SIN-FONDO.png      # Logo corporativo (opcional)
├── Lanzadera.png              # Icono sección Control Lanzaderas (opcional)
├── Clientes.png               # Icono sección Cargas de Cliente (opcional)
├── Pallet.png                 # Icono sección Producción (opcional)
├── Carretilla.png             # Icono sección Reubicaciones, Compactaciones y NCT's (opcional)
├── Cargas.png                 # Icono sección Preparación Cargas (opcional)
└── .streamlit/
    └── secrets.toml           # Credenciales/claves privadas (no subir a Git)
Si falta alguno de los archivos .png, la aplicación continúa funcionando con normalidad usando emojis de respaldo.

Configuración y puesta en marcha
1. Requisitos e instalación
Instala las dependencias necesarias en tu entorno Python:

Bash
pip install streamlit pandas requests pillow
2. Contraseña del Área privada (secrets.toml)
Crea el archivo .streamlit/secrets.toml (y asegúrate de incluir .streamlit/secrets.toml en tu .gitignore):

Ini, TOML
CLAVE_MENSUAL_CARRETILLEROS = "tu_clave_segura"
(Si no se define en st.secrets, la app utiliza "admin123" como valor por defecto).

3. Conexión con Google Apps Script
La URL del Web App de Google Apps Script se configura en WEB_APP_URL dentro de app.py y gestiona las acciones de lectura y escritura (leer, leer_clientes, leer_produccion, leer_reub, leer_prep_cargas, leer_archivos_turno, update, update_cliente, update_produccion, update_reub, update_prep_cargas, update_archivos_turno y enviar_resumen_turno).