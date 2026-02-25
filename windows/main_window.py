import os
import sys
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QHBoxLayout, QMessageBox, QLineEdit, QLabel, QHeaderView, QDialog,
    QFormLayout, QSpinBox, QDoubleSpinBox, QComboBox
)
from PySide6.QtGui import QFont, QColor, QIcon, QPixmap
from PySide6.QtCore import Qt
from database.db import SessionLocal
from database.models import Product, Stock, Bill, BillItem, ProductHistory
from sqlalchemy.orm import joinedload
from datetime import datetime
from windows.excel_import_dialog import ExcelImportDialog


class MainWindow(QWidget):
    """Main window for Battery Shop POS"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Seven Star - POS System")
        self.setWindowState(Qt.WindowMaximized)
        self.cart_items = []  # Items to be billed
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)

        # Stock Summary Section
        summary_widget = QWidget()
        summary_widget.setStyleSheet("""
            QWidget {
                background: #f8f9fa;
                border-radius: 8px;
                border: 1px solid #dee2e6;
            }
        """)
        summary_layout = QHBoxLayout(summary_widget)
        summary_layout.setContentsMargins(15, 10, 15, 10)

        # Total Products
        self.total_products_label = QLabel("Total Products: 0")
        self.total_products_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.total_products_label.setStyleSheet("color: #495057; background: transparent; border: none;")
        summary_layout.addWidget(self.total_products_label)

        summary_layout.addStretch()

        # Total Quantity
        self.total_qty_label = QLabel("Total Quantity: 0")
        self.total_qty_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.total_qty_label.setStyleSheet("color: #0d6efd; background: transparent; border: none;")
        summary_layout.addWidget(self.total_qty_label)

        summary_layout.addStretch()

        # Total Stock Value
        self.total_value_label = QLabel("Total Stock Value: Rs. 0")
        self.total_value_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.total_value_label.setStyleSheet("color: #198754; background: transparent; border: none;")
        summary_layout.addWidget(self.total_value_label)

        main_layout.addWidget(summary_widget)

        # Buttons Row
        btn_layout = QHBoxLayout()
        
        btn_add = QPushButton("➕ Add Stock")
        btn_add.clicked.connect(self.add_stock)
        btn_layout.addWidget(btn_add)
        
        btn_update = QPushButton("✏️ Update Stock")
        btn_update.clicked.connect(self.update_stock)
        btn_layout.addWidget(btn_update)
        
        btn_delete = QPushButton("🗑️ Delete Stock")
        btn_delete.clicked.connect(self.delete_stock)
        btn_layout.addWidget(btn_delete)
        
        btn_stock_in_report = QPushButton("📥 Stock-In Report")
        btn_stock_in_report.setStyleSheet("background: #17a2b8; font-weight: bold;")
        btn_stock_in_report.clicked.connect(self.show_stock_in_report)
        btn_layout.addWidget(btn_stock_in_report)

        btn_low_stock = QPushButton("⚠️ Low Stock")
        btn_low_stock.setStyleSheet("background: #dc3545; font-weight: bold;")
        btn_low_stock.clicked.connect(self.show_low_stock_report)
        btn_layout.addWidget(btn_low_stock)

        btn_layout.addStretch()
        
        btn_new_bill = QPushButton("🧾 New Bill")
        btn_new_bill.setStyleSheet("background: #28a745; font-weight: bold;")
        btn_new_bill.clicked.connect(self.create_new_bill)
        btn_layout.addWidget(btn_new_bill)
        
        btn_khata = QPushButton("👥 Khata Customers")
        btn_khata.setStyleSheet("background: #e91e63; font-weight: bold; margin-left: 10px;")
        btn_khata.clicked.connect(self.show_khata_customers)
        btn_layout.addWidget(btn_khata)
        
        btn_history = QPushButton("📜 Bill History")
        btn_history.clicked.connect(self.show_bill_history)
        btn_layout.addWidget(btn_history)

        btn_bill_back = QPushButton("↩️ Warranty-Items")
        btn_bill_back.setStyleSheet("background: #fd7e14; font-weight: bold;")
        btn_bill_back.clicked.connect(self.show_bill_back)
        btn_layout.addWidget(btn_bill_back)
        
        btn_stock_out = QPushButton("📤 Day-Book")
        btn_stock_out.setStyleSheet("background: #6f42c1; font-weight: bold;")
        btn_stock_out.clicked.connect(self.show_day_book)
        btn_layout.addWidget(btn_stock_out)

        btn_expenses = QPushButton("💰 Expenses")
        btn_expenses.setStyleSheet("background: #e65100; font-weight: bold;")
        btn_expenses.clicked.connect(self.show_expenses)
        btn_layout.addWidget(btn_expenses)

        btn_import = QPushButton("📥 Import Excel")
        btn_import.setStyleSheet("background: #6c757d; font-weight: bold;")
        btn_import.clicked.connect(self.open_excel_import)
        btn_layout.addWidget(btn_import)

        main_layout.addLayout(btn_layout)

        # Filter Bar
        filter_layout = QHBoxLayout()

        filter_layout.addWidget(QLabel("Brand:"))
        self.brand_filter = QComboBox()
        self.brand_filter.setMinimumWidth(120)
        self.brand_filter.currentIndexChanged.connect(self.load_data)
        filter_layout.addWidget(self.brand_filter)

        filter_layout.addWidget(QLabel("Type:"))
        self.type_filter = QComboBox()
        self.type_filter.addItems(["All", "New", "Branded", "Other", "Charger", "Storage.D"])
        self.type_filter.setMinimumWidth(100)
        self.type_filter.currentIndexChanged.connect(self.load_data)
        filter_layout.addWidget(self.type_filter)

        filter_layout.addWidget(QLabel("Placement:"))
        self.placement_filter = QComboBox()
        self.placement_filter.addItems(["All", "INT", "EXT", "Other"])
        self.placement_filter.setMinimumWidth(100)
        self.placement_filter.currentIndexChanged.connect(self.load_data)
        filter_layout.addWidget(self.placement_filter)

        filter_layout.addStretch()

        main_layout.addLayout(filter_layout)

        # Search Bar (real-time search)
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search by model, brand, type, or placement...")
        self.search_input.textChanged.connect(self.load_data)
        search_layout.addWidget(self.search_input)

        btn_refresh = QPushButton("🔄 Refresh")
        btn_refresh.clicked.connect(self.refresh_data)
        search_layout.addWidget(btn_refresh)

        main_layout.addLayout(search_layout)
        
        # Stock Table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        # Updated header with "BOX" instead of "P.Location"
        self.table.setHorizontalHeaderLabels(["ID", "Model", "Brand", "Type", "Placement", "BOX", "Qty", "Price", "Date Added"])
        self.table.setColumnHidden(0, True)  # Hide ID column
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setFont(QFont("Segoe UI", 11))
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        main_layout.addWidget(self.table)
        
        # Status Bar
        self.status_label = QLabel("Total Products: 0 | Total Stock: 0")
        self.status_label.setStyleSheet("color: #666; padding: 5px;")
        main_layout.addWidget(self.status_label)
        
        self.setLayout(main_layout)
        self.load_brands()
        self.load_data()
    
    def resource_path(self, relative_path):
        if getattr(sys, 'frozen', False):
            base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
        else:
            base = os.path.abspath(os.path.dirname(__file__))
        return os.path.join(base, "..", relative_path)
    
    def create_header(self):
        """Create header with logo and title"""
        header = QWidget()
        header.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #1a237e, stop:1 #283593);
                border-radius: 10px;
            }
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 15, 20, 15)

        # Logo
        logo_label = QLabel()
        logo_path = None
        pixmap = None
        try:
            logo_path = self.resource_path(os.path.join("icons", "logo.png"))
            if os.path.exists(logo_path):
                pixmap = QPixmap(logo_path)
                logo_label.setPixmap(pixmap.scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except Exception:
            pass
        logo_label.setStyleSheet("background: transparent;")
        header_layout.addWidget(logo_label)
        
        # Title and Subtitle
        title_container = QWidget()
        title_container.setStyleSheet("background: transparent;")
        title_layout = QVBoxLayout(title_container)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(2)

        import config_loader as config
        title = QLabel(config.SHOP_NAME)
        title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        title.setAlignment(Qt.AlignCenter)
        title_layout.addWidget(title)

        subtitle = QLabel("A House Of Laptop Batteries")
        subtitle.setFont(QFont("Segoe UI", 12))
        subtitle.setStyleSheet("color: #b0bec5; background: transparent;")
        subtitle.setAlignment(Qt.AlignCenter)
        title_layout.addWidget(subtitle)

        header_layout.addWidget(title_container, 1)
        
        # Right logo
        logo_label2 = QLabel()
        try:
            if logo_path and pixmap and os.path.exists(logo_path):
                logo_label2.setPixmap(pixmap.scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except Exception:
            pass
        logo_label2.setStyleSheet("background: transparent;")
        header_layout.addWidget(logo_label2)
        
        return header

    def load_brands(self):
        """Load all unique brands into brand filter dropdown"""
        db = SessionLocal()
        try:
            # Get all unique brands
            brands = db.query(Product.brand).distinct().filter(Product.brand.isnot(None)).all()
            brand_list = ["All"] + sorted([b[0] for b in brands if b[0]])

            self.brand_filter.clear()
            self.brand_filter.addItems(brand_list)
        finally:
            db.close()

    def load_data(self):
        """Load stock data into table"""
        db = SessionLocal()
        search = self.search_input.text().strip()

        query = db.query(Stock).options(joinedload(Stock.product)).join(Product)

        # Apply search filter
        if search:
            query = query.filter(
                (Product.model.ilike(f"%{search}%")) |
                (Product.brand.ilike(f"%{search}%")) |
                (Product.type.ilike(f"%{search}%")) |
                (Product.placement.ilike(f"%{search}%")) |
                (Product.location.ilike(f"%{search}%"))
            )

        # Apply brand filter
        if hasattr(self, 'brand_filter') and self.brand_filter.currentText() != "All":
            query = query.filter(Product.brand == self.brand_filter.currentText())

        # Apply type filter
        if hasattr(self, 'type_filter') and self.type_filter.currentText() != "All":
            query = query.filter(Product.type == self.type_filter.currentText())

        # Apply placement filter
        if hasattr(self, 'placement_filter') and self.placement_filter.currentText() != "All":
            query = query.filter(Product.placement == self.placement_filter.currentText())

        stocks = query.all()

        self.table.setRowCount(len(stocks))
        total_qty = 0
        total_value = 0

        for row, stock in enumerate(stocks):
            product = stock.product
            price = product.price or 0
            items = [
                str(product.id),
                product.model,
                product.brand or "",
                product.type or "New",
                product.placement or "INT",
                product.location or "",
                str(stock.quantity),
                f"Rs. {price:,.0f}",
                product.date_added.strftime("%d-%m-%Y") if product.date_added else ""
            ]

            for col, val in enumerate(items):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)

                # Highlight low stock in red
                if col == 6 and stock.quantity <= stock.low_stock_threshold:
                    item.setBackground(QColor(255, 200, 200))
                    item.setForeground(QColor(180, 0, 0))

                self.table.setItem(row, col, item)

            total_qty += stock.quantity
            total_value += stock.quantity * price

        # Update summary labels
        self.total_products_label.setText(f"Total Products: {len(stocks)}")
        self.total_qty_label.setText(f"Total Quantity: {total_qty}")
        self.total_value_label.setText(f"Total Stock Value: Rs. {total_value:,.0f}")
        self.status_label.setText(f"Total Products: {len(stocks)} | Total Stock: {total_qty} | Value: Rs. {total_value:,.0f}")
        db.close()
    
    def refresh_data(self):
        """Clear search and filters, then reload"""
        self.search_input.clear()
        if hasattr(self, 'brand_filter'):
            self.brand_filter.setCurrentText("All")
        if hasattr(self, 'type_filter'):
            self.type_filter.setCurrentText("All")
        if hasattr(self, 'placement_filter'):
            self.placement_filter.setCurrentText("All")
        self.load_brands()
        self.load_data()
    
    def get_selected_product_id(self):
        """Get selected product ID from table"""
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item:
            return int(item.text())
        return None
    
    def add_stock(self):
        """Add new product/stock"""
        dialog = AddStockDialog(self)
        if dialog.exec():
            self.load_data()
    
    def update_stock(self):
        """Update selected product/stock"""
        product_id = self.get_selected_product_id()
        if not product_id:
            QMessageBox.warning(self, "Warning", "Please select a product to update.")
            return
        
        dialog = UpdateStockDialog(product_id, self)
        if dialog.exec():
            self.load_data()
    
    def delete_stock(self):
        """Delete selected product"""
        product_id = self.get_selected_product_id()
        if not product_id:
            QMessageBox.warning(self, "Warning", "Please select a product to delete.")
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this product?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            db = SessionLocal()
            product = db.query(Product).filter_by(id=product_id).first()
            if product:
                db.delete(product)
                db.commit()
                QMessageBox.information(self, "Success", "Product deleted successfully!")
            db.close()
            self.load_data()
    
    def create_new_bill(self):
        """Open bill creation dialog"""
        from windows.bill_dialog import BillDialog
        dialog = BillDialog(self)
        if dialog.exec():
            self.load_data()
    
    def show_bill_history(self):
        """Show bill history"""
        from windows.bill_history import BillHistoryDialog
        dialog = BillHistoryDialog(self)
        dialog.exec()
    
    def show_day_book(self):
        """Show Day-Book for audit"""
        from windows.day_book import DayBookDialog
        dialog = DayBookDialog(self)
        dialog.exec()
    
    def show_stock_in_report(self):
        """Show stock-in report (current inventory)"""
        from windows.stock_in_report import StockInReportDialog
        dialog = StockInReportDialog(self)
        dialog.exec()

    def show_low_stock_report(self):
        """Show low stock items report"""
        from windows.low_stock_report import LowStockReportDialog
        dialog = LowStockReportDialog(self)
        dialog.exec()

    def show_bill_back(self):
        """Show bill back (returns) management"""
        from windows.bill_back import BillBackDialog
        dialog = BillBackDialog(self)
        dialog.exec()

    def show_khata_customers(self):
        """Show permanent customers management"""
        from windows.permanent_customer_dialog import PermanentCustomerDialog
        dialog = PermanentCustomerDialog(self)
        dialog.exec()
        self.load_data()  # Refresh in case stock was changed if any logic added there

    def show_expenses(self):
        """Show expenses management dialog"""
        from windows.expenses_dialog import ExpensesDialog
        dialog = ExpensesDialog(self)
        dialog.exec()

    def open_excel_import(self):
        """Open Excel import dialog"""
        dialog = ExcelImportDialog(self)
        if dialog.exec():
            self.load_data()  # Refresh table after import


class AddStockDialog(QDialog):
    """Dialog to add new product and stock"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add New Stock")
        self.setFixedSize(400, 400)
        
        layout = QFormLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)
        
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("e.g., AGS-100, Phoenix-150")
        layout.addRow("Model:", self.model_input)
        
        self.brand_input = QLineEdit()
        self.brand_input.setPlaceholderText("e.g., AGS, Phoenix, Osaka")
        layout.addRow("Brand:", self.brand_input)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems(["New", "Branded", "Other", "Charger", "Storage.D"])
        layout.addRow("Type:", self.type_combo)

        self.placement_combo = QComboBox()
        self.placement_combo.addItems(["INT", "EXT", "Other"])
        layout.addRow("Placement:", self.placement_combo)

        self.location_input = QLineEdit()
        self.location_input.setPlaceholderText("e.g., Shelf A, Counter 1, Room 2")
        layout.addRow("BOX:", self.location_input)

        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 9999)
        self.qty_input.setValue(1)
        layout.addRow("Quantity:", self.qty_input)
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 999999)
        self.price_input.setPrefix("Rs. ")
        self.price_input.setDecimals(0)
        layout.addRow("Price:", self.price_input)
        
        self.threshold_input = QSpinBox()
        self.threshold_input.setRange(1, 100)
        self.threshold_input.setValue(5)
        layout.addRow("Low Stock Alert:", self.threshold_input)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("💾 Save")
        btn_save.clicked.connect(self.save_stock)
        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addRow(btn_layout)
        
        self.setLayout(layout)
    
    def save_stock(self):
        model = self.model_input.text().strip()
        if not model:
            QMessageBox.warning(self, "Error", "Model name is required!")
            return

        db = SessionLocal()

        try:
            # Get form values
            brand = self.brand_input.text().strip()
            product_type = self.type_combo.currentText()
            placement = self.placement_combo.currentText()
            location = self.location_input.text().strip()
            price = self.price_input.value()
            quantity = self.qty_input.value()
            threshold = self.threshold_input.value()

            # Check if product with same model, brand, type, and placement exists
            existing_product = db.query(Product).options(joinedload(Product.stocks)).filter(
                Product.model == model,
                Product.brand == brand,
                Product.type == product_type,
                Product.placement == placement
            ).first()

            if existing_product:
                # UPDATE existing product
                existing_product.price = price
                existing_product.location = location

                # Update stock quantity (ADD to existing)
                if existing_product.stocks:
                    stock = existing_product.stocks[0]
                    old_qty = stock.quantity
                    stock.quantity += quantity
                    stock.low_stock_threshold = threshold
                    stock.last_updated = datetime.now()

                    # Log history
                    history = ProductHistory(
                        product_id=existing_product.id,
                        action="Stock Added",
                        details=f"Qty: {old_qty} → {stock.quantity} (+{quantity}), Price: Rs.{price:,.0f}",
                        timestamp=datetime.now()
                    )
                    db.add(history)

                    db.commit()
                    QMessageBox.information(
                        self,
                        "Updated Existing Product",
                        f"Product '{model}' already exists.\n\n"
                        f"Previous quantity: {old_qty}\n"
                        f"Added: {quantity}\n"
                        f"New quantity: {stock.quantity}\n\n"
                        f"Price updated to: Rs. {price:,.0f}"
                    )
                else:
                    # Product exists but no stock record (shouldn't happen, but handle it)
                    stock = Stock(
                        product_id=existing_product.id,
                        quantity=quantity,
                        low_stock_threshold=threshold
                    )
                    db.add(stock)
                    # Log history
                    history = ProductHistory(
                        product_id=existing_product.id,
                        action="Stock Created",
                        details=f"Qty: {quantity}, Price: Rs.{price:,.0f}",
                        timestamp=datetime.now()
                    )
                    db.add(history)
                    db.commit()
                    QMessageBox.information(self, "Success", "Stock updated successfully!")
            else:
                # CREATE new product
                product = Product(
                    model=model,
                    brand=brand,
                    type=product_type,
                    placement=placement,
                    location=location,
                    price=price,
                    date_added=datetime.now()
                )
                db.add(product)
                db.flush()

                # Create stock
                stock = Stock(
                    product_id=product.id,
                    quantity=quantity,
                    low_stock_threshold=threshold
                )
                db.add(stock)

                # Log history
                history = ProductHistory(
                    product_id=product.id,
                    action="Added",
                    details=f"New product: {model} ({brand}), Qty: {quantity}, Price: Rs.{price:,.0f}",
                    timestamp=datetime.now()
                )
                db.add(history)
                db.commit()

                QMessageBox.information(self, "Success", "New product added successfully!")

            self.accept()

        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to save stock: {str(e)}")
        finally:
            db.close()


