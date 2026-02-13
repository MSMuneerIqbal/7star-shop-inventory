import os
import sys
from reportlab.lib.pagesizes import A5
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from datetime import datetime
import html

def get_khata_folder():
    """Get khata reports folder path"""
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    folder = os.path.join(base, "khata_statements")
    os.makedirs(folder, exist_ok=True)
    return folder

def generate_khata_statement(customer, transactions, start_date=None, end_date=None):
    """
    Generate PDF statement for customer khata
    transactions: list of dicts {'date', 'desc', 'debit', 'credit'} - assumed sorted by date
    """
    folder = get_khata_folder()
    safe_name = sanitize_filename(customer.name)
    filename = f"Statement_{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(folder, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=A5,
                            rightMargin=5*mm, leftMargin=5*mm,
                            topMargin=5*mm, bottomMargin=5*mm)
                            
    elements = []
    styles = getSampleStyleSheet()
    
    # helper for logo path
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    logo_path = os.path.join(base, "7star.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(base, "icons", "logo.png")
        
    # ================= HEADER =================
    logo_cell = ''
    if os.path.exists(logo_path):
        try:
            logo_cell = Image(logo_path, width=15*mm, height=15*mm)
        except: pass
        
    import config_loader as config
    header_text = Paragraph(
        f"<b><font size=11 color='#1a237e'>{config.SHOP_NAME}</font></b><br/>"
        f"<font size=7 color='#000000'>{config.SHOP_ADDRESS}</font><br/>"
        f"<font size=7 color='#000000'>MOB: {config.SHOP_MOBILE}</font>",
        ParagraphStyle('H', alignment=TA_CENTER, leading=12)
    )
    
    title_text = Paragraph(
        "<b><font size=9 color='#333333'>ACCOUNT STATEMENT</font></b>",
        ParagraphStyle('T', alignment=TA_RIGHT)
    )
    
    h_data = [[logo_cell, header_text, title_text]]
    h_table = Table(h_data, colWidths=[16*mm, 90*mm, 32*mm])
    h_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    elements.append(h_table)
    elements.append(Spacer(1, 5*mm))
    
    # ================= CUSTOMER INFO =================
    cust_style = ParagraphStyle('C', fontSize=11, leading=14)
    c_info = Paragraph(
        f"<b>Customer:</b> {customer.name}<br/>"
        f"<b>Phone:</b> {customer.phone}<br/>"
        f"<b>Address:</b> {customer.address or '-'}",
        cust_style
    )
    
    period_str = "All Time"
    if start_date and end_date:
        period_str = f"{start_date.strftime('%d-%m-%Y')} to {end_date.strftime('%d-%m-%Y')}"
        
    p_info = Paragraph(
        f"<b>Statement Date:</b> {datetime.now().strftime('%d-%m-%Y')}<br/>"
        f"<b>Period:</b> {period_str}",
        ParagraphStyle('P', fontSize=11, leading=14, alignment=TA_RIGHT)
    )
    
    c_data = [[c_info, p_info]]
    c_table = Table(c_data, colWidths=[70*mm, 65*mm])
    elements.append(c_table)
    elements.append(Spacer(1, 5*mm))
    
    # ================= LEDGER TABLE =================
    # Columns: Date | Description | Debit (Bill) | Credit (Recv) | Balance
    table_data = [['DATE', 'DESCRIPTION', 'DEBIT (BILL)', 'CREDIT (PAID)', 'BALANCE']]
    
    running_balance = 0
    total_debit = 0
    total_credit = 0
    
    # from datetime import datetime (Removed)
    
    for t in transactions:
        t_date = t['date'].strftime("%d-%m-%Y") if hasattr(t['date'], 'strftime') else str(t['date'])
        
        debit = t.get('debit', 0)
        credit = t.get('credit', 0)
        
        running_balance = running_balance + debit - credit
        total_debit += debit
        total_credit += credit
        
        # Format Description (with items if available)
        desc_text = html.escape(t['desc'])
        if 'items' in t and t['items']:
            # Create list of items
            # LIMIT items to prevent page overflow (ReportLab cannot split a single row across pages)
            max_items = 25
            items_to_show = t['items'][:max_items]
            remaining = len(t['items']) - max_items
            
            items_html_list = []
            for item in items_to_show:
                safe_model = html.escape(item['model'])
                items_html_list.append(f"&nbsp;&nbsp;<font color='#555'>• {safe_model} ({item['qty']} x {item['price']:,})</font>")
            
            items_html = "<br/>".join(items_html_list)
            
            if remaining > 0:
                items_html += f"<br/>&nbsp;&nbsp;<i>... and {remaining} more items.</i>"
                
            desc_text += f"<br/>{items_html}"
            
        desc_paragraph = Paragraph(desc_text, ParagraphStyle('Desc', fontSize=9, leading=11))
        
        # Wrap date in paragraph to prevent overflow
        date_paragraph = Paragraph(t_date, ParagraphStyle('Date', fontSize=9, leading=11))
        
        row = [
            date_paragraph,
            desc_paragraph, # Use Paragraph instead of string
            f"{debit:,.0f}" if debit > 0 else "-",
            f"{credit:,.0f}" if credit > 0 else "-",
            f"{running_balance:,.0f}"
        ]
        table_data.append(row)
        
    # TOTAL ROW
    table_data.append(['', 'TOTALS', f"{total_debit:,.0f}", f"{total_credit:,.0f}", f"{running_balance:,.0f}"])
    
    # Column widths: Date needs 22mm to fit dd-mm-yyyy, adjust others proportionally
    cw = [24*mm, 46*mm, 22*mm, 22*mm, 21*mm]
    ledger_table = Table(table_data, colWidths=cw, repeatRows=1)
    
    style = [
        ('BACKGROUND', (0,0), (-1,0), colors.navy),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('ALIGN', (2,0), (-1,-1), 'RIGHT'), # Amounts right aligned
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        
        # Total Row Style
        ('BACKGROUND', (0,-1), (-1,-1), colors.lightgrey),
        ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (4,-1), (4,-1), colors.red if running_balance > 0 else colors.green),
    ]
    
    ledger_table.setStyle(TableStyle(style))
    elements.append(ledger_table)
    
    # Footer Note
    elements.append(Spacer(1, 10*mm))
    elements.append(Paragraph("This is a computer generated statement.", ParagraphStyle('F', alignment=TA_CENTER, fontSize=8, textColor=colors.grey)))
    
    doc.build(elements)
    print(f"Statement generated: {filepath}")
    return filepath

