"""
Admin Authentication - Password dialog for protected operations
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt


# Admin password - change this to your desired password
ADMIN_PASSWORD = "7star"


class AdminPasswordDialog(QDialog):
    """Dialog to verify admin password for protected operations"""

    def __init__(self, action_name="this action", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Admin Authentication Required")
        self.setFixedSize(350, 180)
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
        self.authenticated = False

        layout = QVBoxLayout()
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(15)

        # Warning icon and message
        title_label = QLabel("🔒 Admin Access Required")
        title_label.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #dc3545;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        msg_label = QLabel(f"Enter admin password to {action_name}:")
        msg_label.setFont(QFont("Segoe UI", 10))
        msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(msg_label)

        # Password input
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter admin password")
        self.password_input.setFixedHeight(35)
        self.password_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
                font-size: 13px;
            }
            QLineEdit:focus { border: 2px solid #dc3545; }
        """)
        self.password_input.returnPressed.connect(self.verify_password)
        layout.addWidget(self.password_input)

        # Buttons
        btn_layout = QHBoxLayout()

        btn_verify = QPushButton("Verify")
        btn_verify.setStyleSheet("background: #dc3545; font-weight: bold;")
        btn_verify.clicked.connect(self.verify_password)
        btn_layout.addWidget(btn_verify)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def verify_password(self):
        """Verify the entered password"""
        if self.password_input.text() == ADMIN_PASSWORD:
            self.authenticated = True
            self.accept()
        else:
            QMessageBox.warning(self, "Access Denied", "Incorrect password!")
            self.password_input.clear()
            self.password_input.setFocus()


def require_admin(action_name="perform this action", parent=None):
    """
    Helper function to check admin authentication.
    Returns True if authenticated, False otherwise.

    Usage:
        if require_admin("delete this bill", self):
            # perform the delete operation
    """
    dialog = AdminPasswordDialog(action_name, parent)
    dialog.exec()
    return dialog.authenticated
