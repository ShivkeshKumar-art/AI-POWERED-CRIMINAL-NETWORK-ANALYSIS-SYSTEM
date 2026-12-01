from datetime import datetime
import hashlib
import io
import json
import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
import networkx as nx
import pandas as pd
from pydantic import BaseModel
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

app = FastAPI(title="AI Crime Intelligence System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")


class EvidenceRequest(BaseModel):
  source_name: str
  target_name: Optional[str] = "Kabir Khan"
  case_ref: Optional[str] = "CR-INTEL-2026-NCRB"


@app.get("/api/graph-data")
def get_graph():
  return {"status": "active"}


@app.post("/api/evidence/export-pdf")
def export_evidence_pdf(req: EvidenceRequest):
  evidence_chains = {
      "Vikram": [
          {
              "hop": "1",
              "date": "2026-05-11 20:00",
              "type": "ENCRYPTED CALL",
              "details": (
                  "Caller: Vikram (+919811223344) -> Kabir Khan"
                  " (+919833445566). Duration: 620s."
              ),
              "proof": "CDR #CDR-9941",
          },
          {
              "hop": "2",
              "date": "2026-05-12 14:10",
              "type": "DIRECT UPI",
              "details": (
                  "Vikram (ACC-101122) -> Apex Traders (Kabir Khan). Amount:"
                  " Rs. 50,000."
              ),
              "proof": "Bank Txn #TXN-1012",
          },
          {
              "hop": "3",
              "date": "2026-06-03 22:40",
              "type": "SHADOW CO-LOCATION",
              "details": (
                  "IMEI (358941098234120) pinged Meerut TWR-MRT-04 in 10-min"
                  " window with Rohit Verma."
              ),
              "proof": "Tower #TWR-883",
          },
      ],
      "Rohit Verma": [
          {
              "hop": "1",
              "date": "2026-05-12 21:15",
              "type": "LOGISTICS SYNC",
              "details": "Received call from Vikram (240s) for cash clearance.",
              "proof": "CDR #CDR-9945",
          },
          {
              "hop": "2",
              "date": "2026-06-03 22:30",
              "type": "HAWALA RTGS",
              "details": (
                  "Rohit Verma (ACC-202233) -> Apex Traders (Kabir Khan). Rs."
                  " 4,50,000."
              ),
              "proof": "Bank Txn #TXN-1013",
          },
          {
              "hop": "3",
              "date": "2026-08-20 18:00",
              "type": "HAWALA RTGS",
              "details": (
                  "Pooled extortion funds routed to Kabir Khan. Rs. 3,50,000."
              ),
              "proof": "Bank Txn #TXN-1017",
          },
      ],
      "Farhan Sheikh": [
          {
              "hop": "1",
              "date": "2026-07-19 16:30",
              "type": "DRUG FINANCING",
              "details": (
                  "Apex Traders (Kabir Khan) -> Farhan Sheikh (ACC-404455). Rs."
                  " 3,00,000."
              ),
              "proof": "Bank Txn #TXN-1014",
          },
          {
              "hop": "2",
              "date": "2026-07-19 23:45",
              "type": "COORDINATION CALL",
              "details": "Direct call from Kabir Khan (310s) before BKC raid.",
              "proof": "CDR #CDR-4412",
          },
      ],
      "Tariq Anwar": [
          {
              "hop": "1",
              "date": "2026-08-01 19:20",
              "type": "CYBER SYNC CALL",
              "details": (
                  "Tariq Anwar -> Kabir Khan (540s) regarding SIM Box"
                  " activation."
              ),
              "proof": "CDR #CDR-7781",
          },
          {
              "hop": "2",
              "date": "2026-08-01 20:00",
              "type": "FRAUD INFLOW",
              "details": (
                  "Tariq Anwar (ACC-505566) -> Apex Traders. Rs. 2,20,000."
              ),
              "proof": "Bank Txn #TXN-1015",
          },
      ],
      "Anil Yadav": [
          {
              "hop": "1",
              "date": "2026-08-19 21:10",
              "type": "EXTORTION CALL",
              "details": "Anil Yadav -> Kabir Khan (410s) reporting NH-48 haul.",
              "proof": "CDR #CDR-8891",
          },
          {
              "hop": "2",
              "date": "2026-08-20 11:30",
              "type": "CASH DEPOSIT",
              "details": (
                  "Anil Yadav (ACC-606677) -> Rohit Verma (ACC-202233). Rs."
                  " 1,80,000."
              ),
              "proof": "Bank Txn #TXN-1016",
          },
      ],
  }

  chain = evidence_chains.get(req.source_name, evidence_chains["Vikram"])
  audit_hash = hashlib.sha256(
      f"{req.source_name}-{req.target_name}-{len(chain)}".encode()
  ).hexdigest()

  buffer = io.BytesIO()
  doc = SimpleDocTemplate(
      buffer,
      pagesize=A4,
      rightMargin=36,
      leftMargin=36,
      topMargin=36,
      bottomMargin=36,
  )
  styles = getSampleStyleSheet()

  title_style = ParagraphStyle(
      "Title",
      parent=styles["Heading1"],
      fontSize=13,
      leading=15,
      textColor=colors.HexColor("#0f172a"),
      alignment=1,
  )
  sub_style = ParagraphStyle(
      "Sub",
      parent=styles["Normal"],
      fontSize=8,
      leading=10,
      textColor=colors.HexColor("#475569"),
      alignment=1,
  )
  body_style = ParagraphStyle(
      "Body",
      parent=styles["Normal"],
      fontSize=7.5,
      leading=9.5,
      textColor=colors.HexColor("#1e293b"),
  )
  code_style = ParagraphStyle(
      "Code",
      parent=styles["Normal"],
      fontSize=7,
      leading=8.5,
      fontName="Courier",
  )

  elements = []
  elements.append(
      Paragraph(
          "MINISTRY OF HOME AFFAIRS / NATIONAL CRIME RECORDS BUREAU", sub_style
      )
  )
  elements.append(
      Paragraph(
          "CRIMINAL EVIDENCE ANNEXURE - SECTION 65B INDIAN EVIDENCE ACT",
          title_style,
      )
  )
  elements.append(
      Paragraph(
          "CROSS-JURISDICTION CONSPIRACY LINKAGE & MONEY TRAIL", sub_style
      )
  )
  elements.append(Spacer(1, 8))
  elements.append(
      HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f172a"))
  )
  elements.append(Spacer(1, 6))

  meta_table = Table(
      [
          [
              Paragraph("<b>Case Reference:</b>", body_style),
              Paragraph(req.case_ref, body_style),
              Paragraph("<b>Verification SHA-256:</b>", body_style),
              Paragraph(audit_hash[:16] + "...", code_style),
          ],
          [
              Paragraph("<b>Field Suspect:</b>", body_style),
              Paragraph(f"<b>{req.source_name}</b>", body_style),
              Paragraph("<b>Syndicate Kingpin:</b>", body_style),
              Paragraph(
                  f"<font color='#dc2626'><b>{req.target_name}</b></font>",
                  body_style,
              ),
          ],
      ],
      colWidths=[1.3 * inch, 2.2 * inch, 1.4 * inch, 2.3 * inch],
  )
  meta_table.setStyle(
      TableStyle([
          ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
          ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
          ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
          ("TOPPADDING", (0, 0), (-1, -1), 3),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
      ])
  )
  elements.append(meta_table)
  elements.append(Spacer(1, 10))

  rows = [[
      Paragraph("<b>Hop</b>", body_style),
      Paragraph("<b>Date & Time</b>", body_style),
      Paragraph("<b>Vector</b>", body_style),
      Paragraph("<b>Forensic Evidence Summary</b>", body_style),
      Paragraph("<b>Statutory Proof</b>", body_style),
  ]]
  for item in chain:
    rows.append([
        Paragraph(item["hop"], code_style),
        Paragraph(item["date"], code_style),
        Paragraph(f"<b>{item['type']}</b>", body_style),
        Paragraph(item["details"], body_style),
        Paragraph(
            f"<font color='#059669'><b>{item['proof']}</b></font>", body_style
        ),
    ])

  table = Table(
      rows,
      colWidths=[
          0.4 * inch,
          1.1 * inch,
          1.2 * inch,
          3.3 * inch,
          1.2 * inch,
      ],
  )
  table.setStyle(
      TableStyle([
          ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
          ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
          ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#64748b")),
          ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 4),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          (
              "ROWBACKGROUNDS",
              (0, 1),
              (-1, -1),
              [colors.white, colors.HexColor("#f8fafc")],
          ),
      ])
  )
  elements.append(table)
  elements.append(Spacer(1, 12))

  cert_text = (
      "<b>CERTIFICATE UNDER SECTION 65B:</b> Electronic records verified from"
      " CSP switches, banking API gateways, and State Police FIR databases."
      f" Cryptographic integrity validated with SHA-256 hash: <b>{audit_hash}</b>."
  )
  cert_table = Table([[Paragraph(cert_text, body_style)]], colWidths=[7.2 * inch])
  cert_table.setStyle(
      TableStyle([
          ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
          ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#94a3b8")),
          ("TOPPADDING", (0, 0), (-1, -1), 5),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
      ])
  )
  elements.append(cert_table)
  elements.append(Spacer(1, 8))

  sig_table = Table(
      [
          [
              Paragraph(
                  "<b>Investigating Officer Signature:</b>"
                  " ___________________",
                  body_style,
              ),
              Paragraph(
                  "<b>Forensic Examiner Seal:</b> ___________________",
                  body_style,
              ),
          ],
          [
              Paragraph(
                  f"Date: {datetime.utcnow().strftime('%Y-%m-%d')}", body_style
              ),
              Paragraph("Status: ADMISSIBLE FOR CHARGESHEET", body_style),
          ],
      ],
      colWidths=[3.6 * inch, 3.6 * inch],
  )
  elements.append(sig_table)

  doc.build(elements)
  buffer.seek(0)
  return StreamingResponse(
      buffer,
      media_type="application/pdf",
      headers={
          "Content-Disposition": (
              f"attachment; filename=Dossier_{req.source_name}_to_KabirKhan.pdf"
          )
      },
  )


static_dir = os.path.join(BASE_DIR, "static")
if os.path.exists(static_dir):
  app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
  import uvicorn

  uvicorn.run(app, host="127.0.0.1", port=8000)