class UpdateStockDialog(QDialog):
    """Dialog to update existing product/stock"""
    
    def __init__(self, product_id, parent=None):
        super().__init__(parent)
        self.product_id = product_id
        self.setWindowTitle("Update Stock")
        self.setFixedSize(400, 450)
        
        layout = QFormLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Load existing data
        db = SessionLocal()
        self.product = db.query(Product).options(joinedload(Product.stocks)).filter_by(id=product_id).first()
        
        if not self.product:
            QMessageBox.warning(self, "Error", "Product not found!")
            db.close()
            return
        
        self.stock = self.product.stocks[0] if self.product.stocks else None
        
        self.model_input = QLineEdit()
        self.model_input.setText(self.product.model or "")
        layout.addRow("Model:", self.model_input)
        
        self.brand_input = QLineEdit()
        self.brand_input.setText(self.product.brand or "")
        layout.addRow("Brand:", self.brand_input)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems(["New", "Branded", "Other", "Charger", "Storage.D"])
        product_type = self.product.type or "New"
        if product_type in ["New", "Branded", "Other", "Charger", "Storage.D"]:
            self.type_combo.setCurrentText(product_type)
        layout.addRow("Type:", self.type_combo)

        self.placement_combo = QComboBox()
        self.placement_combo.addItems(["INT", "EXT", "Other"])
        product_placement = self.product.placement or "INT"
        if product_placement in ["INT", "EXT", "Other"]:
            self.placement_combo.setCurrentText(product_placement)
        layout.addRow("Placement:", self.placement_combo)

        self.location_input = QLineEdit()
        self.location_input.setText(self.product.location or "")
        self.location_input.setPlaceholderText("e.g., Shelf A, Counter 1, Room 2")
        layout.addRow("BOX:", self.location_input)

        self.qty_input = QSpinBox()
        self.qty_input.setRange(0, 9999)
        self.qty_input.setValue(self.stock.quantity if self.stock else 0)
        layout.addRow("Quantity:", self.qty_input)
        
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 999999)
        self.price_input.setPrefix("Rs. ")
        self.price_input.setDecimals(0)
        self.price_input.setValue(self.product.price or 0)
        layout.addRow("Price:", self.price_input)
        
        self.threshold_input = QSpinBox()
        self.threshold_input.setRange(1, 100)
        self.threshold_input.setValue(self.stock.low_stock_threshold if self.stock else 5)
        layout.addRow("Low Stock Alert:", self.threshold_input)
        
        # Add/Remove stock quickly
        quick_layout = QHBoxLayout()
        self.quick_qty = QSpinBox()
        self.quick_qty.setRange(1, 999)
        self.quick_qty.setValue(1)
        quick_layout.addWidget(QLabel("Quick:"))
        quick_layout.addWidget(self.quick_qty)
        
        btn_add = QPushButton("+ Add")
        btn_add.setStyleSheet("background: #28a745;")
        btn_add.clicked.connect(self.quick_add)
        quick_layout.addWidget(btn_add)
        
        btn_remove = QPushButton("- Remove")
        btn_remove.setStyleSheet("background: #dc3545;")
        btn_remove.clicked.connect(self.quick_remove)
        quick_layout.addWidget(btn_remove)
        
        layout.addRow(quick_layout)
        
        db.close()
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("💾 Save")
        btn_save.clicked.connect(self.save_stock)
        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addRow(btn_layout)
        
        self.setLayout(layout)
    
    def quick_add(self):
        self.qty_input.setValue(self.qty_input.value() + self.quick_qty.value())
    
    def quick_remove(self):
        new_val = self.qty_input.value() - self.quick_qty.value()
        self.qty_input.setValue(max(0, new_val))
    
    def save_stock(self):
        model = self.model_input.text().strip()
        if not model:
            QMessageBox.warning(self, "Error", "Model name is required!")
            return
        
        db = SessionLocal()
        product = db.query(Product).filter_by(id=self.product_id).first()
        stock = db.query(Stock).filter_by(product_id=self.product_id).first()
        
        # Track changes for history
        changes = []
        if product.model != model:
            changes.append(f"Model: {product.model} → {model}")
        new_brand = self.brand_input.text().strip()
        if product.brand != new_brand:
            changes.append(f"Brand: {product.brand} → {new_brand}")
        new_type = self.type_combo.currentText()
        if product.type != new_type:
            changes.append(f"Type: {product.type} → {new_type}")
        new_placement = self.placement_combo.currentText()
        if product.placement != new_placement:
            changes.append(f"Placement: {product.placement} → {new_placement}")
        new_price = self.price_input.value()
        if product.price != new_price:
            changes.append(f"Price: Rs.{product.price:,.0f} → Rs.{new_price:,.0f}")
        old_qty = stock.quantity if stock else 0
        new_qty = self.qty_input.value()
        if old_qty != new_qty:
            changes.append(f"Qty: {old_qty} → {new_qty}")
        
        product.model = model
        product.brand = new_brand
        product.type = new_type
        product.placement = new_placement
        product.location = self.location_input.text().strip()
        product.price = new_price
        
        if stock:
            stock.quantity = new_qty
            stock.low_stock_threshold = self.threshold_input.value()
        else:
            stock = Stock(
                product_id=product.id,
                quantity=new_qty,
                low_stock_threshold=self.threshold_input.value()
            )
            db.add(stock)
        
        # Log history if there were changes
        if changes:
            history = ProductHistory(
                product_id=self.product_id,
                action="Updated",
                details=", ".join(changes),
                timestamp=datetime.now()
            )
            db.add(history)
        
        db.commit()
        db.close()
        
        QMessageBox.information(self, "Success", "Stock updated successfully!")
        self.accept()
