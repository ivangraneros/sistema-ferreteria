import tkinter as tk
from tkinter import ttk, messagebox, simpledialog



# --- Ventana Gestión de Clientes ---

class VentanaClientes(tk.Toplevel):
    def __init__(self, master, db):
        super().__init__(master)
        self.title("Gestión de Clientes y Cuentas")
        self.geometry("650x400")
        self.grab_set()
        self.db = db

        # Layout dividido: Formulario a la izquierda, Tabla a la derecha
        frame_izq = ttk.LabelFrame(self, text="Nuevo Cliente", padding=10)
        frame_izq.pack(side="left", fill="both", padx=10, pady=10)

        frame_der = ttk.Frame(self, padding=10)
        frame_der.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # Dentro de VentanaClientes, en la parte de la derecha (tabla):
        botones_tabla = ttk.Frame(frame_der)
        botones_tabla.pack(fill="x", pady=(0, 4))
        ttk.Button(botones_tabla, text="📂 Ver Historial y Cuenta del Cliente", command=self._abrir_detalle_cliente).pack(side="left")

        # Formulario
        ttk.Label(frame_izq, text="Nombre/Apellido:").pack(anchor="w")
        self.entry_nombre = ttk.Entry(frame_izq, width=22)
        self.entry_nombre.pack(pady=(0, 8))

        ttk.Label(frame_izq, text="Teléfono:").pack(anchor="w")
        self.entry_tel = ttk.Entry(frame_izq, width=22)
        self.entry_tel.pack(pady=(0, 8))

        ttk.Label(frame_izq, text="Dirección:").pack(anchor="w")
        self.entry_dir = ttk.Entry(frame_izq, width=22)
        self.entry_dir.pack(pady=(0, 15))

        ttk.Button(frame_izq, text="Guardar Cliente", command=self._guardar_cliente).pack(fill="x")

        # Tabla de Clientes
        columnas = ("id", "nombre", "telefono", "deuda")
        self.tree_clientes = ttk.Treeview(frame_der, columns=columnas, show="headings", selectmode="browse")
        self.tree_clientes.heading("id", text="ID")
        self.tree_clientes.heading("nombre", text="Cliente")
        self.tree_clientes.heading("telefono", text="Teléfono")
        self.tree_clientes.heading("deuda", text="Deuda Actual")
        
        self.tree_clientes.column("id", width=30)
        self.tree_clientes.column("nombre", width=150)
        self.tree_clientes.column("telefono", width=90)
        self.tree_clientes.column("deuda", width=90)
        self.tree_clientes.pack(fill="both", expand=True, pady=(0, 8))

        self._cargar_clientes()

    def _cargar_clientes(self):
        for row in self.tree_clientes.get_children():
            self.tree_clientes.delete(row)
        for cli in self.db.listar_clientes():
            cid, nombre, tel, _, deuda = cli
            self.tree_clientes.insert("", "end", iid=str(cid), values=(cid, nombre, tel, f"$ {deuda:,.2f}"))

    def _guardar_cliente(self):
        nombre = self.entry_nombre.get().strip()
        tel = self.entry_tel.get().strip()
        dir_cli = self.entry_dir.get().strip()

        if not nombre:
            messagebox.showerror("Error", "El nombre del cliente es obligatorio.", parent=self)
            return

        self.db.agregar_cliente(nombre, tel, dir_cli)
        messagebox.showinfo("Éxito", "Cliente guardado correctamente.", parent=self)
        self.entry_nombre.delete(0, tk.END)
        self.entry_tel.delete(0, tk.END)
        self.entry_dir.delete(0, tk.END)
        self._cargar_clientes()

    def _abrir_detalle_cliente(self):
        sel = self.tree_clientes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un cliente de la lista para ver su historial.", parent=self)
            return
        
        cliente_id = int(sel[0])
        VentanaDetalleCliente(self, self.db, cliente_id)
        
        self._cargar_clientes()


    def pago_clientes(self):
        sel = self.tree_clientes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un cliente de la lista para registrar un pago.", parent=self)
            return
        
        cliente_id = int(sel[0])
        VentanaDetalleCliente(self, self.db, cliente_id)
        
        self._cargar_clientes()







# --- Ventana Detalle Cliente ---

