"""
RetailMind AI — ReportLab PDF Report Generator.

Generates polished, executive-ready PDF reports directly from live DB data:
  - sales: Executive Sales & Revenue Intelligence Report
  - inventory: Smart Inventory Health & Replenishment Report
  - customers: Customer Intelligence, RFM & Churn Report
  - forecasts: AI Demand Forecasting Accuracy & Horizon Report
  - risks: Retail Risk Radar & Anomaly Report
"""
from __future__ import annotations

import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.db import query_all, query_one

PRIMARY = colors.HexColor("#1E1B4B")
ACCENT = colors.HexColor("#6366F1")
TEAL = colors.HexColor("#06B6D4")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")
TEXT = colors.HexColor("#0F172A")


def _build_pdf(title: str, subtitle: str, kpis: list[tuple[str, str]], headers: list[str], rows: list[list[str]], col_widths=None) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=landscape(A4),
        leftMargin=1.4 * cm, rightMargin=1.4 * cm, topMargin=1.3 * cm, bottomMargin=1.2 * cm,
        title=title,
    )
    styles = getSampleStyleSheet()
    story = []

    header_tbl = Table(
        [[
            Paragraph(f"<font size='18' color='white'><b>RetailMind AI</b></font> &nbsp; <font size='10' color='#A5B4FC'>{title}</font>", styles["Normal"]),
            Paragraph(f"<font size='8' color='#E0E7FF'>Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}</font>", styles["Normal"]),
        ]],
        colWidths=[20 * cm, 6.8 * cm],
    )
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("LINEBELOW", (0, 0), (-1, -1), 3, TEAL),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 0.35 * cm))
    story.append(Paragraph(subtitle, ParagraphStyle("Sub", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#475569"))))
    story.append(Spacer(1, 0.4 * cm))

    # KPI Row
    if kpis:
        kpi_cells = [
            [
                Paragraph(f"<font size='8' color='#64748B'>{lbl}</font><br/><font size='13' color='#1E1B4B'><b>{val}</b></font>", styles["Normal"])
                for lbl, val in kpis
            ]
        ]
        kw = 26.8 / len(kpis)
        kpi_tbl = Table(kpi_cells, colWidths=[kw * cm] * len(kpis))
        kpi_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.75, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(kpi_tbl)
        story.append(Spacer(1, 0.5 * cm))

    # Data table
    data = [headers] + rows
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTSIZE", (0, 1), (-1, -1), 7.8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TEXTCOLOR", (0, 1), (-1, -1), TEXT),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(
        "<font size='7.5' color='#94A3B8'>RetailMind AI — \"Think Smarter. Predict Better. Retail Smarter.\" | Live database intelligence export.</font>",
        styles["Normal"],
    ))
    doc.build(story)
    return buf.getvalue()


def generate_report_pdf(report_type: str) -> tuple[str, bytes]:
    rt = report_type.lower().strip()
    if rt == "sales":
        ov = query_one("SELECT ROUND(SUM(total_amount),2) AS rev, ROUND(SUM(gross_profit),2) AS gp, COUNT(*) AS ord, ROUND(AVG(total_amount),2) AS aov FROM sales WHERE status != 'Cancelled'")
        rows_db = query_all("SELECT store_name, city, region, orders, revenue, gross_profit, margin_pct FROM vw_store_performance ORDER BY revenue DESC")
        pdf = _build_pdf(
            "Sales & Revenue Intelligence Report",
            "Executive store-by-store performance summary calculated from completed retail transactions.",
            [
                ("Total Revenue", f"INR {ov['rev']:,.0f}"),
                ("Gross Profit", f"INR {ov['gp']:,.0f}"),
                ("Total Orders", f"{int(ov['ord']):,}"),
                ("Avg Order Value", f"INR {ov['aov']:,.0f}"),
            ],
            ["Store Name", "City", "Region", "Orders", "Revenue (INR)", "Gross Profit (INR)", "Margin %"],
            [[r["store_name"], r["city"], r["region"], f"{int(r['orders']):,}", f"{r['revenue']:,.0f}", f"{r['gross_profit']:,.0f}", f"{r['margin_pct']:.1f}%"] for r in rows_db],
        )
        return "RetailMind_Sales_Report.pdf", pdf

    if rt == "inventory":
        ov = query_one("SELECT COUNT(*) AS tot, SUM(CASE WHEN stock_status='Critical' THEN 1 ELSE 0 END) AS crit, SUM(CASE WHEN stock_status='Low' THEN 1 ELSE 0 END) AS low, SUM(CASE WHEN stock_status='Healthy' THEN 1 ELSE 0 END) AS hlt FROM inventory")
        rows_db = query_all("SELECT product_name, store_name, stock_qty, reorder_point, avg_daily_sales, days_of_supply, stock_status, recommended_reorder_qty FROM vw_inventory_health WHERE stock_status IN ('Critical','Low') ORDER BY days_of_supply ASC LIMIT 30")
        pdf = _build_pdf(
            "Smart Inventory Guardian Report",
            "Critical and low-stock SKUs prioritized by remaining days of supply with AI reorder quantities.",
            [
                ("Tracked SKUs", f"{int(ov['tot']):,}"),
                ("Critical Stock", f"{int(ov['crit']):,}"),
                ("Low Stock", f"{int(ov['low']):,}"),
                ("Healthy Stock", f"{int(ov['hlt']):,}"),
            ],
            ["Product", "Store", "Stock", "ROP", "Daily Vel.", "Days Supply", "Status", "Rec. Qty"],
            [[r["product_name"][:34], r["store_name"][:22], str(r["stock_qty"]), str(r["reorder_point"]), f"{r['avg_daily_sales']:.2f}", f"{r['days_of_supply']:.1f}", r["stock_status"], str(r["recommended_reorder_qty"])] for r in rows_db],
        )
        return "RetailMind_Inventory_Report.pdf", pdf

    if rt == "customers":
        ov = query_one("SELECT COUNT(*) AS tot, ROUND(SUM(clv_estimate),0) AS clv, SUM(CASE WHEN churn_risk IN ('Critical','High') THEN 1 ELSE 0 END) AS risk FROM customer_segments")
        rows_db = query_all("SELECT c.customer_code, c.full_name, c.city, cs.cluster_label, cs.recency_days, cs.frequency, ROUND(cs.monetary_value,0) AS spend, ROUND(cs.churn_prob*100,1) AS churn, cs.churn_risk, ROUND(cs.clv_estimate,0) AS clv FROM customer_segments cs JOIN customers c ON c.customer_id=cs.customer_id ORDER BY cs.monetary_value DESC LIMIT 30")
        pdf = _build_pdf(
            "Customer Intelligence & Churn Report",
            "Top customers by spend with K-Means segmentation, Random Forest churn probability, and 12-month CLV.",
            [
                ("Segmented Customers", f"{int(ov['tot']):,}"),
                ("High/Critical Churn", f"{int(ov['risk']):,}"),
                ("Total Projected CLV", f"INR {ov['clv']:,.0f}"),
            ],
            ["Code", "Name", "City", "Cluster", "Recency(d)", "Orders", "Spend", "Churn%", "Risk", "CLV"],
            [[r["customer_code"], r["full_name"], r["city"], r["cluster_label"][:20], str(r["recency_days"]), str(r["frequency"]), f"{r['spend']:,.0f}", f"{r['churn']}%", r["churn_risk"], f"{r['clv']:,.0f}"] for r in rows_db],
        )
        return "RetailMind_Customers_Report.pdf", pdf

    if rt == "forecasts":
        reg = query_one("SELECT algorithm, metrics_json FROM model_registry WHERE model_key='demand_forecaster'")
        import json
        m = json.loads(reg["metrics_json"]) if reg and isinstance(reg["metrics_json"], str) else (reg["metrics_json"] if reg else {})
        rows_db = query_all("SELECT forecast_date, ROUND(SUM(predicted_qty),1) AS pq, ROUND(SUM(lower_bound),1) AS lo, ROUND(SUM(upper_bound),1) AS hi, ROUND(SUM(predicted_revenue),0) AS rev, MAX(model_name) AS mdl FROM demand_forecasts WHERE actual_qty IS NULL AND horizon_type='daily' GROUP BY forecast_date ORDER BY forecast_date ASC LIMIT 28")
        pdf = _build_pdf(
            "AI Demand Forecasting Report",
            "28-day forward demand projections with confidence bounds and holdout regression accuracy metrics.",
            [
                ("Active Model", str(m.get("winner", "XGBoost"))),
                ("MAE", str(m.get("mae", "N/A"))),
                ("RMSE", str(m.get("rmse", "N/A"))),
                ("R2 Score", str(m.get("r2", "N/A"))),
            ],
            ["Forecast Date", "Predicted Units", "Lower Bound", "Upper Bound", "Predicted Rev (INR)", "Model"],
            [[r["forecast_date"], f"{r['pq']:,.1f}", f"{r['lo']:,.1f}", f"{r['hi']:,.1f}", f"{r['rev']:,.0f}", r["mdl"]] for r in rows_db],
        )
        return "RetailMind_Forecast_Report.pdf", pdf

    # risks
    ov = query_one("SELECT COUNT(*) AS tot, SUM(CASE WHEN severity='Critical' THEN 1 ELSE 0 END) AS crit, SUM(CASE WHEN severity='High' THEN 1 ELSE 0 END) AS hi, ROUND(AVG(risk_score),1) AS avg_s FROM risk_alerts")
    rows_db = query_all("SELECT alert_code, risk_type, severity, risk_score, title, detection_method, status FROM risk_alerts ORDER BY risk_score DESC LIMIT 30")
    pdf = _build_pdf(
        "Retail Risk Radar & Anomaly Report",
        "Isolation Forest anomalies, return spikes, stock shortages, and churn surges prioritized by risk score.",
        [
            ("Total Alerts", f"{int(ov['tot']):,}"),
            ("Critical", f"{int(ov['crit']):,}"),
            ("High", f"{int(ov['hi']):,}"),
            ("Avg Risk Score", str(ov["avg_s"] or 0)),
        ],
        ["Code", "Type", "Severity", "Score", "Title", "Method", "Status"],
        [[r["alert_code"], r["risk_type"], r["severity"], str(r["risk_score"]), r["title"][:44], r["detection_method"], r["status"]] for r in rows_db],
    )
    return "RetailMind_Risk_Report.pdf", pdf
