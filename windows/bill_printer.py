"""
Standard Bill Printer Module for A5 Paper
Supports standard printers with PDF generation
Customized Invoice Format matching reference design

NOTE: Only PDF bills are generated (no TXT files)
"""
import os
import sys
from datetime import datetime


def get_bills_folder():
    """Get bills folder path"""
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    bills_folder = os.path.join(base, "bills")
    os.makedirs(bills_folder, exist_ok=True)
    return bills_folder


def print_bill(bill, items):
    """
    Print bill to standard printer
    Saves as PDF only (no TXT files)
    Uses Windows print dialog to select printer and settings
    """

    # Save as PDF only (no TXT)
    pdf_filepath = save_bill_as_pdf(bill, items)

    # Try Windows printing with PDF (better quality)
    if sys.platform.startswith('win') and pdf_filepath and os.path.exists(pdf_filepath):
        try:
            # Try to print PDF
            os.startfile(pdf_filepath, "print")
            return True
        except Exception as e:
            # If printing fails (no printer), just open the PDF file for viewing
            try:
                os.startfile(pdf_filepath)  # Open PDF with default viewer
                print(f"No printer found. PDF opened: {pdf_filepath}")
                return True
            except Exception as e2:
                print(f"Could not open PDF: {e2}")

    # Fallback: just save the PDF
    if pdf_filepath:
        print(f"Bill saved to: {pdf_filepath}")
    return False


