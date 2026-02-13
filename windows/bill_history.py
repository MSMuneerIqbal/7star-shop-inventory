from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QHeaderView, QMessageBox, QDateEdit, QWidget, QCheckBox, QSpinBox
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, QDate
from database.db import SessionLocal
from database.models import Bill, BillItem
from sqlalchemy.orm import joinedload
from datetime import datetime


class BillHistoryDialog(QDialog):
    """Dialog to view and reprint bill history"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("📜 Bill History")
        self.setMinimumSize(1200, 600)
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        # Search/Filter
        filter_layout = QHBoxLayout()
        
        filter_layout.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Bill number or customer name...")
        self.search_input.returnPressed.connect(self.load_bills)
        filter_layout.addWidget(self.search_input)
        
        filter_layout.addWidget(QLabel("From:"))
        self.date_from = QDateEdit(QDate.currentDate().addMonths(-1))
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd-MM-yyyy")
        filter_layout.addWidget(self.date_from)
        
        filter_layout.addWidget(QLabel("To:"))
        self.date_to = QDateEdit(QDate.currentDate().addDays(1))
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd-MM-yyyy")
        filter_layout.addWidget(self.date_to)
        
        btn_search = QPushButton("🔍 Search")
        btn_search.clicked.connect(self.load_bills)
        filter_layout.addWidget(btn_search)
        
        btn_today = QPushButton("📅 Today")
        btn_today.clicked.connect(self.show_today)
        filter_layout.addWidget(btn_today)
        
        layout.addLayout(filter_layout)
        
        # Summary
        self.summary_label = QLabel("Total Bills: 0 | Total Sales: Rs. 0")
        self.summary_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.summary_label.setStyleSheet("color: #28a745; padding: 5px;")
        layout.addWidget(self.summary_label)
        
        # Bills Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "ID", "Bill No", "Date", "Customer", "Items", "Total", "Net Amount"
        ])
        self.table.setColumnHidden(0, True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.ExtendedSelection)  # Enable Ctrl+Click multi-selection
        self.table.setAlternatingRowColors(True)
        self.table.doubleClicked.connect(self.view_bill_details)
        layout.addWidget(self.table)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        
        btn_view = QPushButton("👁️ View Details")
        btn_view.clicked.connect(self.view_bill_details)
        btn_layout.addWidget(btn_view)
        
        btn_reprint = QPushButton("🖨️ Reprint Bill")
        btn_reprint.setStyleSheet("background: #28a745;")
        btn_reprint.clicked.connect(self.reprint_bill)
        btn_layout.addWidget(btn_reprint)

        btn_bill_back = QPushButton("↩️ Bill Back")
        btn_bill_back.setStyleSheet("background: #fd7e14; font-weight: bold;")
        btn_bill_back.clicked.connect(self.bill_back_bill)
        btn_layout.addWidget(btn_bill_back)

        btn_delete = QPushButton("🗑️ Delete Bill")
        btn_delete.setStyleSheet("background: #dc3545;")
        btn_delete.clicked.connect(self.delete_bill)
        btn_layout.addWidget(btn_delete)

        btn_layout.addStretch()
        
        btn_close = QPushButton("❌ Close")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        self.load_bills()
    
    def show_today(self):
        """Show today's bills only"""
        today = QDate.currentDate()
        self.date_from.setDate(today)
        self.date_to.setDate(today.addDays(1))
        self.load_bills()
    
    def load_bills(self):
        """Load bills from database"""
        db = SessionLocal()
        
        query = db.query(Bill).options(joinedload(Bill.items))
        
        # Date filter
        from_date = self.date_from.date().toPython()
        to_date = self.date_to.date().toPython()
        query = query.filter(Bill.created_date.between(from_date, to_date))
        
        # Search filter
        search = self.search_input.text().strip()
        if search:
            query = query.filter(
                (Bill.bill_number.ilike(f"%{search}%")) |
                (Bill.customer_name.ilike(f"%{search}%"))
            )
        
        bills = query.order_by(Bill.created_date.desc()).all()
        
        self.table.setRowCount(len(bills))
        total_sales = 0
        
        for row, bill in enumerate(bills):
            items_count = len(bill.items)
            items = [
                str(bill.id),
                bill.bill_number,
                bill.created_date.strftime("%d-%m-%Y %H:%M"),
                bill.customer_name,
                str(items_count),
                f"Rs. {bill.total_amount:,.0f}",
                f"Rs. {bill.net_amount:,.0f}"
            ]
            
            for col, val in enumerate(items):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)
            
            total_sales += bill.net_amount
        
        self.summary_label.setText(f"Total Bills: {len(bills)} | Total Sales: Rs. {total_sales:,.0f}")
        db.close()
    
    def get_selected_bill_id(self):
        """Get selected bill ID"""
        row = self.table.currentRow()
        if row < 0:
            return None
        return int(self.table.item(row, 0).text())
    
    def view_bill_details(self):
        """View bill details"""
        bill_id = self.get_selected_bill_id()
        if not bill_id:
            QMessageBox.warning(self, "Warning", "Please select a bill.")
            return
        
        dialog = BillDetailsDialog(bill_id, self)
        dialog.exec()
    
    def reprint_bill(self):
        """Reprint selected bill"""
        bill_id = self.get_selected_bill_id()
        if not bill_id:
            QMessageBox.warning(self, "Warning", "Please select a bill.")
            return
        
        from windows.bill_preview import BillPreviewDialog
        from database.db import SessionLocal
        from database.models import Bill
        from sqlalchemy.orm import joinedload
        
        db = SessionLocal()
        bill = db.query(Bill).options(joinedload(Bill.items)).filter_by(id=bill_id).first()
        if bill:
            items = [{
                'model': item.model,
                'brand': item.brand or '',
                'type': 'Custom' if item.is_custom else '',  # Show 'Custom' for custom items
                'placement': item.placement or '',
                'qty': item.quantity,
                'price': item.price,
                'total': item.total,
                'is_custom': item.is_custom
            } for item in bill.items]
            db.close()
            preview = BillPreviewDialog(bill, items, self)
            preview.exec()
        else:
            db.close()
            QMessageBox.warning(self, "Error", "Bill not found!")

    def bill_back_bill(self):
        """Bill back selected bill - return selected products and restock"""
        bill_id = self.get_selected_bill_id()
        if not bill_id:
            QMessageBox.warning(self, "Warning", "Please select a bill.")
            return

        # Load bill details
        db = SessionLocal()
        bill = db.query(Bill).options(joinedload(Bill.items)).filter_by(id=bill_id).first()

        if not bill:
            db.close()
            QMessageBox.warning(self, "Error", "Bill not found!")
            return

        # Show selective item return dialog
        dialog = SelectiveItemReturnDialog(bill, self)
        if not dialog.exec():
            db.close()
            return  # User cancelled

        selected_items = dialog.selected_items  # List of (item, return_qty) tuples
        refund_amount = dialog.refund_amount  # Refund amount to deduct from bill

        if not selected_items:
            db.close()
            return

        # Process bill back for selected items
        from database.models import Product, Stock

        try:
            restocked_items = []
            failed_items = []
            updated_bill_items = []

            # Process each selected item
            for item, return_qty in selected_items:
                try:
                    # Only restock if item has a product_id (not custom item)
                    if item.product_id:
                        product = db.query(Product).options(joinedload(Product.stocks)).filter_by(
                            id=item.product_id
                        ).first()

                        if product and product.stocks:
                            stock = product.stocks[0]
                            old_qty = stock.quantity
                            stock.quantity += return_qty
                            stock.last_updated = datetime.now()
                            restocked_items.append(
                                f"{item.model} - Added {return_qty} (now {stock.quantity})"
                            )

                    # Update BillItem quantity (deduct returned quantity)
                    bill_item = db.query(BillItem).filter_by(id=item.id).first()
                    if bill_item:
                        old_item_qty = bill_item.quantity
                        bill_item.quantity -= return_qty
                        bill_item.total = bill_item.quantity * bill_item.price

                        if bill_item.quantity <= 0:
                            # Remove item from bill if quantity becomes 0
                            db.delete(bill_item)
                            updated_bill_items.append(
                                f"{item.model} - Removed (returned all {old_item_qty})"
                            )
                        else:
                            updated_bill_items.append(
                                f"{item.model} - Reduced from {old_item_qty} to {bill_item.quantity}"
                            )

                    # Item restocked and bill updated - no warranty record needed

                except Exception as item_error:
                    failed_items.append(f"{item.model} - Error: {str(item_error)}")

            # Update bill totals
            # Recalculate total_amount from remaining items
            remaining_items = db.query(BillItem).filter_by(bill_id=bill.id).all()
            new_total_amount = sum(item.total for item in remaining_items)

            # Deduct refund amount from net_amount
            bill.total_amount = new_total_amount
            bill.net_amount = new_total_amount - bill.discount

            # Commit all changes
            db.commit()

            # Show success message with details
            success_msg = f"✓ Bill Back Completed Successfully!\n\n"
            success_msg += f"Bill #{bill.bill_number} updated:\n"
            success_msg += f"  • New Total: Rs. {bill.total_amount:,.0f}\n"
            success_msg += f"  • New Net Amount: Rs. {bill.net_amount:,.0f}\n"
            success_msg += f"  • Refund Amount: Rs. {refund_amount:,.0f}\n\n"

            if updated_bill_items:
                success_msg += f"Bill Items Updated ({len(updated_bill_items)}):\n"
                success_msg += "\n".join(updated_bill_items) + "\n\n"

            if restocked_items:
                success_msg += f"Restocked Items ({len(restocked_items)}):\n"
                success_msg += "\n".join(restocked_items)

            if failed_items:
                success_msg += f"\n\nFailed Items ({len(failed_items)}):\n"
                success_msg += "\n".join(failed_items)

            QMessageBox.information(self, "Bill Back Success", success_msg)
            self.load_bills()

        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to process bill back:\n{str(e)}")
        finally:
            db.close()

    def delete_bill(self):
        """Delete selected bill(s) (Admin only)"""
        # Get all selected rows
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Warning", "Please select bill(s) to delete.")
            return

        # Get bill IDs from selected rows
        bill_ids = []
        for row in selected_rows:
            bill_id_item = self.table.item(row.row(), 0)
            if bill_id_item:
                bill_ids.append(int(bill_id_item.text()))

        if not bill_ids:
            QMessageBox.warning(self, "Warning", "No valid bills selected.")
            return

        # Require admin password
        from windows.admin_auth import require_admin
        if not require_admin("delete selected bill(s)", self):
            return

        # Confirmation message
        count = len(bill_ids)
        if count == 1:
            confirm_msg = "Are you sure you want to delete this bill?\nThis action cannot be undone!"
        else:
            confirm_msg = f"Are you sure you want to delete {count} bills?\nThis action cannot be undone!"

        reply = QMessageBox.question(
            self, "Confirm Delete",
            confirm_msg,
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            db = SessionLocal()
            deleted_count = 0
            failed_bills = []

            try:
                for bill_id in bill_ids:
                    try:
                        bill = db.query(Bill).filter_by(id=bill_id).first()
                        if bill:
                            # Delete bill items first
                            db.query(BillItem).filter_by(bill_id=bill_id).delete()
                            db.delete(bill)
                            deleted_count += 1
                    except Exception as item_error:
                        failed_bills.append(f"Bill ID {bill_id}: {str(item_error)}")

                db.commit()

                # Show result
                if deleted_count > 0:
                    success_msg = f"✓ Successfully deleted {deleted_count} bill(s)!"
                    if failed_bills:
                        success_msg += f"\n\nFailed ({len(failed_bills)}):\n" + "\n".join(failed_bills)
                    QMessageBox.information(self, "Delete Complete", success_msg)
                else:
                    QMessageBox.warning(self, "Warning", "No bills were deleted.")

                self.load_bills()

            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete bills:\n{str(e)}")
            finally:
                db.close()


class UpdateBillDialog(QDialog):
    """Dialog to update bill details including items and stock adjustments (Admin only)"""

    def __init__(self, bill_id, parent=None):
        super().__init__(parent)
        self.bill_id = bill_id
        self.setWindowTitle("Update Bill")
        self.setMinimumSize(900, 650)

        self.original_items = {}  # Store original quantities for stock adjustment

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Load existing data
        db = SessionLocal()
        bill = db.query(Bill).options(joinedload(Bill.items)).filter_by(id=bill_id).first()

        if not bill:
            QMessageBox.warning(self, "Error", "Bill not found!")
            db.close()
            return

        # Store bill data
        self.bill_number = bill.bill_number
        customer_name_val = bill.customer_name or ""
        customer_phone_val = bill.customer_phone or ""
        discount_val = bill.discount or 0
        payment_method_val = bill.payment_method or "Cash"
        self.bill_items = list(bill.items)

        # Store original quantities for each item
        for item in self.bill_items:
            self.original_items[item.id] = {
                'quantity': item.quantity,
                'price': item.price,
                'product_id': item.product_id
            }

        db.close()

        # Title
        title = QLabel(f"Update Bill #{self.bill_number}")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet("color: #17a2b8; padding-bottom: 10px;")
        main_layout.addWidget(title)

        # Customer Info Section
        from PySide6.QtWidgets import QFormLayout, QDoubleSpinBox, QComboBox, QGroupBox
        customer_group = QGroupBox("Customer Information")
        customer_layout = QFormLayout()
        customer_layout.setSpacing(10)

        self.customer_name = QLineEdit()
        self.customer_name.setText(customer_name_val)
        self.customer_name.setMinimumWidth(300)
        customer_layout.addRow("Customer Name:", self.customer_name)

        self.customer_phone = QLineEdit()
        self.customer_phone.setText(customer_phone_val)
        self.customer_phone.setMinimumWidth(300)
        customer_layout.addRow("Phone:", self.customer_phone)

        self.payment_combo = QComboBox()
        self.payment_combo.addItems(["Cash", "Card", "Online", "Credit"])
        self.payment_combo.setCurrentText(payment_method_val)
        self.payment_combo.setMinimumWidth(300)
        customer_layout.addRow("Payment Method:", self.payment_combo)

        customer_group.setLayout(customer_layout)
        main_layout.addWidget(customer_group)

        # Items Section
        items_label = QLabel("Bill Items (Edit quantities and prices)")
        items_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        items_label.setStyleSheet("color: #495057; padding-top: 10px;")
        main_layout.addWidget(items_label)

        # Items Table
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(6)
        self.items_table.setHorizontalHeaderLabels([
            "Item ID", "Model", "Brand", "Quantity", "Price (Rs.)", "Total (Rs.)"
        ])
        self.items_table.setColumnHidden(0, True)  # Hide item ID
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.items_table.setFont(QFont("Segoe UI", 10))
        self.items_table.setRowCount(len(self.bill_items))

        self.qty_spinboxes = []
        self.price_spinboxes = []

        for row, item in enumerate(self.bill_items):
            # Item ID (hidden)
            self.items_table.setItem(row, 0, QTableWidgetItem(str(item.id)))

            # Model
            model_item = QTableWidgetItem(item.model)
            model_item.setFlags(model_item.flags() & ~Qt.ItemIsEditable)
            self.items_table.setItem(row, 1, model_item)

            # Brand
            brand_item = QTableWidgetItem(item.brand or "")
            brand_item.setFlags(brand_item.flags() & ~Qt.ItemIsEditable)
            self.items_table.setItem(row, 2, brand_item)

            # Quantity (editable spinbox)
            qty_spinbox = QSpinBox()
            qty_spinbox.setRange(0, 999)
            qty_spinbox.setValue(item.quantity)
            qty_spinbox.setAlignment(Qt.AlignCenter)
            qty_spinbox.valueChanged.connect(self.update_totals)
            self.items_table.setCellWidget(row, 3, qty_spinbox)
            self.qty_spinboxes.append(qty_spinbox)

            # Price (editable spinbox)
            price_spinbox = QDoubleSpinBox()
            price_spinbox.setRange(0, 999999)
            price_spinbox.setDecimals(0)
            price_spinbox.setValue(item.price)
            price_spinbox.setAlignment(Qt.AlignCenter)
            price_spinbox.valueChanged.connect(self.update_totals)
            self.items_table.setCellWidget(row, 4, price_spinbox)
            self.price_spinboxes.append(price_spinbox)

            # Total (calculated, read-only)
            total_item = QTableWidgetItem(f"Rs. {item.total:,.0f}")
            total_item.setFlags(total_item.flags() & ~Qt.ItemIsEditable)
            total_item.setTextAlignment(Qt.AlignCenter)
            self.items_table.setItem(row, 5, total_item)

        main_layout.addWidget(self.items_table)

        # Totals Section
        totals_layout = QHBoxLayout()
        totals_layout.addStretch()

        totals_form = QFormLayout()
        totals_form.setSpacing(8)

        self.subtotal_label = QLabel("Rs. 0")
        self.subtotal_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        totals_form.addRow("Subtotal:", self.subtotal_label)

        self.net_amount_label = QLabel("Rs. 0")
        self.net_amount_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.net_amount_label.setStyleSheet("color: #28a745;")
        totals_form.addRow("Net Amount:", self.net_amount_label)

        totals_layout.addLayout(totals_form)
        main_layout.addLayout(totals_layout)

        # Update totals initially
        self.update_totals()

        # Warning note
        warning = QLabel("⚠️ Note: Changing quantities will automatically adjust stock levels")
        warning.setStyleSheet("background: #fff3cd; padding: 8px; border-radius: 4px; color: #856404;")
        main_layout.addWidget(warning)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_save = QPushButton("💾 Save Changes")
        btn_save.setStyleSheet("background: #28a745; font-weight: bold; padding: 10px 25px;")
        btn_save.clicked.connect(self.save_changes)
        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.setStyleSheet("padding: 10px 25px;")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

        self.setLayout(main_layout)

    def update_totals(self):
        """Update item totals and bill totals when values change"""
        subtotal = 0

        for row in range(len(self.bill_items)):
            qty = self.qty_spinboxes[row].value()
            price = self.price_spinboxes[row].value()
            item_total = qty * price

            # Update total column
            total_item = QTableWidgetItem(f"Rs. {item_total:,.0f}")
            total_item.setFlags(total_item.flags() & ~Qt.ItemIsEditable)
            total_item.setTextAlignment(Qt.AlignCenter)
            self.items_table.setItem(row, 5, total_item)

            subtotal += item_total

        net_amount = subtotal

        self.subtotal_label.setText(f"Rs. {subtotal:,.0f}")
        self.net_amount_label.setText(f"Rs. {net_amount:,.0f}")

    def save_changes(self):
        """Save bill changes and adjust stock levels"""
        from database.models import Product, Stock

        db = SessionLocal()
        try:
            bill = db.query(Bill).options(joinedload(Bill.items)).filter_by(id=self.bill_id).first()
            if not bill:
                QMessageBox.warning(self, "Error", "Bill not found!")
                return

            stock_changes = []
            items_updated = []
            items_removed = []

            # Process each item
            for row in range(len(self.bill_items)):
                item_id = int(self.items_table.item(row, 0).text())
                new_qty = self.qty_spinboxes[row].value()
                new_price = self.price_spinboxes[row].value()

                original = self.original_items[item_id]
                old_qty = original['quantity']
                old_price = original['price']
                product_id = original['product_id']

                # Get bill item
                bill_item = db.query(BillItem).filter_by(id=item_id).first()

                if new_qty == 0:
                    # Remove item from bill and restock fully
                    if product_id:
                        try:
                            product = db.query(Product).options(joinedload(Product.stocks)).filter_by(
                                id=product_id
                            ).first()
                            if product and product.stocks:
                                stock = product.stocks[0]
                                old_stock_qty = stock.quantity
                                stock.quantity += old_qty
                                stock.last_updated = datetime.now()
                                new_stock_qty = stock.quantity
                                stock_changes.append(f"{bill_item.model}: Stock {old_stock_qty}→{new_stock_qty} (+{old_qty} fully restocked)")
                            else:
                                stock_changes.append(f"{bill_item.model}: ⚠️ Product not found - could not restock")
                        except Exception as stock_error:
                            stock_changes.append(f"{bill_item.model}: ⚠️ Restock failed: {str(stock_error)}")

                    items_removed.append(bill_item.model)
                    db.delete(bill_item)
                else:
                    # Update quantity and price
                    qty_diff = new_qty - old_qty

                    # Adjust stock if quantity changed and item has product_id
                    if qty_diff != 0 and product_id:
                        try:
                            # Adjust stock
                            product = db.query(Product).options(joinedload(Product.stocks)).filter_by(
                                id=product_id
                            ).first()
                            if product and product.stocks:
                                stock = product.stocks[0]
                                old_stock_qty = stock.quantity
                                stock.quantity -= qty_diff  # Negative diff = restock, positive = deduct
                                stock.last_updated = datetime.now()
                                new_stock_qty = stock.quantity

                                if qty_diff > 0:
                                    stock_changes.append(f"{bill_item.model}: Stock {old_stock_qty}→{new_stock_qty} (-{qty_diff} increased sale)")
                                else:
                                    stock_changes.append(f"{bill_item.model}: Stock {old_stock_qty}→{new_stock_qty} (+{abs(qty_diff)} restocked)")
                            else:
                                stock_changes.append(f"{bill_item.model}: ⚠️ Product or stock not found in inventory")
                        except Exception as stock_error:
                            stock_changes.append(f"{bill_item.model}: ⚠️ Stock update failed: {str(stock_error)}")
                    elif qty_diff != 0 and not product_id:
                        stock_changes.append(f"{bill_item.model}: ⚠️ Custom item - no stock to adjust")

                    # Update bill item
                    bill_item.quantity = new_qty
                    bill_item.price = new_price
                    bill_item.total = new_qty * new_price

                    if new_qty != old_qty or new_price != old_price:
                        items_updated.append(f"{bill_item.model}: Qty {old_qty}→{new_qty}, Price {old_price:,.0f}→{new_price:,.0f}")

            # Update bill details
            bill.customer_name = self.customer_name.text().strip() or "Walk-in Customer"
            bill.customer_phone = self.customer_phone.text().strip()
            bill.payment_method = self.payment_combo.currentText()
            bill.discount = 0

            # Recalculate totals from remaining items
            remaining_items = db.query(BillItem).filter_by(bill_id=self.bill_id).all()
            bill.total_amount = sum(item.total for item in remaining_items)
            bill.net_amount = bill.total_amount

            db.commit()

            # Show success message with details
            success_msg = f"✓ Bill #{self.bill_number} Updated Successfully!\n\n"
            success_msg += f"New Total: Rs. {bill.total_amount:,.0f}\n"
            success_msg += f"Net Amount: Rs. {bill.net_amount:,.0f}\n\n"

            if items_updated:
                success_msg += f"Items Updated ({len(items_updated)}):\n" + "\n".join(items_updated) + "\n\n"

            if items_removed:
                success_msg += f"Items Removed ({len(items_removed)}):\n" + "\n".join(items_removed) + "\n\n"

            if stock_changes:
                success_msg += f"Stock Adjustments ({len(stock_changes)}):\n" + "\n".join(stock_changes)

            QMessageBox.information(self, "Update Complete", success_msg)
            self.accept()

        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to update bill:\n{str(e)}")
        finally:
            db.close()


class BillDetailsDialog(QDialog):
    """Dialog to view bill details"""
    
    def __init__(self, bill_id, parent=None):
        super().__init__(parent)
        self.bill_id = bill_id
        self.setWindowTitle("Bill Details")
        self.setMinimumSize(500, 400)
        
        layout = QVBoxLayout()
        
        db = SessionLocal()
        bill = db.query(Bill).options(joinedload(Bill.items)).filter_by(id=bill_id).first()
        
        if not bill:
            layout.addWidget(QLabel("Bill not found!"))
            self.setLayout(layout)
            db.close()
            return
        
        # Bill Info
        info_text = f"""
        <h2>Bill #{bill.bill_number}</h2>
        <p><b>Date:</b> {bill.created_date.strftime('%d-%m-%Y %H:%M')}</p>
        <p><b>Customer:</b> {bill.customer_name}</p>
        <p><b>Phone:</b> {bill.customer_phone or 'N/A'}</p>
        <p><b>Payment:</b> {bill.payment_method}</p>
        """
        info_label = QLabel(info_text)
        info_label.setTextFormat(Qt.RichText)
        layout.addWidget(info_label)
        
        # Items Table
        items_table = QTableWidget()
        items_table.setColumnCount(5)
        items_table.setHorizontalHeaderLabels(["Model", "Brand", "Qty", "Price", "Total"])
        items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        items_table.setRowCount(len(bill.items))
        
        for row, item in enumerate(bill.items):
            items_table.setItem(row, 0, QTableWidgetItem(item.model))
            items_table.setItem(row, 1, QTableWidgetItem(item.brand or ""))
            items_table.setItem(row, 2, QTableWidgetItem(str(item.quantity)))
            items_table.setItem(row, 3, QTableWidgetItem(f"Rs. {item.price:,.0f}"))
            items_table.setItem(row, 4, QTableWidgetItem(f"Rs. {item.total:,.0f}"))
        
        layout.addWidget(items_table)
        
        # Totals
        totals_text = f"""
        <p><b>Subtotal:</b> Rs. {bill.total_amount:,.0f}</p>
        <h3 style="color: green;">Net Amount: Rs. {bill.net_amount:,.0f}</h3>
        """
        totals_label = QLabel(totals_text)
        totals_label.setTextFormat(Qt.RichText)
        layout.addWidget(totals_label)
        
        db.close()
        
        # Close button
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.close)
        layout.addWidget(btn_close)

        self.setLayout(layout)


