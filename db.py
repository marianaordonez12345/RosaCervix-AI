import json
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "rosa_cervix.db")


def _conn():
  os.makedirs(DATA_DIR, exist_ok=True)
  conn = sqlite3.connect(DB_PATH, check_same_thread=False)
  conn.row_factory = sqlite3.Row
  return conn


def init_db():
  with _conn() as conn:
    conn.execute("""
            CREATE TABLE IF NOT EXISTS pacientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_paciente TEXT UNIQUE NOT NULL,
                nombres TEXT NOT NULL,
                apellidos TEXT NOT NULL,
                edad INTEGER,
                fecha_nacimiento TEXT,
                telefono TEXT,
                fecha_registro TEXT,
                profesional_responsable TEXT,
                observaciones TEXT
            )
        """)
    conn.execute("""
            CREATE TABLE IF NOT EXISTS analisis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente_id INTEGER NOT NULL,
                codigo_muestra TEXT NOT NULL,
                fecha_analisis TEXT NOT NULL,
                profesional TEXT,
                observaciones_medicas TEXT,
                ruta_original TEXT,
                ruta_segmentada TEXT,
                ruta_pdf TEXT,
                conteo_json TEXT,
                confianzas_json TEXT,
                estado_revision TEXT DEFAULT 'Pendiente de revisión',
                FOREIGN KEY (paciente_id) REFERENCES pacientes(id)
            )
        """)


def upsert_paciente(datos: dict, edit_id=None):
  codigo = (datos.get("codigo_paciente") or "").strip()
  nombres = (datos.get("nombres") or "").strip()
  apellidos = (datos.get("apellidos") or "").strip()
  if not codigo or not nombres or not apellidos:
    return False, "Completa código único del paciente, nombres y apellidos."

  try:
    with _conn() as conn:
      if edit_id:
        conn.execute(
            """
                    UPDATE pacientes
                    SET codigo_paciente=?, nombres=?, apellidos=?, edad=?,
                        fecha_nacimiento=?, telefono=?, fecha_registro=?,
                        profesional_responsable=?, observaciones=?
                    WHERE id=?
                """,
            (
                codigo,
                nombres,
                apellidos,
                datos.get("edad"),
                datos.get("fecha_nacimiento", ""),
                datos.get("telefono", ""),
                datos.get("fecha_registro", ""),
                datos.get("profesional_responsable", ""),
                datos.get("observaciones", ""),
                edit_id,
            ),
        )
        return True, "Paciente actualizado correctamente."
      else:
        conn.execute(
            """
                    INSERT INTO pacientes (
                        codigo_paciente, nombres, apellidos, edad,
                        fecha_nacimiento, telefono, fecha_registro,
                        profesional_responsable, observaciones
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
            (
                codigo,
                nombres,
                apellidos,
                datos.get("edad"),
                datos.get("fecha_nacimiento", ""),
                datos.get("telefono", ""),
                datos.get("fecha_registro", ""),
                datos.get("profesional_responsable", ""),
                datos.get("observaciones", ""),
            ),
        )
        return True, "Paciente registrado correctamente."
  except sqlite3.IntegrityError:
    return False, "Ese código único de paciente ya existe."


def get_all_pacientes(filtro: str = ""):
  q = f"%{(filtro or '').strip()}%"
  with _conn() as conn:
    if (filtro or "").strip():
      rows = conn.execute(
          """
                SELECT * FROM pacientes
                WHERE codigo_paciente LIKE ? OR nombres LIKE ? OR apellidos LIKE ?
                ORDER BY apellidos, nombres
            """,
          (q, q, q),
      ).fetchall()
    else:
      rows = conn.execute(
          "SELECT * FROM pacientes ORDER BY apellidos, nombres"
      ).fetchall()
    return [dict(r) for r in rows]


def get_paciente_by_id(pac_id: int):
  with _conn() as conn:
    row = conn.execute(
        "SELECT * FROM pacientes WHERE id=?", (pac_id,)
    ).fetchone()
    return dict(row) if row else None


def save_analisis(datos: dict):
  with _conn() as conn:
    cur = conn.execute(
        """
            INSERT INTO analisis (
                paciente_id, codigo_muestra, fecha_analisis, profesional,
                observaciones_medicas, ruta_original, ruta_segmentada,
                conteo_json, confianzas_json, estado_revision
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datos["paciente_id"],
            datos["codigo_muestra"],
            datos["fecha_analisis"],
            datos.get("profesional", ""),
            datos.get("observaciones_medicas", ""),
            datos.get("ruta_original", ""),
            datos.get("ruta_segmentada", ""),
            json.dumps(datos.get("conteo", {})),
            json.dumps(datos.get("confianzas", {})),
            datos.get("estado_revision", "Pendiente de revisión"),
        ),
    )
    return cur.lastrowid


def get_analisis_list(paciente_id=None):
  with _conn() as conn:
    if paciente_id is not None:
      rows = conn.execute(
          """
                SELECT a.*, p.codigo_paciente, p.nombres, p.apellidos
                FROM analisis a
                JOIN pacientes p ON a.paciente_id = p.id
                WHERE a.paciente_id = ?
                ORDER BY a.id DESC
            """,
          (paciente_id,),
      ).fetchall()
    else:
      rows = conn.execute("""
                SELECT a.*, p.codigo_paciente, p.nombres, p.apellidos
                FROM analisis a
                JOIN pacientes p ON a.paciente_id = p.id
                ORDER BY a.id DESC
            """).fetchall()

    salida = []
    for r in rows:
      d = dict(r)
      d["conteo"] = json.loads(d["conteo_json"]) if d.get("conteo_json") else {}
      d["confianzas"] = (
          json.loads(d["confianzas_json"]) if d.get("confianzas_json") else {}
      )
      salida.append(d)
    return salida


def update_estado_revision(analisis_id: int, nuevo_estado: str):
  with _conn() as conn:
    conn.execute(
        "UPDATE analisis SET estado_revision=? WHERE id=?",
        (nuevo_estado, analisis_id),
    )


def update_analisis_pdf(analisis_id: int, ruta_pdf: str):
  with _conn() as conn:
    conn.execute(
        "UPDATE analisis SET ruta_pdf=? WHERE id=?", (ruta_pdf, analisis_id)
    )


def get_dashboard_metrics():
  with _conn() as conn:
    total_pacientes = conn.execute(
        "SELECT COUNT(*) FROM pacientes"
    ).fetchone()[0]
    total_analisis = conn.execute("SELECT COUNT(*) FROM analisis").fetchone()[0]
    total_informes = conn.execute(
        "SELECT COUNT(*) FROM analisis WHERE ruta_pdf IS NOT NULL AND ruta_pdf != ''"
    ).fetchone()[0]
    pendientes = conn.execute(
        "SELECT COUNT(*) FROM analisis WHERE estado_revision = 'Pendiente de"
        " revisión'"
    ).fetchone()[0]
  return {
      "total_pacientes": total_pacientes,
      "total_analisis": total_analisis,
      "total_informes": total_informes,
      "pendientes": pendientes,
  }