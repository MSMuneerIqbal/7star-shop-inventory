"""
Expenses Dialog - Track daily shop expenses
Add, Update, Remove, Search by date, Generate PDF report
"""
import os
import sys
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QLineEdit, QDoubleSpinBox, QMessageBox, QHeaderView, QDateEdit,
    QGroupBox, QFileDialog, QAbstractItemView, QWidget
)
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, QDate
from database.db import SessionLocal
from database.models import Expense
from datetime import datetime, date


class ExpensesDialog(QDialog):
    """Dialog to manage daily shop expenses"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("💰 Daily Expenses")
        self.setMinimumSize(850, 600)
        self.editing_id = None  # Track which expense is being edited

        layout = QVBoxLayout()
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)

        # Title
        title = QLabel("💰 Daily Shop Expenses")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setStyleSheet("color: #e65100;")
        layout.addWidget(title)

        # Summary
        summary_widget = QWidget()
        summary_widget.setStyleSheet("""
            QWidget {
                background: #fff3e0;
                border-radius: 8px;
                border: 1px solid #ffcc02;
            }
        """)

        summary_layout = QHBoxLayout(summary_widget)
        summary_layout.setContentsMargins(15, 8, 15, 8)

        self.total_label = QLabel("Total Expenses: Rs. 0")
        self.total_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.total_label.setStyleSheet("color: #e65100; background: transparent; border: none;")
        summary_layout.addWidget(self.total_label)

        summary_layout.addStretch()

        self.count_label = QLabel("Count: 0")
        self.count_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.count_label.setStyleSheet("color: #bf360c; background: transparent; border: none;")
        summary_layout.addWidget(self.count_label)

        layout.addWidget(summary_widget)

        # --- Add/Edit Expense Section ---
        add_group = QGroupBox("Add / Edit Expense")
        add_group.setStyleSheet("QGroupBox { font-weight: bold; color: #e65100; }")
        add_layout = QHBoxLayout()

        add_layout.addWidget(QLabel("Date:"))
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setDisplayFormat("dd-MM-yyyy")
        self.date_input.setFixedWidth(130)
        add_layout.addWidget(self.date_input)

        add_layout.addWidget(QLabel("Description:"))
        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("e.g., Electricity Bill, Tea, Transport...")
        add_layout.addWidget(self.desc_input, 2)

        add_layout.addWidget(QLabel("Amount:"))
        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0, 9999999)
        self.amount_input.setDecimals(0)
        self.amount_input.setPrefix("Rs. ")
        self.amount_input.setFixedWidth(120)
        add_layout.addWidget(self.amount_input)

        self.btn_add = QPushButton("➕ Add")
        self.btn_add.setStyleSheet("background: #e65100; color: white; font-weight: bold; padding: 8px 16px;")
        self.btn_add.clicked.connect(self.add_or_update_expense)
        add_layout.addWidget(self.btn_add)

        self.btn_cancel_edit = QPushButton("✖ Cancel")
        self.btn_cancel_edit.setStyleSheet("background: #757575; color: white; padding: 8px 12px;")
        self.btn_cancel_edit.clicked.connect(self.cancel_edit)
        self.btn_cancel_edit.setVisible(False)
        add_layout.addWidget(self.btn_cancel_edit)

        add_group.setLayout(add_layout)
        layout.addWidget(add_group)

        # --- Search/Filter Section ---
        filter_layout = QHBoxLayout()

        filter_layout.addWidget(QLabel("From:"))
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("dd-MM-yyyy")
        # Default: first day of current month
        today = QDate.currentDate()
        self.from_date.setDate(QDate(today.year(), today.month(), 1))
        self.from_date.setFixedWidth(130)
        filter_layout.addWidget(self.from_date)

        filter_layout.addWidget(QLabel("To:"))
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("dd-MM-yyyy")
        self.to_date.setDate(QDate.currentDate())
        self.to_date.setFixedWidth(130)
        filter_layout.addWidget(self.to_date)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search description...")
        self.search_input.textChanged.connect(self.load_data)
        filter_layout.addWidget(self.search_input, 1)

        btn_filter = QPushButton("🔍 Filter")
        btn_filter.setStyleSheet("background: #0B66D1; color: white; font-weight: bold;")
        btn_filter.clicked.connect(self.load_data)
        filter_layout.addWidget(btn_filter)

        btn_clear = QPushButton("🔄 Clear")
        btn_clear.clicked.connect(self.clear_filters)
        filter_layout.addWidget(btn_clear)

        layout.addLayout(filter_layout)

        # --- Expenses Table ---
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Date", "Description", "Amount", "🗑️"])
        self.table.setColumnHidden(0, True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.cellDoubleClicked.connect(self.edit_expense)
        self.table.cellClicked.connect(self.on_cell_clicked)
        layout.addWidget(self.table)

        # --- Bottom Buttons ---
        btn_layout = QHBoxLayout()

        btn_pdf = QPushButton("📄 Generate PDF Report")
        btn_pdf.setStyleSheet("background: #d32f2f; color: white; font-weight: bold; padding: 10px;")
        btn_pdf.clicked.connect(self.generate_pdf_report)
        btn_layout.addWidget(btn_pdf)

        btn_layout.addStretch()

        btn_close = QPushButton("❌ Close")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)

        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_data()

    def add_or_update_expense(self):
        """Add new expense or update existing one"""
        desc = self.desc_input.text().strip()
        if not desc:
            QMessageBox.warning(self, "Warning", "Please enter a description!")
            self.desc_input.setFocus()
            return

        amount = self.amount_input.value()
        if amount <= 0:
            QMessageBox.warning(self, "Warning", "Please enter a valid amount!")
            self.amount_input.setFocus()
            return

        qdate = self.date_input.date()
        expense_date = datetime(qdate.year(), qdate.month(), qdate.day())

        db = SessionLocal()
        try:
            if self.editing_id:
                # Update existing
                expense = db.query(Expense).filter_by(id=self.editing_id).first()
                if expense:
                    expense.date = expense_date
                    expense.description = desc
                    expense.amount = amount
                    db.commit()
                    QMessageBox.information(self, "Success", "Expense updated!")
                self.cancel_edit()
            else:
                # Add new
                expense = Expense(
                    date=expense_date,
                    description=desc,
                    amount=amount,
                    created_date=datetime.now()
                )
                db.add(expense)
                db.commit()

            # Clear inputs
            self.desc_input.clear()
            self.amount_input.setValue(0)
            self.date_input.setDate(QDate.currentDate())
            self.load_data()

        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to save: {str(e)}")
        finally:
            db.close()

    def edit_expense(self, row, column):
        """Load expense into edit fields on double-click"""
        id_item = self.table.item(row, 0)
        if not id_item:
            return

        self.editing_id = int(id_item.text())

        db = SessionLocal()
        try:
            expense = db.query(Expense).filter_by(id=self.editing_id).first()
            if expense:
                self.date_input.setDate(QDate(expense.date.year, expense.date.month, expense.date.day))
                self.desc_input.setText(expense.description)
                self.amount_input.setValue(expense.amount)

                self.btn_add.setText("💾 Update")
                self.btn_add.setStyleSheet("background: #1565c0; color: white; font-weight: bold; padding: 8px 16px;")
                self.btn_cancel_edit.setVisible(True)
        finally:
            db.close()

    def cancel_edit(self):
        """Cancel editing and reset form"""
        self.editing_id = None
        self.btn_add.setText("➕ Add")
        self.btn_add.setStyleSheet("background: #e65100; color: white; font-weight: bold; padding: 8px 16px;")
        self.btn_cancel_edit.setVisible(False)
        self.desc_input.clear()
        self.amount_input.setValue(0)
        self.date_input.setDate(QDate.currentDate())

    def on_cell_clicked(self, row, column):
        """Handle delete icon click"""
        if column == 4:  # Delete column
            self.delete_expense(row)

    def delete_expense(self, row):
        """Delete expense at row"""
        id_item = self.table.item(row, 0)
        if not id_item:
            return

        expense_id = int(id_item.text())
        desc = self.table.item(row, 2).text() if self.table.item(row, 2) else ""

        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete expense: \"{desc}\"?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            db = SessionLocal()
            try:
                expense = db.query(Expense).filter_by(id=expense_id).first()
                if expense:
                    db.delete(expense)
                    db.commit()
                self.load_data()
            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete: {str(e)}")
            finally:
                db.close()

    def clear_filters(self):
        """Reset all filters"""
        today = QDate.currentDate()
        self.from_date.setDate(QDate(today.year(), today.month(), 1))
        self.to_date.setDate(today)
        self.search_input.clear()
        self.load_data()

    def load_data(self):
        """Load expenses with filters"""
        db = SessionLocal()
        try:
            query = db.query(Expense)

            # Date filter
            from_qdate = self.from_date.date()
            to_qdate = self.to_date.date()
            from_dt = datetime(from_qdate.year(), from_qdate.month(), from_qdate.day(), 0, 0, 0)
            to_dt = datetime(to_qdate.year(), to_qdate.month(), to_qdate.day(), 23, 59, 59)

            query = query.filter(Expense.date >= from_dt, Expense.date <= to_dt)

            # Search filter
            search = self.search_input.text().strip()
            if search:
                query = query.filter(Expense.description.ilike(f"%{search}%"))

            expenses = query.order_by(Expense.date.desc()).all()

            self.table.setRowCount(len(expenses))
            total = 0

            for row, exp in enumerate(expenses):
                self.table.setItem(row, 0, QTableWidgetItem(str(exp.id)))

                date_str = exp.date.strftime("%d-%m-%Y") if exp.date else ""
                date_item = QTableWidgetItem(date_str)
                date_item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, 1, date_item)

                self.table.setItem(row, 2, QTableWidgetItem(exp.description))

                amount_item = QTableWidgetItem(f"Rs. {exp.amount:,.0f}")
                amount_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                amount_item.setForeground(QColor(230, 81, 0))
                self.table.setItem(row, 3, amount_item)

                # Delete icon
                del_item = QTableWidgetItem("❌")
                del_item.setTextAlignment(Qt.AlignCenter)
                del_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                self.table.setItem(row, 4, del_item)

                total += exp.amount

            self.total_label.setText(f"Total Expenses: Rs. {total:,.0f}")
            self.count_label.setText(f"Count: {len(expenses)}")

            # Store data for PDF
            self.report_data = expenses
            self.report_total = total

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load data: {str(e)}")
        finally:
            db.close()

    def generate_pdf_report(self):
        """Generate PDF expense report"""
        if not hasattr(self, 'report_data') or not self.report_data:
            QMessageBox.warning(self, "Warning", "No expenses to export!")
            return

        try:
            from reportlab.lib.pagesizes import A5
            from reportlab.lib import colors
            from reportlab.lib.units import mm
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_RIGHT
        except ImportError:
            QMessageBox.critical(self, "Error", "reportlab not installed. Run: pip install reportlab")
            return

        from_str = self.from_date.date().toString("dd-MM-yyyy")
        to_str = self.to_date.date().toString("dd-MM-yyyy")
        default_name = f"Expenses_{from_str}_to_{to_str}.pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF Report", default_name, "PDF Files (*.pdf)"
        )
        if not file_path:
            return

        try:
            import config_loader as config
            doc = SimpleDocTemplate(file_path, pagesize=A5,
                                    topMargin=15*mm, bottomMargin=15*mm,
                                    leftMargin=12*mm, rightMargin=12*mm)
            styles = getSampleStyleSheet()
            elements = []

            # Title
            title_style = ParagraphStyle('Title', parent=styles['Title'],
                                         fontSize=16, textColor=colors.HexColor('#1a237e'),
                                         spaceAfter=4*mm)
            elements.append(Paragraph(config.SHOP_NAME, title_style))

            subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
                                            fontSize=9, textColor=colors.gray,
                                            alignment=TA_CENTER, spaceAfter=2*mm)
            elements.append(Paragraph(config.SHOP_ADDRESS, subtitle_style))
            elements.append(Paragraph(f"Contact: {config.SHOP_MOBILE}", subtitle_style))

            # Report title
            report_style = ParagraphStyle('Report', parent=styles['Heading2'],
                                          fontSize=13, textColor=colors.HexColor('#e65100'),
                                          alignment=TA_CENTER, spaceAfter=3*mm)
            elements.append(Paragraph("💰 Expenses Report", report_style))

            date_style = ParagraphStyle('Date', parent=styles['Normal'],
                                        fontSize=9, alignment=TA_CENTER,
                                        textColor=colors.gray, spaceAfter=4*mm)
            elements.append(Paragraph(f"Period: {from_str} to {to_str}", date_style))
            elements.append(Paragraph(f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M')}", date_style))

            # Table
            table_data = [["#", "Date", "Description", "Amount"]]
            for i, exp in enumerate(self.report_data, 1):
                date_str = exp.date.strftime("%d-%m-%Y") if exp.date else ""
                table_data.append([
                    str(i),
                    date_str,
                    exp.description,
                    f"Rs. {exp.amount:,.0f}"
                ])

            # Total row
            table_data.append(["", "", "TOTAL", f"Rs. {self.report_total:,.0f}"])

            col_widths = [20*mm, 28*mm, 55*mm, 30*mm]
            table = Table(table_data, colWidths=col_widths, repeatRows=1)

            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e65100')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                ('ALIGN', (3, 0), (3, -1), 'RIGHT'),
                ('GRID', (0, 0), (-1, -2), 0.5, colors.gray),
                ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#fff8f0')]),
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#fff3e0')),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, -1), (-1, -1), 10),
                ('LINEABOVE', (0, -1), (-1, -1), 1.5, colors.HexColor('#e65100')),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))

            elements.append(table)
            doc.build(elements)

            QMessageBox.information(self, "Success", f"PDF Report saved!\n{file_path}")
            os.startfile(file_path)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate PDF: {str(e)}")
