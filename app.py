def _obtener_semana_registro(row):
    """Obtiene la semana desde la columna 'Semana' si existe y tiene valor; si no, la calcula de Fecha Registro."""
    sem_col = str(row.get("Semana", "") or "").strip()
    if sem_col:
        return sem_col
    f_str = str(row.get("Fecha Registro", "") or "").strip()
    try:
        dt = datetime.strptime(f_str[:10], "%Y-%m-%d").date()
        return str(dt.isocalendar().week)
    except Exception:
        return ""

def _obtener_dia_registro(row):
    """Devuelve la fecha operativa/registro (YYYY-MM-DD) para filtrar por día."""
    f_str = str(row.get("Fecha Registro", "") or "").strip()
    return f_str[:10] if len(f_str) >= 10 else f_str

def calcular_matriz_mensual_horas(
    periodo_sel,
    turno_sel,
    semana_sel,
    dia_sel,
    df_lanz,
    df_cli,
    df_prod,
    df_reub,
    df_prep
):
    """Devuelve un DataFrame con Eje Y = Actividades y Eje X = Carretilleros (horas decimales)."""
    actividades_orden = [
        "Muelles",
        "Producción",
        "Compactaciones",
        "NCT's",
        "Preparación Cargas"
    ]
    matriz = {act: {} for act in actividades_orden}

    def pasa_filtro_fila(row):
        f_str = str(row.get("Fecha Registro", "") or "").strip()
        t_str = str(row.get("Turno", "") or "").strip()
        if _extraer_mes_anio(f_str) != periodo_sel:
            return False
        if turno_sel != "Todos" and t_str != turno_sel:
            return False
        if semana_sel != "Todas" and _obtener_semana_registro(row) != str(semana_sel).strip():
            return False
        if dia_sel != "Todos" and _obtener_dia_registro(row) != str(dia_sel).strip():
            return False
        return True

    # 1. MUELLES - LANZADERAS (agrupado por Fecha + Turno + Matrícula, ventana 90 min)
    if df_lanz is not None and not df_lanz.empty:
        eventos_lanz = []
        for idx, row in df_lanz.iterrows():
            if not pasa_filtro_fila(row):
                continue
            f_str = str(row.get("Fecha Registro", "") or "").strip()
            t_str = str(row.get("Turno", "") or "").strip()
            mat = str(row.get("Matrícula", "") or "").strip().upper()
            op = str(row.get("Operación", "") or "").strip()
            h_ini = str(row.get("Hora Inicio", "") or "").strip()
            h_fin = str(row.get("Hora Fin", "") or "").strip()
            carrs = _separar_carretilleros(row.get("Carretillero", ""))
            min_ini = _hora_a_min_operativos(h_ini)
            min_fin = _hora_a_min_operativos(h_fin)
            if min_ini is not None and min_fin is not None and min_fin < min_ini:
                min_fin += 24 * 60
            eventos_lanz.append({
                "orden_orig": idx,
                "fecha": f_str,
                "turno": t_str,
                "matricula": mat,
                "op": op,
                "min_ini": min_ini,
                "min_fin": min_fin,
                "carrs": carrs
            })

        grupos = {}
        for ev in eventos_lanz:
            clave = (ev["fecha"], ev["turno"], ev["matricula"])
            grupos.setdefault(clave, []).append(ev)

        for clave, lista_ev in grupos.items():
            lista_ev.sort(key=lambda x: (x["min_ini"] if x["min_ini"] is not None else 999999, x["orden_orig"]))
            usados = [False] * len(lista_ev)

            for i, ev in enumerate(lista_ev):
                if usados[i] or ev["min_ini"] is None or ev["min_fin"] is None:
                    continue

                if ev["op"] == "Descarga":
                    idx_carga_match = None
                    for j in range(i + 1, len(lista_ev)):
                        cand = lista_ev[j]
                        if not usados[j] and cand["op"] == "Carga" and cand["min_ini"] is not None and cand["min_fin"] is not None:
                            if 0 <= (cand["min_ini"] - ev["min_fin"]) <= 90:
                                idx_carga_match = j
                                break

                    if idx_carga_match is not None:
                        carga_ev = lista_ev[idx_carga_match]
                        usados[i] = True
                        usados[idx_carga_match] = True
                        dur = max(0, carga_ev["min_fin"] - ev["min_ini"])
                        carrs_combinados = list(dict.fromkeys(ev["carrs"] + carga_ev["carrs"]))
                        _sumar_a_matriz(matriz, "Muelles", carrs_combinados, dur)
                    else:
                        usados[i] = True
                        dur = max(0, ev["min_fin"] - ev["min_ini"])
                        _sumar_a_matriz(matriz, "Muelles", ev["carrs"], dur)

                elif ev["op"] == "Carga":
                    usados[i] = True
                    dur = max(0, ev["min_fin"] - ev["min_ini"])
                    _sumar_a_matriz(matriz, "Muelles", ev["carrs"], dur)

    # 2. MUELLES - CARGAS DE CLIENTE (desde H. Picada hasta Hora Fin)
    if df_cli is not None and not df_cli.empty:
        for _, row in df_cli.iterrows():
            if not pasa_filtro_fila(row):
                continue
            dur = _duracion_min(row.get("H. Picada", ""), row.get("Hora Fin", ""))
            carrs = _separar_carretilleros(row.get("Carretillero", ""))
            _sumar_a_matriz(matriz, "Muelles", carrs, dur)

    # 3. PRODUCCIÓN (Tiempo Maquilado + Tiempo Chequeo)
    if df_prod is not None and not df_prod.empty:
        for _, row in df_prod.iterrows():
            if not pasa_filtro_fila(row):
                continue
            try:
                t_maq = float(row.get("Tiempo Maquilado", 0) or 0)
            except Exception:
                t_maq = 0.0
            try:
                t_cheq = float(row.get("Tiempo Chequeo", 0) or 0)
            except Exception:
                t_cheq = 0.0
            carrs = _separar_carretilleros(row.get("Carretillero", ""))
            _sumar_a_matriz(matriz, "Producción", carrs, t_maq + t_cheq)

    # 4. REUB, COMP Y NCT'S (Reubicaciones excluidas; Compactaciones y NCT's sí)
    if df_reub is not None and not df_reub.empty:
        for _, row in df_reub.iterrows():
            if not pasa_filtro_fila(row):
                continue

            try:
                t_comp = float(row.get("Tiempo Compact", 0) or 0)
            except Exception:
                t_comp = 0.0
            carrs_comp = _separar_carretilleros(row.get("Carretillero C.", ""))
            _sumar_a_matriz(matriz, "Compactaciones", carrs_comp, t_comp)

            try:
                t_nct = float(row.get("Tiempo NCT", 0) or 0)
            except Exception:
                t_nct = 0.0
            carrs_nct = _separar_carretilleros(row.get("Carretillero NCT", ""))
            _sumar_a_matriz(matriz, "NCT's", carrs_nct, t_nct)

    # 5. PREPARACIÓN CARGAS (Cliente + Mailing + Persán)
    if df_prep is not None and not df_prep.empty:
        for _, row in df_prep.iterrows():
            if not pasa_filtro_fila(row):
                continue

            try:
                t_p_cli = float(row.get("Tiempo Prep. Clien", 0) or 0)
            except Exception:
                t_p_cli = 0.0
            _sumar_a_matriz(matriz, "Preparación Cargas", _separar_carretilleros(row.get("Carre Cliente", "")), t_p_cli)

            try:
                t_p_mail = float(row.get("Tiempo Prep. Mail", 0) or 0)
            except Exception:
                t_p_mail = 0.0
            _sumar_a_matriz(matriz, "Preparación Cargas", _separar_carretilleros(row.get("Carre Mailing", "")), t_p_mail)

            try:
                t_p_pers = float(row.get("Tiempo Prep. Persán", 0) or 0)
            except Exception:
                t_p_pers = 0.0
            _sumar_a_matriz(matriz, "Preparación Cargas", _separar_carretilleros(row.get("Carre Persán", "")), t_p_pers)

    todos_carrs = sorted(list(dict.fromkeys(
        obtener_lista_carretilleros() + [
            c for act_dict in matriz.values() for c in act_dict.keys()
        ]
    )))

    filas_df = []
    for act in actividades_orden:
        fila = {"Actividad": act}
        for c in todos_carrs:
            fila[c] = round(matriz.get(act, {}).get(c, 0.0), 2)
        filas_df.append(fila)

    df_res = pd.DataFrame(filas_df)
    if not df_res.empty and todos_carrs:
        df_res = df_res[["Actividad"] + todos_carrs]
        df_res["Total Horas"] = df_res.drop(columns=["Actividad"]).sum(axis=1).round(2)
        fila_totales = {"Actividad": "Total Horas"}
        for col in df_res.columns:
            if col != "Actividad":
                fila_totales[col] = round(df_res[col].sum(), 2)
        df_res = pd.concat([df_res, pd.DataFrame([fila_totales])], ignore_index=True)

    return df_res