def sanitize_filename(name):
    """Remove invalid characters from filename"""
    return "".join(c for c in name if c.isalnum() or c in (' ', '_', '-')).strip()


def generate_simple_khata_statement(customer, total_bills=0, total_paid=0, pending_amount=0):
    """
    Generate a SHORT/SIMPLE khata statement PDF
    - Does NOT show full transaction history
    - Only shows: Total Bill, Total Paid, Pending Amount
    - Ideal for long-term customers to keep PDF short
    
    total_bills: Sum of all bill amounts
    total_paid: Sum of all payments received
    pending_amount: Remaining pending (total_bills - total_paid)
    """
    folder = get_khata_folder()
    safe_name = sanitize_filename(customer.name)
    filename = f"Khata_{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(folder, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=A5,
                            rightMargin=5*mm, leftMargin=5*mm,
                            topMargin=5*mm, bottomMargin=5*mm)
    elements = []
    
    # Logo path
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    logo_path = os.path.join(base, "7star.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(base, "icons", "logo.png")
    
    # ================= HEADER =================
    logo_cell = ''
    if os.path.exists(logo_path):
        try:
            logo_cell = Image(logo_path, width=15*mm, height=15*mm)
        except: pass
    
    import config_loader as config
    header_text = Paragraph(
        f"<b><font size=11 color='#1a237e'>{config.SHOP_NAME}</font></b><br/>"
        f"<font size=7 color='#000000'>{config.SHOP_ADDRESS}</font><br/>"
        f"<font size=7 color='#000000'>MOB: {config.SHOP_MOBILE}</font>",
        ParagraphStyle('H', alignment=TA_CENTER, leading=12)
    )
    title_text = Paragraph("<b><font size=9 color='#333333'>KHATA SLIP</font></b>",
                           ParagraphStyle('T', alignment=TA_RIGHT))
    
    h_table = Table([[logo_cell, header_text, title_text]], colWidths=[16*mm, 90*mm, 32*mm])
    h_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    elements.append(h_table)
    elements.append(Spacer(1, 5*mm))
    
    # ================= CUSTOMER INFO =================
    cust_style = ParagraphStyle('C', fontSize=11, leading=14)
    c_info = Paragraph(
        f"<b>Customer:</b> {html.escape(customer.name)}<br/>"
        f"<b>Phone:</b> {html.escape(customer.phone or '-')}<br/>"
        f"<b>Address:</b> {html.escape(customer.address or '-')}",
        cust_style
    )
    date_info = Paragraph(
        f"<b>Date:</b> {datetime.now().strftime('%d-%m-%Y')}",
        ParagraphStyle('P', fontSize=11, leading=14, alignment=TA_RIGHT)
    )
    c_table = Table([[c_info, date_info]], colWidths=[80*mm, 55*mm])
    elements.append(c_table)
    elements.append(Spacer(1, 8*mm))
    
    # ================= SIMPLE SUMMARY (No history, no item details) =================
    summary_data = [
        ['TOTAL BILL:', f"Rs. {total_bills:,.0f}"],
        ['TOTAL PAID:', f"Rs. {total_paid:,.0f}"],
        ['PENDING AMOUNT:', f"Rs. {pending_amount:,.0f}"],
    ]
    
    summary_table = Table(summary_data, colWidths=[70*mm, 65*mm])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (0,-1), 'LEFT'),
        ('ALIGN', (1,0), (1,-1), 'RIGHT'),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('LINEBELOW', (0,0), (-1,0), 0.5, colors.grey),
        ('LINEBELOW', (0,1), (-1,1), 0.5, colors.grey),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#fff3cd')),
        ('TEXTCOLOR', (1,-1), (1,-1), colors.red if pending_amount > 0 else colors.green),
        ('BOX', (0,-1), (-1,-1), 1.5, colors.orange),
    ]))
    elements.append(summary_table)
    
    # Footer
    elements.append(Spacer(1, 10*mm))
    elements.append(Paragraph("Thank you for your business!", 
                              ParagraphStyle('F', alignment=TA_CENTER, fontSize=9, textColor=colors.grey)))
    
    doc.build(elements)
    print(f"Simple Khata Statement generated: {filepath}")
    return filepath


