import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from sqlalchemy import select
from app.core.database import SessionLocal, chat_sessions, chat_messages

OUTPUT_DIR = "/mnt/data/reports"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def _draw_header(c, title: str):
    c.setFont("Helvetica-Bold", 16)
    c.drawString(2 * cm, 28 * cm, title)
    c.setFont("Helvetica", 10)
    c.drawString(
        2 * cm, 27.4 * cm, "Gerado automaticamente pelo sistema de IA (pré-visualização clínica)."
    )
    c.line(2 * cm, 27 * cm, 19 * cm, 27 * cm)


def _draw_kv(c, y, k, v):
    c.setFont("Helvetica-Bold", 11)
    c.drawString(2 * cm, y, f"{k}:")
    c.setFont("Helvetica", 11)
    c.drawString(6 * cm, y, v)


def generate_preconsulta_pdf(session_id: int) -> str:
    path = os.path.join(OUTPUT_DIR, f"preconsulta_{session_id}.pdf")
    with SessionLocal.begin() as db:
        sess = (
            db.execute(select(chat_sessions).where(chat_sessions.c.id == session_id))
            .mappings()
            .first()
        )
        msgs = (
            db.execute(
                select(chat_messages)
                .where(chat_messages.c.session_id == session_id)
                .order_by(chat_messages.c.ts)
            )
            .mappings()
            .all()
        )
    c = canvas.Canvas(path, pagesize=A4)
    _draw_header(c, "Documento de Pré-Consulta")
    y = 26 * cm
    patient = (sess and sess.get("patient_name")) or "Paciente"
    _draw_kv(c, y, "Paciente", str(patient))
    y -= 0.8 * cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2 * cm, y, "Resumo das Interações:")
    y -= 0.5 * cm
    c.setFont("Helvetica", 10)
    for m in msgs[-12:]:
        role_pt = "usuário" if m['role'] == 'user' else "assistente"
        line = f"[{role_pt}] {m['content'][:120]}"
        c.drawString(2.2 * cm, y, line)
        y -= 0.5 * cm
        if y < 3 * cm:
            c.showPage()
            _draw_header(c, "Documento de Pré-Consulta")
            y = 26 * cm
    c.showPage()
    c.save()
    return path


def generate_diario_pdf(session_id: int) -> str:
    path = os.path.join(OUTPUT_DIR, f"diario_{session_id}.pdf")
    with SessionLocal.begin() as db:
        sess = (
            db.execute(select(chat_sessions).where(chat_sessions.c.id == session_id))
            .mappings()
            .first()
        )
    c = canvas.Canvas(path, pagesize=A4)
    _draw_header(c, "Diário de Dor (Mensal)")
    y = 26 * cm
    patient = (sess and sess.get("patient_name")) or "Paciente"
    _draw_kv(c, y, "Paciente", str(patient))
    y -= 1.0 * cm
    c.setFont("Helvetica", 11)
    c.drawString(
        2 * cm,
        y,
        "Modelo de diário: registre intensidade, gatilhos, atividades e observações diariamente.",
    )
    y -= 0.8 * cm
    for day in range(1, 31):
        c.drawString(
            2 * cm,
            y,
            f"Dia {day:02d}: Intensidade __/10 | Gatilhos: ______ | Atividades: ______ | Notas: ______",
        )
        y -= 0.6 * cm
        if y < 3 * cm:
            c.showPage()
            _draw_header(c, "Diário de Dor (Mensal)")
            y = 26 * cm
    c.showPage()
    c.save()
    return path
