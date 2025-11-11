import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from datetime import datetime
import csv
import os
DB_FILE = "pizzeria.db"
class Database:
    def __init__(self, filename=DB_FILE):
        self.conn = sqlite3.connect(filename)
        self.conn.row_factory = sqlite3.Row
        self.init_db()
    def init_db(self):
        cur = self.conn.cursor()
        cur.execute("PRAGMA foreign_keys = ON")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customers(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS pizzas(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                size TEXT,
                price REAL NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                date TEXT,
                total REAL,
                status TEXT,
                FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE SET NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS order_items(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                pizza_id INTEGER,
                quantity INTEGER,
                FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY(pizza_id) REFERENCES pizzas(id) ON DELETE SET NULL
            )
        """)
        self.conn.commit()
    #Customers
    def add_customer(self, name, phone):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO customers(name, phone) VALUES(?, ?)", (name, phone))
        self.conn.commit()
        return cur.lastrowid
    def update_customer(self, cid, name, phone):
        cur = self.conn.cursor()
        cur.execute("UPDATE customers SET name=?, phone=? WHERE id=?", (name, phone, cid))
        self.conn.commit()
    def delete_customer(self, cid):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM customers WHERE id=?", (cid,))
        self.conn.commit()
    def get_customers(self):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM customers ORDER BY name")
        return cur.fetchall()
    #Pizzas
    def add_pizza(self, name, size, price):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO pizzas(name, size, price) VALUES(?, ?, ?)", (name, size, price))
        self.conn.commit()
        return cur.lastrowid
    def update_pizza(self, pid, name, size, price):
        cur = self.conn.cursor()
        cur.execute("UPDATE pizzas SET name=?, size=?, price=? WHERE id=?", (name, size, price, pid))
        self.conn.commit()
    def delete_pizza(self, pid):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM pizzas WHERE id=?", (pid,))
        self.conn.commit()
    def get_pizzas(self):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM pizzas ORDER BY name")
        return cur.fetchall()
    #Orders
    def create_order(self, customer_id, items):
        total = sum(i['quantity'] * i['price'] for i in items)
        cur = self.conn.cursor()
        cur.execute("INSERT INTO orders(customer_id, date, total, status) VALUES(?, ?, ?, ?)",
                    (customer_id, datetime.now().isoformat(timespec='seconds'), total, 'Нове'))
        oid = cur.lastrowid
        for it in items:
            cur.execute("INSERT INTO order_items(order_id, pizza_id, quantity) VALUES(?, ?, ?)",
                        (oid, it['pizza_id'], it['quantity']))
        self.conn.commit()
        return oid
    def update_order_status(self, order_id, status):
        cur = self.conn.cursor()
        cur.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
        self.conn.commit()
    def get_orders(self, status=None):
        cur = self.conn.cursor()
        if status:
            cur.execute("SELECT o.*, c.name as customer_name FROM orders o LEFT JOIN customers c ON o.customer_id=c.id WHERE status=? ORDER BY date DESC", (status,))
        else:
            cur.execute("SELECT o.*, c.name as customer_name FROM orders o LEFT JOIN customers c ON o.customer_id=c.id ORDER BY date DESC")
        return cur.fetchall()
    def get_order_items(self, order_id):
        cur = self.conn.cursor()
        cur.execute("SELECT oi.*, p.name as pizza_name, p.size, p.price FROM order_items oi LEFT JOIN pizzas p ON oi.pizza_id=p.id WHERE oi.order_id=?", (order_id,))
        return cur.fetchall()
    def delete_order(self, order_id):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM orders WHERE id=?", (order_id,))
        self.conn.commit()
    def get_statistics(self, date_from=None, date_to=None):
        cur = self.conn.cursor()
        q = "SELECT o.id, o.date, o.total, o.status, c.name as customer_name FROM orders o LEFT JOIN customers c ON o.customer_id=c.id WHERE 1=1"
        params = []
        if date_from:
            q += " AND date(o.date) >= date(?)"
            params.append(date_from)
        if date_to:
            q += " AND date(o.date) <= date(?)"
            params.append(date_to)
        q += " ORDER BY o.date DESC"
        cur.execute(q, params)
        return cur.fetchall()
class PizzeriaApp(tk.Tk):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.title("Піца — Автоматизована інформаційна система")
        self.geometry("1000x650")
        self.minsize(900, 600)
        self.create_widgets()
    def create_widgets(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        ttk.Button(toolbar, text="Клієнти", command=self.show_customers).pack(side=tk.LEFT, padx=3)
        ttk.Button(toolbar, text="Меню піц", command=self.show_pizzas).pack(side=tk.LEFT, padx=3)
        ttk.Button(toolbar, text="Замовлення", command=self.show_orders).pack(side=tk.LEFT, padx=3)
        ttk.Button(toolbar, text="Звіти", command=self.show_reports).pack(side=tk.LEFT, padx=3)
        ttk.Button(toolbar, text="Вихід", command=self.quit).pack(side=tk.RIGHT, padx=3)
        self.container = ttk.Frame(self)
        self.container.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
    def clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()
    #Customers view
    def show_customers(self):
        self.clear_container()
        frame = ttk.Frame(self.container)
        frame.pack(fill=tk.BOTH, expand=True)
        topbar = ttk.Frame(frame)
        topbar.pack(fill=tk.X, pady=4)
        ttk.Button(topbar, text="Додати клієнта", command=self.add_customer).pack(side=tk.LEFT)
        ttk.Button(topbar, text="Редагувати", command=self.edit_customer).pack(side=tk.LEFT, padx=4)
        ttk.Button(topbar, text="Видалити", command=self.delete_customer).pack(side=tk.LEFT)
        ttk.Button(topbar, text="Оновити", command=self.load_customers).pack(side=tk.LEFT, padx=10)
        cols = ('id', 'name', 'phone')
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        tree.heading('id', text='ID')
        tree.heading('name', text="Ім'я")
        tree.heading('phone', text='Телефон')
        tree.column('id', width=50, anchor='center')
        tree.column('name', width=250)
        tree.column('phone', width=150)
        tree.pack(fill=tk.BOTH, expand=True)
        self.customer_tree = tree
        self.load_customers()
    def load_customers(self):
        for i in self.customer_tree.get_children():
            self.customer_tree.delete(i)
        for c in self.db.get_customers():
            self.customer_tree.insert('', tk.END, values=(c['id'], c['name'], c['phone']))
    def add_customer(self):
        dlg = CustomerDialog(self, "Додати клієнта")
        self.wait_window(dlg.top)
        if dlg.result:
            name, phone = dlg.result
            if not name.strip():
                messagebox.showwarning("Увага", "Ім'я не може бути порожнім.")
                return
            self.db.add_customer(name.strip(), phone.strip())
            self.load_customers()
    def edit_customer(self):
        sel = self.customer_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть клієнта для редагування.")
            return
        item = self.customer_tree.item(sel[0])['values']
        cid, name, phone = item
        dlg = CustomerDialog(self, "Редагувати клієнта", name, phone)
        self.wait_window(dlg.top)
        if dlg.result:
            nname, nphone = dlg.result
            self.db.update_customer(cid, nname.strip(), nphone.strip())
            self.load_customers()
    def delete_customer(self):
        sel = self.customer_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть клієнта для видалення.")
            return
        item = self.customer_tree.item(sel[0])['values']
        cid = item[0]
        if messagebox.askyesno("Підтвердження", "Видалити клієнта?"):
            self.db.delete_customer(cid)
            self.load_customers()
    #Pizzas view
    def show_pizzas(self):
        self.clear_container()
        frame = ttk.Frame(self.container)
        frame.pack(fill=tk.BOTH, expand=True)
        topbar = ttk.Frame(frame)
        topbar.pack(fill=tk.X, pady=4)
        ttk.Button(topbar, text="Додати піцу", command=self.add_pizza).pack(side=tk.LEFT)
        ttk.Button(topbar, text="Редагувати", command=self.edit_pizza).pack(side=tk.LEFT, padx=4)
        ttk.Button(topbar, text="Видалити", command=self.delete_pizza).pack(side=tk.LEFT)
        ttk.Button(topbar, text="Оновити", command=self.load_pizzas).pack(side=tk.LEFT, padx=10)
        cols = ('id', 'name', 'size', 'price')
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.capitalize())
        tree.column('id', width=50, anchor='center')
        tree.column('name', width=300)
        tree.column('size', width=100)
        tree.column('price', width=100, anchor='e')
        tree.pack(fill=tk.BOTH, expand=True)
        self.pizza_tree = tree
        self.load_pizzas()
    def load_pizzas(self):
        for i in self.pizza_tree.get_children():
            self.pizza_tree.delete(i)
        for p in self.db.get_pizzas():
            self.pizza_tree.insert('', tk.END, values=(p['id'], p['name'], p['size'], f"{p['price']:.2f}"))
    def add_pizza(self):
        dlg = PizzaDialog(self, "Додати піцу")
        self.wait_window(dlg.top)
        if dlg.result:
            name, size, price = dlg.result
            try:
                price = float(price)
            except:
                messagebox.showwarning("Увага", "Ціна повинна бути числом.")
                return
            self.db.add_pizza(name.strip(), size.strip(), price)
            self.load_pizzas()
    def edit_pizza(self):
        sel = self.pizza_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть піцу для редагування.")
            return
        item = self.pizza_tree.item(sel[0])['values']
        pid, name, size, price = item
        dlg = PizzaDialog(self, "Редагувати піцу", name, size, price)
        self.wait_window(dlg.top)
        if dlg.result:
            nname, nsize, nprice = dlg.result
            try:
                nprice = float(nprice)
            except:
                messagebox.showwarning("Увага", "Ціна повинна бути числом.")
                return
            self.db.update_pizza(pid, nname.strip(), nsize.strip(), nprice)
            self.load_pizzas()
    def delete_pizza(self):
        sel = self.pizza_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть піцу для видалення.")
            return
        item = self.pizza_tree.item(sel[0])['values']
        pid = item[0]
        if messagebox.askyesno("Підтвердження", "Видалити піцу?"):
            self.db.delete_pizza(pid)
            self.load_pizzas()
    #Orders view
    def show_orders(self):
        self.clear_container()
        frame = ttk.Frame(self.container)
        frame.pack(fill=tk.BOTH, expand=True)
        left = ttk.Frame(frame)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
        right = ttk.Frame(frame, width=380)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=4, pady=4)
        cols = ('id', 'date', 'customer', 'total', 'status')
        tree = ttk.Treeview(left, columns=cols, show='headings')
        tree.heading('id', text='ID')
        tree.heading('date', text='Дата')
        tree.heading('customer', text='Клієнт')
        tree.heading('total', text='Сума')
        tree.heading('status', text='Статус')
        tree.column('id', width=50, anchor='center')
        tree.column('date', width=160)
        tree.column('customer', width=200)
        tree.column('total', width=90, anchor='e')
        tree.column('status', width=120)
        tree.pack(fill=tk.BOTH, expand=True)
        self.orders_tree = tree
        self.load_orders()
        ttk.Label(right, text="Створити замовлення", font=('TkDefaultFont', 10, 'bold')).pack(pady=4)
        ttk.Button(right, text="Нове замовлення", command=self.new_order_form).pack(fill=tk.X)
        ttk.Separator(right).pack(fill=tk.X, pady=6)
        ttk.Label(right, text="Деталі замовлення", font=('TkDefaultFont', 10, 'bold')).pack(pady=4)
        ttk.Button(right, text="Переглянути позиції", command=self.view_order_items).pack(fill=tk.X, pady=2)
        ttk.Button(right, text="Змінити статус", command=self.change_order_status).pack(fill=tk.X, pady=2)
        ttk.Button(right, text="Видалити замовлення", command=self.delete_order).pack(fill=tk.X, pady=2)
        ttk.Button(right, text="Оновити", command=self.load_orders).pack(fill=tk.X, pady=6)
    def load_orders(self):
        for i in self.orders_tree.get_children():
            self.orders_tree.delete(i)
        for o in self.db.get_orders():
            self.orders_tree.insert('', tk.END, values=(o['id'], o['date'], o['customer_name'] or '---', f"{o['total']:.2f}", o['status']))
    def new_order_form(self):
        dlg = NewOrderDialog(self, self.db)
        self.wait_window(dlg.top)
        if dlg.result:
            customer_id, items = dlg.result
            if not items:
                messagebox.showwarning("Увага", "Замовлення порожнє.")
                return
            oid = self.db.create_order(customer_id, items)
            messagebox.showinfo("Готово", f"Створено замовлення #{oid}")
            self.load_orders()
    def view_order_items(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть замовлення для перегляду.")
            return
        oid = self.orders_tree.item(sel[0])['values'][0]
        items = self.db.get_order_items(oid)
        txt = ""
        for it in items:
            txt += f"{it['pizza_name'] or '---'} ({it['size'] or '—'}) x{it['quantity']} — {it['price'] or 0:.2f} грн\n"
        messagebox.showinfo(f"Позиції замовлення #{oid}", txt or "Позицій немає.")
    def change_order_status(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть замовлення для зміни статусу.")
            return
        oid, *_ = self.orders_tree.item(sel[0])['values']
        new = simpledialog.askstring("Зміна статусу", "Введіть новий статус (наприклад: У приготуванні, Готове, Доставлено):", parent=self)
        if new:
            self.db.update_order_status(oid, new.strip())
            self.load_orders()
    def delete_order(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть замовлення для видалення.")
            return
        oid = self.orders_tree.item(sel[0])['values'][0]
        if messagebox.askyesno("Підтвердження", "Видалити замовлення?"):
            self.db.delete_order(oid)
            self.load_orders()
    #Reports view
    def show_reports(self):
        self.clear_container()
        frame = ttk.Frame(self.container)
        frame.pack(fill=tk.BOTH, expand=True)
        top = ttk.Frame(frame)
        top.pack(fill=tk.X, pady=6)
        ttk.Label(top, text="Звіт за період (YYYY-MM-DD)").pack(side=tk.LEFT, padx=6)
        self.date_from = tk.StringVar()
        self.date_to = tk.StringVar()
        ttk.Entry(top, textvariable=self.date_from, width=12).pack(side=tk.LEFT)
        ttk.Label(top, text="—").pack(side=tk.LEFT, padx=3)
        ttk.Entry(top, textvariable=self.date_to, width=12).pack(side=tk.LEFT)
        ttk.Button(top, text="Показати звіт", command=self.show_report_data).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Експорт CSV", command=self.export_report_csv).pack(side=tk.LEFT, padx=6)
        cols = ('id', 'date', 'customer', 'total', 'status')
        tree = ttk.Treeview(frame, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.capitalize())
        tree.pack(fill=tk.BOTH, expand=True)
        self.report_tree = tree
    def show_report_data(self):
        df = self.date_from.get().strip() or None
        dt = self.date_to.get().strip() or None
        try:
            rows = self.db.get_statistics(df, dt)
        except Exception as e:
            messagebox.showerror("Помилка", str(e))
            return
        for i in self.report_tree.get_children():
            self.report_tree.delete(i)
        for r in rows:
            self.report_tree.insert('', tk.END, values=(r['id'], r['date'], r['customer_name'] or '---', f"{r['total']:.2f}", r['status']))
    def export_report_csv(self):
        rows = [self.report_tree.item(i)['values'] for i in self.report_tree.get_children()]
        if not rows:
            messagebox.showinfo("Інфо", "Немає даних для експорту.")
            return
        file = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files","*.csv")], title="Зберегти звіт")
        if not file:
            return
        with open(file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['ID','Date','Customer','Total','Status'])
            for r in rows:
                writer.writerow(r)
        messagebox.showinfo("Готово", f"Звіт збережено у {file}")
#Dialog classes
class CustomerDialog:
    def __init__(self, parent, title, name='', phone=''):
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.top.grab_set()
        self.result = None
        ttk.Label(self.top, text="Ім'я:").grid(row=0, column=0, padx=6, pady=6, sticky='e')
        self.e_name = ttk.Entry(self.top, width=40)
        self.e_name.grid(row=0, column=1, padx=6, pady=6)
        self.e_name.insert(0, name)
        ttk.Label(self.top, text="Телефон:").grid(row=1, column=0, padx=6, pady=6, sticky='e')
        self.e_phone = ttk.Entry(self.top, width=40)
        self.e_phone.grid(row=1, column=1, padx=6, pady=6)
        self.e_phone.insert(0, phone)
        btn = ttk.Frame(self.top)
        btn.grid(row=2, column=0, columnspan=2, pady=8)
        ttk.Button(btn, text="OK", command=self.on_ok).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn, text="Відмінити", command=self.top.destroy).pack(side=tk.LEFT)
    def on_ok(self):
        name = self.e_name.get()
        phone = self.e_phone.get()
        self.result = (name, phone)
        self.top.destroy()
class PizzaDialog:
    def __init__(self, parent, title, name='', size='', price=''):
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.top.grab_set()
        self.result = None
        ttk.Label(self.top, text="Назва:").grid(row=0, column=0, padx=6, pady=6, sticky='e')
        self.e_name = ttk.Entry(self.top, width=40)
        self.e_name.grid(row=0, column=1, padx=6, pady=6)
        self.e_name.insert(0, name)
        ttk.Label(self.top, text="Розмір:").grid(row=1, column=0, padx=6, pady=6, sticky='e')
        self.e_size = ttk.Entry(self.top, width=40)
        self.e_size.grid(row=1, column=1, padx=6, pady=6)
        self.e_size.insert(0, size)
        ttk.Label(self.top, text="Ціна:").grid(row=2, column=0, padx=6, pady=6, sticky='e')
        self.e_price = ttk.Entry(self.top, width=20)
        self.e_price.grid(row=2, column=1, padx=6, pady=6, sticky='w')
        self.e_price.insert(0, str(price))
        btn = ttk.Frame(self.top)
        btn.grid(row=3, column=0, columnspan=2, pady=8)
        ttk.Button(btn, text="OK", command=self.on_ok).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn, text="Відмінити", command=self.top.destroy).pack(side=tk.LEFT)
    def on_ok(self):
        name = self.e_name.get()
        size = self.e_size.get()
        price = self.e_price.get()
        self.result = (name, size, price)
        self.top.destroy()
class NewOrderDialog:
    def __init__(self, parent, db: Database):
        self.top = tk.Toplevel(parent)
        self.top.title("Нове замовлення")
        self.top.geometry("700x500")
        self.top.grab_set()
        self.db = db
        self.result = None
        left = ttk.Frame(self.top)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=6)
        right = ttk.Frame(self.top, width=320)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=6, pady=6)
        ttk.Label(left, text="Клієнт:").pack(anchor='w')
        self.customer_var = tk.StringVar()
        self.customer_cb = ttk.Combobox(left, textvariable=self.customer_var, width=40)
        self.customers = list(self.db.get_customers())
        self.customer_cb['values'] = [f"{c['id']} - {c['name']}" for c in self.customers]
        self.customer_cb.pack(fill=tk.X, pady=4)
        ttk.Button(left, text="Додати клієнта", command=self.add_client_inline).pack(anchor='w')
        ttk.Label(left, text="Меню піц:").pack(anchor='w', pady=(8, 0))
        cols = ('id', 'name', 'size', 'price')
        self.menu_tree = ttk.Treeview(left, columns=cols, show='headings', height=8)
        for c in cols:
            self.menu_tree.heading(c, text=c.capitalize())
        self.menu_tree.pack(fill=tk.BOTH, expand=True, pady=4)
        self.load_menu()
        qty_frame = ttk.Frame(left)
        qty_frame.pack(fill=tk.X)
        ttk.Label(qty_frame, text="Кількість:").pack(side=tk.LEFT)
        self.qty_var = tk.IntVar(value=1)
        ttk.Spinbox(qty_frame, from_=1, to=100, textvariable=self.qty_var, width=6).pack(side=tk.LEFT, padx=6)
        ttk.Button(qty_frame, text="Додати позицію", command=self.add_item_to_order).pack(side=tk.LEFT)
        ttk.Label(right, text="Поточне замовлення:").pack(anchor='w')
        self.items_list = tk.Listbox(right, height=12)
        self.items_list.pack(fill=tk.BOTH, expand=True)
        ttk.Button(right, text="Видалити виділену позицію", command=self.remove_item).pack(fill=tk.X, pady=6)
        self.total_var = tk.StringVar(value="0.00")
        ttk.Label(right, text="Сума:").pack(anchor='w', pady=(6, 0))
        ttk.Label(right, textvariable=self.total_var, font=('TkDefaultFont', 12, 'bold')).pack(anchor='w')
        ttk.Button(right, text="Створити замовлення", command=self.create_order).pack(fill=tk.X, pady=8)
        ttk.Button(right, text="Відмінити", command=self.top.destroy).pack(fill=tk.X)
        self.items = []
        self.update_total()
    def load_menu(self):
        for i in self.menu_tree.get_children():
            self.menu_tree.delete(i)
        for p in self.db.get_pizzas():
            self.menu_tree.insert('', tk.END, values=(p['id'], p['name'], p['size'], f"{p['price']:.2f}"))
    def add_client_inline(self):
        d = simpledialog.askstring("Додати клієнта", "Введіть ім'я та номер (наприклад: Іван, +380501234567):", parent=self.top)
        if not d:
            return
        parts = d.split(',', 1)
        name = parts[0].strip()
        phone = parts[1].strip() if len(parts) > 1 else ''
        if name:
            cid = self.db.add_customer(name, phone)
            self.customers = list(self.db.get_customers())
            self.customer_cb['values'] = [f"{c['id']} - {c['name']}" for c in self.customers]
            self.customer_cb.set(f"{cid} - {name}")
    def add_item_to_order(self):
        sel = self.menu_tree.selection()
        if not sel:
            messagebox.showinfo("Інфо", "Оберіть позицію з меню.")
            return
        item = self.menu_tree.item(sel[0])['values']
        pid = item[0]
        name = item[1]
        price = float(str(item[3]).replace(',', '.'))
        qty = int(self.qty_var.get())
        for it in self.items:
            if it['pizza_id'] == pid:
                it['quantity'] += qty
                break
        else:
            self.items.append({'pizza_id': pid, 'name': name, 'price': price, 'quantity': qty})
        self.refresh_items_list()
        self.update_total()
    def refresh_items_list(self):
        self.items_list.delete(0, tk.END)
        for it in self.items:
            self.items_list.insert(tk.END, f"{it['name']} x{it['quantity']} — {it['price']*it['quantity']:.2f} грн")
    def remove_item(self):
        sel = self.items_list.curselection()
        if not sel:
            return
        idx = sel[0]
        del self.items[idx]
        self.refresh_items_list()
        self.update_total()
    def update_total(self):
        total = sum(it['price']*it['quantity'] for it in self.items)
        self.total_var.set(f"{total:.2f} грн")
    def create_order(self):
        ctext = self.customer_var.get()
        if not ctext:
            messagebox.showwarning("Увага", "Оберіть клієнта або додайте нового.")
            return
        try:
            cid = int(ctext.split('-', 1)[0].strip())
        except:
            messagebox.showwarning("Увага", "Невірно обраний клієнт.")
            return
        items_payload = [{'pizza_id': it['pizza_id'], 'quantity': it['quantity'], 'price': it['price']} for it in self.items]
        if not items_payload:
            messagebox.showwarning("Увага", "Додайте хоча б одну позицію.")
            return
        self.result = (cid, items_payload)
        self.top.destroy()
def main():
    db = Database()
    #Для перевірки
    if not db.get_pizzas():
        db.add_pizza("Маргарита", "30 см", 180.0)
        db.add_pizza("Пепероні", "30 см", 210.0)
        db.add_pizza("4 сира", "30 см", 230.0)
    app = PizzeriaApp(db)
    app.mainloop()
if __name__ == "__main__":
    main()
