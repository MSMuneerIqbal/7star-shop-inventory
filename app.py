from PySide6.QtWidgets import QApplication, QLabel, QDialog, QVBoxLayout, QLineEdit, QPushButton, QHBoxLayout, QMessageBox
from PySide6.QtGui import QPalette, QColor, QFont, QIcon, QPixmap
from PySide6.QtCore import Qt, QTimer
import os
import sys
from database.db import engine, Base, SessionLocal, run_migrations
from windows.main_window import MainWindow


class LoginDialog(QDialog):
    """Login dialog for authentication"""
    def __init__(self):
        super().__init__()
        import config_loader as config
        self.setWindowTitle(f"{config.SHOP_NAME} - Login")
        self.setFixedSize(400, 500)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setFixedHeight(80)
        try:
            logo_path = self.resource_path(os.path.join("icons", "logo.png"))
            if os.path.exists(logo_path):
                pixmap = QPixmap(logo_path)
                logo_label.setPixmap(pixmap.scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except Exception:
            pass
        layout.addWidget(logo_label)
        
        # Title
        title_label = QLabel(config.SHOP_NAME)
        title_label.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title_label.setStyleSheet("color: #1a237e;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Subtitle
        subtitle_label = QLabel("Please login to continue")
        subtitle_label.setFont(QFont("Segoe UI", 10))
        subtitle_label.setStyleSheet("color: #666666;")
        subtitle_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle_label)
        
        layout.addSpacing(15)
        
        # Username
        layout.addWidget(QLabel("Username:"))
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        self.username_input.setFixedHeight(40)
        self.username_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
                font-size: 13px;
            }
            QLineEdit:focus { border: 2px solid #1a237e; }
        """)
        layout.addWidget(self.username_input)
        
        # Password
        layout.addWidget(QLabel("Password:"))
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setFixedHeight(40)
        self.password_input.setStyleSheet("""
            QLineEdit {
                padding: 8px;
                border: 2px solid #ccc;
                border-radius: 5px;
                font-size: 13px;
            }
            QLineEdit:focus { border: 2px solid #1a237e; }
        """)
        self.password_input.returnPressed.connect(self.try_login)
        layout.addWidget(self.password_input)
        
        layout.addSpacing(15)
        
        # Login Button
        login_btn = QPushButton("🔐 Login")
        login_btn.setFont(QFont("Segoe UI", 12, QFont.Bold))
        login_btn.setFixedHeight(45)
        login_btn.setStyleSheet("""
            QPushButton {
                background: #1a237e;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover { background: #283593; }
        """)
        login_btn.clicked.connect(self.try_login)
        layout.addWidget(login_btn)
        
        self.setLayout(layout)
        self.setStyleSheet("QDialog { background-color: #f5f5f5; }")
        self.authenticated = False
    
    def resource_path(self, relative_path):
        if getattr(sys, 'frozen', False):
            base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
        else:
            base = os.path.abspath(os.path.dirname(__file__))
        return os.path.join(base, relative_path)
    
    def try_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        
        # Hardcoded credentials
        if username == "admin" and password == "7star":
            self.authenticated = True
            self.accept()
        else:
            QMessageBox.warning(self, "Login Failed", "Invalid username or password.")
            self.password_input.clear()
            self.password_input.setFocus()


def initialize_database():
    """Initialize database tables"""
    Base.metadata.create_all(engine)
    run_migrations()  # Add new columns to existing tables


# Initialize database
initialize_database()

# Windows taskbar icon fix
try:
    if sys.platform.startswith("win"):
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.sevenstar.batteryshop")
except Exception:
    pass

# Create application
app = QApplication(sys.argv)
app.setStyle("Fusion")
app.setFont(QFont("Segoe UI", 10))

# Light theme
app.setStyleSheet("""
    QWidget { font-family: 'Segoe UI'; color: #111; }
    QPushButton { font-size: 12px; padding: 8px 12px; border-radius: 5px; background: #0B66D1; color: white; }
    QPushButton:hover { background: #0954a8; }
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox { background: #fff; color: #111; padding: 6px; border: 1px solid #ccc; border-radius: 4px; }
    QTableWidget { background: #fff; color: #111; gridline-color: #e6e6e6; }
    QHeaderView::section { background: #eaf4ff; color: #0B66D1; padding: 6px; font-weight: 600; }
    QTableWidget::item:selected { background: #BFDFFA; color: #111; }
""")

# Set palette
palette = QPalette()
palette.setColor(QPalette.Window, QColor(250, 250, 250))
palette.setColor(QPalette.WindowText, Qt.black)
palette.setColor(QPalette.Base, QColor(255, 255, 255))
palette.setColor(QPalette.Text, Qt.black)
palette.setColor(QPalette.Button, QColor(240, 240, 240))
palette.setColor(QPalette.ButtonText, Qt.black)
palette.setColor(QPalette.Highlight, QColor(180, 210, 240))
palette.setColor(QPalette.HighlightedText, Qt.black)
app.setPalette(palette)

# Set app icon
try:
    def resource_path(relative_path):
        if getattr(sys, 'frozen', False):
            base = getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable)
        else:
            base = os.path.abspath(os.path.dirname(__file__))
        return os.path.join(base, relative_path)
    
    icon_path = resource_path(os.path.join("icons", "7star.ico"))
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
except Exception:
    pass

# Show login (disabled for development)
# login_dialog = LoginDialog()
# if login_dialog.exec() != QDialog.Accepted or not login_dialog.authenticated:
#     sys.exit(0)

# Show main window
win = MainWindow()
win.show()

sys.exit(app.exec())
