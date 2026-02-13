import os
import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QSpinBox, QDoubleSpinBox, QMessageBox, QHeaderView,
    QComboBox, QFormLayout, QGroupBox, QCheckBox
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt
from database.db import SessionLocal
from database.models import Product, Stock, Bill, BillItem, PermanentCustomer, KhataBill, KhataBillItem, KhataPayment
from sqlalchemy.orm import joinedload
from datetime import datetime


class BillDialog(QDialog):
    """Dialog to create a new bill"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🧾 Create New Bill")
        self.setMinimumSize(900, 700)
        self.cart = []  # List of items: {product_id, model, brand, placement, qty, price, total, is_custom, description}
        self.selected_product_id = None  # Currently selected product from table
        self.products_data = {}  # All available products
        self.table_product_ids = []  # Product IDs corresponding to table rows
        
        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # --- Top Section: Customer & Khata (Frameless) ---
        top_layout = QHBoxLayout()
        
        # Left: Walk-in
        regular_layout = QHBoxLayout()
        regular_layout.addWidget(QLabel("Name:"))
        self.customer_name = QLineEdit()
        self.customer_name.setPlaceholderText("Customer Name")
        regular_layout.addWidget(self.customer_name)
        
        regular_layout.addWidget(QLabel("Phone:"))
        self.customer_phone = QLineEdit()
        self.customer_phone.setPlaceholderText("0300-xxxxxxx")
        regular_layout.addWidget(self.customer_phone)
        
        regular_layout.addWidget(QLabel("User:"))
        self.user_name_input = QLineEdit()
        self.user_name_input.setPlaceholderText("User Name")
        self.user_name_input.setText("Admin")
        self.user_name_input.setMaximumWidth(100)
        regular_layout.addWidget(self.user_name_input)
        
        top_layout.addLayout(regular_layout, 1)
        
        # Divider
        top_layout.addWidget(QLabel("|"))
        
        # Right: Khata (Vertical for better spacing)
        khata_layout = QVBoxLayout()
        khata_layout.setContentsMargins(0, 0, 0, 0)
        
        self.khata_checkbox = QCheckBox("Add to Khata (Credit)")
        self.khata_checkbox.setStyleSheet("color: #e91e63; font-weight: bold;")
        self.khata_checkbox.stateChanged.connect(self.toggle_khata_mode)
        khata_layout.addWidget(self.khata_checkbox)
        
        khata_combo_row = QHBoxLayout()
        self.khata_customer_combo = QComboBox()
        self.khata_customer_combo.setMinimumHeight(35)
        self.khata_customer_combo.setStyleSheet("""
            QComboBox {
                padding: 5px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background: white;
            }
            QComboBox::drop-down {
                border: 0px;
            }
            QComboBox QAbstractItemView {
                background-color: white;
                selection-background-color: #0B66D1;
                selection-color: white;
                border: 1px solid #ccc;
            }
        """)
        self.khata_customer_combo.setEnabled(False)
        self.khata_customer_combo.currentIndexChanged.connect(self.map_customer_details)
        self.load_permanent_customers()
        khata_combo_row.addWidget(self.khata_customer_combo, 1)
        
        btn_refresh = QPushButton("🔄")
        btn_refresh.setFixedSize(30, 30)
        btn_refresh.clicked.connect(self.load_permanent_customers)
        khata_combo_row.addWidget(btn_refresh)
        
        khata_layout.addLayout(khata_combo_row)
        
        # Invoice Selection (shown when customer is selected)
        invoice_row = QHBoxLayout()
        invoice_row.addWidget(QLabel("Invoice:"))
        
        self.invoice_combo = QComboBox()
        self.invoice_combo.setMinimumHeight(30)
        self.invoice_combo.setEnabled(False)
        self.invoice_combo.setStyleSheet("QComboBox { padding: 3px; }")
        invoice_row.addWidget(self.invoice_combo, 1)
        
        khata_layout.addLayout(invoice_row)
        
        top_layout.addLayout(khata_layout, 1)
        layout.addLayout(top_layout)
        
        # --- Product Search Section ---
        # Search | Qty | Add
        header_row = QHBoxLayout()
        
        self.product_search = QLineEdit()
        self.product_search.setPlaceholderText("⭐ Search Items...") 
        self.product_search.textChanged.connect(self.filter_products)
        header_row.addWidget(self.product_search, 3)
        
        # Add Custom Fields INLINE with Search (or below?)
        # User said: "also remove the line add cutom product and it must show in the line of item name and description"
        # Wait, if "Custom Product" lines are removed, where do inputs go?
        # Interpreting: "it must show in the line of item name and description" -> Maybe the Cart Table headers?
        # Or maybe they mean "Add Custom Product" header removed, and the inputs stay?
        # "remove the line add cutom product" -> Remove Groupbox Title.
        
        header_row.addWidget(QLabel("Qty:"))
        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(1, 999)
        self.qty_spin.setValue(1)
        self.qty_spin.setFixedWidth(50)
        header_row.addWidget(self.qty_spin)
        
        # Price input - editable
        header_row.addWidget(QLabel("Price:"))
        self.price_spin = QDoubleSpinBox()
        self.price_spin.setRange(0, 9999999)
        self.price_spin.setDecimals(0)
        self.price_spin.setPrefix("Rs.")
        self.price_spin.setFixedWidth(100)
        header_row.addWidget(self.price_spin)
        
        btn_add = QPushButton("➕ Add")
        btn_add.setStyleSheet("background: #28a745; color: white; font-weight: bold;")
        btn_add.clicked.connect(self.add_to_cart)
        header_row.addWidget(btn_add)
        
        layout.addLayout(header_row)

        # Products table
        self.products_table = QTableWidget()
        self.products_table.setColumnCount(6)
        self.products_table.setHorizontalHeaderLabels(["Model", "Brand", "Type", "Placement", "Stock", "Price"])
        self.products_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.products_table.setFont(QFont("Segoe UI", 10))
        self.products_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.products_table.setSelectionMode(QTableWidget.SingleSelection)
        self.products_table.setMinimumHeight(150) 
        self.products_table.cellClicked.connect(self.on_product_selected)
        self.products_table.cellDoubleClicked.connect(self.on_product_double_clicked)
        layout.addWidget(self.products_table)
        
        # NO "No product selected" label here (Removed as requested)

        # --- Custom Product Inputs (Frameless) ---
        custom_layout = QHBoxLayout()
        custom_layout.setContentsMargins(0, 5, 0, 5)

        self.custom_name = QLineEdit()
        self.custom_name.setPlaceholderText("Custom Item Name")
        custom_layout.addWidget(self.custom_name, 2)

        self.custom_desc = QLineEdit()
        self.custom_desc.setPlaceholderText("Description")
        custom_layout.addWidget(self.custom_desc, 2)

        self.custom_qty = QSpinBox()
        self.custom_qty.setRange(1, 999)
        self.custom_qty.setValue(1)
        self.custom_qty.setFixedWidth(50)
        self.custom_qty.setToolTip("Qty")
        custom_layout.addWidget(self.custom_qty)

        self.custom_price = QDoubleSpinBox()
        self.custom_price.setRange(0, 999999)
        self.custom_price.setPrefix("Rs.")
        self.custom_price.setDecimals(0)
        self.custom_price.setFixedWidth(80)
        self.custom_price.setToolTip("Price")
        custom_layout.addWidget(self.custom_price)

        btn_add_custom = QPushButton("➕")
        btn_add_custom.setStyleSheet("background: #fd7e14; color: white; font-weight: bold;")
        btn_add_custom.setFixedWidth(40)
        btn_add_custom.clicked.connect(self.add_custom_item)
        custom_layout.addWidget(btn_add_custom)
        
        layout.addLayout(custom_layout)

        # --- Cart Table ---
        self.cart_table = QTableWidget()
        self.cart_table.setColumnCount(8)
        self.cart_table.setHorizontalHeaderLabels(["ID", "Item", "Desc", "Loc", "Qty", "Price", "Total", "🗑️"])
        self.cart_table.setColumnHidden(0, True)
        header = self.cart_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.cart_table.setFont(QFont("Segoe UI", 10))
        self.cart_table.cellClicked.connect(self.on_cart_cell_clicked)
        layout.addWidget(self.cart_table)
        
        # --- Bottom Section: Totals & Generate ---
        bottom_layout = QHBoxLayout()
        
        # Subtotal
        self.subtotal_label = QLabel("Sub: 0")
        self.subtotal_label.setFont(QFont("Segoe UI", 10))
        bottom_layout.addWidget(self.subtotal_label)
        
        # Divider
        bottom_layout.addStretch()
        
        # Payment Method (In between)
        bottom_layout.addWidget(QLabel("Pay:"))
        self.payment_combo = QComboBox()
        self.payment_combo.addItems(["Cash", "Card", "Online", "Credit"])
        self.payment_combo.setFixedWidth(100)
        bottom_layout.addWidget(self.payment_combo)
        
        bottom_layout.addSpacing(20)
        
        # Total Label
        self.total_label = QLabel("TOTAL: Rs. 0")
        self.total_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.total_label.setStyleSheet("color: #28a745;")
        bottom_layout.addWidget(self.total_label)
        
        bottom_layout.addSpacing(10)
        
        # Generate Button (End)
        btn_generate = QPushButton("🖨️ Generate") # Shortened text to fit better
        btn_generate.setStyleSheet("background: #0B66D1; color: white; padding: 10px; font-weight: bold;")
        btn_generate.clicked.connect(self.generate_bill)
        bottom_layout.addWidget(btn_generate)
        
        # NO Cancel button (Removed as requested)
        
        layout.addLayout(bottom_layout)

        self.setLayout(layout)

        # Load products into table
        self.load_products()

    def load_permanent_customers(self):
        """Load permanent customers into dropdown"""
        db = SessionLocal()
        try:
            customers = db.query(PermanentCustomer).all()
            print(f"DEBUG: Found {len(customers)} customers in DB")
            
            # Temporary: Force Enable to check visibility
            self.khata_customer_combo.setEnabled(True)
            
            self.khata_customer_combo.clear()
            self.khata_customer_combo.addItem("-- Select Permanent Customer --", None)
            
            if not customers:
                self.khata_customer_combo.addItem("No customers found", None)
                print("DEBUG: List empty")
            
            for c in customers:
                display_text = f"{c.name} ({c.phone})"
                print(f"DEBUG: Adding item: {display_text}")
                self.khata_customer_combo.addItem(display_text, c.id)
                
            # Force stylesheet again here to be sure
            self.khata_customer_combo.setStyleSheet("""
                QComboBox { color: black; background: white; padding: 5px; border: 1px solid #999; }
                QComboBox QAbstractItemView { color: black; background: white; selection-background-color: #0078d7; }
            """)
            
            # Popup to confirm to user
            # QMessageBox.information(self, "Debug", f"Loaded {len(customers)} customers!\nCheck the dropdown now.")
            
        except Exception as e:
            print(f"ERROR loading customers: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load customers: {str(e)}")
        finally:
            db.close()

    def map_customer_details(self, index):
        """Auto-fill name and phone when permanent customer selected"""
        if index <= 0:
            if hasattr(self, 'invoice_combo'):
                self.invoice_combo.clear()
                self.invoice_combo.setEnabled(False)
            return
            
        customer_id = self.khata_customer_combo.currentData()
        if not customer_id:
            return

        db = SessionLocal()
        try:
            customer = db.query(PermanentCustomer).filter_by(id=customer_id).first()
            if customer:
                self.customer_name.setText(customer.name)
                self.customer_phone.setText(customer.phone)
            
            # Load ALL invoices for this customer and enable dropdown
            if hasattr(self, 'invoice_combo'):
                self.load_customer_invoices(customer_id)
                self.invoice_combo.setEnabled(True)
        finally:
            db.close()
    
    def load_customer_invoices(self, customer_id):
        """Load ALL invoices for the selected customer (ordered by date, newest first)"""
        if not hasattr(self, 'invoice_combo'):
            return
            
        db = SessionLocal()
        try:
            # Get ALL invoices for this customer, ordered by date descending
            invoices = db.query(KhataBill).filter(
                KhataBill.customer_id == customer_id
            ).order_by(KhataBill.created_date.desc()).all()
            
            self.invoice_combo.clear()
            self.invoice_combo.addItem("-- Create New Invoice --", None)
            
            for inv in invoices:
                date_str = inv.created_date.strftime('%d-%m-%Y') if inv.created_date else 'N/A'
                status_icon = "✅" if inv.status == "Paid" else ("⏳" if inv.status == "Partial" else "❌")
                self.invoice_combo.addItem(
                    f"{status_icon} {inv.bill_number} ({date_str}) - {inv.status}",
                    inv.id
                )
        finally:
            db.close()

    def toggle_khata_mode(self, state):
        """Enable/disable customer dropdown based on checkbox"""
        is_khata = (state == Qt.Checked)
        self.khata_customer_combo.setEnabled(is_khata)
        
        # Disable regular customer fields if Khata mode is on
        self.customer_name.setEnabled(not is_khata)
        self.customer_phone.setEnabled(not is_khata)
        
        if is_khata:
            self.customer_name.clear()
            self.customer_phone.clear()
            # If there is already a selection, trigger update
            if self.khata_customer_combo.currentIndex() > 0:
                self.map_customer_details(self.khata_customer_combo.currentIndex())
        else:
            # Disable invoice options when not in khata mode
            self.invoice_combo.setEnabled(False)
            self.invoice_combo.clear()
    
    def load_products(self):
        """Load available products into table"""
        db = SessionLocal()
        stocks = db.query(Stock).options(joinedload(Stock.product)).all()

        self.products_data = {}

        for stock in stocks:
            product = stock.product
            self.products_data[product.id] = {
                'model': product.model,
                'brand': product.brand or '',
                'type': product.type or 'New',
                'price': product.price,
                'available': stock.quantity,
                'placement': product.placement or 'INT'
            }

        db.close()
        self.populate_products_table()

    def populate_products_table(self, search_text=""):
        """Populate products table with optional search filter"""
        search_text = search_text.strip().lower()

        # Filter products based on search
        filtered_products = []
        for product_id, data in self.products_data.items():
            if not search_text or \
               search_text in data['model'].lower() or \
               search_text in data['brand'].lower() or \
               search_text in data['type'].lower() or \
               search_text in data['placement'].lower():
                filtered_products.append((product_id, data))

        # Clear and populate table
        self.products_table.setRowCount(len(filtered_products))
        self.table_product_ids = []  # Clear product ID list

        for row, (product_id, data) in enumerate(filtered_products):
            # Store product_id in list for row index lookup
            self.table_product_ids.append(product_id)

            model_item = QTableWidgetItem(data['model'])
            model_item.setTextAlignment(Qt.AlignCenter)
            self.products_table.setItem(row, 0, model_item)

            brand_item = QTableWidgetItem(data['brand'] or 'N/A')
            brand_item.setTextAlignment(Qt.AlignCenter)
            self.products_table.setItem(row, 1, brand_item)

            type_item = QTableWidgetItem(data['type'])
            type_item.setTextAlignment(Qt.AlignCenter)
            self.products_table.setItem(row, 2, type_item)

            placement_item = QTableWidgetItem(data['placement'])
            placement_item.setTextAlignment(Qt.AlignCenter)
            self.products_table.setItem(row, 3, placement_item)

            qty_item = QTableWidgetItem(str(data['available']))
            qty_item.setTextAlignment(Qt.AlignCenter)
            self.products_table.setItem(row, 4, qty_item)

            price_item = QTableWidgetItem(f"Rs. {data['price']:,.0f}")
            price_item.setTextAlignment(Qt.AlignCenter)
            self.products_table.setItem(row, 5, price_item)

    def filter_products(self, search_text):
        """Filter products table based on search text"""
        self.populate_products_table(search_text)

    def on_product_selected(self, row, column):
        """Update selected product when table row is clicked"""
        if row >= 0 and row < len(self.table_product_ids):
            # Get product_id from the row index
            self.selected_product_id = self.table_product_ids[row]

            if self.selected_product_id and self.selected_product_id in self.products_data:
                data = self.products_data[self.selected_product_id]
                self.qty_spin.setMaximum(data['available'])
                # Only reset quantity if it's currently 0 or invalid
                if self.qty_spin.value() == 0 or self.qty_spin.value() > data['available']:
                    self.qty_spin.setValue(1)
                # Set the price spinner to the product's current price
                self.price_spin.setValue(data['price'])

    def on_product_double_clicked(self, row, column):
        """Add product to cart when double-clicked"""
        self.on_product_selected(row, column)
        self.add_to_cart()
    
    def add_to_cart(self):
        """Add selected product to cart"""
        # Try to get product ID from instance variable first
        product_id = self.selected_product_id

        # If not set, try to get from table's current selection as fallback
        if not product_id:
            selected_row = self.products_table.currentRow()
            if selected_row >= 0 and selected_row < len(self.table_product_ids):
                product_id = self.table_product_ids[selected_row]
                self.selected_product_id = product_id

        if not product_id:
            QMessageBox.warning(self, "Warning", "Please select a product from the table!")
            return
        qty = self.qty_spin.value()
        price = self.price_spin.value()  # Use price from spinner (editable) - applies only to this bill

        # Check available quantity
        available = self.products_data[product_id]['available']
        already_in_cart = sum(item['qty'] for item in self.cart if item.get('product_id') == product_id)

        if qty + already_in_cart > available:
            QMessageBox.warning(self, "Warning", f"Not enough stock! Available: {available - already_in_cart}")
            return

        # Check if product already exists in cart - if so, update quantity instead of adding new row
        existing_item = None
        for item in self.cart:
            if item.get('product_id') == product_id and not item.get('is_custom', False) and item['price'] == price:
                existing_item = item
                break
        
        if existing_item:
            # Update existing item's quantity and total
            existing_item['qty'] += qty
            existing_item['total'] = existing_item['qty'] * existing_item['price']
        else:
            # Add new item to cart
            self.cart.append({
                'product_id': product_id,
                'model': self.products_data[product_id]['model'],
                'brand': self.products_data[product_id]['brand'],
                'placement': self.products_data[product_id]['placement'],
                'qty': qty,
                'price': price,
                'total': qty * price,
                'is_custom': False,
                'description': ''
            })

        self.refresh_cart_table()
        self.qty_spin.setValue(1)
        # Clear selection
        self.selected_product_id = None
        self.products_table.clearSelection()
    
    def add_custom_item(self):
        """Add custom non-battery item to cart"""
        name = self.custom_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Warning", "Please enter item name!")
            return
        
        price = self.custom_price.value()
        if price <= 0:
            QMessageBox.warning(self, "Warning", "Please enter a valid price!")
            return
        
        qty = self.custom_qty.value()
        description = self.custom_desc.text().strip()
        
        # Add to cart
        self.cart.append({
            'product_id': None,
            'model': name,
            'brand': 'Custom',
            'placement': 'Custom',
            'qty': qty,
            'price': price,
            'total': qty * price,
            'is_custom': True,
            'description': description
        })
        
        self.refresh_cart_table()
        
        # Clear custom item fields
        self.custom_name.clear()
        self.custom_desc.clear()
        self.custom_price.setValue(0)
        self.custom_qty.setValue(1)
    
    def remove_from_cart(self):
        """Remove selected item from cart"""
        row = self.cart_table.currentRow()
        if row >= 0 and row < len(self.cart):
            del self.cart[row]
            self.refresh_cart_table()
    
    def refresh_cart_table(self):
        """Refresh cart table display"""
        self.cart_table.setRowCount(len(self.cart))
        self.cart_table.setSortingEnabled(False) # Disable sorting while updating
        
        for row, item in enumerate(self.cart):
            id_display = str(item['product_id']) if item['product_id'] else "Custom"
            self.cart_table.setItem(row, 0, QTableWidgetItem(id_display))
            self.cart_table.setItem(row, 1, QTableWidgetItem(item['model']))
            self.cart_table.setItem(row, 2, QTableWidgetItem(item.get('description', '') or item['brand']))
            self.cart_table.setItem(row, 3, QTableWidgetItem(item['placement']))
            self.cart_table.setItem(row, 4, QTableWidgetItem(str(item['qty'])))
            self.cart_table.setItem(row, 5, QTableWidgetItem(f"Rs. {item['price']:,.0f}"))
            self.cart_table.setItem(row, 6, QTableWidgetItem(f"Rs. {item['total']:,.0f}"))
            
            # Remove Icon Button
            remove_item = QTableWidgetItem("❌")
            remove_item.setTextAlignment(Qt.AlignCenter)
            remove_item.setForeground(Qt.red)
            remove_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable) # Make it clickable
            self.cart_table.setItem(row, 7, remove_item)
        
        self.update_totals()

    def on_cart_cell_clicked(self, row, column):
        """Handle click on cart table"""
        if column == 7: # Remove column
            self.remove_item_at(row)

    def remove_item_at(self, row):
        """Remove item at specific row"""
        if row >= 0 and row < len(self.cart):
            # Confirm? Maybe too annoying. Just remove for speed.
            del self.cart[row]
            self.refresh_cart_table()
    
    def update_totals(self):
        """Update subtotal and total labels"""
        subtotal = sum(item['total'] for item in self.cart)
        total = subtotal
        
        self.subtotal_label.setText(f"Subtotal: Rs. {subtotal:,.0f}")
        self.total_label.setText(f"TOTAL: Rs. {total:,.0f}")
    
    def generate_bill(self):
        """Generate bill, save to database, and print"""
        if not self.cart:
            QMessageBox.warning(self, "Warning", "Please add items to the bill!")
            return
        
        if self.khata_checkbox.isChecked():
            if self.khata_customer_combo.currentIndex() <= 0:
                QMessageBox.warning(self, "Warning", "Please select a permanent customer for Khata Bill!")
                return
        elif not self.customer_phone.text().strip():
            QMessageBox.warning(self, "Warning", "Please enter customer phone number!")
            self.customer_phone.setFocus()
            return
        
        db = SessionLocal()
        
        try:
            # Calculate totals first
            subtotal = sum(item['total'] for item in self.cart)
            net_amount = subtotal

            if self.khata_checkbox.isChecked():
                # ================= KHATA BILL FLOW =================
                customer_id = self.khata_customer_combo.currentData()
                
                if not customer_id:
                     QMessageBox.warning(self, "Error", "Please select a permanent customer!")
                     return

                permanent_customer = db.query(PermanentCustomer).filter_by(id=customer_id).first()
                if not permanent_customer:
                     QMessageBox.warning(self, "Error", "Selected customer database record not found!")
                     return
                
                customer_name = permanent_customer.name
                
                # Check if adding to existing invoice (index > 0 means existing invoice selected)
                if self.invoice_combo.currentIndex() > 0:
                    existing_invoice_id = self.invoice_combo.currentData()
                    if existing_invoice_id:
                        bill = db.query(KhataBill).filter_by(id=existing_invoice_id).first()
                        if bill:
                            # Add items to existing invoice
                            for item in self.cart:
                                bill_item = KhataBillItem(
                                    khata_bill_id=bill.id,
                                    product_id=item['product_id'],
                                    model=item['model'],
                                    brand=item['brand'],
                                    quantity=item['qty'],
                                    price=item['price'],
                                    total=item['total'],
                                    is_custom=item.get('is_custom', False),
                                    description=item.get('description', ''),
                                    placement=item.get('placement', 'N/A'),
                                    created_date=datetime.now()
                                )
                                db.add(bill_item)
                                
                                # Reduce stock
                                if not item.get('is_custom', False) and item['product_id']:
                                    stock = db.query(Stock).filter_by(product_id=item['product_id']).first()
                                    if stock:
                                        stock.quantity -= item['qty']
                                        stock.last_updated = datetime.now()
                            
                            # Update invoice totals
                            bill.total_amount += subtotal
                            bill.net_amount += net_amount
                            
                            # Update status based on paid amount
                            if bill.paid_amount and bill.paid_amount >= bill.net_amount:
                                bill.status = "Paid"
                            elif bill.paid_amount and bill.paid_amount > 0:
                                bill.status = "Partial"
                            else:
                                bill.status = "Due"
                            
                            db.commit()
                            QMessageBox.information(self, "Success", f"Items added to existing invoice {bill.bill_number}!")
                            self.accept()
                            return

                # Generate New Khata Bill Number (format: K-Bill-XXXX)
                from sqlalchemy import func
                max_id = db.query(func.max(KhataBill.id)).scalar() or 0
                bill_number = f"K-Bill-{max_id + 1:04d}"
                
                bill = KhataBill(
                    bill_number=bill_number,
                    customer_id=permanent_customer.id,
                    total_amount=subtotal,
                    discount=0,
                    net_amount=net_amount,
                    paid_amount=0,
                    status="Due",
                    created_date=datetime.now()
                )
                db.add(bill)
                db.flush()
                
                # Add items to KhataBillItem
                for item in self.cart:
                    bill_item = KhataBillItem(
                        khata_bill_id=bill.id,
                        product_id=item['product_id'],
                        model=item['model'],
                        brand=item['brand'],
                        quantity=item['qty'],
                        price=item['price'],
                        total=item['total'],
                        is_custom=item.get('is_custom', False),
                        description=item.get('description', ''),
                        placement=item.get('placement', 'N/A'),
                        created_date=datetime.now()
                    )
                    db.add(bill_item)
                    
                    # Reduce stock (same logic as regular)
                    if not item.get('is_custom', False) and item['product_id']:
                        stock = db.query(Stock).filter_by(product_id=item['product_id']).first()
                        if stock:
                            stock.quantity -= item['qty']
                            stock.last_updated = datetime.now()
                
                # Check for advance payment and apply to this new invoice
                # Exclude the new bill from total_billed calculation
                total_billed_before = sum(
                    b.net_amount for b in db.query(KhataBill).filter(
                        KhataBill.customer_id == permanent_customer.id,
                        KhataBill.id != bill.id
                    ).all()
                )
                total_paid = sum(p.amount for p in db.query(KhataPayment).filter_by(customer_id=permanent_customer.id).all())
                advance = total_paid - total_billed_before
                
                if advance > 0:
                    # Apply advance to this new invoice
                    apply_amount = min(advance, net_amount)
                    
                    # Find advance payments (payments without invoice_id) and link them
                    advance_payments = db.query(KhataPayment).filter(
                        KhataPayment.customer_id == permanent_customer.id,
                        KhataPayment.invoice_id == None
                    ).order_by(KhataPayment.payment_date).all()
                    
                    remaining_to_apply = apply_amount
                    for adv_pay in advance_payments:
                        if remaining_to_apply <= 0:
                            break
                        
                        if adv_pay.amount <= remaining_to_apply:
                            # Link entire payment to this invoice
                            adv_pay.invoice_id = bill.id
                            remaining_to_apply -= adv_pay.amount
                        else:
                            # Split the payment - reduce advance and create new linked payment
                            adv_pay.amount -= remaining_to_apply
                            new_payment = KhataPayment(
                                customer_id=permanent_customer.id,
                                invoice_id=bill.id,
                                amount=remaining_to_apply,
                                description=f"Auto-applied advance for {bill_number}",
                                payment_date=datetime.now()
                            )
                            db.add(new_payment)
                            remaining_to_apply = 0
                    
                    # Update bill paid_amount and status
                    bill.paid_amount = apply_amount
                    if bill.paid_amount >= bill.net_amount:
                        bill.status = "Paid"
                    else:
                        bill.status = "Partial"
                
                db.commit()
                
                # Build success message
                success_msg = f"Khata Bill {bill_number} added to {customer_name}'s account!"
                if advance > 0:
                    apply_amount = min(advance, net_amount)
                    success_msg += f"\n\nAdvance of Rs. {apply_amount:,.0f} auto-applied."
                    if bill.status == "Paid":
                        success_msg += "\nInvoice marked as PAID."
                    else:
                        success_msg += f"\nInvoice status: {bill.status}"
                
                QMessageBox.information(self, "Success", success_msg)
                self.accept()
                return  # RETURN to avoid running regular bill logic

            # ================= REGULAR BILL FLOW =================
            # Generate Walk-in Bill Number (format: W-Bill-XXXX)
            from sqlalchemy import func
            max_id = db.query(func.max(Bill.id)).scalar() or 0
            bill_number = f"W-Bill-{max_id + 1:04d}"
            
            bill = Bill(
                bill_number=bill_number,
                customer_name=self.customer_name.text().strip() or "Walk-in Customer",
                customer_phone=self.customer_phone.text().strip(),
                user_name=self.user_name_input.text().strip() or "Admin",
                total_amount=subtotal,
                discount=0,
                net_amount=net_amount,
                payment_method=self.payment_combo.currentText(),
                created_date=datetime.now()
            )
            db.add(bill)
            db.flush()
            
            # Add bill items and update stock
            for item in self.cart:
                bill_item = BillItem(
                    bill_id=bill.id,
                    product_id=item['product_id'],
                    model=item['model'],
                    brand=item['brand'],
                    quantity=item['qty'],
                    price=item['price'],
                    total=item['total'],
                    is_custom=item.get('is_custom', False),
                    description=item.get('description', ''),
                    placement=item.get('placement', 'N/A')
                )
                db.add(bill_item)
                
                # Reduce stock
                if not item.get('is_custom', False) and item['product_id']:
                    stock = db.query(Stock).filter_by(product_id=item['product_id']).first()
                    if stock:
                        stock.quantity -= item['qty']
                        stock.last_updated = datetime.now()
            
            db.commit()
            
            # Show bill preview
            from windows.bill_preview import BillPreviewDialog
            preview = BillPreviewDialog(bill, self.cart, self)
            preview.exec()
            
            QMessageBox.information(self, "Success", f"Bill {bill_number} saved successfully!")
            self.accept()
            
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to generate bill: {str(e)}")
        finally:
            db.close()
    
    def print_bill(self, bill, items):
        """Print bill to standard printer"""
        from windows.bill_printer import print_bill
        print_bill(bill, items)
