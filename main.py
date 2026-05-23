# main.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from PIL import Image, ImageTk
import database as db

db.init_db()  # create DB and folder on startup

# ── Helper ──────────────────────────────────────────────────────────────
CATEGORIES = ["Food", "Transport", "Bills", "Shopping", "Health", "Other"]

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Expense Tracker")
        self.geometry("750x600")
        self.configure(bg="#f5f5f5")
        self.selected_photo = None  # holds temp path before saving

        # Tabs
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_add    = ttk.Frame(tabs)
        self.tab_list   = ttk.Frame(tabs)
        self.tab_chart  = ttk.Frame(tabs)

        tabs.add(self.tab_add,   text="➕  Add Expense")
        tabs.add(self.tab_list,  text="📋  View Expenses")
        tabs.add(self.tab_chart, text="📊  Chart")

        self.build_add_tab()
        self.build_list_tab()
        self.build_chart_tab()

        tabs.bind("<<NotebookTabChanged>>", self.on_tab_change)

    # ── TAB 1: ADD EXPENSE ───────────────────────────────────────────────
    def build_add_tab(self):
        f = self.tab_add
        pad = {"padx": 10, "pady": 6}

        tk.Label(f, text="Amount (₹)").grid(row=0, column=0, sticky="w", **pad)
        self.amount_var = tk.StringVar()
        tk.Entry(f, textvariable=self.amount_var, width=30).grid(row=0, column=1, **pad)

        tk.Label(f, text="Note").grid(row=1, column=0, sticky="w", **pad)
        self.note_var = tk.StringVar()
        tk.Entry(f, textvariable=self.note_var, width=30).grid(row=1, column=1, **pad)

        tk.Label(f, text="Category").grid(row=2, column=0, sticky="w", **pad)
        self.cat_var = tk.StringVar(value=CATEGORIES[0])
        ttk.Combobox(f, textvariable=self.cat_var, values=CATEGORIES, width=28).grid(row=2, column=1, **pad)

        tk.Label(f, text="Date").grid(row=3, column=0, sticky="w", **pad)
        self.date_var = tk.StringVar(value=str(date.today()))
        tk.Entry(f, textvariable=self.date_var, width=30).grid(row=3, column=1, **pad)
        tk.Label(f, text="Format: YYYY-MM-DD", fg="gray").grid(row=3, column=2, sticky="w")

        tk.Label(f, text="Bill Photo").grid(row=4, column=0, sticky="w", **pad)
        self.photo_label = tk.Label(f, text="No photo selected", fg="gray")
        self.photo_label.grid(row=4, column=1, sticky="w", **pad)
        tk.Button(f, text="Choose Photo", command=self.pick_photo).grid(row=4, column=2, **pad)

        # Photo preview
        self.preview_label = tk.Label(f)
        self.preview_label.grid(row=5, column=1, **pad)

        tk.Button(
            f, text="💾  Save Expense", bg="#4CAF50", fg="white",
            font=("Arial", 11, "bold"), padx=10, command=self.save_expense
        ).grid(row=6, column=1, pady=15)

    def pick_photo(self):
        path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp")]
        )
        if path:
            self.selected_photo = path
            self.photo_label.config(text=path.split("/")[-1], fg="black")
            # Show small preview
            img = Image.open(path).resize((120, 90))
            self.preview_img = ImageTk.PhotoImage(img)
            self.preview_label.config(image=self.preview_img)

    def save_expense(self):
        amount = self.amount_var.get().strip()
        note   = self.note_var.get().strip()
        cat    = self.cat_var.get()
        d      = self.date_var.get().strip()

        if not amount or not d:
            messagebox.showerror("Error", "Amount and date are required!")
            return
        try:
            float(amount)
        except ValueError:
            messagebox.showerror("Error", "Amount must be a number!")
            return

        db.save_expense(float(amount), note, cat, d, self.selected_photo)
        messagebox.showinfo("Saved", "Expense saved!")

        # Clear form
        self.amount_var.set("")
        self.note_var.set("")
        self.date_var.set(str(date.today()))
        self.selected_photo = None
        self.photo_label.config(text="No photo selected", fg="gray")
        self.preview_label.config(image="")

    # ── TAB 2: VIEW & EDIT ───────────────────────────────────────────────
    def build_list_tab(self):
        f = self.tab_list

        # Month filter row
        top = tk.Frame(f)
        top.pack(fill="x", padx=10, pady=6)
        tk.Label(top, text="Filter by Month (YYYY-MM):").pack(side="left")
        self.filter_var = tk.StringVar()
        tk.Entry(top, textvariable=self.filter_var, width=12).pack(side="left", padx=5)
        tk.Button(top, text="Filter", command=self.load_expenses).pack(side="left")
        tk.Button(top, text="Show All", command=lambda: [self.filter_var.set(""), self.load_expenses()]).pack(side="left", padx=5)

        # Total label
        self.total_label = tk.Label(f, text="Total: ₹0", font=("Arial", 11, "bold"), fg="#4CAF50")
        self.total_label.pack(anchor="e", padx=10)

        # Table
        cols = ("ID", "Amount", "Note", "Category", "Date")
        self.tree = ttk.Treeview(f, columns=cols, show="headings", height=15)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120 if c != "Note" else 200)
        self.tree.pack(fill="both", expand=True, padx=10)

        # Buttons row
        btn_row = tk.Frame(f)
        btn_row.pack(pady=6)
        tk.Button(btn_row, text="✏️  Edit Selected",   command=self.edit_expense,   bg="#2196F3", fg="white").pack(side="left", padx=5)
        tk.Button(btn_row, text="🖼️  View Bill Photo", command=self.view_photo,     bg="#9C27B0", fg="white").pack(side="left", padx=5)
        tk.Button(btn_row, text="🗑️  Delete Selected", command=self.delete_expense, bg="#f44336", fg="white").pack(side="left", padx=5)

        self.load_expenses()

    def load_expenses(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        month = self.filter_var.get().strip()
        rows = db.get_expenses_by_month(month) if month else db.get_all_expenses()

        total = 0
        for r in rows:
            self.tree.insert("", "end", values=(r[0], f"₹{r[1]:.2f}", r[2], r[3], r[4]))
            total += r[1]
        self.total_label.config(text=f"Total: ₹{total:.2f}")

    def get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select an expense first.")
            return None
        return self.tree.item(sel[0])["values"][0]

    def edit_expense(self):
        exp_id = self.get_selected_id()
        if not exp_id:
            return
        # Find the full row from DB
        all_rows = db.get_all_expenses()
        row = next((r for r in all_rows if r[0] == exp_id), None)
        if not row:
            return

        # Open edit window
        win = tk.Toplevel(self)
        win.title("Edit Expense")
        win.geometry("350x280")

        fields = {}
        labels = ["Amount", "Note", "Category", "Date"]
        values = [str(row[1]), row[2], row[3], row[4]]

        for i, (label, val) in enumerate(zip(labels, values)):
            tk.Label(win, text=label).grid(row=i, column=0, padx=10, pady=8, sticky="w")
            if label == "Category":
                var = tk.StringVar(value=val)
                widget = ttk.Combobox(win, textvariable=var, values=CATEGORIES, width=25)
                widget.grid(row=i, column=1, padx=10, pady=8)
                fields[label] = var
            else:
                var = tk.StringVar(value=val)
                tk.Entry(win, textvariable=var, width=27).grid(row=i, column=1, padx=10, pady=8)
                fields[label] = var

        def save_edit():
            db.update_expense(
                exp_id,
                float(fields["Amount"].get()),
                fields["Note"].get(),
                fields["Category"].get(),
                fields["Date"].get()
            )
            win.destroy()
            self.load_expenses()
            messagebox.showinfo("Updated", "Expense updated!")

        tk.Button(win, text="💾 Save Changes", bg="#4CAF50", fg="white", command=save_edit).grid(
            row=4, column=1, pady=15
        )

    def view_photo(self):
        exp_id = self.get_selected_id()
        if not exp_id:
            return
        all_rows = db.get_all_expenses()
        row = next((r for r in all_rows if r[0] == exp_id), None)
        if not row or not row[5]:
            messagebox.showinfo("No Photo", "No bill photo for this expense.")
            return

        win = tk.Toplevel(self)
        win.title("Bill Photo")
        img = Image.open(row[5]).resize((400, 300))
        photo = ImageTk.PhotoImage(img)
        lbl = tk.Label(win, image=photo)
        lbl.image = photo  # keep reference
        lbl.pack(padx=10, pady=10)

    def delete_expense(self):
        exp_id = self.get_selected_id()
        if not exp_id:
            return
        if messagebox.askyesno("Delete", "Delete this expense?"):
            db.delete_expense(exp_id)
            self.load_expenses()

    # ── TAB 3: CHART ────────────────────────────────────────────────────
    def build_chart_tab(self):
        self.chart_frame = self.tab_chart  # will draw into this

    def draw_chart(self):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        data = db.get_monthly_totals()
        if not data:
            tk.Label(self.chart_frame, text="No data yet!", font=("Arial", 14)).pack(pady=40)
            return

        months = [r[0] for r in data]
        totals = [r[1] for r in data]

        fig, ax = plt.subplots(figsize=(7, 4))
        bars = ax.bar(months, totals, color="#4CAF50", edgecolor="white", width=0.5)
        ax.set_title("Monthly Expenses", fontsize=13)
        ax.set_ylabel("Amount (₹)")
        ax.tick_params(axis="x", rotation=30)

        # Show value on top of each bar
        for bar, val in zip(bars, totals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 20,
                    f"₹{val:.0f}", ha="center", va="bottom", fontsize=9)

        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def on_tab_change(self, event):
        tab = event.widget.tab("current", "text")
        if "Chart" in tab:
            self.draw_chart()
        elif "View" in tab:
            self.load_expenses()


if __name__ == "__main__":
    App().mainloop()