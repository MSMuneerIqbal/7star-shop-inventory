from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QMessageBox, QHeaderView, QFormLayout
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt
from database.db import SessionLocal
from database.models import PermanentCustomer, KhataBill, KhataPayment
from sqlalchemy import func

class PermanentCustomerDialog(QDialog):
    """Dialog to manage permanent customers and view their khata"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("👥 Khata Customers Management")
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout()
        
        # Header / Actions
        action_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name or phone...")
        self.search_input.textChanged.connect(self.load_customers)
        action_layout.addWidget(self.search_input)
        
        btn_add = QPushButton("➕ Add Customer")
        btn_add.setStyleSheet("background: #28a745; color: white; font-weight: bold;")
        btn_add.clicked.connect(self.add_customer)
        action_layout.addWidget(btn_add)
        
        layout.addLayout(action_layout)
        
        # Summary Card
        self.summary_label = QLabel("Calculating totals...")
        self.summary_label.setStyleSheet("font-size: 14px; font-weight: bold; background: #fff3cd; padding: 10px; border: 1px solid #ffeeba; color: #856404; border-radius: 5px;")
        self.summary_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.summary_label)
        
        # Customers Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Phone", "Address", "Balance", "Actions"])
        self.table.setColumnHidden(0, True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self.open_khata_double_click)
        layout.addWidget(self.table)
        
        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_open = QPushButton("📂 View Khata / Details")
        btn_open.setStyleSheet("background: #0B66D1; color: white; padding: 8px;")
        btn_open.clicked.connect(self.open_selected_khata)
        btn_layout.addWidget(btn_open)
        
        btn_delete = QPushButton("🗑️ Delete Customer")
        btn_delete.setStyleSheet("background: #dc3545; color: white; padding: 8px;")
        btn_delete.clicked.connect(self.delete_customer)
        btn_layout.addWidget(btn_delete)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
        self.load_customers()
    
    def load_customers(self):
        """Load customers with calculated total due"""
        search = self.search_input.text().strip().lower()
        db = SessionLocal()
        
        try:
            query = db.query(PermanentCustomer)
            if search:
                query = query.filter(
                    (PermanentCustomer.name.ilike(f"%{search}%")) |
                    (PermanentCustomer.phone.ilike(f"%{search}%"))
                )
            
            customers = query.all()
            self.table.setRowCount(len(customers))
            
            grand_total_billed = 0
            grand_total_paid = 0
            
            for row, cust in enumerate(customers):
                # Calculate Total Due
                total_billed = db.query(func.sum(KhataBill.net_amount)).filter_by(customer_id=cust.id).scalar() or 0
                total_paid = db.query(func.sum(KhataPayment.amount)).filter_by(customer_id=cust.id).scalar() or 0
                balance_due = total_billed - total_paid
                
                grand_total_billed += total_billed
                grand_total_paid += total_paid
                
                # ID
                self.table.setItem(row, 0, QTableWidgetItem(str(cust.id)))
                # Name
                self.table.setItem(row, 1, QTableWidgetItem(cust.name))
                # Phone
                self.table.setItem(row, 2, QTableWidgetItem(cust.phone))
                # Address
                self.table.setItem(row, 3, QTableWidgetItem(cust.address or "-"))
                
                # Balance
                due_item = QTableWidgetItem(f"Rs. {balance_due:,.0f}")
                due_item.setForeground(QColor("red") if balance_due > 0 else QColor("green"))
                due_item.setFont(QFont("Segoe UI", 10, QFont.Bold))
                self.table.setItem(row, 4, due_item)
                
                # Actions Placeholder (Buttons handled by main layout now to avoid clutter)
                self.table.setItem(row, 5, QTableWidgetItem("Select & Click Buttons"))
            
            # Update Global Summary
            grand_due = grand_total_billed - grand_total_paid
            self.summary_label.setText(
                f"📊 TOTAL SHOP RECEIVABLES: Rs. {grand_due:,.0f}  (Billed: {grand_total_billed:,.0f} | Received: {grand_total_paid:,.0f})"
            )
                
        finally:
            db.close()

    def delete_customer(self):
        """Delete selected customer"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a customer to delete!")
            return
            
        customer_id = int(self.table.item(row, 0).text())
        name = self.table.item(row, 1).text()
        
        confirm = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete '{name}'?\n\n"
            "⚠️ This will delete ALL their bills, payment history, and records permanently.\n"
            "Stock will NOT be restored (assuming items were sold/consumed).",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if confirm == QMessageBox.Yes:
            db = SessionLocal()
            try:
                cust = db.query(PermanentCustomer).get(customer_id)
                if cust:
                    db.delete(cust)
                    db.commit()
                    QMessageBox.information(self, "Success", "Customer deleted successfully.")
                    self.load_customers()
            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete: {str(e)}")
            finally:
                db.close()
    
    def add_customer(self):
        """Dialog to add new permanent customer"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Add Permanent Customer")
        dialog.setFixedSize(400, 300)
        
        layout = QFormLayout(dialog)
        
        name_edit = QLineEdit()
        layout.addRow("Name*:", name_edit)
        
        phone_edit = QLineEdit()
        layout.addRow("Phone*:", phone_edit)
        
        address_edit = QLineEdit()
        layout.addRow("Address:", address_edit)
        
        btn_save = QPushButton("Save")
        btn_save.clicked.connect(lambda: self.save_customer(dialog, name_edit, phone_edit, address_edit))
        layout.addRow(btn_save)
        
        dialog.exec()
    
    def save_customer(self, dialog, name_edit, phone_edit, address_edit):
        name = name_edit.text().strip()
        phone = phone_edit.text().strip()
        address = address_edit.text().strip()
        
        if not name or not phone:
            QMessageBox.warning(dialog, "Error", "Name and Phone are required!")
            return
            
        db = SessionLocal()
        try:
            if db.query(PermanentCustomer).filter_by(phone=phone).first():
                QMessageBox.warning(dialog, "Error", "Customer with this phone already exists!")
                return
            
            cust = PermanentCustomer(name=name, phone=phone, address=address)
            db.add(cust)
            db.commit()
            QMessageBox.information(dialog, "Success", "Customer added successfully!")
            dialog.accept()
            self.load_customers()
        finally:
            db.close()
            
    def open_khata_double_click(self, row, col):
        self.open_selected_khata()

    def open_selected_khata(self):
        """Open detailed khata view for selected customer"""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Warning", "Please select a customer first!")
            return
            
        customer_id = int(self.table.item(row, 0).text())
        
        # Import here to avoid circular dependencies if any
        from windows.customer_khata_dialog import CustomerKhataDialog
        dialog = CustomerKhataDialog(customer_id, self)
        dialog.exec()
        self.load_customers()  # Refresh totals when coming back