class SelectiveItemReturnDialog(QDialog):
    """Dialog to select specific items to return from a bill"""

    def __init__(self, bill, parent=None):
        super().__init__(parent)
        self.bill = bill
        self.selected_items = []  # Will store tuples of (item, return_quantity)

        self.setWindowTitle("Select Items to Return")
        self.setMinimumSize(700, 400)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        # Title
        title = QLabel(f"Select items to return from Bill #{bill.bill_number}")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        title.setStyleSheet("color: #fd7e14;")
        layout.addWidget(title)

        # Bill info
        info_text = f"Customer: {bill.customer_name} | Date: {bill.created_date.strftime('%d-%m-%Y')}"
        info_label = QLabel(info_text)
        info_label.setStyleSheet("color: #666; padding: 5px;")
        layout.addWidget(info_label)

        # Items Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Return", "Model", "Brand", "Sold Qty", "Return Qty", "Price", "Total"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setRowCount(len(bill.items))
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setAlternatingRowColors(True)

        self.checkboxes = []
        self.qty_spinboxes = []

        for row, item in enumerate(bill.items):
            # Checkbox
            checkbox = QCheckBox()
            checkbox.setStyleSheet("margin-left: 30%;")
            checkbox_widget = QWidget()
            checkbox_layout = QHBoxLayout(checkbox_widget)
            checkbox_layout.addWidget(checkbox)
            checkbox_layout.setAlignment(Qt.AlignCenter)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(row, 0, checkbox_widget)
            self.checkboxes.append(checkbox)

            # Model
            model_item = QTableWidgetItem(item.model)
            model_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 1, model_item)

            # Brand
            brand_item = QTableWidgetItem(item.brand or "")
            brand_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 2, brand_item)

            # Sold Quantity (read-only)
            sold_qty_item = QTableWidgetItem(str(item.quantity))
            sold_qty_item.setTextAlignment(Qt.AlignCenter)
            sold_qty_item.setFlags(sold_qty_item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(row, 3, sold_qty_item)

            # Return Quantity (spinbox)
            qty_spinbox = QSpinBox()
            qty_spinbox.setRange(1, item.quantity)
            qty_spinbox.setValue(item.quantity)
            qty_spinbox.setAlignment(Qt.AlignCenter)
            self.table.setCellWidget(row, 4, qty_spinbox)
            self.qty_spinboxes.append(qty_spinbox)

            # Price
            price_item = QTableWidgetItem(f"Rs. {item.price:,.0f}")
            price_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 5, price_item)

            # Total
            total_item = QTableWidgetItem(f"Rs. {item.total:,.0f}")
            total_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 6, total_item)

        layout.addWidget(self.table)

        # Instructions
        instructions = QLabel(
            "✓ Check items you want to return\n"
            "✓ Adjust return quantity if needed (partial return)\n"
            "✓ Unchecked items will remain in the bill"
        )
        instructions.setStyleSheet(
            "background: #fff3cd; border-left: 4px solid #fd7e14; "
            "padding: 10px; border-radius: 5px; color: #856404;"
        )
        layout.addWidget(instructions)

        # Refund Amount Section
        from PySide6.QtWidgets import QDoubleSpinBox, QGroupBox, QFormLayout
        refund_group = QGroupBox("Refund Details")
        refund_layout = QFormLayout()

        self.refund_amount_input = QDoubleSpinBox()
        self.refund_amount_input.setRange(0, 999999)
        self.refund_amount_input.setPrefix("Rs. ")
        self.refund_amount_input.setDecimals(0)
        self.refund_amount_input.setValue(0)
        refund_layout.addRow("Refund Amount:", self.refund_amount_input)

        refund_note = QLabel("(Amount will be deducted from bill total)")
        refund_note.setStyleSheet("color: #666; font-size: 9px;")
        refund_layout.addRow("", refund_note)

        refund_group.setLayout(refund_layout)
        layout.addWidget(refund_group)

        # Buttons
        btn_layout = QHBoxLayout()

        btn_select_all = QPushButton("✓ Select All")
        btn_select_all.clicked.connect(self.select_all)
        btn_layout.addWidget(btn_select_all)

        btn_deselect_all = QPushButton("✗ Deselect All")
        btn_deselect_all.clicked.connect(self.deselect_all)
        btn_layout.addWidget(btn_deselect_all)

        btn_layout.addStretch()

        btn_confirm = QPushButton("Confirm Return")
        btn_confirm.setStyleSheet("background: #28a745; font-weight: bold;")
        btn_confirm.clicked.connect(self.confirm_return)
        btn_layout.addWidget(btn_confirm)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)

        self.setLayout(layout)

        # Connect checkboxes and spinboxes to update refund amount
        for checkbox in self.checkboxes:
            checkbox.stateChanged.connect(self.update_refund_amount)
        for spinbox in self.qty_spinboxes:
            spinbox.valueChanged.connect(self.update_refund_amount)

    def update_refund_amount(self):
        """Update refund amount based on selected items"""
        total = 0
        for idx, (checkbox, item) in enumerate(zip(self.checkboxes, self.bill.items)):
            if checkbox.isChecked():
                return_qty = self.qty_spinboxes[idx].value()
                total += item.price * return_qty
        self.refund_amount_input.setValue(total)

    def select_all(self):
        """Select all items"""
        for checkbox in self.checkboxes:
            checkbox.setChecked(True)
        self.update_refund_amount()

    def deselect_all(self):
        """Deselect all items"""
        for checkbox in self.checkboxes:
            checkbox.setChecked(False)
        self.update_refund_amount()

    def confirm_return(self):
        """Confirm selected items for return"""
        self.selected_items = []

        for idx, (checkbox, item) in enumerate(zip(self.checkboxes, self.bill.items)):
            if checkbox.isChecked():
                return_qty = self.qty_spinboxes[idx].value()
                self.selected_items.append((item, return_qty))

        if not self.selected_items:
            QMessageBox.warning(self, "Warning", "Please select at least one item to return!")
            return

        # Get refund amount
        self.refund_amount = self.refund_amount_input.value()

        # Show confirmation
        items_text = "\n".join([
            f"  • {item.model} ({item.brand or 'N/A'}) - Return Qty: {qty} (of {item.quantity})"
            for item, qty in self.selected_items
        ])

        total_items_amount = sum(item.price * qty for item, qty in self.selected_items)

        confirmation_msg = (
            f"Confirm Return\n\n"
            f"Items to return ({len(self.selected_items)}):\n{items_text}\n\n"
            f"Items Value: Rs. {total_items_amount:,.0f}\n"
            f"Refund Amount: Rs. {self.refund_amount:,.0f}\n\n"
            f"This will:\n"
            f"  • Restock returned items\n"
            f"  • Deduct quantities from bill\n"
            f"  • Deduct Rs. {self.refund_amount:,.0f} from bill total\n\n"
            f"Proceed with return?"
        )

        reply = QMessageBox.question(
            self, "Confirm Return",
            confirmation_msg,
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.accept()  # Close dialog with success
