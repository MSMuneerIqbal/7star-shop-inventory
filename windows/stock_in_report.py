"""
Stock In Report - Shows current inventory with Excel export
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QHeaderView, QMessageBox, QGroupBox, QFileDialog
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt
from database.db import SessionLocal
from database.models import Product, Stock, ProductHistory
from sqlalchemy.orm import joinedload
from datetime import datetime
import os


class StockInReportDialog(QDialog):
    """Dialog to view current inventory with Excel export"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📥 Stock-In Report (Current Inventory)")
        self.setMinimumSize(900, 550)
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        # Title
        title = QLabel("📥 Stock-In Report - Current Inventory")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #17a2b8;")
        layout.addWidget(title)
        
        # Summary Section
        summary_group = QGroupBox("Inventory Summary")
        summary_layout = QHBoxLayout()
        
        self.total_products_label = QLabel("Total Products: 0")
        self.total_products_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        summary_layout.addWidget(self.total_products_label)
        
        self.total_stock_label = QLabel("Total Stock: 0")
        self.total_stock_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.total_stock_label.setStyleSheet("color: #28a745;")
        summary_layout.addWidget(self.total_stock_label)
        
        self.low_stock_label = QLabel("Low Stock Items: 0")
        self.low_stock_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.low_stock_label.setStyleSheet("color: #dc3545;")
        summary_layout.addWidget(self.low_stock_label)
        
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
            "ID", "Model", "Brand", "Type", "Placement", "Qty", "Price", "Stock Value", "📋"
        ])
        self.table.setColumnHidden(0, True)  # Hide ID
        header = self.table.horizontalHeader()
        for i in range(8):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(8, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.cellClicked.connect(self.on_cell_clicked)
        layout.addWidget(self.table)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        btn_refresh = QPushButton("🔄 Refresh")
        btn_refresh.clicked.connect(self.load_data)
        btn_layout.addWidget(btn_refresh)
        
        btn_export = QPushButton("📊 Export to Excel")
        btn_export.setStyleSheet("background: #28a745; font-weight: bold;")
        btn_export.clicked.connect(self.export_to_excel)
        btn_layout.addWidget(btn_export)
        
        btn_layout.addStretch()
        
        btn_close = QPushButton("❌ Close")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        self.load_data()
    
    def load_data(self):
        """Load current stock data"""
        db = SessionLocal()
        
        stocks = db.query(Stock).options(joinedload(Stock.product)).all()
        
        total_products = len(stocks)
        total_stock = 0
        low_stock_count = 0
        total_value = 0
        
        self.table.setRowCount(total_products)
        
        for row_idx, stock in enumerate(stocks):
            product = stock.product
            stock_value = stock.quantity * product.price
            total_stock += stock.quantity
            total_value += stock_value
            
            if stock.quantity <= stock.low_stock_threshold:
                low_stock_count += 1
            
            self.table.setItem(row_idx, 0, QTableWidgetItem(str(product.id)))
            self.table.setItem(row_idx, 1, QTableWidgetItem(product.model))
            self.table.setItem(row_idx, 2, QTableWidgetItem(product.brand or ''))
            self.table.setItem(row_idx, 3, QTableWidgetItem(product.type or 'New'))
            self.table.setItem(row_idx, 4, QTableWidgetItem(product.placement or 'INT'))
            
            qty_item = QTableWidgetItem(str(stock.quantity))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if stock.quantity <= stock.low_stock_threshold:
                qty_item.setForeground(QColor(220, 53, 69))  # Red for low stock
            self.table.setItem(row_idx, 5, qty_item)
            
            price_item = QTableWidgetItem(f"Rs. {product.price:,.0f}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 6, price_item)
            
            value_item = QTableWidgetItem(f"Rs. {stock_value:,.0f}")
            value_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            value_item.setForeground(QColor(0, 128, 0))
            self.table.setItem(row_idx, 7, value_item)

            # History button
            history_item = QTableWidgetItem("📋")
            history_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            history_item.setToolTip("Click to view update history")
            self.table.setItem(row_idx, 8, history_item)
        
        # Update summary
        self.total_products_label.setText(f"Total Products: {total_products}")
        self.total_stock_label.setText(f"Total Stock: {total_stock}")
        self.low_stock_label.setText(f"Low Stock Items: {low_stock_count}")
        self.total_value_label.setText(f"Total Value: Rs. {total_value:,.0f}")
        
        # Store for export
        self.summary_data = {
            'total_products': total_products,
            'total_stock': total_stock,
            'low_stock_count': low_stock_count,
            'total_value': total_value
        }

        # Store stock data for export
        self.report_data = []
        for stock in stocks:
            product = stock.product
            stock_value = stock.quantity * product.price
            status = "Low Stock" if stock.quantity <= stock.low_stock_threshold else "OK"
            self.report_data.append({
                'model': product.model,
                'brand': product.brand or '',
                'type': product.type or 'New',
                'placement': product.placement or 'INT',
                'quantity': stock.quantity,
                'price': product.price,
                'stock_value': stock_value,
                'status': status
            })

        db.close()

    def on_cell_clicked(self, row, column):
        """Handle click on history column"""
        if column == 8:  # History column
            id_item = self.table.item(row, 0)
            model_item = self.table.item(row, 1)
            if id_item:
                self.show_history(int(id_item.text()), model_item.text() if model_item else "")

    def show_history(self, product_id, product_name):
        """Show product update history in a popup"""
        db = SessionLocal()
        try:
            history = db.query(ProductHistory).filter_by(
                product_id=product_id
            ).order_by(ProductHistory.timestamp.desc()).all()

            if not history:
                QMessageBox.information(self, "History", f"No history found for '{product_name}'.")
                return

            # Create history dialog
            dialog = QDialog(self)
            dialog.setWindowTitle(f"📋 History: {product_name}")
            dialog.setMinimumSize(600, 400)
            dlayout = QVBoxLayout()

            title = QLabel(f"📋 Update History: {product_name}")
            title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
            title.setStyleSheet("color: #1a237e;")
            dlayout.addWidget(title)

            htable = QTableWidget()
            htable.setColumnCount(3)
            htable.setHorizontalHeaderLabels(["Date/Time", "Action", "Details"])
            htable.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            htable.setFont(QFont("Segoe UI", 10))
            htable.setAlternatingRowColors(True)
            htable.setRowCount(len(history))

            for i, h in enumerate(history):
                ts = h.timestamp.strftime("%d-%m-%Y %H:%M") if h.timestamp else ""
                htable.setItem(i, 0, QTableWidgetItem(ts))

                action_item = QTableWidgetItem(h.action)
                action_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if h.action == "Added":
                    action_item.setForeground(QColor(40, 167, 69))
                elif h.action == "Updated":
                    action_item.setForeground(QColor(13, 110, 253))
                elif h.action == "Stock Added":
                    action_item.setForeground(QColor(230, 81, 0))
                htable.setItem(i, 1, action_item)

                htable.setItem(i, 2, QTableWidgetItem(h.details or ""))

            dlayout.addWidget(htable)

            btn_close = QPushButton("✕ Close")
            btn_close.clicked.connect(dialog.close)
            dlayout.addWidget(btn_close)

            dialog.setLayout(dlayout)
            dialog.exec()

        finally:
            db.close()
    
    def export_to_excel(self):
        """Export stock-in report to Excel"""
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
        today = datetime.now().strftime("%Y-%m-%d")
        default_name = f"StockIn_Report_{today}.xlsx"
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Excel Report", default_name, "Excel Files (*.xlsx)"
        )
        
        if not file_path:
            return
        
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Stock-In Report"
            db2 = SessionLocal()  # separate session for history export
            
            # Styles
            header_font = Font(bold=True, size=14, color="FFFFFF")
            header_fill = PatternFill(start_color="17a2b8", end_color="17a2b8", fill_type="solid")
            title_font = Font(bold=True, size=20, color="1a237e")
            subtitle_font = Font(bold=True, size=14, color="17a2b8")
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
            ws.merge_cells('B1:H2')
            ws['B1'] = config.SHOP_NAME.upper()
            ws['B1'].font = title_font
            ws['B1'].alignment = Alignment(horizontal='center', vertical='center')

            # Address
            ws.merge_cells('B3:H3')
            ws['B3'] = config.SHOP_ADDRESS
            ws['B3'].font = Font(size=10, color="666666")
            ws['B3'].alignment = Alignment(horizontal='center')

            # Mobile
            ws.merge_cells('B4:H4')
            ws['B4'] = f"Contact: {config.SHOP_MOBILE}"
            ws['B4'].font = Font(size=10, color="666666")
            ws['B4'].alignment = Alignment(horizontal='center')

            # Subtitle
            ws.merge_cells('B5:H5')
            ws['B5'] = "Stock-In Report - Current Inventory"
            ws['B5'].font = subtitle_font
            ws['B5'].alignment = Alignment(horizontal='center')

            # Date
            ws.merge_cells('B6:H6')
            ws['B6'] = f"Generated: {datetime.now().strftime('%d %B %Y at %H:%M')}"
            ws['B6'].font = date_font
            ws['B6'].alignment = Alignment(horizontal='center')
            
            # Summary Section
            ws['A8'] = "SUMMARY"
            ws['A8'].font = summary_font

            ws['A9'] = f"Total Products: {self.summary_data['total_products']}"
            ws['C9'] = f"Total Stock: {self.summary_data['total_stock']}"
            ws['E9'] = f"Low Stock Items: {self.summary_data['low_stock_count']}"
            ws['G9'] = f"Total Value: Rs. {self.summary_data['total_value']:,.0f}"
            ws['G9'].font = Font(bold=True, size=12, color="008000")

            # Headers (row 11)
            headers = ["Model", "Brand", "Type", "Placement", "Qty", "Price", "Stock Value", "Status"]
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=11, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center')
                cell.border = border

            # Data rows - Use the data already loaded in the table
            row_num = 12
            for row_data in self.report_data:
                ws.cell(row=row_num, column=1, value=row_data['model']).border = border
                ws.cell(row=row_num, column=2, value=row_data['brand']).border = border
                ws.cell(row=row_num, column=3, value=row_data['type']).border = border
                ws.cell(row=row_num, column=4, value=row_data['placement']).border = border
                ws.cell(row=row_num, column=5, value=row_data['quantity']).border = border
                ws.cell(row=row_num, column=6, value=row_data['price']).border = border
                ws.cell(row=row_num, column=7, value=row_data['stock_value']).border = border

                status_cell = ws.cell(row=row_num, column=8, value=row_data['status'])
                status_cell.border = border
                if row_data['status'] == "Low Stock":
                    status_cell.font = Font(color="FF0000")

                row_num += 1
            
            # Adjust column widths
            ws.column_dimensions['A'].width = 20
            ws.column_dimensions['B'].width = 15
            ws.column_dimensions['C'].width = 12
            ws.column_dimensions['D'].width = 12
            ws.column_dimensions['E'].width = 8
            ws.column_dimensions['F'].width = 12
            ws.column_dimensions['G'].width = 14
            ws.column_dimensions['H'].width = 12
            
            wb.save(file_path)

            # Add history sheet
            try:
                all_history = db2.query(ProductHistory).order_by(ProductHistory.timestamp.desc()).all()
                if all_history:
                    ws2 = wb.create_sheet("Product History")
                    hist_headers = ["Product", "Action", "Details", "Date/Time"]
                    for col, h in enumerate(hist_headers, 1):
                        cell = ws2.cell(row=1, column=col, value=h)
                        cell.font = header_font
                        cell.fill = header_fill
                        cell.alignment = Alignment(horizontal='center')
                    for r, hist in enumerate(all_history, 2):
                        prod = db2.query(Product).filter_by(id=hist.product_id).first()
                        ws2.cell(row=r, column=1, value=prod.model if prod else str(hist.product_id))
                        ws2.cell(row=r, column=2, value=hist.action)
                        ws2.cell(row=r, column=3, value=hist.details or '')
                        ws2.cell(row=r, column=4, value=hist.timestamp.strftime('%d-%m-%Y %H:%M') if hist.timestamp else '')
                    ws2.column_dimensions['A'].width = 20
                    ws2.column_dimensions['B'].width = 15
                    ws2.column_dimensions['C'].width = 50
                    ws2.column_dimensions['D'].width = 18
                    wb.save(file_path)
            except Exception:
                pass  # History sheet is optional
            finally:
                db2.close()

            QMessageBox.information(self, "Success", f"Report exported successfully!\n{file_path}")
            
            # Open the file
            os.startfile(file_path)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export: {str(e)}")
