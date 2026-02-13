"""
Low Stock Report - Shows items below threshold with Excel export
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QHeaderView, QMessageBox, QGroupBox, QFileDialog
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt
from database.db import SessionLocal
from database.models import Product, Stock
from sqlalchemy.orm import joinedload
from datetime import datetime
import os


class LowStockReportDialog(QDialog):
    """Dialog to view low stock items with Excel export"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Low Stock Report")
        self.setMinimumSize(900, 550)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        # Title
        title = QLabel("Low Stock Items")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #dc3545;")
        layout.addWidget(title)

        # Summary Section
        summary_group = QGroupBox("Summary")
        summary_layout = QHBoxLayout()

        self.total_items_label = QLabel("Low Stock Items: 0")
        self.total_items_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.total_items_label.setStyleSheet("color: #dc3545;")
        summary_layout.addWidget(self.total_items_label)

        self.total_qty_label = QLabel("Total Quantity: 0")
        self.total_qty_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        summary_layout.addWidget(self.total_qty_label)

        self.total_value_label = QLabel("Total Value: Rs. 0")
        self.total_value_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.total_value_label.setStyleSheet("color: #0B66D1;")
        summary_layout.addWidget(self.total_value_label)

        summary_layout.addStretch()
        summary_group.setLayout(summary_layout)
        layout.addWidget(summary_group)

        # Stock Table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "ID", "Model", "Brand", "Type", "Placement", "Qty", "Threshold", "Price", "Stock Value"
        ])
        self.table.setColumnHidden(0, True)  # Hide ID
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        # Buttons
        btn_layout = QHBoxLayout()

        btn_refresh = QPushButton("Refresh")
        btn_refresh.clicked.connect(self.load_data)
        btn_layout.addWidget(btn_refresh)

        btn_export = QPushButton("Export to Excel")
        btn_export.setStyleSheet("background: #28a745; font-weight: bold;")
        btn_export.clicked.connect(self.export_to_excel)
        btn_layout.addWidget(btn_export)

        btn_layout.addStretch()

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)

        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_data()

    def load_data(self):
        """Load low stock data"""
        db = SessionLocal()

        # Query only low stock items
        stocks = db.query(Stock).options(joinedload(Stock.product)).all()
        low_stock_items = [s for s in stocks if s.quantity <= s.low_stock_threshold]

        total_items = len(low_stock_items)
        total_qty = 0
        total_value = 0

        self.table.setRowCount(total_items)

        for row_idx, stock in enumerate(low_stock_items):
            product = stock.product
            stock_value = stock.quantity * product.price
            total_qty += stock.quantity
            total_value += stock_value

            self.table.setItem(row_idx, 0, QTableWidgetItem(str(product.id)))
            self.table.setItem(row_idx, 1, QTableWidgetItem(product.model))
            self.table.setItem(row_idx, 2, QTableWidgetItem(product.brand or ''))
            self.table.setItem(row_idx, 3, QTableWidgetItem(product.type or 'New'))
            self.table.setItem(row_idx, 4, QTableWidgetItem(product.placement or 'INT'))

            qty_item = QTableWidgetItem(str(stock.quantity))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            qty_item.setForeground(QColor(220, 53, 69))  # Red
            self.table.setItem(row_idx, 5, qty_item)

            threshold_item = QTableWidgetItem(str(stock.low_stock_threshold))
            threshold_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 6, threshold_item)

            price_item = QTableWidgetItem(f"Rs. {product.price:,.0f}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 7, price_item)

            value_item = QTableWidgetItem(f"Rs. {stock_value:,.0f}")
            value_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 8, value_item)

        # Update summary
        self.total_items_label.setText(f"Low Stock Items: {total_items}")
        self.total_qty_label.setText(f"Total Quantity: {total_qty}")
        self.total_value_label.setText(f"Total Value: Rs. {total_value:,.0f}")

        # Store for export
        self.summary_data = {
            'total_items': total_items,
            'total_qty': total_qty,
            'total_value': total_value
        }

        db.close()

    def export_to_excel(self):
        """Export low stock report to Excel"""
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        except ImportError:
            QMessageBox.critical(self, "Error", "openpyxl not installed. Run: pip install openpyxl")
            return

        # Ask for save location
        today = datetime.now().strftime("%Y-%m-%d")
        default_name = f"LowStock_Report_{today}.xlsx"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Excel Report", default_name, "Excel Files (*.xlsx)"
        )

        if not file_path:
            return

        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Low Stock Report"

            # Styles
            header_font = Font(bold=True, size=14, color="FFFFFF")
            header_fill = PatternFill(start_color="dc3545", end_color="dc3545", fill_type="solid")
            title_font = Font(bold=True, size=16)
            summary_font = Font(bold=True, size=12)
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            # Title - Shop Info
            import config_loader as config
            ws.merge_cells('A1:I1')
            ws['A1'] = config.SHOP_NAME.upper()
            ws['A1'].font = title_font
            ws['A1'].alignment = Alignment(horizontal='center')

            # Address
            ws.merge_cells('A2:I2')
            ws['A2'] = config.SHOP_ADDRESS
            ws['A2'].alignment = Alignment(horizontal='center')
            ws['A2'].font = Font(size=10, color="666666")

            # Mobile
            ws.merge_cells('A3:I3')
            ws['A3'] = f"Contact: {config.SHOP_MOBILE}"
            ws['A3'].alignment = Alignment(horizontal='center')
            ws['A3'].font = Font(size=10, color="666666")

            # Report Title
            ws.merge_cells('A4:I4')
            ws['A4'] = "Low Stock Report"
            ws['A4'].font = Font(bold=True, size=14, color="dc3545")
            ws['A4'].alignment = Alignment(horizontal='center')

            # Date
            ws.merge_cells('A5:I5')
            ws['A5'] = f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M')}"
            ws['A5'].alignment = Alignment(horizontal='center')
            ws['A5'].font = Font(size=10, color="666666")

            # Summary Section
            ws['A7'] = "SUMMARY"
            ws['A7'].font = summary_font

            ws['A8'] = f"Low Stock Items: {self.summary_data['total_items']}"
            ws['A8'].font = Font(bold=True, color="FF0000")
            ws['C8'] = f"Total Quantity: {self.summary_data['total_qty']}"
            ws['E8'] = f"Total Value: Rs. {self.summary_data['total_value']:,.0f}"
            ws['E8'].font = Font(bold=True, size=12, color="008000")

            # Headers (row 10)
            headers = ["Model", "Brand", "Type", "Placement", "Qty", "Threshold", "Price", "Stock Value", "Action Needed"]
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=10, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center')
                cell.border = border

            # Data rows
            db = SessionLocal()
            stocks = db.query(Stock).options(joinedload(Stock.product)).all()
            low_stock_items = [s for s in stocks if s.quantity <= s.low_stock_threshold]

            row_num = 11
            for stock in low_stock_items:
                product = stock.product
                stock_value = stock.quantity * product.price
                needed = stock.low_stock_threshold - stock.quantity + 5  # Suggest restock amount

                ws.cell(row=row_num, column=1, value=product.model).border = border
                ws.cell(row=row_num, column=2, value=product.brand or '').border = border
                ws.cell(row=row_num, column=3, value=product.type or 'New').border = border
                ws.cell(row=row_num, column=4, value=product.placement or 'INT').border = border

                qty_cell = ws.cell(row=row_num, column=5, value=stock.quantity)
                qty_cell.border = border
                qty_cell.font = Font(color="FF0000", bold=True)

                ws.cell(row=row_num, column=6, value=stock.low_stock_threshold).border = border
                ws.cell(row=row_num, column=7, value=product.price).border = border
                ws.cell(row=row_num, column=8, value=stock_value).border = border

                action_cell = ws.cell(row=row_num, column=9, value=f"Restock {needed} units")
                action_cell.border = border
                action_cell.font = Font(color="0000FF", italic=True)

                row_num += 1

            db.close()

            # Adjust column widths
            ws.column_dimensions['A'].width = 20
            ws.column_dimensions['B'].width = 15
            ws.column_dimensions['C'].width = 12
            ws.column_dimensions['D'].width = 12
            ws.column_dimensions['E'].width = 8
            ws.column_dimensions['F'].width = 10
            ws.column_dimensions['G'].width = 12
            ws.column_dimensions['H'].width = 14
            ws.column_dimensions['I'].width = 18

            wb.save(file_path)
            QMessageBox.information(self, "Success", f"Report exported successfully!\n{file_path}")

            # Open the file
            os.startfile(file_path)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export: {str(e)}")
