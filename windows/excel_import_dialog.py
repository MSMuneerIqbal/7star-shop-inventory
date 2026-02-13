"""
Excel Import Dialog for Battery Shop
Allows importing products from Excel files with preview and validation
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QScrollArea, QWidget
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from datetime import datetime
from database.db import SessionLocal
from database.models import Product, Stock
from sqlalchemy.orm import joinedload
import os


class ExcelParser:
    """Parse and validate Excel files for product import"""

    def __init__(self):
        self.column_map = {}
        self.errors = []

    def parse_file(self, file_path):
        """
        Parse Excel file and return validated rows
        Returns: (rows_list, errors_list)
        """
        try:
            import openpyxl
        except ImportError:
            return [], ["openpyxl not installed. Run: pip install openpyxl"]

        # Validate file exists
        if not file_path or not os.path.exists(file_path):
            return [], ["File not found"]

        # Load workbook
        try:
            wb = openpyxl.load_workbook(file_path, data_only=True)
            ws = wb.active
        except Exception as e:
            return [], [f"Cannot open Excel file: {str(e)}"]

        # Check if empty
        if ws.max_row < 2:
            return [], ["Excel file is empty (no data rows)"]

        # Read header row
        headers = []
        for cell in ws[1]:
            headers.append(str(cell.value).strip().lower() if cell.value else "")

        # Map columns
        self.column_map = self._map_columns(headers)

        # Validate required columns exist
        required = ['model', 'brand', 'type', 'placement']
        missing = []
        for req in required:
            if req not in self.column_map:
                missing.append(req.capitalize())

        if missing:
            return [], [f"Required columns missing: {', '.join(missing)}"]

        # Parse data rows
        rows = []
        errors = []

        for row_num in range(2, ws.max_row + 1):
            row_data = {}

            # Extract values
            for field, col_idx in self.column_map.items():
                cell = ws.cell(row=row_num, column=col_idx)
                row_data[field] = cell.value

            # Skip empty rows
            if self._is_empty_row(row_data):
                continue

            # Validate row
            row_errors = self._validate_row(row_data, row_num)
            if row_errors:
                errors.extend(row_errors)
                continue

            # Clean and add to results
            cleaned_row = self._clean_row(row_data)
            rows.append(cleaned_row)

        return rows, errors

    def _map_columns(self, headers):
        """Map Excel column headers to field names"""
        column_map = {}

        # Define column name variations
        mappings = {
            'model': ['model', 'product', 'product name', 'item'],
            'brand': ['brand', 'manufacturer', 'make'],
            'type': ['type', 'product type', 'category'],
            'placement': ['placement', 'place'],
            'location': ['box', 'p.location', 'location', 'product location', 'shop location', 'shelf'],
            'quantity': ['quantity', 'qty', 'stock', 'amount'],
            'price': ['price', 'unit price', 'cost'],
            'threshold': ['threshold', 'low stock threshold', 'low stock', 'alert level', 'min stock']
        }

        for col_idx, header in enumerate(headers, start=1):
            header_lower = header.lower().strip()
            for field, variations in mappings.items():
                if header_lower in variations:
                    column_map[field] = col_idx
                    break

        return column_map

    def _is_empty_row(self, row_data):
        """Check if row is completely empty"""
        for value in row_data.values():
            if value is not None and str(value).strip():
                return False
        return True

    def _validate_row(self, row_data, row_num):
        """Validate a single row, return list of errors"""
        errors = []

        # Required: Model
        model = row_data.get('model')
        if not model or not str(model).strip():
            errors.append(f"Row {row_num}: Model field is required")

        # Required: Brand
        brand = row_data.get('brand')
        if not brand or not str(brand).strip():
            errors.append(f"Row {row_num}: Brand field is required")

        # Required: Type (must be New or Branded)
        type_val = row_data.get('type')
        if not type_val or not str(type_val).strip():
            errors.append(f"Row {row_num}: Type field is required")
        elif str(type_val).strip() not in ['New', 'Branded']:
            errors.append(f"Row {row_num}: Type must be 'New' or 'Branded', got '{type_val}'")

        # Required: Placement (must be INT or EXT)
        placement = row_data.get('placement')
        if not placement or not str(placement).strip():
            errors.append(f"Row {row_num}: Placement field is required")
        elif str(placement).strip() not in ['INT', 'EXT']:
            errors.append(f"Row {row_num}: Placement must be 'INT' or 'EXT', got '{placement}'")

        # Optional: Quantity (must be numeric >= 0)
        qty = row_data.get('quantity')
        if qty is not None and qty != '':
            try:
                qty_val = float(qty)
                if qty_val < 0:
                    errors.append(f"Row {row_num}: Quantity cannot be negative")
            except (ValueError, TypeError):
                errors.append(f"Row {row_num}: Quantity must be a number, got '{qty}'")

        # Optional: Price (must be numeric >= 0)
        price = row_data.get('price')
        if price is not None and price != '':
            try:
                price_val = float(price)
                if price_val < 0:
                    errors.append(f"Row {row_num}: Price cannot be negative")
            except (ValueError, TypeError):
                errors.append(f"Row {row_num}: Price must be a number, got '{price}'")

        # Optional: Threshold (must be numeric > 0)
        threshold = row_data.get('threshold')
        if threshold is not None and threshold != '':
            try:
                thresh_val = float(threshold)
                if thresh_val <= 0:
                    errors.append(f"Row {row_num}: Threshold must be greater than 0")
            except (ValueError, TypeError):
                errors.append(f"Row {row_num}: Threshold must be a number, got '{threshold}'")

        return errors

    def _clean_row(self, row_data):
        """Clean and convert row data to proper types"""
        cleaned = {}

        # Required fields
        cleaned['model'] = str(row_data.get('model', '')).strip()
        cleaned['brand'] = str(row_data.get('brand', '')).strip()
        cleaned['type'] = str(row_data.get('type', 'New')).strip()
        cleaned['placement'] = str(row_data.get('placement', 'INT')).strip()
        cleaned['location'] = str(row_data.get('location', '')).strip()

        # Optional fields with defaults
        try:
            cleaned['quantity'] = int(float(row_data.get('quantity', 0) or 0))
        except (ValueError, TypeError):
            cleaned['quantity'] = 0

        try:
            cleaned['price'] = float(row_data.get('price', 0) or 0)
        except (ValueError, TypeError):
            cleaned['price'] = 0

        try:
            cleaned['threshold'] = int(float(row_data.get('threshold', 5) or 5))
        except (ValueError, TypeError):
            cleaned['threshold'] = 5

        return cleaned


class ProductMatcher:
    """Match Excel rows against existing database products"""

    def __init__(self, db_session):
        self.db = db_session
        self.existing_products = {}
        self.load_existing_products()

    def load_existing_products(self):
        """Load all products with stocks into memory for fast matching"""
        try:
            products = self.db.query(Product).options(joinedload(Product.stocks)).all()

            for product in products:
                # Create matching key
                key = self._create_key(
                    product.model,
                    product.brand or '',
                    product.type or 'New',
                    product.placement or 'INT'
                )

                # Get stock (assume first stock record)
                stock = product.stocks[0] if product.stocks else None
                self.existing_products[key] = (product, stock)
        except Exception as e:
            print(f"Error loading products: {e}")

    def _create_key(self, model, brand, type_val, placement):
        """Create normalized matching key"""
        return (
            str(model).strip().lower(),
            str(brand).strip().lower(),
            str(type_val).strip(),
            str(placement).strip()
        )

    def find_match(self, row_data):
        """Find existing product matching the row data"""
        key = self._create_key(
            row_data['model'],
            row_data['brand'],
            row_data['type'],
            row_data['placement']
        )
        return self.existing_products.get(key)

    def get_status(self, row_data):
        """Return 'NEW' or 'UPDATE' status for a row"""
        return 'UPDATE' if self.find_match(row_data) else 'NEW'


class ExcelPreviewDialog(QDialog):
    """Preview dialog showing NEW and UPDATE items before import"""

    def __init__(self, import_data, parent=None):
        super().__init__(parent)
        self.import_data = import_data
        self.setWindowTitle("📥 Excel Import Preview")
        self.setMinimumSize(900, 500)
        self.create_ui()

    def create_ui(self):
        """Create the preview UI"""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("Excel Import Preview")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Summary
        new_count = sum(1 for item in self.import_data if item['status'] == 'NEW')
        update_count = sum(1 for item in self.import_data if item['status'] == 'UPDATE')

        summary = QLabel(f"Total: {len(self.import_data)} items | NEW: {new_count} | UPDATE: {update_count}")
        summary.setFont(QFont("Segoe UI", 12))
        summary.setAlignment(Qt.AlignCenter)
        summary.setStyleSheet("color: #495057; padding: 10px; background: #f8f9fa; border-radius: 5px;")
        layout.addWidget(summary)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Status", "Model", "Brand", "Type", "Placement", "Qty", "Price", "Threshold"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)

        self.populate_table()
        layout.addWidget(self.table)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_verify = QPushButton("✓ Verify & Import")
        btn_verify.setStyleSheet("background: #28a745; color: white; font-weight: bold; padding: 10px 20px;")
        btn_verify.setFont(QFont("Segoe UI", 11))
        btn_verify.clicked.connect(self.accept)
        btn_layout.addWidget(btn_verify)

        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.setStyleSheet("background: #dc3545; color: white; font-weight: bold; padding: 10px 20px;")
        btn_cancel.setFont(QFont("Segoe UI", 11))
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def populate_table(self):
        """Populate table with import data"""
        self.table.setRowCount(len(self.import_data))

        for row, item in enumerate(self.import_data):
            # Status
            status_item = QTableWidgetItem(item['status'])
            status_item.setTextAlignment(Qt.AlignCenter)
            status_item.setFont(QFont("Segoe UI", 10, QFont.Bold))

            if item['status'] == 'NEW':
                status_item.setBackground(QColor(212, 237, 218))  # Light green
                status_item.setForeground(QColor(25, 135, 84))    # Dark green
            else:  # UPDATE
                status_item.setBackground(QColor(255, 243, 205))  # Light yellow
                status_item.setForeground(QColor(133, 100, 4))    # Dark yellow

            self.table.setItem(row, 0, status_item)

            # Data columns
            data_items = [
                item['model'],
                item['brand'],
                item['type'],
                item['placement'],
                str(item['quantity']),
                f"Rs. {item['price']:,.0f}",
                str(item['threshold'])
            ]

            for col, value in enumerate(data_items, start=1):
                table_item = QTableWidgetItem(value)
                table_item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, table_item)


class ImportSummaryDialog(QDialog):
    """Summary dialog showing import results"""

    def __init__(self, summary_data, parent=None):
        super().__init__(parent)
        self.summary = summary_data
        self.setWindowTitle("Import Summary")
        self.setMinimumSize(600, 500)
        self.create_ui()

    def create_ui(self):
        """Create the summary UI"""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Success/Error icon and title
        if self.summary['errors']:
            title = QLabel("⚠️ Import Completed with Errors")
            title.setStyleSheet("color: #dc3545;")
        else:
            title = QLabel("✓ Import Completed Successfully!")
            title.setStyleSheet("color: #28a745;")

        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Statistics
        stats_widget = QWidget()
        stats_widget.setStyleSheet("background: #f8f9fa; border-radius: 8px; padding: 15px;")
        stats_layout = QVBoxLayout(stats_widget)

        stats_font = QFont("Segoe UI", 11)

        stat_labels = [
            f"NEW Items Added: {self.summary['added']}",
            f"Existing Items Updated: {self.summary['updated']}",
            f"Total Quantity Added: {self.summary['total_qty']}",
            f"Total Processed: {self.summary['total']}",
        ]

        if self.summary['errors']:
            stat_labels.append(f"Errors: {len(self.summary['errors'])}")

        for stat in stat_labels:
            label = QLabel(stat)
            label.setFont(stats_font)
            label.setStyleSheet("color: #495057; background: transparent;")
            stats_layout.addWidget(label)

        layout.addWidget(stats_widget)

        # Details section
        details_label = QLabel("Details:")
        details_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        layout.addWidget(details_label)

        # Scrollable details
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("background: white; border: 1px solid #dee2e6; border-radius: 5px;")

        details_widget = QWidget()
        details_layout = QVBoxLayout(details_widget)
        details_layout.setAlignment(Qt.AlignTop)

        # Add success details
        for detail in self.summary['details']:
            detail_label = QLabel(detail)
            detail_label.setFont(QFont("Segoe UI", 10))
            detail_label.setWordWrap(True)
            details_layout.addWidget(detail_label)

        # Add errors
        if self.summary['errors']:
            error_header = QLabel("\nErrors:")
            error_header.setFont(QFont("Segoe UI", 10, QFont.Bold))
            error_header.setStyleSheet("color: #dc3545;")
            details_layout.addWidget(error_header)

            for error in self.summary['errors']:
                error_label = QLabel(f"• {error}")
                error_label.setFont(QFont("Segoe UI", 9))
                error_label.setStyleSheet("color: #dc3545;")
                error_label.setWordWrap(True)
                details_layout.addWidget(error_label)

        scroll_area.setWidget(details_widget)
        layout.addWidget(scroll_area)

        # OK button
        btn_ok = QPushButton("✓ OK")
        btn_ok.setStyleSheet("background: #0d6efd; color: white; font-weight: bold; padding: 10px 30px;")
        btn_ok.setFont(QFont("Segoe UI", 11))
        btn_ok.clicked.connect(self.accept)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.setLayout(layout)


class ExcelImportDialog(QDialog):
    """Main dialog for Excel import workflow"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.file_path = None
        self.setWindowTitle("📥 Import from Excel")
        self.setFixedSize(600, 400)
        self.create_ui()

    def create_ui(self):
        """Create the main import dialog UI"""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # Title
        title = QLabel("📥 Import from Excel")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Description
        desc = QLabel("Import battery products from Excel spreadsheet")
        desc.setFont(QFont("Segoe UI", 11))
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("color: #6c757d; margin-bottom: 10px;")
        layout.addWidget(desc)

        # Instructions
        instructions = QLabel(
            "Instructions:\n"
            "• Excel must have columns: Model, Brand, Type, Placement\n"
            "• Optional columns: BOX, Quantity, Price, Low Stock Threshold\n"
            "• Type must be 'New' or 'Branded'\n"
            "• Placement must be 'INT' or 'EXT'\n"
            "• BOX is for shop location (e.g., Shelf A, Counter 1)\n"
            "• Matching products will be UPDATED (quantity added)\n"
            "• New products will be ADDED to inventory"
        )
        instructions.setFont(QFont("Segoe UI", 10))
        instructions.setStyleSheet(
            "background: #e7f3ff; border-left: 4px solid #0d6efd; "
            "padding: 15px; border-radius: 5px; color: #004085;"
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)

        # File selection
        file_layout = QHBoxLayout()
        file_label = QLabel("Selected File:")
        file_label.setFont(QFont("Segoe UI", 10))
        file_layout.addWidget(file_label)

        self.file_path_label = QLabel("No file selected")
        self.file_path_label.setFont(QFont("Segoe UI", 10))
        self.file_path_label.setStyleSheet("color: #6c757d; padding: 5px;")
        file_layout.addWidget(self.file_path_label, stretch=1)

        btn_browse = QPushButton("📁 Browse")
        btn_browse.setFont(QFont("Segoe UI", 10))
        btn_browse.setStyleSheet("padding: 5px 15px;")
        btn_browse.clicked.connect(self.browse_file)
        file_layout.addWidget(btn_browse)

        layout.addLayout(file_layout)

        layout.addStretch()

        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_import = QPushButton("✓ Import")
        self.btn_import.setStyleSheet(
            "background: #28a745; color: white; font-weight: bold; padding: 12px 30px;"
        )
        self.btn_import.setFont(QFont("Segoe UI", 11))
        self.btn_import.setEnabled(False)
        self.btn_import.clicked.connect(self.start_import)
        btn_layout.addWidget(self.btn_import)

        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.setStyleSheet(
            "background: #6c757d; color: white; font-weight: bold; padding: 12px 30px;"
        )
        btn_cancel.setFont(QFont("Segoe UI", 11))
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def browse_file(self):
        """Open file browser to select Excel file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Excel File",
            "",
            "Excel Files (*.xlsx *.xls)"
        )

        if file_path:
            self.file_path = file_path
            self.file_path_label.setText(os.path.basename(file_path))
            self.file_path_label.setStyleSheet("color: #28a745; padding: 5px; font-weight: bold;")
            self.btn_import.setEnabled(True)

    def start_import(self):
        """Start the import workflow"""
        # Step 1: Parse Excel
        parser = ExcelParser()
        rows, errors = parser.parse_file(self.file_path)

        # Step 2: Check for parsing errors
        if errors:
            self.show_error_dialog(errors)
            return

        if not rows:
            QMessageBox.warning(self, "No Data", "No valid data rows found in Excel file.")
            return

        # Step 3: Match against existing products
        db = SessionLocal()
        try:
            matcher = ProductMatcher(db)
            import_data = []

            for row in rows:
                status = matcher.get_status(row)
                import_data.append({**row, 'status': status})

        finally:
            db.close()

        # Step 4: Show preview dialog
        preview = ExcelPreviewDialog(import_data, self)
        if preview.exec() != QDialog.Accepted:
            return  # User cancelled

        # Step 5: Execute import
        result = self.execute_import(import_data)

        # Step 6: Show summary
        summary_dialog = ImportSummaryDialog(result, self)
        summary_dialog.exec()

        # Step 7: Close and refresh parent
        self.accept()

    def execute_import(self, import_data):
        """Execute the actual database import"""
        db = SessionLocal()
        added = 0
        updated = 0
        total_qty = 0
        errors = []
        details = []

        try:
            matcher = ProductMatcher(db)

            for row in import_data:
                try:
                    existing = matcher.find_match(row)

                    if existing:
                        # UPDATE existing product
                        product, stock = existing

                        # Update price and location
                        product.price = row.get('price', 0)
                        product.location = row.get('location', '')

                        # ADD quantity to existing stock
                        old_qty = stock.quantity
                        add_qty = row.get('quantity', 0)
                        stock.quantity += add_qty
                        total_qty += add_qty

                        # Update threshold
                        stock.low_stock_threshold = row.get('threshold', 5)
                        stock.last_updated = datetime.now()

                        updated += 1
                        details.append(
                            f"• {row['model']} ({row['brand']}) - Updated +{add_qty} units (was {old_qty}, now {stock.quantity})"
                        )
                    else:
                        # INSERT new product + stock
                        product = Product(
                            model=row['model'],
                            brand=row['brand'],
                            type=row['type'],
                            placement=row['placement'],
                            location=row.get('location', ''),
                            price=row.get('price', 0),
                            date_added=datetime.now()
                        )
                        db.add(product)
                        db.flush()  # Get product.id

                        qty = row.get('quantity', 0)
                        stock = Stock(
                            product_id=product.id,
                            quantity=qty,
                            low_stock_threshold=row.get('threshold', 5)
                        )
                        db.add(stock)

                        added += 1
                        total_qty += qty
                        details.append(
                            f"• {row['model']} ({row['brand']}) - Added {qty} units"
                        )

                except Exception as e:
                    errors.append(f"{row['model']}: {str(e)}")
                    db.rollback()
                    continue

            db.commit()

        except Exception as e:
            db.rollback()
            errors.append(f"Database error: {str(e)}")
        finally:
            db.close()

        return {
            'added': added,
            'updated': updated,
            'total': added + updated,
            'total_qty': total_qty,
            'errors': errors,
            'details': details
        }

    def show_error_dialog(self, errors):
        """Show validation errors in dialog"""
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("Import Validation Errors")
        msg.setText("Cannot proceed with import due to the following errors:")
        msg.setDetailedText("\n".join(errors))
        msg.setStandardButtons(QMessageBox.Ok)
        msg.exec()
