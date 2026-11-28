from datetime import date, datetime
import os
import time
from branding import apply_theme, render_header
from db import (
    DATA_DIR,
    get_all_pacientes,
    get_analisis_list,
    get_dashboard_metrics,
    get_paciente_by_id,
    init_db,
    save_analisis,
    update_analisis_pdf,
    update_estado_revision,
    upsert_paciente,
)
from fpdf import FPDF
from PIL import Image
import streamlit as st
from ultralytics import YOLO

st.set_page_config(
    page_title="ROSA CERVIX AI",
    page_icon="🌹",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()
init_db()

MODEL_FILENAME = "best_citologia_v4_hsil_lsil.pt"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, MODEL_FILENAME)

SECCIONES = [
    "Inicio",
    "Registrar paciente",
    "Nuevo análisis",
    "Expedientes clínicos",
    "Historial de análisis",
    "Informes médicos",
    "Estadísticas",
]

ETIQUETAS_CLASES = {
    "HSIL": "Lesión de alto grado (HSIL)",
    "LSIL": "Lesión de bajo grado (LSIL)",
    "carcinoma": "Carcinoma",
    "normal": "Células normales",
}


@st.cache_resource
def cargar_modelo(ruta: str):
  return YOLO(ruta)


def limpiar_texto_pdf(texto: str) -> str:
  return str(texto or "").encode("latin-1", errors="replace").decode("latin-1")


def generar_pdf_informe(salida_pdf: str, analisis: dict, paciente: dict):
  pdf = FPDF()
  pdf.add_page()
  pdf.set_auto_page_break(auto=True, margin=14)

  pdf.set_font("Helvetica", "B", 15)
  pdf.cell(0, 8, limpiar_texto_pdf("ROSA CERVIX AI"), ln=True)
  pdf.set_font("Helvetica", "", 10)
  pdf.cell(
      0,
      6,
      limpiar_texto_pdf("Sistema de Apoyo al Analisis de Citologia Cervical"),
      ln=True,
  )
  pdf.ln(4)

  pdf.set_font("Helvetica", "B", 11)
  pdf.cell(0, 7, limpiar_texto_pdf("Datos del Paciente y Muestra"), ln=True)
  pdf.set_font("Helvetica", "", 10)
  pdf.cell(
      0,
      6,
      limpiar_texto_pdf(
          f"Codigo: {paciente.get('codigo_paciente', '')} | Paciente:"
          f" {paciente.get('apellidos', '')}, {paciente.get('nombres', '')}"
          f" | Edad: {paciente.get('edad') or '-'}"
      ),
      ln=True,
  )
  pdf.cell(
      0,
      6,
      limpiar_texto_pdf(
          f"Muestra: {analisis.get('codigo_muestra', '')} | Fecha:"
          f" {analisis.get('fecha_analisis', '')} | Profesional:"
          f" {analisis.get('profesional', '')}"
      ),
      ln=True,
  )
  pdf.ln(3)

  pdf.set_font("Helvetica", "B", 11)
  pdf.cell(0, 7, limpiar_texto_pdf("Resultados de Deteccion / Segmentacion"), ln=True)
  pdf.set_font("Helvetica", "", 10)
  conteo = analisis.get("conteo", {})
  for clave, desc in ETIQUETAS_CLASES.items():
    pdf.cell(
        0,
        6,
        limpiar_texto_pdf(f"- {desc}: {conteo.get(clave, 0)}"),
        ln=True,
    )
  pdf.ln(3)

  if analisis.get("observaciones_medicas"):
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, limpiar_texto_pdf("Observaciones Medicas"), ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(
        0, 6, limpiar_texto_pdf(analisis["observaciones_medicas"])
    )
    pdf.ln(3)

  y_img = pdf.get_y()
  if y_img > 165:
    pdf.add_page()
    y_img = 20

  if analisis.get("ruta_original") and os.path.exists(
      analisis["ruta_original"]
  ):
    pdf.image(analisis["ruta_original"], x=14, y=y_img, w=88)
  if analisis.get("ruta_segmentada") and os.path.exists(
      analisis["ruta_segmentada"]
  ):
    pdf.image(analisis["ruta_segmentada"], x=108, y=y_img, w=88)

  pdf.output(salida_pdf)