def save_bill_as_pdf(bill, items):
    """
    Save bill as PDF with logo - Customized Invoice Format
    Matches the reference bill design exactly
    """
    try:
        from reportlab.lib.pagesizes import A5
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    except ImportError:
        print("reportlab not installed. Cannot create PDF.")
        return None

    # Save PDF to bills folder
    bills_folder = get_bills_folder()
    pdf_filename = f"{bill.bill_number}.pdf"
    pdf_filepath = os.path.join(bills_folder, pdf_filename)

    # Create PDF document with A5 size (148mm x 210mm) - fits A5 paper
    doc = SimpleDocTemplate(pdf_filepath, pagesize=A5,
                            rightMargin=5*mm, leftMargin=5*mm,
                            topMargin=5*mm, bottomMargin=5*mm)

    # Container for PDF elements
    elements = []
    styles = getSampleStyleSheet()

    # Get base path for logo
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    # Try multiple logo paths
    logo_path = os.path.join(base, "7star.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(base, "icons", "logo.png")

    # ==================== HEADER SECTION ====================
    # Logo on left, Shop name in center, empty right (for balance)
    logo_cell = ''
    if os.path.exists(logo_path):
        try:
            logo_cell = Image(logo_path, width=20*mm, height=20*mm)
        except:
            pass

    # Shop name and details - styled like reference
    import config_loader as config
    # Shop name and details - centered with proper spacing
    header_text = Paragraph(
        f"<b><font size=11 color='#1a237e'>{config.SHOP_NAME}</font></b><br/>"
        f"<font size=7 color='#000000'>{config.SHOP_ADDRESS}</font><br/>"
        f"<font size=7 color='#000000'>MOB: {config.SHOP_MOBILE.replace(chr(10), '<br/>MOB: ')}</font>",
        ParagraphStyle('HeaderText', alignment=TA_CENTER, leading=11)
    )

    # INVOICE title on right side
    invoice_title = Paragraph(
        "<b><font size=14 color='#333333'><i>INVOICE</i></font></b>",
        ParagraphStyle('InvoiceTitle', alignment=TA_RIGHT)
    )

    header_data = [[logo_cell, header_text, invoice_title]]
    header_table = Table(header_data, colWidths=[18*mm, 88*mm, 28*mm])
    header_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 8*mm))

    # ==================== CUSTOMER INFO & BILL INFO ====================
    # Left side: Customer details, Right side: Date, Bill No, Time
    
    customer_style = ParagraphStyle('CustomerInfo', fontSize=9, leading=11)
    bill_info_style = ParagraphStyle('BillInfo', fontSize=9, leading=11, alignment=TA_RIGHT)
    
    # Customer info on left
    customer_name = bill.customer_name if bill.customer_name else ""
    customer_phone = bill.customer_phone if bill.customer_phone else ""
    
    # Get user name from bill (default to Admin if not set)
    user_name = getattr(bill, 'user_name', 'Admin') or 'Admin'
    
    left_info = Paragraph(
        f"<b>Customer Name:</b> <u>{customer_name}</u><br/>"
        f"<b>MOBILE:</b> <u>{customer_phone}</u><br/>"
        f"<b>USER:</b> <u>{user_name}</u>",
        customer_style
    )
    
    # Bill info on right
    right_info = Paragraph(
        f"<b>DATE:</b> {bill.created_date.strftime('%d/%m/%Y')}<br/>"
        f"<b>BILL NO:</b> {bill.bill_number}<br/>"
        f"<b>TIME:</b> {bill.created_date.strftime('%H:%M:%S')}",
        bill_info_style
    )
    
    info_data = [[left_info, right_info]]
    info_table = Table(info_data, colWidths=[70*mm, 60*mm])
    info_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 3*mm))
    
    # Page indicator
    page_text = Paragraph(
        "<font size=9>Page 1 of 1</font>",
        ParagraphStyle('PageInfo', alignment=TA_CENTER)
    )
    elements.append(page_text)
    elements.append(Spacer(1, 5*mm))

    # ==================== ITEMS TABLE ====================
    # Header row with yellow/gold background like reference
    table_data = [['ITEM NAME', 'BRAND/TYPE', 'QTY', 'RATE', 'AMOUNT']]

    for item in items:
        model = item['model']
        if len(model) > 30:
            model = model[:29] + "."
        
        # Brand/Placement info - matching preview format (e.g., DELL-INT)
        brand = item.get('brand', '') or ''
        placement = item.get('placement', '') or ''
        description = item.get('description', '') or ''

        if item.get('is_custom'):
            brand_info = 'Custom'
            if description and len(description) <= 12:
                brand_info = description[:12]
        else:
            brand_info = brand[:8] if brand else ''
            if placement and len(brand_info) < 10:
                brand_info += f"-{placement[:3]}"

        if len(brand_info) > 12:
            brand_info = brand_info[:11] + "."

        table_data.append([
            model,
            brand_info,
            str(item['qty']),
            f"{item['price']:,.2f}",
            f"{item['total']:,.0f}"
        ])

    # No empty rows - only show actual products to maximize space

    items_table = Table(table_data, colWidths=[45*mm, 25*mm, 15*mm, 20*mm, 23*mm])
    items_table.setStyle(TableStyle([
        # Header styling - yellow/gold background like reference
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#DAA520')),  # Golden color
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        # Body styling - compact for more items
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        # Grid
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, colors.black),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 3*mm))

    # ==================== FOOTER/TOTALS SECTION ====================
    total_items = len([i for i in items if i['model']])  # Count actual items
    
    # Left section: Bill number and totals info
    # Right section: Amount calculations
    
    # Calculate values
    bill_balance = bill.total_amount
    present_balance = bill.net_amount
    
    # Create footer table matching reference layout
    footer_data = [
        [f"{bill.bill_number}", f"TOTAL ITEMS: {total_items}", '', 'AMOUNT', f"{bill.total_amount:,.0f}"],
        ['', '', '', '', ''],
        ['', 'BILL BALANCE', f"{bill_balance:,.0f}", '', ''],
        ['', 'PRESENT BALANCE', f"{present_balance:,.0f}", 'NET AMOUNT', f"{bill.net_amount:,.0f}"],
    ]
    
    footer_table = Table(footer_data, colWidths=[20*mm, 30*mm, 25*mm, 30*mm, 25*mm])
    footer_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('FONTNAME', (3, 0), (3, -1), 'Helvetica-Bold'),
        ('FONTNAME', (-1, -1), (-1, -1), 'Helvetica-Bold'),
        ('ALIGN', (0, 0), (1, -1), 'LEFT'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        # Box around amount section
        ('BOX', (3, 0), (-1, 0), 1, colors.black),
        ('BOX', (3, -1), (-1, -1), 1, colors.black),
        ('BACKGROUND', (3, -1), (-1, -1), colors.HexColor('#DAA520')),  # Golden for NET AMOUNT
    ]))
    elements.append(footer_table)

    # Build PDF
    doc.build(elements)

    return pdf_filepath


