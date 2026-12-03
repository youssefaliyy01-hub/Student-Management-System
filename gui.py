import csv
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from database import Database
from student import Student


class StudentManagementApp:
    BG = "#EAF5FC"
    BLUE = "#4299ED"
    GREEN = "#24C78B"
    TEXT = "#334155"

    def __init__(self, root):
        self.root = root
        self.root.title("Student Management System")
        self.root.geometry("1100x680")
        self.root.minsize(900, 600)
        self.root.configure(bg=self.BG)
        self.db = Database()
        self.db.create_table()
        self.current_username = None
        self.show_auth_screen()

    def clear_root(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_auth_screen(self):
        self.clear_root()
        first_run = not self.db.has_users()
        panel = tk.Frame(self.root, bg="#FFFFFF", padx=42, pady=34)
        panel.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            panel,
            text="STUDY WITH ME",
            font=("Arial", 19, "bold"),
            bg="#FFFFFF",
            fg=self.BLUE,
        ).pack(pady=(0, 8))
        tk.Label(
            panel,
            text="Create your administrator account" if first_run else "Sign in to continue",
            font=("Arial", 12),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(pady=(0, 20))

        self.auth_entries = {}
        fields = [("Username", False), ("Password", True)]
        if first_run:
            fields.append(("Confirm password", True))
        for label, is_password in fields:
            tk.Label(
                panel,
                text=label,
                font=("Arial", 10, "bold"),
                bg="#FFFFFF",
                fg=self.TEXT,
            ).pack(anchor="w", pady=(8, 4))
            entry = tk.Entry(
                panel,
                font=("Arial", 11),
                width=34,
                relief="solid",
                bd=1,
                show="*" if is_password else "",
            )
            entry.pack(ipady=8)
            self.auth_entries[label] = entry

        button_text = "Create administrator" if first_run else "Log in"
        tk.Button(
            panel,
            text=button_text,
            font=("Arial", 11, "bold"),
            bg=self.BLUE,
            fg="#FFFFFF",
            activebackground="#3182CE",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=24,
            pady=10,
            command=self.submit_auth,
        ).pack(fill="x", pady=(24, 0))
        self.auth_entries["Username"].focus_set()
        self.root.bind("<Return>", self.submit_auth)

    def submit_auth(self, event=None):
        username = self.auth_entries["Username"].get().strip()
        password = self.auth_entries["Password"].get()
        if not username or not password:
            messagebox.showwarning("Missing information", "Enter your username and password.")
            return

        if not self.db.has_users():
            confirm = self.auth_entries["Confirm password"].get()
            if len(username) < 3:
                messagebox.showwarning("Invalid username", "Username must be at least 3 characters.")
                return
            if len(password) < 8:
                messagebox.showwarning("Weak password", "Use a password with at least 8 characters.")
                return
            if password != confirm:
                messagebox.showwarning("Password mismatch", "The passwords do not match.")
                return
            try:
                self.db.create_user(username, password)
            except sqlite3.IntegrityError:
                messagebox.showerror("Account error", "That username is already in use.")
                return
            self.current_username = username
            self.root.unbind("<Return>")
            self.show_application()
            return

        if not self.db.authenticate(username, password):
            messagebox.showerror("Sign-in failed", "The username or password is incorrect.")
            return
        self.current_username = username
        self.root.unbind("<Return>")
        self.show_application()

    def show_application(self):
        self.clear_root()
        self.sidebar = tk.Frame(self.root, bg="#FFFFFF", width=205)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.main_area = tk.Frame(self.root, bg=self.BG)
        self.main_area.pack(side="right", fill="both", expand=True)

        tk.Label(
            self.sidebar,
            text="STUDY WITH ME",
            font=("Arial", 14, "bold"),
            bg="#FFFFFF",
            fg=self.BLUE,
        ).pack(pady=(28, 32))
        self.nav_buttons = {}
        for page in ("Dashboard", "Students", "Departments", "Reports", "Settings"):
            button = tk.Button(
                self.sidebar,
                text=f"   {page}",
                font=("Arial", 11),
                bg="#FFFFFF",
                fg="#475569",
                activebackground="#EAF5FC",
                activeforeground=self.BLUE,
                anchor="w",
                padx=16,
                pady=13,
                relief="flat",
                command=lambda selected=page: self.show_page(selected),
            )
            button.pack(fill="x", padx=8, pady=2)
            self.nav_buttons[page] = button

        self.topbar = tk.Frame(self.main_area, bg="#FFFFFF", height=64)
        self.topbar.pack(fill="x", padx=16, pady=(16, 8))
        self.topbar.pack_propagate(False)
        self.page_title = tk.Label(
            self.topbar,
            text="Dashboard",
            font=("Arial", 16, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        )
        self.page_title.pack(side="left", padx=18)
        tk.Label(
            self.topbar,
            text=f"Admin: {self.current_username}",
            font=("Arial", 10, "bold"),
            bg="#FFFFFF",
            fg="#64748B",
        ).pack(side="right", padx=(8, 18))
        tk.Button(
            self.topbar,
            text="Log out",
            font=("Arial", 9, "bold"),
            bg="#F1F5F9",
            fg="#475569",
            relief="flat",
            padx=12,
            pady=6,
            command=self.logout,
        ).pack(side="right")

        self.content = tk.Frame(self.main_area, bg=self.BG)
        self.content.pack(fill="both", expand=True, padx=16, pady=(4, 16))
        self.show_page("Dashboard")

    def show_page(self, page):
        self.current_page = page
        self.page_title.config(text=page)
        for name, button in self.nav_buttons.items():
            button.config(
                bg="#EAF5FC" if name == page else "#FFFFFF",
                fg=self.BLUE if name == page else "#475569",
            )
        for widget in self.content.winfo_children():
            widget.destroy()
        renderers = {
            "Dashboard": self.build_dashboard,
            "Students": self.build_students_page,
            "Departments": self.build_departments_page,
            "Reports": self.build_reports_page,
            "Settings": self.build_settings_page,
        }
        renderers[page]()

    def create_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=color, height=105)
        card.pack(side="left", fill="x", expand=True, padx=6)
        card.pack_propagate(False)
        tk.Label(
            card, text=str(value), font=("Arial", 22, "bold"), bg=color, fg="#FFFFFF"
        ).pack(pady=(17, 4))
        tk.Label(
            card, text=title, font=("Arial", 10, "bold"), bg=color, fg="#FFFFFF"
        ).pack()

    def build_dashboard(self):
        students = self.db.get_all_students()
        departments = self.db.get_departments()
        levels = {student[4] for student in students}
        contacts = sum(1 for student in students if student[5] or student[6])
        cards = tk.Frame(self.content, bg=self.BG)
        cards.pack(fill="x", pady=(4, 14))
        for title, value, color in (
            ("Total Students", len(students), self.GREEN),
            ("Departments", len(departments), self.BLUE),
            ("Academic Levels", len(levels), "#9275E8"),
            ("Contact Details", contacts, "#F5B642"),
        ):
            self.create_card(cards, title, value, color)

        charts = tk.Frame(self.content, bg=self.BG)
        charts.pack(fill="both", expand=True)
        self.create_pie_chart_panel(
            charts, "Students by Department", self.db.get_report_counts("department")
        )
        self.create_pie_chart_panel(
            charts, "Students by Academic Level", self.db.get_report_counts("level")
        )
        note = tk.Label(
            self.content,
            text="Use the menu to manage students, departments, reports, and account settings.",
            font=("Arial", 10),
            bg=self.BG,
            fg="#64748B",
        )
        note.pack(anchor="w", pady=(8, 0))

    def create_pie_chart_panel(self, parent, title, rows):
        panel = tk.Frame(parent, bg="#FFFFFF")
        panel.pack(side="left", fill="both", expand=True, padx=6)
        tk.Label(
            panel, text=title, font=("Arial", 13, "bold"), bg="#FFFFFF", fg=self.TEXT
        ).pack(anchor="w", padx=16, pady=16)
        chart_body = tk.Frame(panel, bg="#FFFFFF")
        chart_body.pack(fill="both", expand=True, padx=8, pady=(0, 12))
        canvas = tk.Canvas(
            chart_body,
            width=220,
            height=220,
            bg="#FFFFFF",
            highlightthickness=0,
        )
        canvas.pack(side="left", padx=(4, 8), pady=4)
        legend = tk.Frame(chart_body, bg="#FFFFFF")
        legend.pack(side="left", fill="both", expand=True, padx=(4, 10))
        chart_colors = ("#4299ED", "#24C78B", "#9275E8", "#F5B642", "#D98BEA", "#F56565")
        rows = [(label, count) for label, count in rows if count > 0]
        total = sum(count for _, count in rows)
        if not total:
            canvas.create_text(
                110, 110, text="No data yet", fill="#64748B", font=("Arial", 11)
            )
            tk.Label(
                legend,
                text="No data available yet.",
                font=("Arial", 10),
                bg="#FFFFFF",
                fg="#64748B",
                wraplength=150,
            ).pack(anchor="w", pady=12)
            return
        start_angle = 0
        for index, (label, count) in enumerate(rows):
            extent = count / total * 360
            color = chart_colors[index % len(chart_colors)]
            canvas.create_arc(
                12,
                12,
                208,
                208,
                start=start_angle,
                extent=extent,
                fill=color,
                outline="#FFFFFF",
                width=2,
            )
            start_angle += extent
            line = tk.Frame(legend, bg="#FFFFFF")
            line.pack(fill="x", pady=5)
            tk.Label(
                line, bg=color, width=2, height=1
            ).pack(side="left", padx=(0, 7))
            tk.Label(
                line,
                text=f"{label}  ({count}, {count / total:.0%})",
                anchor="w",
                bg="#FFFFFF",
                fg=self.TEXT,
                font=("Arial", 9),
                wraplength=170,
                justify="left",
            ).pack(side="left", fill="x", expand=True)

    def build_students_page(self):
        toolbar = tk.Frame(self.content, bg="#FFFFFF")
        toolbar.pack(fill="x", pady=(0, 10))
        tk.Label(
            toolbar,
            text="Search students",
            bg="#FFFFFF",
            fg="#64748B",
            font=("Arial", 10),
        ).pack(side="left", padx=(14, 8), pady=12)
        self.student_search = tk.Entry(toolbar, font=("Arial", 10), width=26, relief="solid", bd=1)
        self.student_search.pack(side="left", ipady=5, pady=8)
        self.student_search.bind("<KeyRelease>", self.search_students)
        actions = tk.Frame(toolbar, bg="#FFFFFF")
        actions.pack(side="right", padx=10, pady=8)
        for text, color, command in (
            ("Add Student", self.GREEN, self.open_add_student_window),
            ("Edit", self.BLUE, self.open_update_student_window),
            ("Delete", "#E53E3E", self.delete_student),
        ):
            tk.Button(
                actions,
                text=text,
                font=("Arial", 9, "bold"),
                bg=color,
                fg="#FFFFFF",
                relief="flat",
                padx=12,
                pady=7,
                command=command,
            ).pack(side="left", padx=3)

        table_panel = tk.Frame(self.content, bg="#FFFFFF")
        table_panel.pack(fill="both", expand=True)
        tk.Label(
            table_panel,
            text="Student List",
            font=("Arial", 13, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(anchor="w", padx=15, pady=12)
        columns = ("ID", "Student Code", "Name", "Department", "Level", "Email", "Phone")
        self.students_tree = ttk.Treeview(
            table_panel, columns=columns, show="headings", height=14
        )
        for column in columns:
            self.students_tree.heading(column, text=column)
            self.students_tree.column(column, width=120, anchor="center")
        y_scroll = ttk.Scrollbar(table_panel, orient="vertical", command=self.students_tree.yview)
        x_scroll = ttk.Scrollbar(table_panel, orient="horizontal", command=self.students_tree.xview)
        self.students_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.students_tree.pack(fill="both", expand=True, padx=(12, 0), pady=(0, 0))
        y_scroll.place(relx=0.985, rely=0.18, relheight=0.76, anchor="ne")
        x_scroll.pack(fill="x", padx=12, pady=(0, 10))
        self.refresh_students_table()

    def refresh_students_table(self, rows=None):
        if not hasattr(self, "students_tree") or not self.students_tree.winfo_exists():
            return
        for item in self.students_tree.get_children():
            self.students_tree.delete(item)
        for student in self.db.get_all_students() if rows is None else rows:
            self.students_tree.insert("", "end", values=student)

    def search_students(self, event=None):
        keyword = self.student_search.get().strip()
        rows = self.db.search_student(keyword) if keyword else self.db.get_all_students()
        self.refresh_students_table(rows)

    def open_add_student_window(self):
        self.open_student_form()

    def open_update_student_window(self):
        selected = self.students_tree.selection()
        if not selected:
            messagebox.showwarning("No selection", "Select a student to edit.")
            return
        values = self.students_tree.item(selected[0], "values")
        self.open_student_form(values)

    def open_student_form(self, student_data=None):
        is_edit = student_data is not None
        window = tk.Toplevel(self.root)
        window.title("Edit Student" if is_edit else "Add Student")
        window.geometry("410x520")
        window.configure(bg="#FFFFFF")
        window.transient(self.root)
        window.grab_set()
        tk.Label(
            window,
            text="Edit Student" if is_edit else "Add New Student",
            font=("Arial", 17, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(pady=(18, 12))

        fields = ("Student Code", "Name", "Department", "Level", "Email", "Phone")
        entries = {}
        department_names = [name for name, _ in self.db.get_departments()]
        for index, field in enumerate(fields, start=1):
            tk.Label(
                window,
                text=field,
                font=("Arial", 10, "bold"),
                bg="#FFFFFF",
                fg=self.TEXT,
            ).pack(anchor="w", padx=30, pady=(5, 2))
            if field == "Department":
                entry = ttk.Combobox(window, values=department_names, font=("Arial", 10))
            else:
                entry = tk.Entry(window, font=("Arial", 10), width=35)
            entry.pack(padx=30, pady=2, ipady=4)
            if is_edit:
                entry.insert(0, student_data[index])
                if field == "Student Code":
                    entry.configure(state="readonly")
            entries[field] = entry

        def save():
            values = {field: entries[field].get().strip() for field in fields}
            if any(not values[field] for field in ("Student Code", "Name", "Department", "Level")):
                messagebox.showwarning(
                    "Missing data", "Student code, name, department, and level are required."
                )
                return
            student = Student(
                student_code=values["Student Code"],
                name=values["Name"],
                department=values["Department"],
                level=values["Level"],
                email=values["Email"],
                phone=values["Phone"],
            )
            try:
                if is_edit:
                    self.db.update_student(student)
                else:
                    self.db.add_student(student)
            except sqlite3.IntegrityError:
                messagebox.showerror(
                    "Student code already exists",
                    "Choose a unique student code and try again.",
                )
                return
            window.destroy()
            self.refresh_students_table()

        tk.Button(
            window,
            text="Save Changes" if is_edit else "Save Student",
            font=("Arial", 10, "bold"),
            bg=self.GREEN,
            fg="#FFFFFF",
            relief="flat",
            padx=18,
            pady=9,
            command=save,
        ).pack(pady=18)

    def delete_student(self):
        selected = self.students_tree.selection()
        if not selected:
            messagebox.showwarning("No selection", "Select a student to delete.")
            return
        values = self.students_tree.item(selected[0], "values")
        if not messagebox.askyesno("Confirm deletion", f"Delete {values[2]}?"):
            return
        self.db.delete_student(values[1])
        self.refresh_students_table()

    def build_departments_page(self):
        toolbar = tk.Frame(self.content, bg="#FFFFFF")
        toolbar.pack(fill="x", pady=(0, 10))
        tk.Label(
            toolbar,
            text="Manage academic departments",
            font=("Arial", 11, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(side="left", padx=15, pady=14)
        for text, color, command in (
            ("Add Department", self.GREEN, self.add_department),
            ("Rename", self.BLUE, self.rename_department),
            ("Delete", "#E53E3E", self.delete_department),
        ):
            tk.Button(
                toolbar,
                text=text,
                font=("Arial", 9, "bold"),
                bg=color,
                fg="#FFFFFF",
                relief="flat",
                padx=12,
                pady=7,
                command=command,
            ).pack(side="right", padx=5, pady=7)
        panel = tk.Frame(self.content, bg="#FFFFFF")
        panel.pack(fill="both", expand=True)
        tk.Label(
            panel,
            text="Departments and enrolled students",
            font=("Arial", 13, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(anchor="w", padx=15, pady=12)
        self.departments_tree = ttk.Treeview(
            panel, columns=("Department", "Students"), show="headings", height=14
        )
        self.departments_tree.heading("Department", text="Department")
        self.departments_tree.heading("Students", text="Students")
        self.departments_tree.column("Department", width=350, anchor="w")
        self.departments_tree.column("Students", width=150, anchor="center")
        self.departments_tree.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        self.refresh_departments_table()

    def refresh_departments_table(self):
        for item in self.departments_tree.get_children():
            self.departments_tree.delete(item)
        for department in self.db.get_departments():
            self.departments_tree.insert("", "end", values=department)

    def selected_department(self):
        selected = self.departments_tree.selection()
        if not selected:
            messagebox.showwarning("No selection", "Select a department first.")
            return None
        return self.departments_tree.item(selected[0], "values")[0]

    def add_department(self):
        name = self.ask_department_name("Add Department", "Department name:")
        if name is None:
            return
        try:
            self.db.add_department(name)
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate department", "That department already exists.")
            return
        self.refresh_departments_table()

    def rename_department(self):
        old_name = self.selected_department()
        if old_name is None:
            return
        new_name = self.ask_department_name("Rename Department", "New department name:")
        if new_name is None:
            return
        if new_name.casefold() == old_name.casefold():
            return
        try:
            self.db.rename_department(old_name, new_name)
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate department", "That department already exists.")
            return
        self.refresh_departments_table()

    def delete_department(self):
        name = self.selected_department()
        if name is None:
            return
        if not messagebox.askyesno("Confirm deletion", f"Delete department '{name}'?"):
            return
        try:
            self.db.delete_department(name)
        except ValueError as error:
            messagebox.showwarning("Department in use", str(error))
            return
        self.refresh_departments_table()

    def ask_department_name(self, title, prompt):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry("360x170")
        window.configure(bg="#FFFFFF")
        window.transient(self.root)
        window.grab_set()
        result = {"name": None}
        tk.Label(
            window, text=prompt, font=("Arial", 11), bg="#FFFFFF", fg=self.TEXT
        ).pack(anchor="w", padx=24, pady=(22, 8))
        entry = tk.Entry(window, font=("Arial", 11), width=32)
        entry.pack(padx=24, ipady=6)

        def submit():
            name = entry.get().strip()
            if not name:
                messagebox.showwarning("Missing name", "Enter a department name.")
                return
            result["name"] = name
            window.destroy()

        tk.Button(
            window,
            text="Save",
            font=("Arial", 10, "bold"),
            bg=self.BLUE,
            fg="#FFFFFF",
            relief="flat",
            padx=18,
            pady=7,
            command=submit,
        ).pack(pady=14)
        entry.focus_set()
        self.root.wait_window(window)
        return result["name"]

    def build_reports_page(self):
        students = self.db.get_all_students()
        cards = tk.Frame(self.content, bg=self.BG)
        cards.pack(fill="x", pady=(4, 14))
        for title, value, color in (
            ("Total Students", len(students), self.GREEN),
            ("Departments", len(self.db.get_departments()), self.BLUE),
            ("Academic Levels", len({student[4] for student in students}), "#9275E8"),
        ):
            self.create_card(cards, title, value, color)
        toolbar = tk.Frame(self.content, bg="#FFFFFF")
        toolbar.pack(fill="x")
        tk.Label(
            toolbar,
            text="Enrollment summary",
            font=("Arial", 13, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(side="left", padx=15, pady=13)
        tk.Button(
            toolbar,
            text="Export students to CSV",
            font=("Arial", 9, "bold"),
            bg=self.BLUE,
            fg="#FFFFFF",
            relief="flat",
            padx=12,
            pady=7,
            command=self.export_students,
        ).pack(side="right", padx=12, pady=7)
        self.report_tree = ttk.Treeview(
            self.content,
            columns=("Category", "Students"),
            show="headings",
            height=12,
        )
        self.report_tree.heading("Category", text="Department / Level")
        self.report_tree.heading("Students", text="Student Count")
        self.report_tree.column("Category", width=350, anchor="w")
        self.report_tree.column("Students", width=150, anchor="center")
        self.report_tree.pack(fill="both", expand=True, pady=(0, 10))
        for kind, title in (("department", "Department"), ("level", "Level")):
            for name, count in self.db.get_report_counts(kind):
                self.report_tree.insert("", "end", values=(f"{title}: {name}", count))

    def export_students(self):
        path = filedialog.asksaveasfilename(
            title="Export student report",
            defaultextension=".csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
            initialfile="students_report.csv",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(
                    ("ID", "Student Code", "Name", "Department", "Level", "Email", "Phone")
                )
                writer.writerows(self.db.get_all_students())
        except OSError as error:
            messagebox.showerror("Export failed", f"Could not save the report:\n{error}")
            return
        messagebox.showinfo("Export complete", "The student report was exported successfully.")

    def build_settings_page(self):
        panel = tk.Frame(self.content, bg="#FFFFFF", padx=24, pady=22)
        panel.pack(fill="x", anchor="n")
        tk.Label(
            panel,
            text="Account settings",
            font=("Arial", 14, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(anchor="w")
        tk.Label(
            panel,
            text=f"Signed in as {self.current_username}",
            font=("Arial", 10),
            bg="#FFFFFF",
            fg="#64748B",
        ).pack(anchor="w", pady=(5, 18))
        tk.Label(
            panel,
            text="Change password",
            font=("Arial", 12, "bold"),
            bg="#FFFFFF",
            fg=self.TEXT,
        ).pack(anchor="w", pady=(0, 6))
        self.password_entries = {}
        for label in ("Current password", "New password", "Confirm new password"):
            tk.Label(
                panel, text=label, font=("Arial", 10), bg="#FFFFFF", fg=self.TEXT
            ).pack(anchor="w", pady=(8, 3))
            entry = tk.Entry(panel, show="*", font=("Arial", 10), width=35)
            entry.pack(anchor="w", ipady=5)
            self.password_entries[label] = entry
        tk.Button(
            panel,
            text="Update password",
            font=("Arial", 10, "bold"),
            bg=self.BLUE,
            fg="#FFFFFF",
            relief="flat",
            padx=16,
            pady=8,
            command=self.update_password,
        ).pack(anchor="w", pady=(18, 0))

    def update_password(self):
        current = self.password_entries["Current password"].get()
        new = self.password_entries["New password"].get()
        confirm = self.password_entries["Confirm new password"].get()
        if not current or not new or not confirm:
            messagebox.showwarning("Missing information", "Complete all password fields.")
            return
        if len(new) < 8:
            messagebox.showwarning("Weak password", "Use a password with at least 8 characters.")
            return
        if new != confirm:
            messagebox.showwarning("Password mismatch", "The new passwords do not match.")
            return
        if not self.db.change_password(self.current_username, current, new):
            messagebox.showerror("Incorrect password", "The current password is incorrect.")
            return
        for entry in self.password_entries.values():
            entry.delete(0, "end")
        messagebox.showinfo("Password updated", "Your password was changed successfully.")

    def logout(self):
        self.current_username = None
        self.show_auth_screen()
