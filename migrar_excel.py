import datetime
from pathlib import Path
import re
import pandas as pd
from pymongo import MongoClient

URI = "mongodb+srv://carlosnuevedos_db_user:x1xIwQVpMfXuryJT@caliasaz.xg7c8hl.mongodb.net/?retryWrites=true&w=majority"
NOMBRE_BD = "control_muelles"


def localizar_archivo_excel() -> Path:
    for candidato in ("Registro Actividad La Red.xlsx", "Registro Actividad La Red.xls"):
        ruta = Path(candidato)
        if ruta.exists():
            return ruta
    raise FileNotFoundError(
        "No se encontró 'Registro Actividad La Red.xlsx' ni '.xls' en la carpeta actual. "
        "Revisa el nombre y la extensión del archivo."
    )


def limpiar_valor(v):
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass

    if isinstance(v, datetime.time):
        return v.strftime("%H:%M:%S")
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()
    return v


def main():
    archivo_xlsx = localizar_archivo_excel()
    print(f"Leyendo archivo: {archivo_xlsx.name}")

    client = MongoClient(URI)
    db = client[NOMBRE_BD]

    hojas = pd.read_excel(archivo_xlsx, sheet_name=None)

    for nombre_hoja, df in hojas.items():
        if df.empty:
            print(f"Hoja '{nombre_hoja}' vacía, se omite.")
            continue

        coleccion_nombre = (
            re.sub(r"[^a-zA-Z0-9_]+", "_", nombre_hoja.strip().lower()).strip("_")
            or "hoja"
        )

        registros = [
            {k: limpiar_valor(v) for k, v in fila.items()}
            for fila in df.to_dict(orient="records")
        ]

        if registros:
            resultado = db[coleccion_nombre].insert_many(registros)
            print(
                f"Hoja '{nombre_hoja}' -> {len(resultado.inserted_ids)} registros "
                f"en '{NOMBRE_BD}.{coleccion_nombre}'."
            )

    print("Migración finalizada.")


if __name__ == "__main__":
    main()