def print_bill_from_db(bill_id):
    """Print an existing bill from database"""
    from database.db import SessionLocal
    from database.models import Bill

    db = SessionLocal()
    bill = db.query(Bill).filter_by(id=bill_id).first()
    db.close()

    if not bill:
        return False

    items = [{
        'model': item.model,
        'brand': item.brand,
        'qty': item.quantity,
        'price': item.price,
        'total': item.total
    } for item in bill.items]

    return print_bill(bill, items)


def print_khata_bill(bill, items, payments=None, pending_bills=None):
    """
    Print Khata bill with payment history and pending dues from older bills
    Extended version for credit invoices
    """
    pdf_filepath = save_khata_bill_as_pdf(bill, items, payments, pending_bills)
    
    if sys.platform.startswith('win') and pdf_filepath and os.path.exists(pdf_filepath):
        try:
            os.startfile(pdf_filepath, "print")
            return True
        except Exception:
            try:
                os.startfile(pdf_filepath)
                return True
            except Exception:
                pass
    
    return False


def save_khata_bill_as_pdf(bill, items, payments=None, pending_bills=None):
    """
    Save Khata bill as PDF with payment history and pending dues from older bills
    """
    try:
        from reportlab.lib.pagesizes import A5
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    except ImportError:
        print("reportlab not installed. Cannot create PDF.")
        return None

    bills_folder = get_bills_folder()
    pdf_filename = f"{bill.bill_number}_khata.pdf"
    pdf_filepath = os.path.join(bills_folder, pdf_filename)

    doc = SimpleDocTemplate(pdf_filepath, pagesize=A5,
                            rightMargin=5*mm, leftMargin=5*mm,
                            topMargin=5*mm, bottomMargin=5*mm)

    elements = []
    styles = getSampleStyleSheet()

    # Get base path for logo
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    # Try multiple logo paths
    logo_path = os.path.join(base, "7star.png")
    if not os.path.exists(logo_path):
        logo_path = os.path.join(base, "icons", "logo.png")

    # ==================== HEADER ====================
    try:
        import config_loader as config
        shop_name = config.SHOP_NAME
        shop_address = config.SHOP_ADDRESS
        shop_mobile = config.SHOP_MOBILE
    except:
        shop_name = "Battery Shop"
        shop_address = ""
        shop_mobile = ""

    # Logo cell
    logo_cell = ''
    if os.path.exists(logo_path):
        try:
            logo_cell = Image(logo_path, width=18*mm, height=18*mm)
        except:
            pass

    # Shop name and details
    header_text = Paragraph(
        f"<b><font size=11 color='#1a237e'>{shop_name}</font></b><br/>"
        f"<font size=7 color='#000000'>{shop_address}</font><br/>"
        f"<font size=7 color='#000000'>MOB: {shop_mobile}</font>",
        ParagraphStyle('HeaderText', alignment=TA_CENTER, leading=11)
    )

    # Invoice title
    invoice_title = Paragraph(
        "<b><font size=10 color='#6f42c1'>KHATA INVOICE</font></b>",
        ParagraphStyle('InvoiceTitle', alignment=TA_RIGHT)
    )

    header_data = [[logo_cell, header_text, invoice_title]]
    header_table = Table(header_data, colWidths=[18*mm, 88*mm, 28*mm])
    header_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 3*mm))

    # Bill info
    info_style = ParagraphStyle('Info', parent=styles['Normal'], fontSize=9, alignment=TA_LEFT)
    elements.append(Paragraph(f"<b>Bill #:</b> {bill.bill_number}  |  <b>Date:</b> {bill.created_date.strftime('%d-%m-%Y')}", info_style))
    elements.append(Paragraph(f"<b>Customer:</b> {bill.customer_name}  |  <b>Phone:</b> {bill.customer_phone}", info_style))
    elements.append(Spacer(1, 3*mm))

    # ==================== ITEMS TABLE ====================
    table_data = [["Date", "Model", "Brand/Loc", "Qty", "Price", "Total"]]
    for item in items:
        model = item['model'][:18] if len(item['model']) > 18 else item['model']
        brand_info = f"{item.get('brand', '')} {item.get('placement', '')}"[:10]
        # Get item date
        item_date_str = ""
        if item.get('item_date'):
            item_date_str = item['item_date'].strftime('%d-%m')
        table_data.append([
            item_date_str, model, brand_info, str(item['qty']), f"{item['price']:,.0f}", f"{item['total']:,.0f}"
        ])

    items_table = Table(table_data, colWidths=[18*mm, 38*mm, 22*mm, 12*mm, 18*mm, 20*mm])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6f42c1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 3*mm))

    # ==================== CALCULATE TOTAL PENDING (No detailed table) ====================
    total_pending = 0
    pending_invoice_nums = []
    if pending_bills and len(pending_bills) > 0:
        for pb in pending_bills:
            total_pending += pb['due_amount']
            # Extract just the number part from bill_number (e.g., "K-Bill-0001" -> "0001")
            bill_num = pb['bill_number']
            # Try to get the numeric part
            num_part = ''.join(filter(str.isdigit, bill_num))
            if num_part:
                pending_invoice_nums.append(num_part.lstrip('0') or '0')  # Remove leading zeros but keep at least one digit

    # ==================== TOTALS ====================
    # Calculate grand total including pending
    grand_total = bill.net_amount + total_pending
    grand_remaining = getattr(bill, 'remaining_amount', bill.net_amount) + total_pending
    
    totals_data = [
        ["This Bill Amount:", f"Rs. {bill.net_amount:,.0f}"],
    ]
    
    if total_pending > 0:
        # Format: "Previous Pending INV(001, 002, 003):"
        inv_list = ", ".join(pending_invoice_nums)
        pending_label = Paragraph(f"<b>Previous Pending INV({inv_list}):</b>", 
                                  ParagraphStyle('PendingLabel', fontSize=9, alignment=TA_RIGHT))
        totals_data.append([pending_label, f"Rs. {total_pending:,.0f}"])
        totals_data.append(["Grand Total:", f"Rs. {grand_total:,.0f}"])
    
    totals_data.append(["Paid (This Bill):", f"Rs. {getattr(bill, 'paid_amount', 0):,.0f}"])
    totals_data.append(["Total Remaining:", f"Rs. {grand_remaining:,.0f}"])
    
    totals_table = Table(totals_data, colWidths=[60*mm, 40*mm])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#28a745') if grand_remaining <= 0 else colors.HexColor('#dc3545')),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 3*mm))

    # ==================== PAYMENT HISTORY ====================
    if payments and len(payments) > 0:
        payment_header = ParagraphStyle('PaymentHeader', parent=styles['Normal'], fontSize=10, 
                                        textColor=colors.HexColor('#28a745'), alignment=TA_LEFT)
        elements.append(Paragraph("<b>Payment History:</b>", payment_header))
        elements.append(Spacer(1, 2*mm))
        
        payment_data = [["Date", "Description", "Amount"]]
        for pay in payments:
            payment_data.append([
                pay['date'],
                pay['description'][:25] if len(pay['description']) > 25 else pay['description'],
                f"Rs. {pay['amount']:,.0f}"
            ])
        
        payment_table = Table(payment_data, colWidths=[35*mm, 65*mm, 28*mm])
        payment_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#28a745')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
        ]))
        elements.append(payment_table)

    doc.build(elements)
    return pdf_filepath
