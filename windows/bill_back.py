"""
Bill Back - Manage returned/refunded products
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QHeaderView, QMessageBox, QGroupBox, QFileDialog, QLineEdit,
    QSpinBox, QDoubleSpinBox, QComboBox, QFormLayout, QDateEdit
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt, QDate
from database.db import SessionLocal
from database.models import BillBack
from datetime import datetime
import os


class BillBackDialog(QDialog):
    """Dialog to manage bill back (warranty products)"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(" Warranty Products")
        self.setMinimumSize(1000, 600)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        # Title
        title = QLabel("Warranty Products")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #fd7e14;")
        layout.addWidget(title)

        # Add New Return Section
        add_group = QGroupBox("Add New Return")
        add_layout = QVBoxLayout()

        # Row 1: Product details
        row1 = QHBoxLayout()

        row1.addWidget(QLabel("Model:"))
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("Product model name")
        row1.addWidget(self.model_input)

        row1.addWidget(QLabel("Brand:"))
        self.brand_input = QLineEdit()
        self.brand_input.setPlaceholderText("Brand name")
        row1.addWidget(self.brand_input)

        row1.addWidget(QLabel("Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["New", "Branded", "Other", "Charger", "Storage.D"])
        row1.addWidget(self.type_combo)

        row1.addWidget(QLabel("Placement:"))
        self.placement_combo = QComboBox()
        self.placement_combo.addItems(["INT", "EXT", "Other"])
        row1.addWidget(self.placement_combo)

        add_layout.addLayout(row1)

        # Row 2: Quantity, Price, Date
        row2 = QHBoxLayout()

        row2.addWidget(QLabel("Qty:"))
        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 999)
        self.qty_input.setValue(1)
        self.qty_input.valueChanged.connect(self.update_total)
        row2.addWidget(self.qty_input)

        row2.addWidget(QLabel("Price:"))
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 999999)
        self.price_input.setPrefix("Rs. ")
        self.price_input.setDecimals(0)
        self.price_input.valueChanged.connect(self.update_total)
        row2.addWidget(self.price_input)

        row2.addWidget(QLabel("Total:"))
        self.total_label = QLabel("Rs. 0")
        self.total_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.total_label.setStyleSheet("color: #28a745;")
        row2.addWidget(self.total_label)

        row2.addWidget(QLabel("Return Date:"))
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        row2.addWidget(self.date_input)

        add_layout.addLayout(row2)

        # Row 3: Customer info and description
        row3 = QHBoxLayout()

        row3.addWidget(QLabel("Customer:"))
        self.customer_input = QLineEdit()
        self.customer_input.setPlaceholderText("Customer name")
        row3.addWidget(self.customer_input)

        row3.addWidget(QLabel("Phone:"))
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Phone number")
        row3.addWidget(self.phone_input)

        row3.addWidget(QLabel("Original Bill#:"))
        self.bill_ref_input = QLineEdit()
        self.bill_ref_input.setPlaceholderText("Optional")
        row3.addWidget(self.bill_ref_input)

        add_layout.addLayout(row3)

        # Row 4: Description and Add button
        row4 = QHBoxLayout()

        row4.addWidget(QLabel("Reason/Description:"))
        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("Reason for return (e.g., Defective, Wrong item, etc.)")
        self.desc_input.setMinimumWidth(300)
        row4.addWidget(self.desc_input)

        btn_add = QPushButton("Add Return")
        btn_add.setStyleSheet("background: #fd7e14; font-weight: bold;")
        btn_add.clicked.connect(self.add_return)
        row4.addWidget(btn_add)

        add_layout.addLayout(row4)

        add_group.setLayout(add_layout)
        layout.addWidget(add_group)

        # Summary
        summary_layout = QHBoxLayout()
        self.total_items_label = QLabel("Total Returns: 0")
        self.total_items_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        summary_layout.addWidget(self.total_items_label)

        self.total_value_label = QLabel("Total Value: Rs. 0")
        self.total_value_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.total_value_label.setStyleSheet("color: #dc3545;")
        summary_layout.addWidget(self.total_value_label)

        summary_layout.addStretch()
        layout.addLayout(summary_layout)

        # Returns Table
        self.table = QTableWidget()
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            "ID", "Model", "Brand", "Type", "Placement", "Qty", "Price", "Total",
            "Return Date", "Customer", "Phone", "Description"
        ])
        self.table.setColumnHidden(0, True)  # Hide ID
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setFont(QFont("Segoe UI", 10))
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)  # Enable Ctrl+Click multi-selection
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        # Action Buttons
        btn_layout = QHBoxLayout()

        btn_refresh = QPushButton("Refresh")
        btn_refresh.clicked.connect(self.load_data)
        btn_layout.addWidget(btn_refresh)

        btn_delete = QPushButton("Delete Selected")
        btn_delete.setStyleSheet("background: #dc3545; font-weight: bold;")
        btn_delete.clicked.connect(self.delete_return)
        btn_layout.addWidget(btn_delete)

        btn_layout.addStretch()

        btn_export = QPushButton("Export to PDF")
        btn_export.setStyleSheet("background: #28a745; font-weight: bold;")
        btn_export.clicked.connect(self.export_to_pdf)
        btn_layout.addWidget(btn_export)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)

        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_data()

    def update_total(self):
        """Update total label based on qty and price"""
        total = self.qty_input.value() * self.price_input.value()
        self.total_label.setText(f"Rs. {total:,.0f}")

    def clear_inputs(self):
        """Clear all input fields"""
        self.model_input.clear()
        self.brand_input.clear()
        self.type_combo.setCurrentIndex(0)
        self.placement_combo.setCurrentIndex(0)
        self.qty_input.setValue(1)
        self.price_input.setValue(0)
        self.date_input.setDate(QDate.currentDate())
        self.customer_input.clear()
        self.phone_input.clear()
        self.bill_ref_input.clear()
        self.desc_input.clear()
        self.total_label.setText("Rs. 0")

    def add_return(self):
        """Add new return to database"""
        model = self.model_input.text().strip()
        if not model:
            QMessageBox.warning(self, "Warning", "Please enter product model name!")
            self.model_input.setFocus()
            return

        db = SessionLocal()
        try:
            qty = self.qty_input.value()
            price = self.price_input.value()

            bill_back = BillBack(
                model=model,
                brand=self.brand_input.text().strip(),
                type=self.type_combo.currentText(),
                placement=self.placement_combo.currentText(),
                quantity=qty,
                price=price,
                total=qty * price,
                description=self.desc_input.text().strip(),
                return_date=self.date_input.date().toPython(),
                customer_name=self.customer_input.text().strip(),
                customer_phone=self.phone_input.text().strip(),
                original_bill_number=self.bill_ref_input.text().strip()
            )
            db.add(bill_back)
            db.commit()

            QMessageBox.information(self, "Success", "Return added successfully!")
            self.clear_inputs()
            self.load_data()

        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to add return: {str(e)}")
        finally:
            db.close()

    def load_data(self):
        """Load bill back data into table"""
        db = SessionLocal()

        returns = db.query(BillBack).order_by(BillBack.return_date.desc()).all()

        total_items = len(returns)
        total_value = 0

        self.table.setRowCount(total_items)

        for row_idx, item in enumerate(returns):
            total_value += item.total or 0

            self.table.setItem(row_idx, 0, QTableWidgetItem(str(item.id)))
            self.table.setItem(row_idx, 1, QTableWidgetItem(item.model or ''))
            self.table.setItem(row_idx, 2, QTableWidgetItem(item.brand or ''))
            self.table.setItem(row_idx, 3, QTableWidgetItem(item.type or 'New'))
            self.table.setItem(row_idx, 4, QTableWidgetItem(item.placement or 'INT'))

            qty_item = QTableWidgetItem(str(item.quantity))
            qty_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 5, qty_item)

            price_item = QTableWidgetItem(f"Rs. {item.price:,.0f}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 6, price_item)

            total_item = QTableWidgetItem(f"Rs. {item.total:,.0f}")
            total_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row_idx, 7, total_item)

            date_str = item.return_date.strftime("%d-%m-%Y") if item.return_date else ''
            self.table.setItem(row_idx, 8, QTableWidgetItem(date_str))

            self.table.setItem(row_idx, 9, QTableWidgetItem(item.customer_name or ''))
            self.table.setItem(row_idx, 10, QTableWidgetItem(item.customer_phone or ''))
            self.table.setItem(row_idx, 11, QTableWidgetItem(item.description or ''))

        # Update summary
        self.total_items_label.setText(f"Total Returns: {total_items}")
        self.total_value_label.setText(f"Total Value: Rs. {total_value:,.0f}")

        db.close()

    def get_selected_id(self):
        """Get selected return ID from table"""
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item:
            return int(item.text())
        return None

    def update_return(self):
        """Update selected return item"""
        return_id = self.get_selected_id()
        if not return_id:
            QMessageBox.warning(self, "Warning", "Please select an item to update.")
            return

        dialog = UpdateBillBackDialog(return_id, self)
        if dialog.exec():
            self.load_data()

    def delete_return(self):
        """Delete selected return item(s)"""
        # Get all selected rows
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Warning", "Please select item(s) to delete.")
            return

        # Get return IDs from selected rows
        return_ids = []
        for row in selected_rows:
            return_id_item = self.table.item(row.row(), 0)
            if return_id_item:
                return_ids.append(int(return_id_item.text()))

        if not return_ids:
            QMessageBox.warning(self, "Warning", "No valid items selected.")
            return

        # Confirmation message
        count = len(return_ids)
        if count == 1:
            confirm_msg = "Are you sure you want to delete this return record?\nThis action cannot be undone!"
        else:
            confirm_msg = f"Are you sure you want to delete {count} return records?\nThis action cannot be undone!"

        reply = QMessageBox.question(
            self, "Confirm Delete",
            confirm_msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            db = SessionLocal()
            deleted_count = 0
            failed_items = []

            try:
                for return_id in return_ids:
                    try:
                        item = db.query(BillBack).filter_by(id=return_id).first()
                        if item:
                            db.delete(item)
                            deleted_count += 1
                    except Exception as item_error:
                        failed_items.append(f"Return ID {return_id}: {str(item_error)}")

                db.commit()

                # Show result
                if deleted_count > 0:
                    success_msg = f"✓ Successfully deleted {deleted_count} return record(s)!"
                    if failed_items:
                        success_msg += f"\n\nFailed ({len(failed_items)}):\n" + "\n".join(failed_items)
                    QMessageBox.information(self, "Delete Complete", success_msg)
                else:
                    QMessageBox.warning(self, "Warning", "No records were deleted.")

                self.load_data()

            except Exception as e:
                db.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete records:\n{str(e)}")
            finally:
                db.close()

    def export_to_pdf(self):
        """Export warranty products report to PDF"""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A5, landscape
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch, mm
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        except ImportError:
            QMessageBox.critical(self, "Error", "reportlab not installed. Run: pip install reportlab")
            return

        # Ask for save location
        today = datetime.now().strftime("%Y-%m-%d")
        default_name = f"Warranty_Report_{today}.pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF Report", default_name, "PDF Files (*.pdf)"
        )

        if not file_path:
            return

        try:
            # Get data from database
            db = SessionLocal()
            returns = db.query(BillBack).order_by(BillBack.return_date.desc()).all()
            total_value = sum(r.total or 0 for r in returns)
            db.close()

            # Create PDF with A5 landscape orientation
            doc = SimpleDocTemplate(file_path, pagesize=landscape(A5),
                                    rightMargin=5*mm, leftMargin=5*mm,
                                    topMargin=5*mm, bottomMargin=5*mm)

            # Container for PDF elements
            elements = []

            # Styles
            styles = getSampleStyleSheet()
            
            # ==================== HEADER SECTION (Same as other bills) ====================
            import config_loader as config
            
            # Get base path for logo
            import sys
            if getattr(sys, 'frozen', False):
                base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
            else:
                base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            
            # Try multiple logo paths
            logo_path = os.path.join(base, "7star.png")
            if not os.path.exists(logo_path):
                logo_path = os.path.join(base, "icons", "logo.png")
            
            # Logo cell
            logo_cell = ''
            if os.path.exists(logo_path):
                try:
                    logo_cell = RLImage(logo_path, width=20*mm, height=20*mm)
                except:
                    pass
            
            # Shop name and details - centered
            header_text = Paragraph(
                f"<b><font size=11 color='#1a237e'>{config.SHOP_NAME}</font></b><br/>"
                f"<font size=7 color='#000000'>{config.SHOP_ADDRESS}</font><br/>"
                f"<font size=7 color='#000000'>MOB: {config.SHOP_MOBILE.replace(chr(10), '<br/>MOB: ')}</font>",
                ParagraphStyle('HeaderText', alignment=TA_CENTER, leading=11)
            )
            
            # Report title on right side
            report_title = Paragraph(
                "<b><font size=12 color='#fd7e14'><i>WARRANTY<br/>REPORT</i></font></b>",
                ParagraphStyle('ReportTitle', alignment=TA_RIGHT, leading=14)
            )
            
            header_data = [[logo_cell, header_text, report_title]]
            header_table = Table(header_data, colWidths=[18*mm, 150*mm, 35*mm])
            header_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'CENTER'),
                ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            elements.append(header_table)
            elements.append(Spacer(1, 5*mm))
            
            # ==================== SUMMARY & DATE ====================
            date_style = ParagraphStyle('DateStyle', fontSize=9, textColor=colors.HexColor('#666666'), alignment=TA_CENTER)
            summary_style = ParagraphStyle('Summary', fontSize=10, alignment=TA_LEFT)
            
            # Generated date
            date_text = f"Generated: {datetime.now().strftime('%d %B %Y at %H:%M')}"
            date_para = Paragraph(date_text, date_style)
            elements.append(date_para)
            elements.append(Spacer(1, 3*mm))

            # Summary
            summary_text = f"<b>Total Returns:</b> {len(returns)} | <b>Total Value:</b> Rs. {total_value:,.0f}"
            summary_para = Paragraph(summary_text, summary_style)
            elements.append(summary_para)
            elements.append(Spacer(1, 5*mm))

            # ==================== TABLE ====================
            # Style for wrapped text in cells
            cell_style = ParagraphStyle(
                'CellStyle',
                parent=styles['Normal'],
                fontSize=7,
                leading=9,
                alignment=TA_LEFT
            )
            cell_style_center = ParagraphStyle(
                'CellStyleCenter',
                parent=styles['Normal'],
                fontSize=7,
                leading=9,
                alignment=TA_CENTER
            )
            cell_style_right = ParagraphStyle(
                'CellStyleRight',
                parent=styles['Normal'],
                fontSize=7,
                leading=9,
                alignment=TA_RIGHT
            )

            # Table headers - Date column at end
            table_data = [
                ["Model", "Brand", "Type", "Plcmt", "Qty", "Price", "Total",
                 "Customer", "Phone", "Bill Ref", "Description", "Date"]
            ]

            for item in returns:
                date_str = item.return_date.strftime("%d-%m-%Y") if item.return_date else ''
                
                # Wrap all columns with Paragraph for text wrapping
                row = [
                    Paragraph(item.model or '', cell_style),
                    Paragraph(item.brand or '', cell_style),
                    Paragraph(item.type or 'New', cell_style_center),
                    Paragraph(item.placement or 'INT', cell_style_center),
                    Paragraph(str(item.quantity), cell_style_center),
                    Paragraph(f"Rs. {item.price:,.0f}", cell_style_right),
                    Paragraph(f"Rs. {item.total:,.0f}", cell_style_right),
                    Paragraph(item.customer_name or '', cell_style),
                    Paragraph(item.customer_phone or '', cell_style),
                    Paragraph(item.original_bill_number or '', cell_style),
                    Paragraph(item.description or '', cell_style),
                    Paragraph(date_str, cell_style_center)
                ]
                table_data.append(row)

            # Create table with adjusted column widths for A5 landscape - Date at end
            table = Table(table_data, colWidths=[
                25*mm, 15*mm, 12*mm, 10*mm, 10*mm, 18*mm, 18*mm,
                22*mm, 22*mm, 15*mm, 20*mm, 18*mm
            ])

            # Table style
            table.setStyle(TableStyle([
                # Header row
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#fd7e14')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('TOPPADDING', (0, 0), (-1, 0), 6),

                # Data rows
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 1), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ]))

            elements.append(table)

            # Build PDF
            doc.build(elements)

            QMessageBox.information(self, "Success", f"PDF report exported successfully!\n{file_path}")

            # Open the file
            os.startfile(file_path)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export PDF: {str(e)}")


