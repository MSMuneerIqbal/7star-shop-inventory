"""
Day-Book - Shows all sales records for audit
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QHeaderView, QMessageBox, QDateEdit, QGroupBox, QFileDialog,
    QWidget, QComboBox
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, QDate
from database.db import SessionLocal
from database.models import Bill, BillItem, KhataBill, PermanentCustomer, KhataBillItem
from sqlalchemy.orm import joinedload
from datetime import datetime, timedelta
import os


class DayBookDialog(QDialog):
    """Dialog to view day-book records with date filtering"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📤 Day-Book (Sales Audit)")
        self.setMinimumSize(1000, 600)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)
        
        # Header
        header = QWidget()
        header.setObjectName("header")
        header_layout = QHBoxLayout(header)
        
        # Title
        title = QLabel("📤 Day-Book - Sales Audit")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #1a237e;")
        header_layout.addWidget(title)
        
        header_layout.addStretch() # Add stretch to push title to left
        main_layout.addWidget(header)
        
        # Filter Section
        filter_group = QGroupBox("Filter by Date & Payment")
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("From:"))
        self.date_from = QDateEdit(QDate.currentDate().addDays(-7))
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd-MM-yyyy")
        filter_layout.addWidget(self.date_from)
        
        filter_layout.addWidget(QLabel("To:"))
        self.date_to = QDateEdit(QDate.currentDate().addDays(1))
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd-MM-yyyy")
        filter_layout.addWidget(self.date_to)
        
        filter_layout.addWidget(QLabel("Payment:"))
        self.payment_filter = QComboBox()
        self.payment_filter.addItems(["All", "Cash", "Card", "Online", "Khata"])
        self.payment_filter.setMinimumWidth(100)
        self.payment_filter.currentIndexChanged.connect(self.load_data)
        filter_layout.addWidget(self.payment_filter)
        
        btn_search = QPushButton("🔍 Search")
        btn_search.clicked.connect(self.load_data)
        filter_layout.addWidget(btn_search)
        
        btn_today = QPushButton("📅 Today")
        btn_today.clicked.connect(self.show_today)
        filter_layout.addWidget(btn_today)
        
        btn_week = QPushButton("📆 This Week")
        btn_week.clicked.connect(self.show_week)
        filter_layout.addWidget(btn_week)
        
        btn_month = QPushButton("🗓️ This Month")
        btn_month.clicked.connect(self.show_month)
        filter_layout.addWidget(btn_month)
        
        filter_layout.addStretch()
        filter_group.setLayout(filter_layout)
        main_layout.addWidget(filter_group)
        
        # Summary Section
        summary_group = QGroupBox("Sales Summary")
        summary_layout = QHBoxLayout()
        
        self.total_bills_label = QLabel("Total Bills: 0")
        self.total_bills_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        summary_layout.addWidget(self.total_bills_label)
        
        self.total_items_label = QLabel("Total Items Sold: 0")
        self.total_items_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        summary_layout.addWidget(self.total_items_label)
        
        self.total_sales_label = QLabel("Total Sales: Rs. 0")
        self.total_sales_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.total_sales_label.setStyleSheet("color: #28a745;")
        summary_layout.addWidget(self.total_sales_label)
        
        summary_layout.addStretch()
        summary_group.setLayout(summary_layout)
        main_layout.addWidget(summary_group)
        
        # Day-Book Table (Detailed items)
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Bill ID", "Date", "Bill No", "Customer", "Model", "Brand", "Qty", "Price", "Total", "Payment"
        ])
        self.table.setColumnHidden(0, True)  # Hide Bill ID
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        main_layout.addWidget(self.table)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        btn_refresh = QPushButton("🔄 Refresh")
        btn_refresh.clicked.connect(self.load_data)
        btn_layout.addWidget(btn_refresh)
        
        btn_export = QPushButton("📊 Export to Excel")
        btn_export.setStyleSheet("background: #28a745; font-weight: bold;")
        btn_export.clicked.connect(self.export_to_excel)
        btn_layout.addWidget(btn_export)
        
        btn_delete = QPushButton("🗑️ Delete Bill")
        btn_delete.setStyleSheet("background: #dc3545; font-weight: bold;")
        btn_delete.clicked.connect(self.delete_bill)
        btn_layout.addWidget(btn_delete)
        
        btn_layout.addStretch()
        
        btn_close = QPushButton("❌ Close")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)
        
        main_layout.addLayout(btn_layout)
        
        self.setLayout(main_layout)
        self.load_data()
    
    def show_today(self):
        """Show today's sales"""
        today = QDate.currentDate()
        self.date_from.setDate(today)
        self.date_to.setDate(today.addDays(1))
        self.load_data()
    
    def show_week(self):
        """Show this week's sales"""
        today = QDate.currentDate()
        self.date_from.setDate(today.addDays(-7))
        self.date_to.setDate(today.addDays(1))
        self.load_data()
    
    def show_month(self):
        """Show this month's sales"""
        today = QDate.currentDate()
        self.date_from.setDate(today.addMonths(-1))
        self.date_to.setDate(today.addDays(1))
        self.load_data()
    
    def load_data(self):
        """Load sales data from database (Bills + KhataBills) with payment filter"""
        db = SessionLocal()
        
        # Date filter
        from_date = self.date_from.date().toPython()
        to_date = self.date_to.date().toPython()
        
        # Payment filter
        payment_filter = self.payment_filter.currentText()
        
        rows = []
        total_items = 0
        total_sales = 0
        bill_count = 0
        
        # 1. CASH/CARD/ONLINE BILLS (only if not filtering for Khata only)
        if payment_filter != "Khata":
            bills = db.query(Bill).options(joinedload(Bill.items)).filter(
                Bill.created_date.between(from_date, to_date)
            ).all()
            
            for bill in bills:
                # Apply payment filter
                if payment_filter != "All" and bill.payment_method != payment_filter:
                    continue
                
                bill_count += 1
                for item in bill.items:
                    rows.append({
                        'bill_id': f"B-{bill.id}",
                        'date_obj': bill.created_date,
                        'date': bill.created_date.strftime("%d-%m-%Y %H:%M"),
                        'bill_no': bill.bill_number,
                        'customer': bill.customer_name,
                        'phone': bill.customer_phone or '',
                        'model': item.model,
                        'brand': item.brand or '',
                        'placement': item.placement or 'N/A',
                        'qty': item.quantity,
                        'price': item.price,
                        'total': item.total,
                        'payment': bill.payment_method
                    })
                    total_items += item.quantity
                
                total_sales += bill.net_amount
        
        # 2. KHATA BILLS (only if filter is All or Khata)
        if payment_filter == "All" or payment_filter == "Khata":
            khata_bills = db.query(KhataBill).options(
                joinedload(KhataBill.items), joinedload(KhataBill.customer)
            ).filter(
                KhataBill.created_date.between(from_date, to_date)
            ).all()
            
            for kb in khata_bills:
                bill_count += 1
                cust_name = kb.customer.name if kb.customer else "Unknown"
                cust_phone = kb.customer.phone if kb.customer else ""
                
                for item in kb.items:
                    rows.append({
                        'bill_id': f"K-{kb.id}",
                        'date_obj': kb.created_date,
                        'date': kb.created_date.strftime("%d-%m-%Y %H:%M"),
                        'bill_no': kb.bill_number,
                        'customer': cust_name,
                        'phone': cust_phone,
                        'model': item.model,
                        'brand': item.brand or '',
                        'placement': item.placement or 'N/A',
                        'qty': item.quantity,
                        'price': item.price,
                        'total': item.total,
                        'payment': f"Khata ({kb.status})"
                    })
                    total_items += item.quantity
                    
                total_sales += kb.net_amount
            
        # Sort by date descending
        rows.sort(key=lambda x: x['date_obj'], reverse=True)
        
        # Update table
        self.table.setRowCount(len(rows))
        
        for row_idx, row in enumerate(rows):
            self.table.setItem(row_idx, 0, QTableWidgetItem(row['bill_id']))
            self.table.setItem(row_idx, 1, QTableWidgetItem(row['date']))
            self.table.setItem(row_idx, 2, QTableWidgetItem(row['bill_no']))
            self.table.setItem(row_idx, 3, QTableWidgetItem(row['customer']))
            self.table.setItem(row_idx, 4, QTableWidgetItem(row['model']))
            self.table.setItem(row_idx, 5, QTableWidgetItem(row['brand']))
            
            qty_item = QTableWidgetItem(str(row['qty']))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 6, qty_item)
            
            price_item = QTableWidgetItem(f"Rs. {row['price']:,.0f}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 7, price_item)
            
            total_item = QTableWidgetItem(f"Rs. {row['total']:,.0f}")
            total_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            total_item.setForeground(QColor(0, 128, 0))
            self.table.setItem(row_idx, 8, total_item)
            
            self.table.setItem(row_idx, 9, QTableWidgetItem(row['payment']))
            
        # Update summary
        filter_text = f" ({payment_filter})" if payment_filter != "All" else ""
        self.total_bills_label.setText(f"Total Bills{filter_text}: {bill_count}")
        self.total_items_label.setText(f"Total Items Sold: {total_items}")
        self.total_sales_label.setText(f"Total Sales: Rs. {total_sales:,.0f}")
        
        # Store for export
        self.report_data = rows
        self.summary_data = {
            'total_bills': bill_count,
            'total_items': total_items,
            'total_sales': total_sales,
            'payment_filter': payment_filter
        }
        
        db.close()
        
    def export_to_excel(self):
        """Export Day-Book report to Excel"""
        if not hasattr(self, 'report_data') or not self.report_data:
            QMessageBox.warning(self, "Warning", "No data to export!")
            return
            
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
            from openpyxl.drawing.image import Image
        except ImportError:
            QMessageBox.critical(self, "Error", "openpyxl not installed. Run: pip install openpyxl")
            return
            
        # Ask for save location
        from_date = self.date_from.date().toString("yyyy-MM-dd")
        to_date = self.date_to.date().toString("yyyy-MM-dd")
        default_name = f"DayBook_Report_{from_date}_to_{to_date}.xlsx"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Excel Report", default_name, "Excel Files (*.xlsx)"
        )
        
        if not file_path:
            return
            
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Day-Book"
            
            # Styles
            header_font = Font(bold=True, size=14, color="FFFFFF")
            header_fill = PatternFill(start_color="1a237e", end_color="1a237e", fill_type="solid")
            title_font = Font(bold=True, size=20, color="1a237e")
            subtitle_font = Font(bold=True, size=14, color="1a237e")
            date_font = Font(size=10, color="666666")
            summary_font = Font(bold=True, size=12)
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # Add logo if available
            logo_path = os.path.join(os.path.dirname(__file__), "..", "icons", "logo.png")
            if os.path.exists(logo_path):
                try:
                    logo = Image(logo_path)
                    logo.width = 60
                    logo.height = 60
                    ws.add_image(logo, 'A1')
                    ws.row_dimensions[1].height = 50
                    ws.row_dimensions[2].height = 20
                except:
                    pass  # Skip logo if there's an error
                    
            # Title with attractive styling
            import config_loader as config
            ws.merge_cells('B1:J2')
            ws['B1'] = config.SHOP_NAME.upper()
            ws['B1'].font = title_font
            ws['B1'].alignment = Alignment(horizontal='center', vertical='center')

            # Address
            ws.merge_cells('B3:J3')
            ws['B3'] = config.SHOP_ADDRESS
            ws['B3'].font = Font(size=10, color="666666")
            ws['B3'].alignment = Alignment(horizontal='center')

            # Mobile
            ws.merge_cells('B4:J4')
            ws['B4'] = f"Contact: {config.SHOP_MOBILE}"
            ws['B4'].font = Font(size=10, color="666666")
            ws['B4'].alignment = Alignment(horizontal='center')

            # Subtitle
            ws.merge_cells('B5:J5')
            ws['B5'] = "Day-Book - Sales Audit"
            ws['B5'].font = subtitle_font
            ws['B5'].alignment = Alignment(horizontal='center')

            # Date Range
            ws.merge_cells('B6:J6')
            ws['B6'] = f"Period: {from_date} to {to_date} | Generated: {datetime.now().strftime('%d %B %Y at %H:%M')}"
            ws['B6'].font = date_font
            ws['B6'].alignment = Alignment(horizontal='center')
            
            # Summary Section
            ws['A8'] = "SUMMARY"
            ws['A8'].font = summary_font
            
            payment_filter = self.summary_data.get('payment_filter', 'All')
            filter_text = f" ({payment_filter})" if payment_filter != "All" else ""

            ws['A9'] = f"Total Bills{filter_text}: {self.summary_data['total_bills']}"
            ws['C9'] = f"Total Items Sold: {self.summary_data['total_items']}"
            ws['E9'] = f"Total Sales: Rs. {self.summary_data['total_sales']:,.0f}"
            ws['E9'].font = Font(bold=True, size=12, color="008000")

            # Headers (row 12)
            headers = ["Date", "Bill No", "Customer", "Phone", "Model", "Placement", "Qty", "Price", "Total", "Payment"]
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=12, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center')
                cell.border = border

            # Data rows - Use the filtered data already loaded in the table
            row_num = 13
            for row_data in self.report_data:
                ws.cell(row=row_num, column=1, value=row_data['date']).border = border
                ws.cell(row=row_num, column=2, value=row_data['bill_no']).border = border
                ws.cell(row=row_num, column=3, value=row_data['customer']).border = border
                ws.cell(row=row_num, column=4, value=row_data['phone']).border = border
                ws.cell(row=row_num, column=5, value=row_data['model']).border = border
                ws.cell(row=row_num, column=6, value=row_data['placement']).border = border
                ws.cell(row=row_num, column=7, value=row_data['qty']).border = border
                ws.cell(row=row_num, column=8, value=row_data['price']).border = border
                ws.cell(row=row_num, column=9, value=row_data['total']).border = border
                ws.cell(row=row_num, column=10, value=row_data['payment']).border = border
                row_num += 1
                
            # Adjust column widths
            ws.column_dimensions['A'].width = 18
            ws.column_dimensions['B'].width = 20
            ws.column_dimensions['C'].width = 18
            ws.column_dimensions['D'].width = 14
            ws.column_dimensions['E'].width = 20
            ws.column_dimensions['F'].width = 12
            ws.column_dimensions['G'].width = 8
            ws.column_dimensions['H'].width = 12
            ws.column_dimensions['I'].width = 12
            ws.column_dimensions['J'].width = 12
            
            wb.save(file_path)
            QMessageBox.information(self, "Success", f"Report exported successfully!\n{file_path}")
            
            # Open the file
            os.startfile(file_path)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export: {str(e)}")
            
    def delete_bill(self):
        """Delete the bill associated with selected row (Admin only)"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a record to delete.")
            return
            
        bill_id_str = self.table.item(row, 0).text()
        bill_no = self.table.item(row, 2).text()
        
        # Check if it's a regular bill or khata bill
        is_khata = bill_id_str.startswith("K-")
        bill_id = int(bill_id_str.split("-")[1])
        
        # Require admin password
        from windows.admin_auth import require_admin
        if not require_admin("delete this bill", self):
            return
            
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete Bill {bill_no}?\nThis will remove the entire bill and all its items.\nThis action cannot be undone!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            db = SessionLocal()
            try:
                if is_khata:
                    bill = db.query(KhataBill).filter_by(id=bill_id).first()
                else:
                    bill = db.query(Bill).filter_by(id=bill_id).first()
                    
                if bill:
                    # Items are deleted automatically due to cascade="all, delete-orphan"
                    db.delete(bill)
                    db.commit()
                    QMessageBox.information(self, "Success", f"Bill {bill_no} deleted successfully!")
                    self.load_data()
            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete: {str(e)}")
            finally:
                db.close()