with st.sidebar:
  st.markdown("### 🌹 ROSA CERVIX AI")
  st.caption("Sistema de Apoyo al Análisis de Citología Cervical")
  st.markdown("---")
  sec = st.radio("Navegación", SECCIONES, label_visibility="collapsed")

if sec == "Inicio":
  render_header()
  metrics = get_dashboard_metrics()
  cols = st.columns(4)
  kpis = [
      ("Pacientes registrados", metrics["total_pacientes"]),
      ("Muestras analizadas", metrics["total_analisis"]),
      ("Informes generados", metrics["total_informes"]),
      ("Casos pendientes de revisión", metrics["pendientes"]),
  ]
  for col, (titulo, valor) in zip(cols, kpis):
    with col:
      st.markdown(
          f"""
                <div class="rc-kpi-card">
                    <div class="rc-kpi-label">{titulo}</div>
                    <div class="rc-kpi-value">{valor}</div>
                </div>
                """,
          unsafe_allow_html=True,
      )

elif sec == "Registrar paciente":
  st.markdown("## Registrar paciente")
  pacientes = get_all_pacientes()
  opciones = {0: "-- Nuevo registro --"} | {
      p["id"]: f"{p['codigo_paciente']} — {p['apellidos']}, {p['nombres']}"
      for p in pacientes
  }
  edit_id = st.selectbox(
      "Seleccionar paciente para editar o crear nuevo",
      options=list(opciones.keys()),
      format_func=lambda x: opciones[x],
  )
  pac_edit = get_paciente_by_id(edit_id) if edit_id else None

  with st.form("form_registrar_paciente"):
    c1, c2 = st.columns(2)
    with c1:
      codigo_paciente = st.text_input(
          "Código único del paciente",
          value=pac_edit["codigo_paciente"] if pac_edit else "",
      )
      nombres = st.text_input(
          "Nombres",
          value=pac_edit["nombres"] if pac_edit else "",
      )
      apellidos = st.text_input(
          "Apellidos",
          value=pac_edit["apellidos"] if pac_edit else "",
      )
      edad = st.number_input(
          "Edad",
          min_value=1,
          max_value=99,
          value=int(pac_edit["edad"]) if (pac_edit and pac_edit["edad"]) else None,
          placeholder="",
      )
    with c2:
      fecha_registro = st.text_input(
          "Fecha de registro",
          value=(
              pac_edit["fecha_registro"]
              if pac_edit
              else date.today().isoformat()
          ),
      )
      fecha_nacimiento = st.text_input(
          "Fecha de nacimiento",
          value=pac_edit["fecha_nacimiento"] if pac_edit else "",
      )
      profesional_responsable = st.text_input(
          "Profesional responsable",
          value=pac_edit["profesional_responsable"] if pac_edit else "",
      )
      telefono = st.text_input(
          "Teléfono (opcional)",
          value=pac_edit["telefono"] if pac_edit else "",
      )

    observaciones = st.text_area(
        "Observaciones clínicas",
        value=pac_edit["observaciones"] if pac_edit else "",
    )
    enviar = st.form_submit_button("Guardar paciente", type="primary")

  if enviar:
    ok, msg = upsert_paciente(
        {
            "codigo_paciente": codigo_paciente,
            "nombres": nombres,
            "apellidos": apellidos,
            "edad": edad,
            "fecha_nacimiento": fecha_nacimiento,
            "telefono": telefono,
            "fecha_registro": fecha_registro,
            "profesional_responsable": profesional_responsable,
            "observaciones": observaciones,
        },
        edit_id=edit_id if edit_id else None,
    )
    if ok:
      st.success(msg)
    else:
      st.error(msg)