def generate_bill_summary_report(customer, bills_data):
    """
    Generate a summary report for selected bills
    bills_data: list of dicts {'date', 'bill_no', 'items':[], 'amount', 'status'}
    """
    folder = get_khata_folder()
    safe_name = sanitize_filename(customer.name)
    filename = f"Bill_Report_{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    filepath = os.path.join(folder, filename)
    
    doc = SimpleDocTemplate(filepath, pagesize=A5,
                            rightMargin=5*mm, leftMargin=5*mm,
                            topMargin=5*mm, bottomMargin=5*mm)
    elements = []
    
    # ... header ...
    styles = getSampleStyleSheet()
    # helper for logo path
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    logo_path = os.path.join(base, "7star.png")
    if not os.path.exists(logo_path): logo_path = os.path.join(base, "icons", "logo.png")
    
    logo_cell = ''
    if os.path.exists(logo_path):
        try: logo_cell = Image(logo_path, width=15*mm, height=15*mm)
        except: pass
        
    import config_loader as config
    header_text = Paragraph(
        f"<b><font size=11 color='#1a237e'>{config.SHOP_NAME}</font></b><br/>"
        f"<font size=7 color='#000000'>{config.SHOP_ADDRESS}</font><br/>"
        f"<font size=7 color='#000000'>MOB: {config.SHOP_MOBILE}</font>",
        ParagraphStyle('H', alignment=TA_CENTER, leading=12)
    )
    title_text = Paragraph("<b><font size=9>ORDERS SUMMARY</font></b>", ParagraphStyle('T', alignment=TA_RIGHT))
    
    h_table = Table([[logo_cell, header_text, title_text]], colWidths=[16*mm, 90*mm, 32*mm])
    h_table.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
    elements.append(h_table)
    elements.append(Spacer(1, 5*mm))
    
    # 2. Customer Info
    elements.append(Paragraph(f"<b>Customer:</b> {html.escape(customer.name)} ({html.escape(customer.phone)})", styles["Normal"]))
    elements.append(Spacer(1, 3*mm))
    
    # 3. Table Header
    # Columns: Date | Bill # | Details | Status | Total | Due
    table_data = [['DATE', 'BILL #', 'ITEMS / DETAILS', 'STATUS', 'TOTAL', 'DUE']]
    
    grand_total = 0
    total_due = 0
    
    for b in bills_data:
        date_str = b['date'].strftime("%d-%m-%Y")
        
        # Format Items
        desc_text = ""
        if b['items']:
            # LIMIT items
            max_items = 25
            items_to_show = b['items'][:max_items]
            remaining = len(b['items']) - max_items
            
            items_html_list = []
            for i in items_to_show:
                safe_model = html.escape(i['model'])
                # Include item date if available
                item_date_str = ""
                if i.get('item_date'):
                    item_date_str = f"<font size=7 color='#0d6efd'>[{i['item_date'].strftime('%d-%m')}]</font> "
                items_html_list.append(f"• {item_date_str}{safe_model} <font size=8>({i['qty']} x {i['price']})</font>")
            
            items_list = "<br/>".join(items_html_list)
            
            if remaining > 0:
                items_list += f"<br/>&nbsp;&nbsp;<i>... and {remaining} more items.</i>"
                
            desc_text = items_list
        
        desc_para = Paragraph(desc_text, ParagraphStyle('d', fontSize=9, leading=10))
        
        # Status Color
        status = b['status']
        s_color = "black"
        if status == "Paid": s_color = "green"
        elif status == "Partial": s_color = "orange"
        elif status == "Due": s_color = "red"
        
        status_para = Paragraph(f"<b><font color='{s_color}'>{status}</font></b>", styles["Normal"])
        
        # Calculate remaining due amount
        full_amount = b['amount']
        paid_amount = b.get('paid_amount', 0) or 0
        remaining_due = full_amount - paid_amount
        
        grand_total += full_amount
        
        # Display due based on status
        if status == "Paid":
            display_due = "-"  # Nothing to show for paid
        else:
            display_due = f"{remaining_due:,.0f}"
            total_due += remaining_due
            
        # Wrap Bill # in Paragraph to prevent overlap
        bill_para = Paragraph(html.escape(b['bill_no']), ParagraphStyle('b_no', fontSize=9))
        
        row = [
            Paragraph(date_str, ParagraphStyle('date', fontSize=9)),
            bill_para,
            desc_para,
            status_para,
            f"{full_amount:,.0f}",
            display_due
        ]
        table_data.append(row)
        
    # Total Row
    table_data.append(['', '', '', 'TOTAL:', f"{grand_total:,.0f}", f"{total_due:,.0f}"])
    
    # Style - 6 columns: DATE | BILL # | ITEMS | STATUS | TOTAL | DUE
    cw = [22*mm, 20*mm, 45*mm, 16*mm, 18*mm, 18*mm]
    t = Table(table_data, colWidths=cw, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.navy),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (3,-1), 'LEFT'),
        ('ALIGN', (4,0), (-1,-1), 'RIGHT'), # TOTAL and DUE columns right-aligned
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        
        # Footer
        ('BACKGROUND', (0,-1), (-1,-1), colors.lightgrey),
        ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (-1,-1), (-1,-1), colors.red),
    ]))
    
    elements.append(t)
    doc.build(elements)
    print(f"Bill Report generated: {filepath}")
    return filepath