class UpdateBillBackDialog(QDialog):
    """Dialog to update a bill back record"""

    def __init__(self, return_id, parent=None):
        super().__init__(parent)
        self.return_id = return_id
        self.setWindowTitle("Update Return")
        self.setMinimumSize(550, 500)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Load existing data
        db = SessionLocal()
        self.item = db.query(BillBack).filter_by(id=return_id).first()

        if not self.item:
            QMessageBox.warning(self, "Error", "Record not found!")
            db.close()
            return

        # Store values before closing db
        model_val = self.item.model or ""
        brand_val = self.item.brand or ""
        type_val = self.item.type or "New"
        placement_val = self.item.placement or "INT"
        qty_val = self.item.quantity or 1
        price_val = self.item.price or 0
        return_date_val = self.item.return_date
        customer_val = self.item.customer_name or ""
        phone_val = self.item.customer_phone or ""
        bill_ref_val = self.item.original_bill_number or ""
        desc_val = self.item.description or ""

        db.close()

        # Title
        title = QLabel("Update Return Record")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setStyleSheet("color: #fd7e14; padding-bottom: 10px;")
        main_layout.addWidget(title)

        # Form Layout for better alignment
        form_layout = QFormLayout()
        form_layout.setSpacing(12)
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.model_input = QLineEdit()
        self.model_input.setText(model_val)
        self.model_input.setMinimumWidth(280)
        form_layout.addRow("Model:", self.model_input)

        self.brand_input = QLineEdit()
        self.brand_input.setText(brand_val)
        self.brand_input.setMinimumWidth(280)
        form_layout.addRow("Brand:", self.brand_input)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["New", "Branded", "Other", "Charger", "Storage.D"])
        if type_val in ["New", "Branded", "Other", "Charger", "Storage.D"]:
            self.type_combo.setCurrentText(type_val)
        self.type_combo.setMinimumWidth(280)
        form_layout.addRow("Type:", self.type_combo)

        self.placement_combo = QComboBox()
        self.placement_combo.addItems(["INT", "EXT", "Other"])
        if placement_val in ["INT", "EXT", "Other"]:
            self.placement_combo.setCurrentText(placement_val)
        self.placement_combo.setMinimumWidth(280)
        form_layout.addRow("Placement:", self.placement_combo)

        self.qty_input = QSpinBox()
        self.qty_input.setRange(1, 999)
        self.qty_input.setValue(qty_val)
        self.qty_input.setMinimumWidth(280)
        form_layout.addRow("Quantity:", self.qty_input)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 999999)
        self.price_input.setPrefix("Rs. ")
        self.price_input.setDecimals(0)
        self.price_input.setValue(price_val)
        self.price_input.setMinimumWidth(280)
        form_layout.addRow("Price:", self.price_input)

        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        if return_date_val:
            self.date_input.setDate(QDate(return_date_val.year,
                                          return_date_val.month,
                                          return_date_val.day))
        self.date_input.setMinimumWidth(280)
        form_layout.addRow("Return Date:", self.date_input)

        self.customer_input = QLineEdit()
        self.customer_input.setText(customer_val)
        self.customer_input.setMinimumWidth(280)
        form_layout.addRow("Customer:", self.customer_input)

        self.phone_input = QLineEdit()
        self.phone_input.setText(phone_val)
        self.phone_input.setMinimumWidth(280)
        form_layout.addRow("Phone:", self.phone_input)

        self.bill_ref_input = QLineEdit()
        self.bill_ref_input.setText(bill_ref_val)
        self.bill_ref_input.setMinimumWidth(280)
        form_layout.addRow("Bill Ref:", self.bill_ref_input)

        self.desc_input = QLineEdit()
        self.desc_input.setText(desc_val)
        self.desc_input.setMinimumWidth(280)
        form_layout.addRow("Description:", self.desc_input)

        main_layout.addLayout(form_layout)
        main_layout.addStretch()

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_save = QPushButton("💾 Save Changes")
        btn_save.setStyleSheet("background: #28a745; font-weight: bold; padding: 8px 20px;")
        btn_save.clicked.connect(self.save_changes)
        btn_cancel = QPushButton("❌ Cancel")
        btn_cancel.setStyleSheet("padding: 8px 20px;")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        main_layout.addLayout(btn_layout)

        self.setLayout(main_layout)

    def save_changes(self):
        """Save changes to database"""
        model = self.model_input.text().strip()
        if not model:
            QMessageBox.warning(self, "Error", "Model name is required!")
            return

        db = SessionLocal()
        try:
            item = db.query(BillBack).filter_by(id=self.return_id).first()
            if item:
                qty = self.qty_input.value()
                price = self.price_input.value()

                item.model = model
                item.brand = self.brand_input.text().strip()
                item.type = self.type_combo.currentText()
                item.placement = self.placement_combo.currentText()
                item.quantity = qty
                item.price = price
                item.total = qty * price
                item.return_date = self.date_input.date().toPython()
                item.customer_name = self.customer_input.text().strip()
                item.customer_phone = self.phone_input.text().strip()
                item.original_bill_number = self.bill_ref_input.text().strip()
                item.description = self.desc_input.text().strip()

                db.commit()
                QMessageBox.information(self, "Success", "Return updated successfully!")
                self.accept()

        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Error", f"Failed to update: {str(e)}")
        finally:
            db.close()