elif sec == "Nuevo análisis":
  st.markdown("## Nuevo análisis")

  if not os.path.exists(MODEL_PATH):
    st.error(
        f"No se encontró el archivo del modelo en `{MODEL_PATH}`. Coloca tu"
        " archivo `.pt` en la carpeta del proyecto y revisa `MODEL_FILENAME`."
    )
    st.stop()

  pacientes = get_all_pacientes()
  if not pacientes:
    st.warning("Primero registra un paciente en **Registrar paciente**.")
    st.stop()

  pac_map = {
      p["id"]: f"{p['codigo_paciente']} — {p['apellidos']}, {p['nombres']}"
      for p in pacientes
  }
  paciente_id = st.selectbox(
      "Paciente registrado",
      options=list(pac_map.keys()),
      format_func=lambda pid: pac_map[pid],
  )
  pac_sel = get_paciente_by_id(paciente_id)

  foto = st.file_uploader(
      "Selecciona una fotografía de citología cervical",
      type=["jpg", "jpeg", "png", "tif", "tiff"],
  )

  if foto is not None:
    img_orig = Image.open(foto).convert("RGB")
    st.image(img_orig, caption="Fotografía seleccionada", width="stretch")

    if st.button("Segmentar imagen", type="primary"):
      try:
        with st.spinner("Segmentando imagen..."):
          modelo = cargar_modelo(MODEL_PATH)
          t0 = time.perf_counter()
          resultados = modelo.predict(source=img_orig, conf=0.15, iou=0.45, verbose=False)
          ms = (time.perf_counter() - t0) * 1000.0
          res = resultados[0]

          img_seg = Image.fromarray(res.plot()[:, :, ::-1].copy())

          conteo = {k: 0 for k in ETIQUETAS_CLASES}
          confs_map = {k: [] for k in ETIQUETAS_CLASES}
          if res.boxes is not None and len(res.boxes) > 0:
            clases_idx = res.boxes.cls.cpu().numpy().astype(int)
            confs_arr = res.boxes.conf.cpu().numpy().astype(float)
            for cid, cval in zip(clases_idx, confs_arr):
              nombre_cls = modelo.names.get(cid, str(cid))
              conteo[nombre_cls] = conteo.get(nombre_cls, 0) + 1
              confs_map.setdefault(nombre_cls, []).append(cval * 100.0)

          confianzas = {
              k: (sum(v) / len(v) if v else 0.0) for k, v in confs_map.items()
          }

          os.makedirs(DATA_DIR, exist_ok=True)
          stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
          codigo_muestra = f"M-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
          ruta_orig = os.path.join(DATA_DIR, f"{stamp}_orig.png")
          ruta_seg = os.path.join(DATA_DIR, f"{stamp}_seg.png")
          img_orig.save(ruta_orig)
          img_seg.save(ruta_seg)

          save_analisis({
              "paciente_id": paciente_id,
              "codigo_muestra": codigo_muestra,
              "fecha_analisis": date.today().isoformat(),
              "profesional": pac_sel.get("profesional_responsable", ""),
              "observaciones_medicas": pac_sel.get("observaciones", ""),
              "ruta_original": ruta_orig,
              "ruta_segmentada": ruta_seg,
              "conteo": conteo,
              "confianzas": confianzas,
              "estado_revision": "Pendiente de revisión",
          })

        st.success(f"Segmentación completada en {ms:.1f} ms.")
        col_a, col_b = st.columns(2)
        col_a.image(img_orig, caption="Original", width="stretch")
        col_b.image(img_seg, caption="Segmentada", width="stretch")

        for clave, desc in ETIQUETAS_CLASES.items():
          st.write(
              f"- **{desc}**: {conteo.get(clave, 0)} detecciones · Confianza"
              f" promedio: {confianzas.get(clave, 0.0):.1f}%"
          )
      except Exception as err:
        st.error(f"Ocurrió un error al segmentar: {err}")

