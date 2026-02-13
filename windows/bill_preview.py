"""
Bill Preview Dialog - Shows bill on screen before printing (Standard A5/Half A4 Format)
"""
import os
import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QMessageBox, QScrollArea, QWidget
)
from PySide6.QtGui import QFont, QPixmap
from PySide6.QtCore import Qt
from datetime import datetime


class BillPreviewDialog(QDialog):
    """Dialog to preview bill before printing - Standard A5/Half A4 format"""

    def __init__(self, bill, items, parent=None):
        super().__init__(parent)
        self.bill = bill
        self.items = items
        self.setWindowTitle(f"Bill Preview - {bill.bill_number}")
        # Width for A5/Half A4 paper (60 chars)
        self.setFixedWidth(550)
        self.setMinimumHeight(700)

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)

        # Scrollable bill content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: 1px solid #ccc; background: white; }")

        # Bill content widget
        bill_widget = QWidget()
        bill_widget.setStyleSheet("background: white;")
        bill_layout = QVBoxLayout(bill_widget)
        bill_layout.setContentsMargins(15, 20, 15, 20)
        bill_layout.setSpacing(5)

        # Header with Logo and Shop Name
        header_layout = QHBoxLayout()

        # Logo on the left
        logo_path = self.resource_path("icons/logo.png")
        if os.path.exists(logo_path):
            logo_label = QLabel()
            pixmap = QPixmap(logo_path)
            scaled_pixmap = pixmap.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            logo_label.setPixmap(scaled_pixmap)
            logo_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            header_layout.addWidget(logo_label)

        # Center section with shop name and tagline
        center_section = QVBoxLayout()

        import config_loader as config
        shop_name = QLabel(config.SHOP_NAME)
        shop_name.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        shop_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        shop_name.setStyleSheet("color: #1a237e;")
        center_section.addWidget(shop_name)

        tagline = QLabel(config.SHOP_ADDRESS)
        tagline.setFont(QFont("Arial", 10))
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setStyleSheet("color: #000;")
        center_section.addWidget(tagline)

        contact = QLabel(f"MOB: {config.SHOP_MOBILE}")
        contact.setFont(QFont("Arial", 9))
        contact.setAlignment(Qt.AlignmentFlag.AlignCenter)
        contact.setStyleSheet("color: #000;")
        center_section.addWidget(contact)

        header_layout.addLayout(center_section)

        # Add spacer on right to balance the logo
        if os.path.exists(logo_path):
            spacer = QLabel()
            spacer.setFixedWidth(60)
            header_layout.addWidget(spacer)

        bill_layout.addLayout(header_layout)

        # Add spacing
        bill_layout.addSpacing(5)

        # Bill content as a single label with pre-formatted text
        bill_content = QLabel()
        bill_content.setFont(QFont("Consolas", 9))
        bill_content.setAlignment(Qt.AlignmentFlag.AlignLeft)
        bill_content.setStyleSheet("color: #000; background: white; padding: 5px;")
        bill_content.setTextFormat(Qt.TextFormat.PlainText)
        bill_content.setText(self.format_bill())
        bill_layout.addWidget(bill_content)

        bill_layout.addStretch()

        scroll.setWidget(bill_widget)
        layout.addWidget(scroll, 1)  # Give scroll area stretch priority

        # Buttons
        btn_layout = QHBoxLayout()

        btn_pdf = QPushButton("Save as PDF")
        btn_pdf.setStyleSheet("background: #007bff; font-weight: bold; padding: 10px;")
        btn_pdf.clicked.connect(self.save_pdf)
        btn_layout.addWidget(btn_pdf)

        btn_print = QPushButton("Print")
        btn_print.setStyleSheet("background: #28a745; font-weight: bold; padding: 10px;")
        btn_print.clicked.connect(self.print_bill)
        btn_layout.addWidget(btn_print)

        btn_close = QPushButton("Close")
        btn_close.setStyleSheet("padding: 10px;")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)

        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def resource_path(self, relative_path):
        if getattr(sys, 'frozen', False):
            base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
        else:
            base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        return os.path.join(base, relative_path)

    def format_bill(self):
        """Format bill as text for standard A5/Half A4 printer display"""
        WIDTH = 60  # Characters for A5/Half A4 paper
        LINE = "=" * WIDTH
        DASH = "-" * WIDTH

        lines = []

        # Separator after header
        lines.append(LINE)
        lines.append("")

        # Bill Info
        lines.append(f"Bill Number: {self.bill.bill_number:<20} Date: {self.bill.created_date.strftime('%d-%m-%Y %H:%M')}")
        cust_name = self.bill.customer_name
        if len(cust_name) > 25:
            cust_name = cust_name[:24] + "."
        phone = self.bill.customer_phone if self.bill.customer_phone else ""
        lines.append(f"Customer: {cust_name:<23} Phone: {phone}")
        lines.append(LINE)
        lines.append("")

        # Table with vertical lines only
        lines.append(f"+{'-'*24}+{'-'*14}+{'-'*7}+{'-'*9}+{'-'*9}+")
        lines.append(f"| {'Model':<22} | {'Brand/Type':<12} | {'Qty':^5} | {'Rate':>7} | {'Total':>7} |")
        lines.append(f"+{'-'*24}+{'-'*14}+{'-'*7}+{'-'*9}+{'-'*9}+")

        # Items with vertical separators only
        for idx, item in enumerate(self.items, 1):
            model = item['model']
            if len(model) > 22:
                model = model[:21] + "."

            qty = item['qty']
            price = item['price']
            total = item['total']

            # Brand/Placement info
            brand = item.get('brand', '') or ''
            placement = item.get('placement', '') or ''
            description = item.get('description', '') or ''

            if item.get('is_custom'):
                brand_info = 'Custom'
                if description and len(description) <= 12:
                    brand_info = description[:12]
            else:
                brand_info = brand[:8] if brand else ''
                if placement and len(brand_info) < 8:
                    brand_info += f"-{placement[:3]}"

            if len(brand_info) > 12:
                brand_info = brand_info[:11] + "."

            # Item row with vertical separators only
            lines.append(f"| {model:<22} | {brand_info:<12} | {qty:^5} | {price:>7,.0f} | {total:>7,.0f} |")

        # Bottom border
        lines.append(f"+{'-'*24}+{'-'*14}+{'-'*7}+{'-'*9}+{'-'*9}+")

        # Totals section
        lines.append("")
        lines.append(f"{'':<40}{'Subtotal:':<12}Rs. {self.bill.total_amount:>7,.0f}")
        lines.append(f"{'':<40}{LINE[:20]}")
        lines.append(f"{'':<40}{'TOTAL:':<12}Rs. {self.bill.net_amount:>7,.0f}")
        lines.append(f"{'':<40}{LINE[:20]}")
        lines.append("")

        # Payment method
        lines.append(f"Payment Method: {self.bill.payment_method}")
        lines.append("")

        # Footer
        lines.append(LINE)
        lines.append(self.center_text("Thank You For Your Business!", WIDTH))
        lines.append(self.center_text("Please Visit Again", WIDTH))
        lines.append(LINE)

        return "\n".join(lines)

    def center_text(self, text, width):
        """Center text within given width"""
        return text.center(width)

    def save_pdf(self):
        """Save bill as PDF with logo"""
        from windows.bill_printer import save_bill_as_pdf

        pdf_path = save_bill_as_pdf(self.bill, self.items)

        if pdf_path:
            QMessageBox.information(self, "Success", f"Bill saved as PDF!\n\n{pdf_path}")
            # Open the PDF file
            import os
            try:
                os.startfile(pdf_path)
            except:
                pass
        else:
            QMessageBox.warning(self, "Error", "Failed to save PDF.\nPlease install reportlab: pip install reportlab")

    def print_bill(self):
        """Print the bill to standard printer"""
        from windows.bill_printer import print_bill

        result = print_bill(self.bill, self.items)

        if result:
            QMessageBox.information(self, "Success", "Bill sent to printer!")
        else:
            QMessageBox.information(self, "Info", "Bill saved to bills folder.\nConnect a printer to print.")
