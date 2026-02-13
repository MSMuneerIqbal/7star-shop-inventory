from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QMessageBox, QHeaderView, QTabWidget, QWidget,
    QComboBox, QDateEdit, QFormLayout, QDialogButtonBox, QDoubleSpinBox,
    QAbstractItemView, QSpinBox, QCheckBox, QScrollArea, QFrame
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, QDate
from database.db import SessionLocal
from database.models import PermanentCustomer, KhataBill, KhataBillItem, KhataPayment, Stock, Product
from sqlalchemy import desc
from sqlalchemy.orm import joinedload
from datetime import datetime
import os

class CustomerKhataDialog(QDialog):
    """Detailed Khata view for a specific customer"""
    
    def __init__(self, customer_id, parent=None):
        super().__init__(parent)
        self.customer_id = customer_id
        
        # Load customer name for title
        db = SessionLocal()
        self.customer = db.query(PermanentCustomer).filter_by(id=customer_id).first()
        db.close()
        
        if not self.customer:
            self.close()
            return

        self.setWindowTitle(f"📒 Khata: {self.customer.name} ({self.customer.phone})")
        self.resize(1000, 700)
        
        layout = QVBoxLayout()
        
        # Summary Header Row
        summary_row = QHBoxLayout()
        
        self.summary_card = QLabel("Loading...")
        self.summary_card.setStyleSheet("font-size: 16px; font-weight: bold; padding: 10px; background: #e3f2fd; border-radius: 5px;")
        self.summary_card.setAlignment(Qt.AlignCenter)
        summary_row.addWidget(self.summary_card, stretch=1)
        
        # Adjust Advance Button (hidden by default)
        self.btn_adjust_advance = QPushButton("💰 Adjust Advance")
        self.btn_adjust_advance.setStyleSheet("background: #0d6efd; color: white; font-weight: bold; padding: 8px 15px;")
        self.btn_adjust_advance.clicked.connect(self.adjust_advance_payment)
        self.btn_adjust_advance.setVisible(False)
        summary_row.addWidget(self.btn_adjust_advance)
        
        layout.addLayout(summary_row)
        
        # Tabs
        self.tabs = QTabWidget()
        
        # Tab 1: Stock Out (Bills)
        self.tab_bills = QWidget()
        self.setup_bills_tab()
        self.tabs.addTab(self.tab_bills, "📦 Stock Out (Bills)")
        
        # Tab 2: Money History
        self.tab_money = QWidget()
        self.setup_money_tab()
        self.tabs.addTab(self.tab_money, "💰 Money History")
        
        layout.addWidget(self.tabs)
        self.setLayout(layout)
        
        self.refresh_all()

    def refresh_all(self):
        self.sync_invoice_statuses()  # Sync paid amounts with actual payments
        self.load_bills()
        self.load_payments()
        self.update_summary()
    
    def sync_invoice_statuses(self):
        """Sync each invoice's paid_amount with actual linked payments"""
        db = SessionLocal()
        try:
            invoices = db.query(KhataBill).filter_by(customer_id=self.customer_id).all()
            
            for inv in invoices:
                # Calculate actual paid amount from linked payments
                actual_paid = sum(
                    p.amount for p in db.query(KhataPayment).filter_by(
                        customer_id=self.customer_id,
                        invoice_id=inv.id
                    ).all()
                )
                
                # Update if different
                if inv.paid_amount != actual_paid:
                    inv.paid_amount = actual_paid
                
                # Update status
                if inv.paid_amount >= inv.net_amount:
                    inv.status = "Paid"
                elif inv.paid_amount > 0:
                    inv.status = "Partial"
                else:
                    inv.status = "Due"
            
            db.commit()
        except Exception as e:
            db.rollback()
        finally:
            db.close()

    def update_summary(self):
        db = SessionLocal()
        try:
            total_billed = sum(b.net_amount for b in db.query(KhataBill).filter_by(customer_id=self.customer_id).all())
            total_paid = sum(p.amount for p in db.query(KhataPayment).filter_by(customer_id=self.customer_id).all())
            balance = total_billed - total_paid
            
            if balance > 0:
                balance_text = f"<font color='red'>Due: Rs. {balance:,.0f}</font>"
                self.btn_adjust_advance.setVisible(False)
            elif balance < 0:
                balance_text = f"<font color='blue'>ADVANCE: Rs. {abs(balance):,.0f}</font>"
                # Check if there are unpaid invoices to apply advance to
                unpaid_count = db.query(KhataBill).filter(
                    KhataBill.customer_id == self.customer_id,
                    KhataBill.status.in_(["Due", "Partial"])
                ).count()
                self.btn_adjust_advance.setVisible(unpaid_count > 0)
                self.advance_amount = abs(balance)
            else:
                balance_text = "<font color='green'>CLEAR (Zero Balance)</font>"
                self.btn_adjust_advance.setVisible(False)
            
            self.summary_card.setText(
                f"Total Billed: Rs. {total_billed:,.0f}  |  "
                f"Total Paid: Rs. {total_paid:,.0f}  |  "
                f"Status: {balance_text}"
            )
        finally:
            db.close()

    def adjust_advance_payment(self):
        """Adjust advance payment by allocating to unpaid invoices"""
        if not hasattr(self, 'advance_amount') or self.advance_amount <= 0:
            QMessageBox.warning(self, "No Advance", "No advance payment available to adjust.")
            return
        
        db = SessionLocal()
        try:
            # Get unpaid invoices
            unpaid_invoices = db.query(KhataBill).filter(
                KhataBill.customer_id == self.customer_id,
                KhataBill.status.in_(["Due", "Partial"])
            ).order_by(KhataBill.created_date).all()
            
            if not unpaid_invoices:
                QMessageBox.information(self, "Info", "No unpaid invoices to apply advance to.")
                return
            
            # Get advance payments (payments without invoice_id or excess)
            advance_payments = db.query(KhataPayment).filter(
                KhataPayment.customer_id == self.customer_id,
                KhataPayment.invoice_id == None
            ).order_by(KhataPayment.payment_date).all()
            
            if not advance_payments:
                QMessageBox.information(self, "Info", "No advance payments found to adjust.")
                return
            
            # Show dialog to allocate
            dialog = AdjustAdvanceDialog(
                advance_amount=self.advance_amount,
                advance_payments=advance_payments,
                unpaid_invoices=unpaid_invoices,
                customer_id=self.customer_id,
                parent=self
            )
            
            if dialog.exec():
                self.refresh_all()
                
        finally:
            db.close()

    # ================= TAB 1: BILLS =================
    
    def setup_bills_tab(self):
        layout = QVBoxLayout(self.tab_bills)
        
        # Search Row
        search_row = QHBoxLayout()
        search_row.addWidget(QLabel("Search:"))
        self.bills_search_input = QLineEdit()
        self.bills_search_input.setPlaceholderText("Bill # or Customer Name...")
        self.bills_search_input.setFixedWidth(200)
        self.bills_search_input.textChanged.connect(self.apply_bills_filter)
        search_row.addWidget(self.bills_search_input)
        
        search_row.addWidget(QLabel("Status:"))
        self.bills_status_filter = QComboBox()
        self.bills_status_filter.addItems(["All", "Due", "Partial", "Paid"])
        self.bills_status_filter.setFixedWidth(100)
        self.bills_status_filter.currentIndexChanged.connect(self.apply_bills_filter)
        search_row.addWidget(self.bills_status_filter)
        
        search_row.addStretch()
        layout.addLayout(search_row)
        
        # Date Filter Row
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("From:"))
        self.bills_start_date = QDateEdit()
        self.bills_start_date.setCalendarPopup(True)
        self.bills_start_date.setDate(QDate.currentDate().addMonths(-1))
        self.bills_start_date.setFixedWidth(120)
        filter_row.addWidget(self.bills_start_date)
        
        filter_row.addWidget(QLabel("To:"))
        self.bills_end_date = QDateEdit()
        self.bills_end_date.setCalendarPopup(True)
        self.bills_end_date.setDate(QDate.currentDate())
        self.bills_end_date.setFixedWidth(120)
        filter_row.addWidget(self.bills_end_date)
        
        btn_filter = QPushButton("🔍 Filter")
        btn_filter.setStyleSheet("background: #0d6efd; color: white;")
        btn_filter.clicked.connect(self.apply_bills_filter)
        filter_row.addWidget(btn_filter)
        
        btn_clear_filter = QPushButton("✖ Clear")
        btn_clear_filter.clicked.connect(self.clear_bills_filter)
        filter_row.addWidget(btn_clear_filter)
        
        filter_row.addStretch()
        layout.addLayout(filter_row)
        
        # Bills Table
        self.bills_table = QTableWidget()
        self.bills_table.setColumnCount(7)
        self.bills_table.setHorizontalHeaderLabels(["Bill #", "Date", "Items", "Amount", "Paid", "Status", "ID"])
        self.bills_table.setColumnHidden(6, True)  # Hide ID column
        self.bills_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.bills_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.bills_table.setSelectionMode(QAbstractItemView.ExtendedSelection) # Enable Multi-select
        self.bills_table.cellDoubleClicked.connect(self.update_selected_bill)  # Double-click to update
        layout.addWidget(self.bills_table)
        
        # Actions for Bills
        btn_layout = QHBoxLayout()
        btn_print = QPushButton("🖨️ Print Single")
        btn_print.clicked.connect(self.print_selected_bill)
        
        btn_update = QPushButton("✏️ Update Bill")
        btn_update.setStyleSheet("background: #ffc107; color: black;")
        btn_update.clicked.connect(self.update_selected_bill)
        
        btn_view = QPushButton("👁️ View Invoice")
        btn_view.setStyleSheet("background: #17a2b8; color: white;")
        btn_view.clicked.connect(self.view_selected_invoice)
        
        btn_report = QPushButton("📄 Report Selected (Multi)")
        btn_report.setStyleSheet("background: #6f42c1; color: white;")
        btn_report.clicked.connect(self.generate_selected_bills_report)
        
        btn_delete = QPushButton("🗑️ Delete Bill")
        btn_delete.setStyleSheet("background: #dc3545; color: white;")
        btn_delete.clicked.connect(self.delete_selected_bill)
        
        btn_bill_back = QPushButton("↩️ Bill Back")
        btn_bill_back.setStyleSheet("background: #fd7e14; color: white; font-weight: bold;")
        btn_bill_back.clicked.connect(self.bill_back_selected_bill)
        
        btn_layout.addWidget(btn_print)
        btn_layout.addWidget(btn_view)
        btn_layout.addWidget(btn_update)
        btn_layout.addWidget(btn_report)
        btn_layout.addWidget(btn_bill_back)
        btn_layout.addWidget(btn_delete)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
    def generate_selected_bills_report(self):
        """Generate PDF report for ALL selected bills"""
        rows = sorted(set(index.row() for index in self.bills_table.selectedIndexes()))
        if not rows:
            QMessageBox.warning(self, "Warning", "Please select at least one bill (Select multiple with Ctrl/Shift)")
            return
            
        bill_ids = []
        for r in rows:
            bill_ids.append(int(self.bills_table.item(r, 6).text()))  # ID is now column 6
            
        db = SessionLocal()
        try:
            # Fetch selected bills
            bills = db.query(KhataBill).filter(KhataBill.id.in_(bill_ids)).order_by(KhataBill.created_date).all()
            
            bills_data = []
            for b in bills:
                items_data = []
                for i in b.items:
                    item_date = i.created_date if i.created_date else b.created_date
                    items_data.append({
                        'model': i.model,
                        'qty': i.quantity,
                        'price': i.price,
                        'item_date': item_date
                    })
                
                bills_data.append({
                    'date': b.created_date,
                    'bill_no': b.bill_number,
                    'items': items_data,
                    'amount': b.net_amount,
                    'paid_amount': b.paid_amount or 0,
                    'status': b.status
                })
            
            # Generate Report
            from windows.khata_pdf_generator import generate_bill_summary_report
            pdf_path = generate_bill_summary_report(self.customer, bills_data)
            
            if pdf_path and os.path.exists(pdf_path):
                try:
                    os.startfile(pdf_path)
                except:
                    QMessageBox.information(self, "Success", f"Report saved: {pdf_path}")
            else:
                QMessageBox.warning(self, "Error", "Failed to generate PDF")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Report failed: {str(e)}")
        finally:
            db.close()

    def load_bills(self, start_date=None, end_date=None, search_text=None, status_filter=None):
        self.bills_table.setRowCount(0)
        db = SessionLocal()
        try:
            query = db.query(KhataBill).filter_by(customer_id=self.customer_id)
            
            # Apply date filter if provided
            if start_date and end_date:
                query = query.filter(KhataBill.created_date.between(start_date, end_date))
            
            # Apply status filter if provided and not "All"
            if status_filter and status_filter != "All":
                query = query.filter(KhataBill.status == status_filter)
            
            bills = query.order_by(desc(KhataBill.created_date)).all()
            
            # Apply search filter (client-side for bill number search)
            if search_text:
                search_text = search_text.lower()
                bills = [b for b in bills if search_text in b.bill_number.lower()]
            
            self.bills_table.setRowCount(len(bills))
            
            for row, bill in enumerate(bills):
                self.bills_table.setItem(row, 0, QTableWidgetItem(bill.bill_number))
                self.bills_table.setItem(row, 1, QTableWidgetItem(bill.created_date.strftime("%d-%m-%Y")))
                self.bills_table.setItem(row, 2, QTableWidgetItem(str(len(bill.items))))
                self.bills_table.setItem(row, 3, QTableWidgetItem(f"Rs. {bill.net_amount:,.0f}"))
                
                # Paid amount column
                paid_amount = bill.paid_amount or 0
                paid_item = QTableWidgetItem(f"Rs. {paid_amount:,.0f}")
                paid_item.setForeground(QColor("green") if paid_amount > 0 else QColor("gray"))
                self.bills_table.setItem(row, 4, paid_item)
                
                status_item = QTableWidgetItem(bill.status)
                if bill.status == "Paid":
                    status_item.setForeground(QColor("green"))
                elif bill.status == "Partial":
                    status_item.setForeground(QColor("orange"))
                else:
                    status_item.setForeground(QColor("red"))
                self.bills_table.setItem(row, 5, status_item)
                
                # Hidden ID for retrieval
                self.bills_table.setItem(row, 6, QTableWidgetItem(str(bill.id)))
        finally:
            db.close()
    
    def apply_bills_filter(self):
        """Apply all filters (date, search, status)"""
        start = datetime.combine(self.bills_start_date.date().toPython(), datetime.min.time())
        end = datetime.combine(self.bills_end_date.date().toPython(), datetime.max.time())
        search_text = self.bills_search_input.text().strip()
        status_filter = self.bills_status_filter.currentText()
        self.load_bills(start, end, search_text, status_filter)
    
    def filter_bills_by_date(self):
        """Filter bills by selected date range"""
        self.apply_bills_filter()
    
    def clear_bills_filter(self):
        """Clear all filters and show all bills"""
        self.bills_start_date.setDate(QDate.currentDate().addMonths(-1))
        self.bills_end_date.setDate(QDate.currentDate())
        self.bills_search_input.clear()
        self.bills_status_filter.setCurrentIndex(0)  # "All"
        self.load_bills()

    def update_selected_bill(self):
        """Update selected bill - add/remove items, change quantities"""
        row = self.bills_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a bill to update!")
            return
        
        bill_id = int(self.bills_table.item(row, 6).text())
        
        dialog = UpdateBillDialog(bill_id, self.customer_id, self)
        if dialog.exec():
            self.refresh_all()
    
    def view_selected_invoice(self):
        """View selected invoice with items grouped by date added"""
        row = self.bills_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select an invoice to view!")
            return
        
        bill_id = int(self.bills_table.item(row, 6).text())
        
        dialog = ViewInvoiceDialog(bill_id, self.customer.name, self)
        dialog.exec()

    def change_bill_status(self):
        row = self.bills_table.currentRow()
        if row < 0: return
        
        bill_id = int(self.bills_table.item(row, 6).text())
        
        # Simple Dialog to pick status
        dialog = QDialog(self)
        dialog.setWindowTitle("Change Status")
        l = QVBoxLayout(dialog)
        combo = QComboBox()
        combo.addItems(["Due", "Partial", "Paid"])
        l.addWidget(QLabel("Select Status:"))
        l.addWidget(combo)
        btn = QPushButton("Save")
        btn.clicked.connect(dialog.accept)
        l.addWidget(btn)
        
        if dialog.exec():
            new_status = combo.currentText()
            db = SessionLocal()
            bill = db.query(KhataBill).get(bill_id)
            if bill:
                bill.status = new_status
                db.commit()
            db.close()
            self.load_bills()
    
    def delete_selected_bill(self):
        """Delete selected bill and restore stock"""
        row = self.bills_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a bill to delete!")
            return
            
        bill_id = int(self.bills_table.item(row, 6).text())
        
        confirm = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure you want to delete this bill?\n"
            "This will DELETE the record and RESTORE stock quantity.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if confirm == QMessageBox.Yes:
            db = SessionLocal()
            try:
                # Eager load items to restore stock
                from database.models import Stock
                bill = db.query(KhataBill).options(joinedload(KhataBill.items)).get(bill_id)
                
                if bill:
                    # Restore Stock
                    for item in bill.items:
                        if item.product_id:
                            stock = db.query(Stock).filter_by(product_id=item.product_id).first()
                            if stock:
                                stock.quantity += item.quantity
                    
                    db.delete(bill)
                    db.commit()
                    QMessageBox.information(self, "Success", "Bill deleted and stock restored.")
                    self.refresh_all()
            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete: {str(e)}")
            finally:
                db.close()

    def bill_back_selected_bill(self):
        """Bill back selected khata bill - return selected products and restock"""
        row = self.bills_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a bill for Bill Back!")
            return
            
        bill_id = int(self.bills_table.item(row, 6).text())
        
        db = SessionLocal()
        try:
            bill = db.query(KhataBill).options(
                joinedload(KhataBill.items),
                joinedload(KhataBill.customer)
            ).filter_by(id=bill_id).first()
            
            if not bill:
                QMessageBox.warning(self, "Error", "Bill not found!")
                return
                
            if not bill.items:
                QMessageBox.warning(self, "Warning", "This bill has no items to return!")
                return
            
            # Show selective item return dialog
            dialog = KhataSelectiveReturnDialog(bill, self)
            if not dialog.exec():
                return  # User cancelled
                
            selected_items = dialog.selected_items  # List of (item, return_qty) tuples
            
            if not selected_items:
                return
                
            # Process bill back for selected items
            restocked_items = []
            updated_bill_items = []
            refund_amount = 0
            
            for item, return_qty in selected_items:
                return_total = item.price * return_qty
                refund_amount += return_total
                
                # Restock if item has a product_id (not custom item)
                if item.product_id:
                    stock = db.query(Stock).filter_by(product_id=item.product_id).first()
                    if stock:
                        stock.quantity += return_qty
                        stock.last_updated = datetime.now()
                        restocked_items.append(f"{item.model} - Added {return_qty} to stock")
                
                # Update KhataBillItem quantity (deduct returned quantity)
                bill_item = db.query(KhataBillItem).filter_by(id=item.id).first()
                if bill_item:
                    old_qty = bill_item.quantity
                    bill_item.quantity -= return_qty
                    bill_item.total = bill_item.quantity * bill_item.price
                    
                    if bill_item.quantity <= 0:
                        db.delete(bill_item)
                        updated_bill_items.append(f"{item.model} - Removed (returned all {old_qty})")
                    else:
                        updated_bill_items.append(f"{item.model} - Reduced from {old_qty} to {bill_item.quantity}")
                
                # Item restocked and bill updated - no warranty record needed
            
            # Update Khata bill totals
            remaining_items = db.query(KhataBillItem).filter_by(khata_bill_id=bill.id).all()
            new_total_amount = sum(i.total for i in remaining_items)
            
            bill.total_amount = new_total_amount
            bill.net_amount = new_total_amount
            
            # If bill becomes empty, optionally delete it or set to zero
            if new_total_amount <= 0:
                bill.total_amount = 0
                bill.net_amount = 0
                bill.status = "Paid"  # Mark as settled since nothing is owed
            
            db.commit()
            
            # Show success message
            success_msg = f"✓ Khata Bill Back Completed!\n\n"
            success_msg += f"Bill #{bill.bill_number} updated:\n"
            success_msg += f"  • New Total: Rs. {bill.net_amount:,.0f}\n"
            success_msg += f"  • Amount Deducted: Rs. {refund_amount:,.0f}\n\n"
            
            if restocked_items:
                success_msg += f"Restocked ({len(restocked_items)}):\n"
                for r in restocked_items[:5]:
                    success_msg += f"  • {r}\n"
                if len(restocked_items) > 5:
                    success_msg += f"  ... and {len(restocked_items) - 5} more\n"
            
            QMessageBox.information(self, "Bill Back Complete", success_msg)
            self.refresh_all()
            
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Bill Back failed: {str(e)}")
        finally:
            db.close()

    def print_selected_bill(self):
        row = self.bills_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a bill to print!")
            return
        
        bill_id = int(self.bills_table.item(row, 6).text())
        
        db = SessionLocal()
        try:
            from sqlalchemy.orm import joinedload
            bill = db.query(KhataBill).options(
                joinedload(KhataBill.customer), 
                joinedload(KhataBill.items),
                joinedload(KhataBill.payments)
            ).get(bill_id)
            
            if not bill:
                QMessageBox.warning(self, "Error", "Bill not found!")
                return
            
            # Wrapper for printer
            class BillWrapper:
                pass
            bill_obj = BillWrapper()
            bill_obj.bill_number = bill.bill_number
            bill_obj.created_date = bill.created_date
            bill_obj.customer_name = bill.customer.name
            bill_obj.customer_phone = bill.customer.phone
            bill_obj.payment_method = "Via Khata (Credit)"
            bill_obj.total_amount = bill.total_amount
            bill_obj.discount = bill.discount
            bill_obj.net_amount = bill.net_amount
            bill_obj.paid_amount = bill.paid_amount or 0
            bill_obj.remaining_amount = bill.net_amount - (bill.paid_amount or 0)
            bill_obj.status = bill.status
            
            items_list = []
            for item in bill.items:
                item_date = item.created_date if item.created_date else bill.created_date
                items_list.append({
                    'model': item.model,
                    'brand': item.brand,
                    'placement': item.placement,
                    'qty': item.quantity,
                    'price': item.price,
                    'total': item.total,
                    'description': item.description or '',
                    'item_date': item_date
                })
            
            # Get pending amounts from OLDER bills (created before this bill, or same date but lower ID)
            pending_bills = []
            from sqlalchemy import or_, and_
            older_bills = db.query(KhataBill).filter(
                KhataBill.customer_id == self.customer_id,
                KhataBill.id != bill.id,
                or_(
                    KhataBill.created_date < bill.created_date,
                    and_(KhataBill.created_date == bill.created_date, KhataBill.id < bill.id)
                ),
                KhataBill.status.in_(["Due", "Partial"])
            ).order_by(KhataBill.created_date, KhataBill.id).all()
            
            for older_bill in older_bills:
                due_amount = older_bill.net_amount - (older_bill.paid_amount or 0)
                if due_amount > 0:
                    pending_bills.append({
                        'bill_number': older_bill.bill_number,
                        'due_amount': due_amount,
                        'bill_date': older_bill.created_date.strftime("%d-%m-%Y")
                    })
            
            # Get payment history for this invoice
            payments_list = []
            for pay in bill.payments:
                payments_list.append({
                    'date': pay.payment_date.strftime("%d-%m-%Y"),
                    'amount': pay.amount,
                    'description': pay.description or 'Payment'
                })
            
            from windows.bill_printer import print_khata_bill
            print_khata_bill(bill_obj, items_list, payments_list, pending_bills)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to print bill: {str(e)}")
        finally:
            db.close()

    # ================= TAB 2: MONEY HISTORY =================

    def setup_money_tab(self):
        layout = QVBoxLayout(self.tab_money)
        
        # Action Bar
        action_row = QHBoxLayout()
        btn_add_payment = QPushButton("➕ Add Payment")
        btn_add_payment.setStyleSheet("background: #28a745; color: white;")
        btn_add_payment.clicked.connect(self.add_payment_dialog)
        action_row.addWidget(btn_add_payment)
        
        btn_remove_from_inv = QPushButton("➖ Remove from Invoice")
        btn_remove_from_inv.setStyleSheet("background: #fd7e14; color: white;")
        btn_remove_from_inv.clicked.connect(self.remove_payment_from_invoice_dialog)
        action_row.addWidget(btn_remove_from_inv)
        
        btn_del_payment = QPushButton("🗑️ Delete Payment")
        btn_del_payment.setStyleSheet("background: #dc3545; color: white;")
        btn_del_payment.clicked.connect(self.delete_selected_payment)
        action_row.addWidget(btn_del_payment)
        
        btn_pdf = QPushButton("📄 Stock Out Report (PDF)")
        btn_pdf.setStyleSheet("background: #17a2b8; color: white; font-weight: bold;")
        btn_pdf.clicked.connect(self.generate_statement_pdf)
        action_row.addWidget(btn_pdf)
        
        btn_simple_slip = QPushButton("📋 Simple Slip")
        btn_simple_slip.setStyleSheet("background: #6f42c1; color: white; font-weight: bold;")
        btn_simple_slip.setToolTip("Short PDF with only pending summary (no full history)")
        btn_simple_slip.clicked.connect(self.generate_simple_slip)
        action_row.addWidget(btn_simple_slip)
        
        action_row.addStretch()
        layout.addLayout(action_row)
        
        # Ledger Table
        self.ledger_table = QTableWidget()
        self.ledger_table.setColumnCount(6) # Added ID column hidden
        self.ledger_table.setHorizontalHeaderLabels(["Date", "Description", "Bill Amount (Debit)", "Received (Credit)", "Balance", "ID"])
        self.ledger_table.setColumnHidden(5, True)
        self.ledger_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.ledger_table.setAlternatingRowColors(True)
        self.ledger_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.ledger_table)

    def load_payments(self):
        # We need to interleave Bills and Payments by date to show a running ledger
        db = SessionLocal()
        try:
            bills = db.query(KhataBill).filter_by(customer_id=self.customer_id).all()
            payments = db.query(KhataPayment).filter_by(customer_id=self.customer_id).all()
            
            # Combine into a single list of transactions
            transactions = []
            for b in bills:
                transactions.append({
                    'date': b.created_date,
                    'type': 'BILL',
                    'desc': f"Bill #{b.bill_number}",
                    'debit': b.net_amount,
                    'credit': 0,
                    'id': b.id # Store ID
                })
                
            for p in payments:
                transactions.append({
                    'date': p.payment_date,
                    'type': 'PAYMENT',
                    'desc': p.description or "Payment Received",
                    'debit': 0,
                    'credit': p.amount,
                    'id': p.id # Store ID
                })
            
            # Sort by date
            transactions.sort(key=lambda x: x['date'])
            
            self.ledger_table.setRowCount(len(transactions))
            running_balance = 0
            
            for row, t in enumerate(transactions):
                running_balance = running_balance + t['debit'] - t['credit']
                
                self.ledger_table.setItem(row, 0, QTableWidgetItem(t['date'].strftime("%d-%m-%Y")))
                self.ledger_table.setItem(row, 1, QTableWidgetItem(t['desc']))
                
                debit_item = QTableWidgetItem(f"{t['debit']:,.0f}" if t['debit'] > 0 else "-")
                debit_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.ledger_table.setItem(row, 2, debit_item)
                
                credit_item = QTableWidgetItem(f"{t['credit']:,.0f}" if t['credit'] > 0 else "-")
                credit_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                credit_item.setForeground(QColor("green"))
                self.ledger_table.setItem(row, 3, credit_item)
                
                bal_item = QTableWidgetItem(f"{running_balance:,.0f}")
                bal_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                bal_item.setFont(QFont("Segoe UI", 10, QFont.Bold))
                bal_item.setForeground(QColor("red") if running_balance > 0 else QColor("blue"))
                self.ledger_table.setItem(row, 4, bal_item)
                
                # Hidden ID and Type for deletion
                # Format: "TYPE:ID" e.g., "PAYMENT:5" or "BILL:2"
                self.ledger_table.setItem(row, 5, QTableWidgetItem(f"{t['type']}:{t['id']}"))
                
        finally:
            db.close()
            
    def delete_selected_payment(self):
        """Delete selected payment and update linked invoice"""
        row = self.ledger_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a row to delete!")
            return
            
        tag = self.ledger_table.item(row, 5).text()
        type_, id_str = tag.split(":")
        
        if type_ != "PAYMENT":
            QMessageBox.warning(self, "Warning", "You can only delete Payments here.\nTo delete Bills, go to the 'Stock Out (Bills)' tab.")
            return
            
        if QMessageBox.question(self, "Confirm", "Delete this payment record?\nThis will also update the linked invoice status.", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            db = SessionLocal()
            try:
                pay = db.query(KhataPayment).get(int(id_str))
                if pay:
                    # Update linked invoice if exists
                    if pay.invoice_id:
                        invoice = db.query(KhataBill).filter_by(id=pay.invoice_id).first()
                        if invoice:
                            invoice.paid_amount = (invoice.paid_amount or 0) - pay.amount
                            if invoice.paid_amount < 0:
                                invoice.paid_amount = 0
                            
                            # Update status
                            if invoice.paid_amount >= invoice.net_amount:
                                invoice.status = "Paid"
                            elif invoice.paid_amount > 0:
                                invoice.status = "Partial"
                            else:
                                invoice.status = "Due"
                    
                    db.delete(pay)
                    db.commit()
                    QMessageBox.information(self, "Success", "Payment deleted and invoice updated.")
                    self.refresh_all()
            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete payment: {str(e)}")
            finally:
                db.close()

    def remove_payment_from_invoice_dialog(self):
        """Remove a specific payment amount from a specific invoice"""
        d = QDialog(self)
        d.setWindowTitle("Remove Payment from Invoice")
        d.setMinimumWidth(500)
        lay = QVBoxLayout(d)
        
        lay.addWidget(QLabel("Select Invoice:"))
        invoice_combo = QComboBox()
        
        db = SessionLocal()
        try:
            # Get invoices with payments
            invoices = db.query(KhataBill).filter(
                KhataBill.customer_id == self.customer_id,
                KhataBill.paid_amount > 0
            ).order_by(KhataBill.created_date.desc()).all()
            
            for inv in invoices:
                invoice_combo.addItem(
                    f"{inv.bill_number} - Paid: Rs.{inv.paid_amount:,.0f} / Rs.{inv.net_amount:,.0f}",
                    inv.id
                )
        finally:
            db.close()
        
        if invoice_combo.count() == 0:
            QMessageBox.information(self, "Info", "No invoices with payments found!")
            return
        
        lay.addWidget(invoice_combo)
        
        # Payments list for selected invoice
        lay.addWidget(QLabel("Payments on this Invoice:"))
        payments_table = QTableWidget()
        payments_table.setColumnCount(4)
        payments_table.setHorizontalHeaderLabels(["Date", "Description", "Amount", "ID"])
        payments_table.setColumnHidden(3, True)
        payments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        payments_table.setSelectionBehavior(QTableWidget.SelectRows)
        lay.addWidget(payments_table)
        
        def load_payments():
            invoice_id = invoice_combo.currentData()
            if not invoice_id:
                return
            
            db = SessionLocal()
            try:
                payments = db.query(KhataPayment).filter_by(invoice_id=invoice_id).order_by(KhataPayment.payment_date.desc()).all()
                payments_table.setRowCount(len(payments))
                
                for row, pay in enumerate(payments):
                    payments_table.setItem(row, 0, QTableWidgetItem(pay.payment_date.strftime("%d-%m-%Y")))
                    payments_table.setItem(row, 1, QTableWidgetItem(pay.description or "Payment"))
                    amt_item = QTableWidgetItem(f"Rs. {pay.amount:,.0f}")
                    amt_item.setForeground(QColor("green"))
                    payments_table.setItem(row, 2, amt_item)
                    payments_table.setItem(row, 3, QTableWidgetItem(str(pay.id)))
            finally:
                db.close()
        
        invoice_combo.currentIndexChanged.connect(load_payments)
        load_payments()  # Initial load
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(d.reject)
        btn_layout.addWidget(btn_cancel)
        
        btn_remove = QPushButton("🗑️ Remove Selected Payment")
        btn_remove.setStyleSheet("background: #dc3545; color: white; font-weight: bold;")
        
        def remove_selected():
            row = payments_table.currentRow()
            if row < 0:
                QMessageBox.warning(d, "Warning", "Please select a payment to remove!")
                return
            
            payment_id = int(payments_table.item(row, 3).text())
            
            if QMessageBox.question(d, "Confirm", "Remove this payment from the invoice?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
                db = SessionLocal()
                try:
                    pay = db.query(KhataPayment).get(payment_id)
                    if pay and pay.invoice_id:
                        invoice = db.query(KhataBill).filter_by(id=pay.invoice_id).first()
                        if invoice:
                            invoice.paid_amount = (invoice.paid_amount or 0) - pay.amount
                            if invoice.paid_amount < 0:
                                invoice.paid_amount = 0
                            
                            if invoice.paid_amount >= invoice.net_amount:
                                invoice.status = "Paid"
                            elif invoice.paid_amount > 0:
                                invoice.status = "Partial"
                            else:
                                invoice.status = "Due"
                        
                        db.delete(pay)
                        db.commit()
                        QMessageBox.information(d, "Success", "Payment removed from invoice!")
                        load_payments()
                        self.refresh_all()
                except Exception as e:
                    db.rollback()
                    QMessageBox.critical(d, "Error", f"Failed: {str(e)}")
                finally:
                    db.close()
        
        btn_remove.clicked.connect(remove_selected)
        btn_layout.addWidget(btn_remove)
        
        lay.addLayout(btn_layout)
        d.exec()

    def add_payment_dialog(self):
        d = QDialog(self)
        d.setWindowTitle("Add Payment")
        d.setMinimumWidth(450)
        lay = QVBoxLayout(d)
        
        # Amount
        form_layout = QFormLayout()
        amt = QDoubleSpinBox()
        amt.setRange(1, 9999999)
        amt.setPrefix("Rs. ")
        amt.setDecimals(0)
        form_layout.addRow("Amount Received:", amt)
        
        desc = QLineEdit()
        desc.setPlaceholderText("e.g. Weekly Payment")
        form_layout.addRow("Description:", desc)
        lay.addLayout(form_layout)
        
        # Invoice Selection
        lay.addWidget(QLabel("Apply Payment To:"))
        invoice_combo = QComboBox()
        invoice_combo.addItem("🔄 Auto-Allocate (Oldest First)", "auto")
        
        # Load unpaid invoices
        db = SessionLocal()
        try:
            invoices = db.query(KhataBill).filter(
                KhataBill.customer_id == self.customer_id,
                KhataBill.status.in_(["Due", "Partial"])
            ).order_by(KhataBill.created_date).all()
            
            for inv in invoices:
                remaining = inv.net_amount - (inv.paid_amount or 0)
                invoice_combo.addItem(
                    f"{inv.bill_number} - Due: Rs.{remaining:,.0f}",
                    inv.id
                )
        finally:
            db.close()
        
        lay.addWidget(invoice_combo)
        
        btn = QPushButton("💾 Save Payment")
        btn.setStyleSheet("background: #28a745; color: white; font-weight: bold; padding: 10px;")
        
        def save():
            if amt.value() <= 0: 
                QMessageBox.warning(d, "Warning", "Please enter a valid amount!")
                return
            
            payment_amount = amt.value()
            allocation_type = invoice_combo.currentData()
            
            db = SessionLocal()
            try:
                if allocation_type == "auto":
                    # Auto-allocate to oldest unpaid invoices first
                    remaining_payment = payment_amount
                    invoices = db.query(KhataBill).filter(
                        KhataBill.customer_id == self.customer_id,
                        KhataBill.status.in_(["Due", "Partial"])
                    ).order_by(KhataBill.created_date).all()
                    
                    allocations = []
                    
                    for inv in invoices:
                        if remaining_payment <= 0:
                            break
                        
                        invoice_due = inv.net_amount - (inv.paid_amount or 0)
                        if invoice_due <= 0:
                            continue
                        
                        # Allocate to this invoice
                        allocation = min(remaining_payment, invoice_due)
                        remaining_payment -= allocation
                        
                        # Create payment record linked to invoice
                        pay = KhataPayment(
                            customer_id=self.customer_id,
                            invoice_id=inv.id,
                            amount=allocation,
                            description=desc.text() or f"Payment for {inv.bill_number}",
                            payment_date=datetime.now()
                        )
                        db.add(pay)
                        
                        # Update invoice paid_amount and status
                        inv.paid_amount = (inv.paid_amount or 0) + allocation
                        if inv.paid_amount >= inv.net_amount:
                            inv.status = "Paid"
                        else:
                            inv.status = "Partial"
                        
                        allocations.append(f"{inv.bill_number}: Rs.{allocation:,.0f}")
                    
                    # If payment exceeds all invoices, create advance
                    if remaining_payment > 0:
                        pay = KhataPayment(
                            customer_id=self.customer_id,
                            invoice_id=None,
                            amount=remaining_payment,
                            description="Advance (Excess Payment)",
                            payment_date=datetime.now()
                        )
                        db.add(pay)
                        allocations.append(f"ADVANCE: Rs.{remaining_payment:,.0f}")
                    
                    db.commit()
                    
                    allocation_msg = "Payment allocated:\n" + "\n".join(allocations)
                    QMessageBox.information(d, "Success", allocation_msg)
                    
                else:
                    # Specific invoice selected
                    invoice_id = allocation_type
                    inv = db.query(KhataBill).filter_by(id=invoice_id).first()
                    
                    if not inv:
                        QMessageBox.warning(d, "Error", "Invoice not found!")
                        return
                    
                    invoice_due = inv.net_amount - (inv.paid_amount or 0)
                    remaining_payment = payment_amount
                    
                    # Apply to selected invoice
                    allocation = min(remaining_payment, invoice_due)
                    remaining_payment -= allocation
                    
                    if allocation > 0:
                        pay = KhataPayment(
                            customer_id=self.customer_id,
                            invoice_id=inv.id,
                            amount=allocation,
                            description=desc.text() or f"Payment for {inv.bill_number}",
                            payment_date=datetime.now()
                        )
                        db.add(pay)
                        
                        inv.paid_amount = (inv.paid_amount or 0) + allocation
                        if inv.paid_amount >= inv.net_amount:
                            inv.status = "Paid"
                        else:
                            inv.status = "Partial"
                    
                    # Handle excess - auto-allocate to next invoices
                    if remaining_payment > 0:
                        next_invoices = db.query(KhataBill).filter(
                            KhataBill.customer_id == self.customer_id,
                            KhataBill.id != invoice_id,
                            KhataBill.status.in_(["Due", "Partial"])
                        ).order_by(KhataBill.created_date).all()
                        
                        for next_inv in next_invoices:
                            if remaining_payment <= 0:
                                break
                            
                            next_due = next_inv.net_amount - (next_inv.paid_amount or 0)
                            if next_due <= 0:
                                continue
                            
                            next_allocation = min(remaining_payment, next_due)
                            remaining_payment -= next_allocation
                            
                            pay = KhataPayment(
                                customer_id=self.customer_id,
                                invoice_id=next_inv.id,
                                amount=next_allocation,
                                description=f"Overflow from {inv.bill_number}",
                                payment_date=datetime.now()
                            )
                            db.add(pay)
                            
                            next_inv.paid_amount = (next_inv.paid_amount or 0) + next_allocation
                            if next_inv.paid_amount >= next_inv.net_amount:
                                next_inv.status = "Paid"
                            else:
                                next_inv.status = "Partial"
                        
                        # Any remaining becomes advance
                        if remaining_payment > 0:
                            pay = KhataPayment(
                                customer_id=self.customer_id,
                                invoice_id=None,
                                amount=remaining_payment,
                                description="Advance (Excess Payment)",
                                payment_date=datetime.now()
                            )
                            db.add(pay)
                    
                    db.commit()
                    QMessageBox.information(d, "Success", f"Payment of Rs. {payment_amount:,.0f} applied!")
                
                d.accept()
                self.refresh_all()
                
            except Exception as e:
                db.rollback()
                QMessageBox.critical(d, "Error", f"Failed to save payment: {str(e)}")
            finally:
                db.close()
            
        btn.clicked.connect(save)
        lay.addWidget(btn)
        d.exec()

    def generate_simple_slip(self):
        """Generate a simple/short khata slip PDF showing only pending summary - NO full history"""
        db = SessionLocal()
        try:
            # Calculate totals
            bills = db.query(KhataBill).filter_by(customer_id=self.customer_id).all()
            payments = db.query(KhataPayment).filter_by(customer_id=self.customer_id).all()
            
            total_bills = sum(b.net_amount for b in bills)
            total_paid = sum(p.amount for p in payments)
            pending_amount = total_bills - total_paid
            
            # Generate simple slip with just 3 lines: Total Bill, Total Paid, Pending
            from windows.khata_pdf_generator import generate_simple_khata_statement
            pdf_path = generate_simple_khata_statement(
                customer=self.customer,
                total_bills=total_bills,
                total_paid=total_paid,
                pending_amount=pending_amount
            )
            
            if pdf_path and os.path.exists(pdf_path):
                try:
                    os.startfile(pdf_path)
                except:
                    QMessageBox.information(self, "Success", f"Simple slip saved: {pdf_path}")
            else:
                QMessageBox.warning(self, "Error", "Failed to generate PDF")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error generating slip: {str(e)}")
        finally:
            db.close()

    def generate_statement_pdf(self):
        """Ask for date range and generate PDF statement"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Select Date Range")
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel("Start Date:"))
        start_date = QDateEdit()
        start_date.setCalendarPopup(True)
        start_date.setDate(QDate.currentDate().addMonths(-1))
        layout.addWidget(start_date)
        
        layout.addWidget(QLabel("End Date:"))
        end_date = QDateEdit()
        end_date.setCalendarPopup(True)
        end_date.setDate(QDate.currentDate())
        layout.addWidget(end_date)
        
        btn_all = QPushButton("All Time")
        btn_all.clicked.connect(lambda: dialog.done(2)) # Custom code 2 for all time
        layout.addWidget(btn_all)
        
        btn_ok = QPushButton("Generate Report")
        btn_ok.clicked.connect(dialog.accept)
        layout.addWidget(btn_ok)
        
        result = dialog.exec()
        
        s_date = None
        e_date = None
        
        if result == QDialog.Accepted:
            s_date = datetime.combine(start_date.date().toPython(), datetime.min.time())
            e_date = datetime.combine(end_date.date().toPython(), datetime.max.time())
        elif result == 2:
            # All time - leave None
            pass
        else:
            return # Cancelled
            
        # Collect filtered transactions
        db = SessionLocal()
        try:
            # Get all bills and payments
            query_bills = db.query(KhataBill).filter_by(customer_id=self.customer_id)
            query_payments = db.query(KhataPayment).filter_by(customer_id=self.customer_id)
            
            if s_date and e_date:
                query_bills = query_bills.filter(KhataBill.created_date.between(s_date, e_date))
                query_payments = query_payments.filter(KhataPayment.payment_date.between(s_date, e_date))
                
            bills = query_bills.all()
            payments = query_payments.all()
            
            transactions = []
            for b in bills:
                items_data = []
                # Pre-fetch items if not joined loaded? They are lazy loaded by default which is fine here
                for i in b.items:
                    items_data.append({
                        'model': i.model,
                        'qty': i.quantity,
                        'price': i.price
                    })
                
                transactions.append({
                    'date': b.created_date,
                    'desc': f"Bill #{b.bill_number}",
                    'debit': b.net_amount,
                    'credit': 0,
                    'items': items_data # Pass detailed items
                })
            for p in payments:
                transactions.append({
                    'date': p.payment_date,
                    'desc': p.description or "Payment Received",
                    'debit': 0,
                    'credit': p.amount
                })
            
            # Retrieve opening balance if specific date range selected
            if s_date:
                # Calculate balance before start_date
                prior_bills = db.query(KhataBill).filter(KhataBill.customer_id==self.customer_id, KhataBill.created_date < s_date).all()
                prior_pays = db.query(KhataPayment).filter(KhataPayment.customer_id==self.customer_id, KhataPayment.payment_date < s_date).all()
                
                op_debit = sum(b.net_amount for b in prior_bills)
                op_credit = sum(p.amount for p in prior_pays)
                opening_balance = op_debit - op_credit
                
                if opening_balance != 0:
                    transactions.append({
                        'date': s_date, # Show at start
                        'desc': "** OPENING BALANCE **",
                        'debit': opening_balance if opening_balance > 0 else 0,
                        'credit': abs(opening_balance) if opening_balance < 0 else 0
                    })
            
            transactions.sort(key=lambda x: x['date'])
            
            from windows.khata_pdf_generator import generate_khata_statement
            pdf_path = generate_khata_statement(self.customer, transactions, s_date, e_date)
            
            if pdf_path and os.path.exists(pdf_path):
                try:
                    os.startfile(pdf_path)
                except:
                    QMessageBox.information(self, "Success", f"Statement saved: {pdf_path}")
            else:
                QMessageBox.warning(self, "Error", "Failed to generate PDF")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error generating PDF: {str(e)}")
        finally:
            db.close()



class KhataSelectiveReturnDialog(QDialog):
    """Dialog to select specific items to return from a Khata bill"""
    
    def __init__(self, bill, parent=None):
        super().__init__(parent)
        self.bill = bill
        self.selected_items = []
        
        self.setWindowTitle(f"Bill Back - {bill.bill_number}")
        self.setMinimumSize(600, 400)
        
        layout = QVBoxLayout(self)
        
        title = QLabel(f"Select items to return from Bill #{bill.bill_number}")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        customer_info = QLabel(f"Customer: {bill.customer.name} | Phone: {bill.customer.phone}")
        customer_info.setAlignment(Qt.AlignCenter)
        customer_info.setStyleSheet("color: #666; padding: 5px;")
        layout.addWidget(customer_info)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        
        self.checkboxes = []
        self.qty_spinboxes = []
        
        for item in bill.items:
            item_frame = QFrame()
            item_frame.setFrameStyle(QFrame.StyledPanel)
            item_frame.setStyleSheet("background: #f8f9fa; padding: 5px; margin: 2px; border-radius: 5px;")
            item_layout = QHBoxLayout(item_frame)
            
            checkbox = QCheckBox()
            checkbox.setChecked(False)
            self.checkboxes.append(checkbox)
            item_layout.addWidget(checkbox)
            
            details = QLabel(f"{item.model} ({item.brand or 'N/A'}) - Rs. {item.price:,.0f} x {item.quantity}")
            details.setStyleSheet("font-size: 11px;")
            item_layout.addWidget(details, 1)
            
            qty_label = QLabel("Return Qty:")
            item_layout.addWidget(qty_label)
            
            qty_spin = QSpinBox()
            qty_spin.setRange(1, item.quantity)
            qty_spin.setValue(item.quantity)
            qty_spin.setFixedWidth(60)
            self.qty_spinboxes.append(qty_spin)
            item_layout.addWidget(qty_spin)
            
            scroll_layout.addWidget(item_frame)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        btn_layout = QHBoxLayout()
        
        btn_select_all = QPushButton("Select All")
        btn_select_all.clicked.connect(self.select_all)
        btn_layout.addWidget(btn_select_all)
        
        btn_deselect_all = QPushButton("Deselect All")
        btn_deselect_all.clicked.connect(self.deselect_all)
        btn_layout.addWidget(btn_deselect_all)
        
        btn_layout.addStretch()
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        btn_confirm = QPushButton("Confirm Return")
        btn_confirm.setStyleSheet("background: #fd7e14; color: white; font-weight: bold; padding: 8px 16px;")
        btn_confirm.clicked.connect(self.confirm_return)
        btn_layout.addWidget(btn_confirm)
        
        layout.addLayout(btn_layout)
    
    def select_all(self):
        for cb in self.checkboxes:
            cb.setChecked(True)
    
    def deselect_all(self):
        for cb in self.checkboxes:
            cb.setChecked(False)
    
    def confirm_return(self):
        self.selected_items = []
        
        for idx, (checkbox, item) in enumerate(zip(self.checkboxes, self.bill.items)):
            if checkbox.isChecked():
                return_qty = self.qty_spinboxes[idx].value()
                self.selected_items.append((item, return_qty))
        
        if not self.selected_items:
            QMessageBox.warning(self, "Warning", "Please select at least one item to return!")
            return
        
        total_return = sum(item.price * qty for item, qty in self.selected_items)
        
        items_list = [f"  - {item.model}: {qty} pcs (Rs. {item.price * qty:,.0f})" for item, qty in self.selected_items]
        
        confirmation_msg = (
            f"Confirm Bill Back?\n\n"
            f"Items to return:\n" + "\n".join(items_list) + f"\n\n"
            f"Total Return Value: Rs. {total_return:,.0f}\n\n"
            f"This will restock items and reduce customer dues."
        )
        
        reply = QMessageBox.question(
            self, "Confirm Bill Back",
            confirmation_msg,
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.accept()


class ViewInvoiceDialog(QDialog):
    """Dialog to view invoice items with date added column and pending dues from older bills"""
    
    def __init__(self, bill_id, customer_name, parent=None):
        super().__init__(parent)
        self.bill_id = bill_id
        
        self.setWindowTitle(f"👁️ View Invoice - {customer_name}")
        self.setMinimumSize(750, 600)
        
        layout = QVBoxLayout(self)
        
        db = SessionLocal()
        try:
            bill = db.query(KhataBill).options(joinedload(KhataBill.items)).filter_by(id=bill_id).first()
            if not bill:
                QMessageBox.warning(self, "Error", "Invoice not found!")
                self.reject()
                return
            
            # Header info
            header = QLabel(f"<b>Invoice:</b> {bill.bill_number} | <b>Created:</b> {bill.created_date.strftime('%d-%m-%Y')}")
            header.setStyleSheet("font-size: 14px; padding: 10px; background: #e3f2fd; border-radius: 5px;")
            layout.addWidget(header)
            
            # Status info
            paid = bill.paid_amount or 0
            due = bill.net_amount - paid
            status_text = f"<b>Total:</b> Rs. {bill.net_amount:,.0f} | <b>Paid:</b> Rs. {paid:,.0f} | <b>Due:</b> Rs. {due:,.0f} | <b>Status:</b> {bill.status}"
            status_label = QLabel(status_text)
            if bill.status == "Paid":
                status_label.setStyleSheet("font-size: 13px; padding: 8px; background: #d4edda; border-radius: 5px;")
            elif bill.status == "Partial":
                status_label.setStyleSheet("font-size: 13px; padding: 8px; background: #fff3cd; border-radius: 5px;")
            else:
                status_label.setStyleSheet("font-size: 13px; padding: 8px; background: #f8d7da; border-radius: 5px;")
            layout.addWidget(status_label)
            
            # Items table with Date Added column
            layout.addWidget(QLabel("<b>Bill Items:</b>"))
            table = QTableWidget()
            table.setColumnCount(6)
            table.setHorizontalHeaderLabels(["Date Added", "Model", "Brand", "Qty", "Price", "Total"])
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            table.setEditTriggers(QTableWidget.NoEditTriggers)
            table.setSelectionBehavior(QTableWidget.SelectRows)
            table.setAlternatingRowColors(True)
            
            # Sort items by date (oldest first - chronological order)
            sorted_items = sorted(bill.items, key=lambda x: x.created_date if x.created_date else bill.created_date)
            
            table.setRowCount(len(sorted_items))
            for row, item in enumerate(sorted_items):
                # Date Added column
                if item.created_date:
                    date_str = item.created_date.strftime('%d-%m-%Y')
                else:
                    date_str = bill.created_date.strftime('%d-%m-%Y')
                date_item = QTableWidgetItem(date_str)
                date_item.setForeground(QColor("#0d6efd"))
                table.setItem(row, 0, date_item)
                
                table.setItem(row, 1, QTableWidgetItem(item.model or item.description or "Custom"))
                table.setItem(row, 2, QTableWidgetItem(item.brand or "-"))
                table.setItem(row, 3, QTableWidgetItem(str(item.quantity)))
                table.setItem(row, 4, QTableWidgetItem(f"Rs. {item.price:,.0f}"))
                table.setItem(row, 5, QTableWidgetItem(f"Rs. {item.total:,.0f}"))
            
            layout.addWidget(table)
            
            # ========= PENDING DUES FROM OLDER BILLS =========
            from sqlalchemy import or_, and_
            older_bills = db.query(KhataBill).filter(
                KhataBill.customer_id == bill.customer_id,
                KhataBill.id != bill.id,
                or_(
                    KhataBill.created_date < bill.created_date,
                    and_(KhataBill.created_date == bill.created_date, KhataBill.id < bill.id)
                ),
                KhataBill.status.in_(["Due", "Partial"])
            ).order_by(KhataBill.created_date, KhataBill.id).all()
            
            total_pending = 0
            pending_bills = []
            for older in older_bills:
                due_amt = older.net_amount - (older.paid_amount or 0)
                if due_amt > 0:
                    pending_bills.append((older, due_amt))
                    total_pending += due_amt
            
            if pending_bills:
                layout.addWidget(QLabel("<b style='color: #dc3545;'>Previous Pending Dues:</b>"))
                pending_table = QTableWidget()
                pending_table.setColumnCount(3)
                pending_table.setHorizontalHeaderLabels(["Bill #", "Bill Date", "Due Amount"])
                pending_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
                pending_table.setEditTriggers(QTableWidget.NoEditTriggers)
                pending_table.setRowCount(len(pending_bills) + 1)  # +1 for total row
                pending_table.setStyleSheet("QTableWidget { background-color: #fff3cd; }")
                
                for row, (older, due_amt) in enumerate(pending_bills):
                    pending_table.setItem(row, 0, QTableWidgetItem(older.bill_number))
                    pending_table.setItem(row, 1, QTableWidgetItem(older.created_date.strftime('%d-%m-%Y')))
                    due_item = QTableWidgetItem(f"Rs. {due_amt:,.0f}")
                    due_item.setForeground(QColor("#dc3545"))
                    pending_table.setItem(row, 2, due_item)
                
                # Total row
                total_row = len(pending_bills)
                pending_table.setItem(total_row, 0, QTableWidgetItem(""))
                total_label = QTableWidgetItem("TOTAL PENDING:")
                total_label.setFont(QFont("", -1, QFont.Bold))
                pending_table.setItem(total_row, 1, total_label)
                total_val = QTableWidgetItem(f"Rs. {total_pending:,.0f}")
                total_val.setFont(QFont("", -1, QFont.Bold))
                total_val.setForeground(QColor("#dc3545"))
                pending_table.setItem(total_row, 2, total_val)
                
                pending_table.setFixedHeight(min(35 * (len(pending_bills) + 2), 150))
                layout.addWidget(pending_table)
                
                # Grand Total Summary
                grand_total = bill.net_amount + total_pending
                grand_remaining = due + total_pending
                summary = QLabel(f"<b>Grand Total (This Bill + Pending):</b> Rs. {grand_total:,.0f} | <b>Grand Remaining:</b> Rs. {grand_remaining:,.0f}")
                summary.setStyleSheet("font-size: 13px; padding: 8px; background: #f8d7da; border-radius: 5px; color: #721c24;")
                layout.addWidget(summary)
            
            # Close button
            btn_close = QPushButton("Close")
            btn_close.setStyleSheet("background: #6c757d; color: white; padding: 8px 20px;")
            btn_close.clicked.connect(self.accept)
            layout.addWidget(btn_close, alignment=Qt.AlignCenter)
            
        finally:
            db.close()


class UpdateBillDialog(QDialog):
    """Dialog to update an existing Khata bill - add/remove items, change quantities"""
    
    def __init__(self, bill_id, customer_id, parent=None):
        super().__init__(parent)
        self.bill_id = bill_id
        self.customer_id = customer_id
        
        self.setWindowTitle("✏️ Update Bill")
        self.setMinimumSize(800, 600)
        
        db = SessionLocal()
        try:
            self.bill = db.query(KhataBill).options(joinedload(KhataBill.items)).filter_by(id=bill_id).first()
            if not self.bill:
                QMessageBox.warning(self, "Error", "Bill not found!")
                self.reject()
                return
            
            # Store items in memory for editing
            self.items = []
            for item in self.bill.items:
                self.items.append({
                    'id': item.id,
                    'product_id': item.product_id,
                    'model': item.model,
                    'brand': item.brand,
                    'placement': item.placement,
                    'quantity': item.quantity,
                    'price': item.price,
                    'total': item.total,
                    'is_custom': item.is_custom,
                    'description': item.description
                })
            
            # Load available products
            self.products_data = {}
            from database.models import Stock
            stocks = db.query(Stock).options(joinedload(Stock.product)).all()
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
        finally:
            db.close()
        
        self.setup_ui()
        self.refresh_items_table()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Bill Info
        info_label = QLabel(f"Bill #: {self.bill.bill_number}  |  Date: {self.bill.created_date.strftime('%d-%m-%Y')}")
        info_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        info_label.setStyleSheet("padding: 10px; background: #e3f2fd; border-radius: 5px;")
        layout.addWidget(info_label)
        
        # Current Items Table
        layout.addWidget(QLabel("Current Items:"))
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(7)
        self.items_table.setHorizontalHeaderLabels(["Model", "Brand", "Placement", "Qty", "Price", "Total", "🗑️"])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.items_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.items_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.items_table.cellClicked.connect(self.on_item_cell_clicked)
        layout.addWidget(self.items_table)
        
        # Add New Item Section
        add_layout = QHBoxLayout()
        add_layout.addWidget(QLabel("Add Product:"))
        
        self.product_combo = QComboBox()
        self.product_combo.addItem("-- Select Product --", None)
        for pid, pdata in self.products_data.items():
            self.product_combo.addItem(f"{pdata['model']} ({pdata['brand']}) - Rs.{pdata['price']:,.0f}", pid)
        self.product_combo.currentIndexChanged.connect(self.on_product_selected)
        add_layout.addWidget(self.product_combo, 2)
        
        add_layout.addWidget(QLabel("Qty:"))
        self.qty_spin = QSpinBox()
        self.qty_spin.setRange(1, 999)
        self.qty_spin.setValue(1)
        add_layout.addWidget(self.qty_spin)
        
        btn_add = QPushButton("➕ Add")
        btn_add.setStyleSheet("background: #28a745; color: white;")
        btn_add.clicked.connect(self.add_product_to_bill)
        add_layout.addWidget(btn_add)
        
        layout.addLayout(add_layout)
        
        # Custom Item Section
        custom_layout = QHBoxLayout()
        custom_layout.addWidget(QLabel("Custom:"))
        self.custom_name = QLineEdit()
        self.custom_name.setPlaceholderText("Item Name")
        custom_layout.addWidget(self.custom_name)
        
        self.custom_desc = QLineEdit()
        self.custom_desc.setPlaceholderText("Description")
        custom_layout.addWidget(self.custom_desc)
        
        self.custom_qty = QSpinBox()
        self.custom_qty.setRange(1, 999)
        self.custom_qty.setValue(1)
        custom_layout.addWidget(self.custom_qty)
        
        self.custom_price = QDoubleSpinBox()
        self.custom_price.setRange(0, 999999)
        self.custom_price.setPrefix("Rs.")
        self.custom_price.setDecimals(0)
        custom_layout.addWidget(self.custom_price)
        
        btn_add_custom = QPushButton("➕")
        btn_add_custom.setStyleSheet("background: #fd7e14; color: white;")
        btn_add_custom.clicked.connect(self.add_custom_item)
        custom_layout.addWidget(btn_add_custom)
        
        layout.addLayout(custom_layout)
        
        # Totals
        totals_layout = QHBoxLayout()
        self.subtotal_label = QLabel("Subtotal: Rs. 0")
        self.subtotal_label.setFont(QFont("Segoe UI", 11))
        totals_layout.addWidget(self.subtotal_label)
        
        totals_layout.addStretch()
        
        self.total_label = QLabel("TOTAL: Rs. 0")
        self.total_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.total_label.setStyleSheet("color: #28a745;")
        totals_layout.addWidget(self.total_label)
        
        layout.addLayout(totals_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        btn_save = QPushButton("💾 Save Changes")
        btn_save.setStyleSheet("background: #0d6efd; color: white; font-weight: bold; padding: 10px 20px;")
        btn_save.clicked.connect(self.save_changes)
        btn_layout.addWidget(btn_save)
        
        layout.addLayout(btn_layout)
    
    def refresh_items_table(self):
        self.items_table.setRowCount(len(self.items))
        for row, item in enumerate(self.items):
            self.items_table.setItem(row, 0, QTableWidgetItem(item['model']))
            self.items_table.setItem(row, 1, QTableWidgetItem(item['brand'] or ''))
            self.items_table.setItem(row, 2, QTableWidgetItem(item['placement'] or ''))
            
            qty_item = QTableWidgetItem(str(item['quantity']))
            qty_item.setTextAlignment(Qt.AlignCenter)
            self.items_table.setItem(row, 3, qty_item)
            
            self.items_table.setItem(row, 4, QTableWidgetItem(f"Rs. {item['price']:,.0f}"))
            self.items_table.setItem(row, 5, QTableWidgetItem(f"Rs. {item['total']:,.0f}"))
            
            remove_item = QTableWidgetItem("❌")
            remove_item.setTextAlignment(Qt.AlignCenter)
            remove_item.setForeground(QColor("red"))
            self.items_table.setItem(row, 6, remove_item)
        
        self.update_totals()
    
    def on_item_cell_clicked(self, row, column):
        if column == 6:  # Remove column
            if row >= 0 and row < len(self.items):
                item = self.items[row]
                confirm = QMessageBox.question(
                    self, "Remove Item",
                    f"Remove {item['model']} from this bill?",
                    QMessageBox.Yes | QMessageBox.No
                )
                if confirm == QMessageBox.Yes:
                    del self.items[row]
                    self.refresh_items_table()
        elif column == 3:  # Qty column - allow editing
            self.edit_item_quantity(row)
    
    def edit_item_quantity(self, row):
        if row < 0 or row >= len(self.items):
            return
        item = self.items[row]
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Edit Quantity")
        layout = QFormLayout(dialog)
        
        qty_spin = QSpinBox()
        qty_spin.setRange(1, 999)
        qty_spin.setValue(item['quantity'])
        layout.addRow("New Quantity:", qty_spin)
        
        btn = QPushButton("Update")
        btn.clicked.connect(dialog.accept)
        layout.addRow(btn)
        
        if dialog.exec():
            new_qty = qty_spin.value()
            self.items[row]['quantity'] = new_qty
            self.items[row]['total'] = new_qty * self.items[row]['price']
            self.refresh_items_table()
    
    def on_product_selected(self, index):
        if index <= 0:
            return
        product_id = self.product_combo.currentData()
        if product_id and product_id in self.products_data:
            self.qty_spin.setMaximum(self.products_data[product_id]['available'])
    
    def add_product_to_bill(self):
        index = self.product_combo.currentIndex()
        if index <= 0:
            QMessageBox.warning(self, "Warning", "Please select a product!")
            return
        
        product_id = self.product_combo.currentData()
        if not product_id or product_id not in self.products_data:
            return
        
        pdata = self.products_data[product_id]
        qty = self.qty_spin.value()
        
        if qty > pdata['available']:
            QMessageBox.warning(self, "Warning", f"Only {pdata['available']} available in stock!")
            return
        
        # Check if already in items list
        for item in self.items:
            if item['product_id'] == product_id:
                # Update quantity
                item['quantity'] += qty
                item['total'] = item['quantity'] * item['price']
                self.refresh_items_table()
                self.product_combo.setCurrentIndex(0)
                return
        
        # Add new item
        self.items.append({
            'id': None,  # New item
            'product_id': product_id,
            'model': pdata['model'],
            'brand': pdata['brand'],
            'placement': pdata['placement'],
            'quantity': qty,
            'price': pdata['price'],
            'total': qty * pdata['price'],
            'is_custom': 0,
            'description': ''
        })
        
        self.refresh_items_table()
        self.product_combo.setCurrentIndex(0)
    
    def add_custom_item(self):
        name = self.custom_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Warning", "Please enter custom item name!")
            return
        
        qty = self.custom_qty.value()
        price = self.custom_price.value()
        desc = self.custom_desc.text().strip()
        
        self.items.append({
            'id': None,
            'product_id': None,
            'model': name,
            'brand': '',
            'placement': 'N/A',
            'quantity': qty,
            'price': price,
            'total': qty * price,
            'is_custom': 1,
            'description': desc
        })
        
        self.refresh_items_table()
        self.custom_name.clear()
        self.custom_desc.clear()
        self.custom_price.setValue(0)
        self.custom_qty.setValue(1)
    
    def update_totals(self):
        subtotal = sum(item['total'] for item in self.items)
        total = subtotal
        
        self.subtotal_label.setText(f"Subtotal: Rs. {subtotal:,.0f}")
        self.total_label.setText(f"TOTAL: Rs. {total:,.0f}")
    
    def save_changes(self):
        if not self.items:
            QMessageBox.warning(self, "Warning", "Bill must have at least one item!")
            return
        
        db = SessionLocal()
        try:
            bill = db.query(KhataBill).options(joinedload(KhataBill.items)).filter_by(id=self.bill_id).first()
            if not bill:
                QMessageBox.warning(self, "Error", "Bill not found!")
                return
            
            # Track stock changes
            old_items = {item.id: item for item in bill.items}
            
            # Process removed items - restore stock
            current_item_ids = {item['id'] for item in self.items if item['id']}
            for old_id, old_item in old_items.items():
                if old_id not in current_item_ids:
                    # Item was removed - restore stock
                    if old_item.product_id:
                        stock = db.query(Stock).filter_by(product_id=old_item.product_id).first()
                        if stock:
                            stock.quantity += old_item.quantity
            
            # Delete all old items
            for item in bill.items:
                db.delete(item)
            
            # Add updated items
            subtotal = 0
            for item_data in self.items:
                new_item = KhataBillItem(
                    khata_bill_id=bill.id,
                    product_id=item_data['product_id'],
                    model=item_data['model'],
                    brand=item_data['brand'],
                    placement=item_data['placement'],
                    quantity=item_data['quantity'],
                    price=item_data['price'],
                    total=item_data['total'],
                    is_custom=item_data['is_custom'],
                    description=item_data['description']
                )
                db.add(new_item)
                subtotal += item_data['total']
                
                # Deduct stock for new items
                if not item_data['id'] and item_data['product_id']:
                    # This is a newly added item
                    stock = db.query(Stock).filter_by(product_id=item_data['product_id']).first()
                    if stock:
                        stock.quantity -= item_data['quantity']
                elif item_data['id'] and item_data['product_id']:
                    # Existing item - check if quantity changed
                    old_item = old_items.get(item_data['id'])
                    if old_item:
                        qty_diff = item_data['quantity'] - old_item.quantity
                        if qty_diff != 0:
                            stock = db.query(Stock).filter_by(product_id=item_data['product_id']).first()
                            if stock:
                                stock.quantity -= qty_diff  # Deduct if increased, add if decreased
            
            # Update bill totals
            bill.total_amount = subtotal
            bill.discount = 0
            new_net_amount = subtotal
            bill.net_amount = new_net_amount
            
            # Recalculate status based on paid_amount vs new net_amount
            paid = bill.paid_amount or 0
            if paid >= new_net_amount:
                bill.status = "Paid"
                # Cap paid_amount at net_amount (don't allow overpayment on single bill)
                if paid > new_net_amount:
                    bill.paid_amount = new_net_amount
            elif paid > 0:
                bill.status = "Partial"
            else:
                bill.status = "Due"
            
            db.commit()
            QMessageBox.information(self, "Success", "Bill updated successfully!")
            self.accept()
            
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to update bill: {str(e)}")
        finally:
            db.close()


class AdjustAdvanceDialog(QDialog):
    """Dialog to adjust advance payment by allocating to unpaid invoices"""
    
    def __init__(self, advance_amount, advance_payments, unpaid_invoices, customer_id, parent=None):
        super().__init__(parent)
        self.advance_amount = advance_amount
        self.advance_payments = advance_payments
        self.unpaid_invoices = unpaid_invoices
        self.customer_id = customer_id
        
        self.setWindowTitle("💰 Adjust Advance Payment")
        self.setMinimumWidth(600)
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Info
        info_label = QLabel(f"<b>Available Advance: Rs. {self.advance_amount:,.0f}</b>")
        info_label.setStyleSheet("font-size: 16px; color: #0d6efd; padding: 10px;")
        info_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(info_label)
        
        # Unpaid invoices table
        layout.addWidget(QLabel("<b>Select invoices to apply advance to:</b>"))
        
        self.invoices_table = QTableWidget()
        self.invoices_table.setColumnCount(5)
        self.invoices_table.setHorizontalHeaderLabels(["Select", "Invoice #", "Date", "Total Due", "Apply Amount"])
        self.invoices_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.invoices_table.setRowCount(len(self.unpaid_invoices))
        
        self.apply_spins = []
        
        for row, inv in enumerate(self.unpaid_invoices):
            # Checkbox
            check = QCheckBox()
            check.stateChanged.connect(self.update_totals)
            check_widget = QWidget()
            check_layout = QHBoxLayout(check_widget)
            check_layout.addWidget(check)
            check_layout.setAlignment(Qt.AlignCenter)
            check_layout.setContentsMargins(0, 0, 0, 0)
            self.invoices_table.setCellWidget(row, 0, check_widget)
            
            # Invoice number
            self.invoices_table.setItem(row, 1, QTableWidgetItem(inv.bill_number))
            
            # Date
            date_str = inv.created_date.strftime("%d-%m-%Y") if inv.created_date else "N/A"
            self.invoices_table.setItem(row, 2, QTableWidgetItem(date_str))
            
            # Due amount
            due = inv.net_amount - (inv.paid_amount or 0)
            self.invoices_table.setItem(row, 3, QTableWidgetItem(f"Rs. {due:,.0f}"))
            
            # Apply amount spin
            spin = QDoubleSpinBox()
            spin.setRange(0, min(due, self.advance_amount))
            spin.setDecimals(0)
            spin.setPrefix("Rs. ")
            spin.setValue(0)
            spin.valueChanged.connect(self.update_totals)
            self.apply_spins.append(spin)
            self.invoices_table.setCellWidget(row, 4, spin)
        
        layout.addWidget(self.invoices_table)
        
        # Summary row
        summary_row = QHBoxLayout()
        self.total_apply_label = QLabel("Total to Apply: Rs. 0")
        self.total_apply_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.total_apply_label.setStyleSheet("color: #28a745;")
        summary_row.addWidget(self.total_apply_label)
        
        summary_row.addStretch()
        
        self.remaining_label = QLabel(f"Remaining Advance: Rs. {self.advance_amount:,.0f}")
        self.remaining_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.remaining_label.setStyleSheet("color: #0d6efd;")
        summary_row.addWidget(self.remaining_label)
        
        layout.addLayout(summary_row)
        
        # Auto-fill button
        btn_auto = QPushButton("⚡ Auto-Fill (Oldest First)")
        btn_auto.setStyleSheet("background: #6f42c1; color: white; font-weight: bold; padding: 8px;")
        btn_auto.clicked.connect(self.auto_fill)
        layout.addWidget(btn_auto)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_apply = QPushButton("✅ Apply Adjustment")
        btn_apply.setStyleSheet("background: #28a745; color: white; font-weight: bold; padding: 10px 20px;")
        btn_apply.clicked.connect(self.apply_adjustment)
        btn_layout.addWidget(btn_apply)
        
        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)
    
    def update_totals(self):
        total = sum(spin.value() for spin in self.apply_spins)
        self.total_apply_label.setText(f"Total to Apply: Rs. {total:,.0f}")
        remaining = self.advance_amount - total
        self.remaining_label.setText(f"Remaining Advance: Rs. {remaining:,.0f}")
        
        if total > self.advance_amount:
            self.remaining_label.setStyleSheet("color: red;")
        else:
            self.remaining_label.setStyleSheet("color: #0d6efd;")
    
    def auto_fill(self):
        """Auto-fill amounts starting from oldest invoice"""
        remaining = self.advance_amount
        
        for row, inv in enumerate(self.unpaid_invoices):
            if remaining <= 0:
                self.apply_spins[row].setValue(0)
                continue
            
            due = inv.net_amount - (inv.paid_amount or 0)
            allocation = min(remaining, due)
            self.apply_spins[row].setValue(allocation)
            remaining -= allocation
            
            # Check the checkbox
            check_widget = self.invoices_table.cellWidget(row, 0)
            if check_widget:
                check = check_widget.findChild(QCheckBox)
                if check:
                    check.setChecked(allocation > 0)
        
        self.update_totals()
    
    def apply_adjustment(self):
        """Apply the adjustment to selected invoices"""
        total_to_apply = sum(spin.value() for spin in self.apply_spins)
        
        if total_to_apply <= 0:
            QMessageBox.warning(self, "Warning", "Please enter amounts to apply.")
            return
        
        if total_to_apply > self.advance_amount:
            QMessageBox.warning(self, "Warning", f"Total to apply (Rs. {total_to_apply:,.0f}) exceeds available advance (Rs. {self.advance_amount:,.0f})!")
            return
        
        db = SessionLocal()
        try:
            allocations = []
            
            for row, inv in enumerate(self.unpaid_invoices):
                amount = self.apply_spins[row].value()
                if amount <= 0:
                    continue
                
                # Fetch fresh invoice
                invoice = db.query(KhataBill).filter_by(id=inv.id).first()
                if not invoice:
                    continue
                
                # Create payment record linked to invoice
                payment = KhataPayment(
                    customer_id=self.customer_id,
                    invoice_id=invoice.id,
                    amount=amount,
                    description=f"Advance adjustment for {invoice.bill_number}",
                    payment_date=datetime.now()
                )
                db.add(payment)
                
                # Update invoice paid_amount and status
                invoice.paid_amount = (invoice.paid_amount or 0) + amount
                if invoice.paid_amount >= invoice.net_amount:
                    invoice.status = "Paid"
                else:
                    invoice.status = "Partial"
                
                allocations.append(f"{invoice.bill_number}: Rs. {amount:,.0f}")
            
            # Reduce the advance payments (find ones without invoice_id and reduce/delete)
            remaining_to_reduce = total_to_apply
            advance_payments = db.query(KhataPayment).filter(
                KhataPayment.customer_id == self.customer_id,
                KhataPayment.invoice_id == None
            ).order_by(KhataPayment.payment_date).all()
            
            for adv_pay in advance_payments:
                if remaining_to_reduce <= 0:
                    break
                
                if adv_pay.amount <= remaining_to_reduce:
                    # Delete this payment entirely
                    remaining_to_reduce -= adv_pay.amount
                    db.delete(adv_pay)
                else:
                    # Reduce the payment amount
                    adv_pay.amount -= remaining_to_reduce
                    remaining_to_reduce = 0
            
            db.commit()
            
            msg = "Advance adjusted successfully!\n\nAllocations:\n" + "\n".join(allocations)
            QMessageBox.information(self, "Success", msg)
            self.accept()
            
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to adjust advance: {str(e)}")
        finally:
            db.close()