elif sec == "Expedientes clínicos":
  st.markdown("## Expedientes clínicos")
  buscar = st.text_input("Buscar paciente por código, nombre o apellido")
  lista_pac = get_all_pacientes(buscar)
  if not lista_pac:
    st.info("No hay pacientes para mostrar.")
  else:
    sel_id = st.selectbox(
        "Seleccionar expediente",
        options=[p["id"] for p in lista_pac],
        format_func=lambda pid: next(
            f"{p['codigo_paciente']} — {p['apellidos']}, {p['nombres']}"
            for p in lista_pac
            if p["id"] == pid
        ),
    )
    pac = get_paciente_by_id(sel_id)
    analisis_pac = get_analisis_list(sel_id)

    st.write(
        f"**Código:** {pac['codigo_paciente']} | **Paciente:**"
        f" {pac['apellidos']}, {pac['nombres']} | **Edad:**"
        f" {pac['edad'] or '-'}"
    )
    st.write(
        f"**Profesional responsable:** {pac['profesional_responsable'] or '-'} |"
        f" **Observaciones clínicas:** {pac['observaciones'] or '-'}"
    )

    for a in analisis_pac:
      with st.expander(
          f"{a['codigo_muestra']} · {a['fecha_analisis']} ·"
          f" {a['estado_revision']}"
      ):
        st.write(f"**Conteo:** {a['conteo']}")
        c1, c2 = st.columns(2)
        if a.get("ruta_original") and os.path.exists(a["ruta_original"]):
          c1.image(a["ruta_original"], caption="Original", width="stretch")
        if a.get("ruta_segmentada") and os.path.exists(a["ruta_segmentada"]):
          c2.image(a["ruta_segmentada"], caption="Segmentada", width="stretch")

elif sec == "Historial de análisis":
  st.markdown("## Historial de análisis")
  todos = get_analisis_list()
  if not todos:
    st.info("Aún no hay análisis guardados.")
  else:
    estados = ["Pendiente de revisión", "En revisión", "Validado"]
    for item in todos:
      c_info, c_est = st.columns([3, 1])
      with c_info:
        st.write(
            f"**{item['fecha_analisis']}** · `{item['codigo_muestra']}` ·"
            f" {item['apellidos']}, {item['nombres']} · {item['conteo']}"
        )
      with c_est:
        estado_actual = (
            item["estado_revision"]
            if item["estado_revision"] in estados
            else "Pendiente de revisión"
        )
        nuevo = st.selectbox(
            "Estado",
            estados,
            index=estados.index(estado_actual),
            key=f"estado_{item['id']}",
            label_visibility="collapsed",
        )
        if nuevo != item["estado_revision"]:
          update_estado_revision(item["id"], nuevo)
          st.rerun()

elif sec == "Informes médicos":
  st.markdown("## Informes médicos")
  todos = get_analisis_list()
  if not todos:
    st.info("Realiza un análisis primero para generar un informe PDF.")
  else:
    sel_a = st.selectbox(
        "Seleccionar análisis",
        options=[a["id"] for a in todos],
        format_func=lambda aid: next(
            f"{a['codigo_muestra']} — {a['fecha_analisis']} ({a['apellidos']},"
            f" {a['nombres']})"
            for a in todos
            if a["id"] == aid
        ),
    )
    an = next(a for a in todos if a["id"] == sel_a)
    pac = get_paciente_by_id(an["paciente_id"])

    if st.button("Generar informe PDF", type="primary"):
      pdf_dir = os.path.join(DATA_DIR, "informes")
      os.makedirs(pdf_dir, exist_ok=True)
      salida = os.path.join(pdf_dir, f"Informe_{an['codigo_muestra']}.pdf")
      generar_pdf_informe(salida, an, pac)
      update_analisis_pdf(an["id"], salida)
      an["ruta_pdf"] = salida
      st.success("Informe PDF generado.")

    if an.get("ruta_pdf") and os.path.exists(an["ruta_pdf"]):
      with open(an["ruta_pdf"], "rb") as f:
        st.download_button(
            "Descargar PDF",
            data=f.read(),
            file_name=os.path.basename(an["ruta_pdf"]),
            mime="application/pdf",
        )

elif sec == "Estadísticas":
  st.markdown("## Estadísticas")
  metrics = get_dashboard_metrics()
  todos = get_analisis_list()

  c1, c2, c3 = st.columns(3)
  c1.metric("Pacientes registrados", metrics["total_pacientes"])
  c2.metric("Muestras analizadas", metrics["total_analisis"])
  c3.metric("Casos pendientes de revisión", metrics["pendientes"])

  totales = {k: 0 for k in ETIQUETAS_CLASES}
  for a in todos:
    for k, v in a.get("conteo", {}).items():
      totales[k] = totales.get(k, 0) + int(v)

  st.subheader("Detecciones por categoría")
  for clave, desc in ETIQUETAS_CLASES.items():
    st.write(f"- **{desc}**: {totales.get(clave, 0)}")

  if any(totales.values()):
    st.bar_chart(totales)