# ==============================================================================
# SECCIÓN 7 (PRIVADA): CUADRO MENSUAL DE CARRETILLEROS
# ==============================================================================
elif modo_app == "Cuadro Mensual Carretilleros":
    st.subheader("🔐 Cuadro Mensual de Carretilleros (Horas)")

    if "acceso_mensual_ok" not in st.session_state:
        st.session_state.acceso_mensual_ok = False

    clave_correcta = st.secrets.get("CLAVE_MENSUAL_CARRETILLEROS", "admin123")

    if not st.session_state.acceso_mensual_ok:
        st.info("Introduce la contraseña para consultar el cuadro mensual por carretillero y actividad.")
        with st.form("form_login_mensual"):
            clave_ingresada = st.text_input("Contraseña", type="password")
            entrar_btn = st.form_submit_button("Desbloquear")
            if entrar_btn:
                if clave_ingresada == clave_correcta:
                    st.session_state.acceso_mensual_ok = True
                    st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta.")
    else:
        col_lock1, col_lock2 = st.columns([0.8, 0.2])
        with col_lock2:
            if st.button("🔒 Bloquear"):
                st.session_state.acceso_mensual_ok = False
                st.rerun()

        with st.spinner("Cargando datos para el cuadro de horas..."):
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

        # Recopilar semanas y días disponibles dentro del mes (y turno si aplica) seleccionado
        semanas_set = set()
        dias_set = set()
        for df_tmp in dfs_fuente:
            if df_tmp is not None and not df_tmp.empty and "Fecha Registro" in df_tmp.columns:
                for _, row in df_tmp.iterrows():
                    f_val = str(row.get("Fecha Registro", "") or "").strip()
                    t_val = str(row.get("Turno", "") or "").strip()
                    if _extraer_mes_anio(f_val) != periodo_sel:
                        continue
                    if turno_sel != "Todos" and t_val != turno_sel:
                        continue
                    sem_v = _obtener_semana_registro(row)
                    dia_v = _obtener_dia_registro(row)
                    if sem_v:
                        semanas_set.add(sem_v)
                    if dia_v:
                        dias_set.add(dia_v)

        semanas_lista = ["Todas"] + sorted(list(semanas_set), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x))

        col_f3, col_f4 = st.columns(2)
        with col_f3:
            semana_sel = st.selectbox("Semana", semanas_lista)

        # Filtrar días disponibles según semana seleccionada
        dias_filtrados_set = set()
        for df_tmp in dfs_fuente:
            if df_tmp is not None and not df_tmp.empty and "Fecha Registro" in df_tmp.columns:
                for _, row in df_tmp.iterrows():
                    f_val = str(row.get("Fecha Registro", "") or "").strip()
                    t_val = str(row.get("Turno", "") or "").strip()
                    if _extraer_mes_anio(f_val) != periodo_sel:
                        continue
                    if turno_sel != "Todos" and t_val != turno_sel:
                        continue
                    if semana_sel != "Todas" and _obtener_semana_registro(row) != str(semana_sel).strip():
                        continue
                    dia_v = _obtener_dia_registro(row)
                    if dia_v:
                        dias_filtrados_set.add(dia_v)

        dias_lista = ["Todos"] + sorted(list(dias_filtrados_set))
        with col_f4:
            dia_sel = st.selectbox("Día", dias_lista)

        st.caption("Valores en **horas decimales** (ej. `1.5` = 1h 30m). Se muestran todos los carretilleros. Reubicaciones excluidas.")

        df_matriz = calcular_matriz_mensual_horas(
            periodo_sel,
            turno_sel,
            semana_sel,
            dia_sel,
            st.session_state.df_registros,
            st.session_state.df_clientes,
            st.session_state.df_produccion,
            st.session_state.df_reub,
            st.session_state.df_prep_cargas
        )

        if not df_matriz.empty and len(df_matriz.columns) > 1:
            st.dataframe(df_matriz.set_index("Actividad"), use_container_width=True)
        else:
            st.info(f"No hay horas registradas para **{periodo_sel}** | Turno: **{turno_sel}** | Semana: **{semana_sel}** | Día: **{dia_sel}**.")