class VentanaDetalleCliente(tk.Toplevel):
    def __init__(self, master, db, cliente_id):
        super().__init__(master)
        self.title("Historial de Cuenta del Cliente")
        self.geometry("780x520")
        self.grab_set()
        self.db = db
        self.cliente_id = cliente_id

        self.deuda_actual = 0.0

        # Layout principal
        top_frame = ttk.Frame(self, padding=10)
        top_frame.pack(fill="x")

        self.lbl_info_cliente = ttk.Label(top_frame, text="Cargando datos...", font=("Segoe UI", 11, "bold"))
        self.lbl_info_cliente.pack(side="left")

        ttk.Button(top_frame, text="💵 Registrar Pago / Abonar", command=self._registrar_pago).pack(side="right")

        # PanedWindow para dividir Historial de Remitos (Izquierda) y Detalle de Ítems (Derecha)
        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=10, pady=5)

        frame_remitos = ttk.LabelFrame(paned, text="Remitos del Cliente", padding=8)
        frame_items = ttk.LabelFrame(paned, text="Detalle del Remito Seleccionado", padding=8)
        paned.add(frame_remitos, weight=1)
        paned.add(frame_items, weight=1)

        # Tabla de Remitos
        self.tree_remitos = ttk.Treeview(frame_remitos, columns=("id", "numero", "fecha"), show="headings", selectmode="browse")
        self.tree_remitos.heading("id", text="ID")
        self.tree_remitos.heading("numero", text="N° Remito")
        self.tree_remitos.heading("fecha", text="Fecha")
        self.tree_remitos.column("id", width=40, anchor="center")
        self.tree_remitos.column("numero", width=90, anchor="w")
        self.tree_remitos.column("fecha", width=90, anchor="w")
        self.tree_remitos.pack(fill="both", expand=True)
        self.tree_remitos.bind("<<TreeviewSelect>>", self._ver_detalle_remito)

        # Tabla de Ítems del Remito
        self.tree_detalle = ttk.Treeview(frame_items, columns=("nombre", "cant", "precio"), show="headings")
        self.tree_detalle.heading("nombre", text="Producto")
        self.tree_detalle.heading("cant", text="Cant.")
        self.tree_detalle.heading("precio", text="P. Unit.")
        self.tree_detalle.column("nombre", width=150, anchor="w")
        self.tree_detalle.column("cant", width=50, anchor="center")
        self.tree_detalle.column("precio", width=80, anchor="e")
        self.tree_detalle.pack(fill="both", expand=True)

        # Cargar la información inicial de forma segura
        try:
            self._cargar_datos_cliente()
            self._cargar_remitos()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el historial:\n{e}", parent=self)

    def _cargar_datos_cliente(self):
        cursor = self.db.conn.cursor()
        cursor.execute("SELECT nombre, telefono, saldo_deudor FROM clientes WHERE id = ?", (self.cliente_id,))
        res = cursor.fetchone()
        if res:
            nombre, tel, deuda = res
            self.deuda_actual = deuda if deuda else 0.0
            self.lbl_info_cliente.config(text=f"Cliente: {nombre} | Tel: {tel or 'Sin tel'} | Deuda: $ {self.deuda_actual:,.2f}")

    def _cargar_remitos(self):
        for r in self.tree_remitos.get_children():
            self.tree_remitos.delete(r)
        
        remitos = self.db.listar_remitos_por_cliente(self.cliente_id)
        for rem in remitos:
            rid, numero, fecha = rem
            self.tree_remitos.insert("", "end", iid=str(rid), values=(rid, f"N° {numero:06d}", fecha))

    def _ver_detalle_remito(self, event):
        sel = self.tree_remitos.selection()
        if not sel:
            return
        rid = int(sel[0])

        for r in self.tree_detalle.get_children():
            self.tree_detalle.delete(r)

        items = self.db.listar_items_remito(rid)
        for it in items:
            nombre, cant, precio = it
            self.tree_detalle.insert("", "end", values=(nombre, cant, f"$ {precio:,.2f}"))

    def _registrar_pago(self):
        if self.deuda_actual <= 0:
            messagebox.showinfo("Aviso", "El cliente no registra deuda pendiente en este momento.", parent=self)
            return

        monto_str = simpledialog.askstring("Registrar Pago", f"Deuda actual: $ {self.deuda_actual:,.2f}\nIngresá el monto que abona el cliente:", parent=self)
        if not monto_str:
            return

        try:
            monto = float(monto_str.replace(",", "."))
            if monto <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("Error", "Ingresá un monto válido.", parent=self)
            return

        if monto > self.deuda_actual:
            if not messagebox.askyesno("Atención", "El monto ingresado es mayor a la deuda total. ¿Deseas continuar igual?", parent=self):
                return

        self.db.registrar_pago_cliente(self.cliente_id, monto)
        messagebox.showinfo("Éxito", f"Se registraron $ {monto:,.2f} abonados correctamente.", parent=self)
        
        # Refrescar vista
        self._cargar_datos_cliente()
