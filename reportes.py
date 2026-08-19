import tkinter as tk
from tkinter import ttk

        # --- Ventana Reporte de Caja ---

class VentanaReporteCaja(tk.Toplevel):
    def __init__(self, master, db):
        super().__init__(master)
        self.title("Reporte de Caja y Movimientos")
        self.geometry("900x560")
        self.grab_set()
        self.db = db

        self._construir_layout()
        self._cargar_datos()

    def _construir_layout(self):
        # Panel superior de Resumen Financiero
        frame_resumen = ttk.LabelFrame(self, text=" Resumen General ", padding=10)
        frame_resumen.pack(fill="x", padx=10, pady=10)

        self.lbl_total_remitos = ttk.Label(frame_resumen, text="Total Facturado en Remitos: $ 0.00", font=("Segoe UI", 11, "bold"), foreground="#0056b3")
        self.lbl_total_remitos.pack(anchor="w", pady=2)

        self.lbl_total_deuda = ttk.Label(frame_resumen, text="Deuda Total Pendiente de Clientes: $ 0.00", font=("Segoe UI", 11, "bold"), foreground="#c82333")
        self.lbl_total_deuda.pack(anchor="w", pady=2)

        # Usamos un Notebook (Pestañas) para organizar los reportes de manera limpia
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Pestaña 1: Remitos y Deudas (Dividido en dos)
        tab_general = ttk.Frame(notebook)
        notebook.add(tab_general, text="📋 Remitos y Deudores")

        paned = ttk.PanedWindow(tab_general, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=5, pady=5)

        frame_izq = ttk.LabelFrame(paned, text=" Detalle de Remitos Emitidos ", padding=6)
        frame_der = ttk.LabelFrame(paned, text=" Cuentas Corrientes (Deudores) ", padding=6)
        paned.add(frame_izq, weight=1)
        paned.add(frame_der, weight=1)

        # Tabla de Remitos
        col_remitos = ("numero", "fecha", "cliente", "total")
        self.tree_remitos = ttk.Treeview(frame_izq, columns=col_remitos, show="headings", selectmode="browse")
        self.tree_remitos.heading("numero", text="N° Remito")
        self.tree_remitos.heading("fecha", text="Fecha")
        self.tree_remitos.heading("cliente", text="Cliente")
        self.tree_remitos.heading("total", text="Total")

        self.tree_remitos.column("numero", width=70, anchor="center")
        self.tree_remitos.column("fecha", width=80, anchor="center")
        self.tree_remitos.column("cliente", width=110, anchor="w")
        self.tree_remitos.column("total", width=80, anchor="e")
        self.tree_remitos.pack(fill="both", expand=True)

        # Tabla de Deudas de Clientes
        col_clientes = ("nombre", "telefono", "deuda")
        self.tree_deudas = ttk.Treeview(frame_der, columns=col_clientes, show="headings", selectmode="browse")
        self.tree_deudas.heading("nombre", text="Cliente")
        self.tree_deudas.heading("telefono", text="Teléfono")
        self.tree_deudas.heading("deuda", text="Deuda Actual")

        self.tree_deudas.column("nombre", width=130, anchor="w")
        self.tree_deudas.column("telefono", width=90, anchor="center")
        self.tree_deudas.column("deuda", width=90, anchor="e")
        self.tree_deudas.pack(fill="both", expand=True)

        # Pestaña 2: Listado de Productos Vendidos
        tab_productos = ttk.Frame(notebook)
        notebook.add(tab_productos, text="📦 Productos Vendidos (Historial)")

        col_prod_vendidos = ("nombre", "cantidad", "recaudado")
        self.tree_prod_vendidos = ttk.Treeview(tab_productos, columns=col_prod_vendidos, show="headings", selectmode="browse")
        self.tree_prod_vendidos.heading("nombre", text="Producto")
        self.tree_prod_vendidos.heading("cantidad", text="Total Unidades Vendidas")
        self.tree_prod_vendidos.heading("recaudado", text="Total Recaudado")

        self.tree_prod_vendidos.column("nombre", width=350, anchor="w")
        self.tree_prod_vendidos.column("cantidad", width=150, anchor="center")
        self.tree_prod_vendidos.column("recaudado", width=150, anchor="e")
        self.tree_prod_vendidos.pack(fill="both", expand=True, padx=5, pady=5)

        # Botonera inferior
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(btn_frame, text="🔄 Actualizar Reporte", command=self._cargar_datos).pack(side="left")
        ttk.Button(btn_frame, text="❌ Cerrar", command=self.destroy).pack(side="right")

    def _cargar_datos(self):
        # Limpiar tablas
        for r in self.tree_remitos.get_children():
            self.tree_remitos.delete(r)
        for c in self.tree_deudas.get_children():
            self.tree_deudas.delete(c)
        for p in self.tree_prod_vendidos.get_children():
            self.tree_prod_vendidos.delete(p)

        # Obtener datos
        datos = self.db.obtener_reporte_caja()

        # Resumen
        self.lbl_total_remitos.config(text=f"Total Facturado en Remitos: $ {datos['total_remitos']:,.2f}")
        self.lbl_total_deuda.config(text=f"Deuda Total Pendiente de Clientes: $ {datos['total_deuda']:,.2f}")

        # Remitos
        for rem in datos["remitos_detalle"]:
            numero, fecha, cliente, total = rem
            total_val = total if total else 0.0
            self.tree_remitos.insert("", "end", values=(f"N° {numero:06d}", fecha, cliente, f"$ {total_val:,.2f}"))

        # Deudas
        for cli in datos["clientes_con_deuda"]:
            nombre, tel, deuda = cli
            self.tree_deudas.insert("", "end", values=(nombre, tel or "Sin tel", f"$ {deuda:,.2f}"))

        # Productos vendidos
        for prod in datos["productos_vendidos"]:
            nombre, cant, recaudado = prod
            rec_val = recaudado if recaudado else 0.0
            self.tree_prod_vendidos.insert("", "end", values=(nombre, cant, f"$ {rec_val:,.2f}"))
