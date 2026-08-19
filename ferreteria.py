import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from database import DB
from clientes import VentanaClientes
from reportes import VentanaReporteCaja
import datetime
import os

class DialogoProducto(tk.Toplevel):
    def __init__(self, master, titulo="Nuevo Producto", datos=None):
        super().__init__(master)
        self.title(titulo)
        self.geometry("320x350")
        self.resizable(False, False)
        self.grab_set() 

        self.resultado = None
        datos = datos or {}

        frame_form = ttk.Frame(self, padding=15)
        frame_form.pack(fill="both", expand=True)


        # Campos
        ttk.Label(frame_form, text="Código:", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 2))
        self.entry_codigo = ttk.Entry(frame_form, width=32)
        self.entry_codigo.pack(pady=(0, 10))
        if "codigo" in datos:
            self.entry_codigo.insert(0, str(datos["codigo"]))

        ttk.Label(frame_form, text="Nombre:", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 2))
        self.entry_nombre = ttk.Entry(frame_form, width=32)
        self.entry_nombre.pack(pady=(0, 10))
        if "nombre" in datos:
            self.entry_nombre.insert(0, str(datos["nombre"]))

        ttk.Label(frame_form, text="Precio ($):", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 2))
        self.entry_precio = ttk.Entry(frame_form, width=32)
        self.entry_precio.pack(pady=(0, 10))
        if "precio" in datos:
            self.entry_precio.insert(0, str(datos["precio"]))

        ttk.Label(frame_form, text="Stock:", font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 2))
        self.entry_stock = ttk.Entry(frame_form, width=32)
        self.entry_stock.pack(pady=(0, 15))
        if "stock" in datos:
            self.entry_stock.insert(0, str(datos["stock"]))


        # Botón Guardar
        btn_guardar = ttk.Button(self, text="Guardar Producto", command=self._guardar)
        btn_guardar.pack(fill="x", pady=5)

    def _guardar(self):
        codigo = self.entry_codigo.get().strip()
        nombre = self.entry_nombre.get().strip()
        precio_str = self.entry_precio.get().strip()
        stock_str = self.entry_stock.get().strip()

        if not nombre or not precio_str or not stock_str:
            messagebox.showerror("Error", "Todos los campos (salvo código si querés) son obligatorios.", parent=self)
            return

        try:
            precio = float(precio_str.replace(",", "."))
            stock = int(stock_str)
        except ValueError:
            messagebox.showerror("Error", "El precio debe ser un número y el stock un número entero.", parent=self)
            return

        self.resultado = (codigo, nombre, precio, stock)
        self.destroy()

REMITOS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "remitos")





# --- Principal ---

class AppFerreteria(tk.Tk):
    def __init__(self, db):
        super().__init__()

        self.db = db
        self.title("Sistema de Ferretería - Mostrador")
        self.geometry("1150x620")
        self.minsize(950, 550)

        self.db = DB()
        self.remito_items = []  # Lista temporal de productos para el remito actual

        self._construir_layout()
        self._cargar_productos()

    def _construir_layout(self):
        # Contenedor principal dividido en dos paneles (Izquierda: Productos, Derecha: Remito)
        contenedor = ttk.PanedWindow(self, orient="horizontal")
        contenedor.pack(fill="both", expand=True, padx=8, pady=8)

        self.frame_productos = ttk.Frame(contenedor)
        self.frame_remito = ttk.Frame(contenedor)
        contenedor.add(self.frame_productos, weight=3)
        contenedor.add(self.frame_remito, weight=2)

        self._construir_panel_productos(self.frame_productos)
        self._construir_panel_remito(self.frame_remito)

    # -------------------- PANEL PRODUCTOS (IZQUIERDA) --------------------
    def _construir_panel_productos(self, frame):
        ttk.Label(frame, text="Catálogo de Productos", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))

        barra = ttk.Frame(frame)
        barra.pack(fill="x", pady=(0, 6))
        ttk.Label(barra, text="Buscar:").pack(side="left")
        
        self.var_busqueda = tk.StringVar()
        entry_busqueda = ttk.Entry(barra, textvariable=self.var_busqueda)
        entry_busqueda.pack(side="left", fill="x", expand=True, padx=6)
        entry_busqueda.bind("<KeyRelease>", lambda e: self._cargar_productos())

        columnas = ("codigo", "nombre", "precio", "stock")
        self.tree_productos = ttk.Treeview(frame, columns=columnas, show="headings", selectmode="browse")
        
        encabezados = {
            "codigo": ("Código", 80),
            "nombre": ("Nombre", 250),
            "precio": ("Precio", 90),
            "stock": ("Stock", 70),
        }
        for col, (texto, ancho) in encabezados.items():
            self.tree_productos.heading(col, text=texto)
            self.tree_productos.column(col, width=ancho, anchor="w")

        self.tree_productos.pack(fill="both", expand=True)
        self.tree_productos.bind("<Double-1>", self._agregar_a_remito_desde_lista)

        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree_productos.yview)
        self.tree_productos.configure(yscroll=scroll.set)

        ttk.Label(frame, text="💡 Doble clic en un producto para agregarlo al remito →", foreground="#555").pack(anchor="w", pady=(4, 6))

        botones = ttk.Frame(frame)
        botones.pack(fill="x", pady=5)
        ttk.Button(botones, text="+ Nuevo producto", command=self._abrir_nuevo_producto).pack(side="left", padx=(0, 6))
        ttk.Button(botones, text="✏️ Editar", command=self._abrir_editar_producto).pack(side="left", padx=6)
        ttk.Button(botones, text="🗑️ Eliminar", command=self._eliminar_producto).pack(side="left", padx=6)
        
        ttk.Button(botones, text="📊 Reporte de Caja", command=self._abrir_reporte_caja).pack(side="left", padx=6)

    def _cargar_productos(self):
        for row in self.tree_productos.get_children():
            self.tree_productos.delete(row)

        filtro = self.var_busqueda.get().strip()
        productos = self.db.listar_productos(filtro)

        for prod in productos:
            pid, codigo, nombre, precio, stock = prod
            self.tree_productos.insert("", "end", iid=str(pid), values=(codigo, nombre, f"{precio:,.2f}", stock))

    # -------------------- PANEL REMITO (DERECHA) --------------------
    def _construir_panel_remito(self, frame):
        ttk.Label(frame, text="Armado de Remito", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))

        datos = ttk.Frame(frame)
        datos.pack(fill="x", pady=(0, 8))

        ttk.Label(datos, text="Cliente:").grid(row=0, column=0, sticky="e", padx=4, pady=3)
        self.var_cliente = tk.StringVar(value="Consumidor final")

        self.combo_cliente = ttk.Combobox(datos, width=22, state="readonly")
        self.combo_cliente.grid(row=0, column=1, sticky="w", padx=4, pady=3)
        self._actualizar_combo_clientes()

        ttk.Button(datos, text="👥 +", width=3, command=self._abrir_gestion_clientes).grid(row=0, column=2, padx=2)


        ttk.Label(datos, text="Fecha:").grid(row=1, column=0, sticky="e", padx=4, pady=3)
        self.var_fecha = tk.StringVar(value=datetime.date.today().strftime("%d/%m/%Y"))
        ttk.Entry(datos, textvariable=self.var_fecha, width=26).grid(row=1, column=1, sticky="w", padx=4, pady=3)

        ttk.Label(datos, text="N° remito:").grid(row=2, column=0, sticky="e", padx=4, pady=3)
        self.lbl_numero = ttk.Label(datos, text=str(self.db.proximo_numero_remito()), font=("Segoe UI", 10, "bold"))
        self.lbl_numero.grid(row=2, column=1, sticky="w", padx=4, pady=3)

        # Tabla del remito actual
        columnas = ("nombre", "cantidad", "precio", "subtotal")
        self.tree_remito = ttk.Treeview(frame, columns=columnas, show="headings", selectmode="browse", height=10)
        
        encabezados_remito = {
            "nombre": ("Producto", 160),
            "cantidad": ("Cant.", 50),
            "precio": ("P. Unit.", 75),
            "subtotal": ("Subtotal", 85),
        }
        for col, (texto, ancho) in encabezados_remito.items():
            self.tree_remito.heading(col, text=texto)
            self.tree_remito.column(col, width=ancho, anchor="w")
            
        self.tree_remito.pack(fill="both", expand=True)

        botones_items = ttk.Frame(frame)
        botones_items.pack(fill="x", pady=6)
        ttk.Button(botones_items, text="❌ Quitar ítem seleccionado", command=self._quitar_item).pack(side="left")

        self.lbl_total = ttk.Label(frame, text="Total: $ 0.00", font=("Segoe UI", 12, "bold"))
        self.lbl_total.pack(anchor="e", pady=(4, 8))

        botones_finales = ttk.Frame(frame)
        botones_finales.pack(fill="x")
        ttk.Button(botones_finales, text="💾 Generar y Guardar Remito", command=self._generar_remito).pack(side="left", padx=(0, 6))
        ttk.Button(botones_finales, text="🧹 Limpiar", command=self._limpiar_remito).pack(side="left", padx=6)

    def _actualizar_combo_clientes(self):
        clientes = self.db.listar_clientes()

        self.clientes_dict = {f"{c[1]} (ID: {c[0]})": c[0] for c in clientes}
        self.combo_cliente['values'] = list(self.clientes_dict.keys())
        if self.clientes_dict:
            self.combo_cliente.current(0)

    def _abrir_gestion_clientes(self):
        ventana = VentanaClientes(self, self.db)
        self.wait_window(ventana)
        
        self._actualizar_combo_clientes()

    def _agregar_a_remito_desde_lista(self, event=None):
        sel = self.tree_productos.selection()
        if not sel:
            return
        pid = int(sel[0])
        
        # Buscar info fresca del producto en DB
        cursor = self.db.conn.cursor()
        cursor.execute("SELECT nombre, precio, stock FROM productos WHERE id = ?", (pid,))
        prod = cursor.fetchone()
        if not prod:
            return
        nombre, precio, stock = prod

        # Pedir cantidad mediante un diálogo simple
        cantidad = simpledialog.askinteger("Cantidad", f"Cantidad para '{nombre}':", minvalue=1, initialvalue=1, parent=self)
        if not cantidad:
            return

        if cantidad > stock:
            if not messagebox.askyesno("Stock insuficiente", f"Stock disponible: {stock}. ¿Deseas agregarlo de todas formas?"):
                return

        # Agregar a la lista temporal del remito
        self.remito_items.append({
            "producto_id": pid,
            "nombre": nombre,
            "cantidad": cantidad,
            "precio": precio
        })
        self._refrescar_remito_ui()

    def _refrescar_remito_ui(self):
        for row in self.tree_remito.get_children():
            self.tree_remito.delete(row)

        total = 0.0
        for i, it in enumerate(self.remito_items):
            subtotal = it["cantidad"] * it["precio"]
            total += subtotal
            self.tree_remito.insert(
                "", "end", iid=str(i),
                values=(it["nombre"], it["cantidad"], f"{it['precio']:,.2f}", f"{subtotal:,.2f}")
            )
        self.lbl_total.config(text=f"Total: $ {total:,.2f}")

    def _quitar_item(self):
        sel = self.tree_remito.selection()
        if not sel:
            return
        idx = int(sel[0])
        del self.remito_items[idx]
        self._refrescar_remito_ui()

    def _limpiar_remito(self):
        self.remito_items = []
        self.var_cliente.set("Consumidor final")
        self.var_fecha.set(datetime.date.today().strftime("%d/%m/%Y"))
        self.lbl_numero.config(text=str(self.db.proximo_numero_remito()))
        self._refrescar_remito_ui()

    def _generar_remito(self):
        if not self.remito_items:
            messagebox.showwarning("Aviso", "El remito está vacío. Agregá al menos un producto.")
            return

        seleccion_cli = self.combo_cliente.get()
        if not seleccion_cli:
            messagebox.showwarning("Aviso", "Seleccioná un cliente para el remito.")
            return

        cliente_id = self.clientes_dict[seleccion_cli]
        nombre_cliente_str = seleccion_cli.split(" (ID:")[0]
        fecha = self.var_fecha.get().strip()
        numero = self.db.proximo_numero_remito()

        total_remito = sum(it["cantidad"] * it["precio"] for it in self.remito_items)

        # Guardar en base de datos y descontar stock
        self.db.guardar_remito(numero, cliente_id, fecha, self.remito_items, total_remito)

        # Exportar a archivo TXT en carpeta 'remitos/'
        ruta_txt = self._exportar_remito_txt(numero, nombre_cliente_str, fecha, self.remito_items)

        # Recargar productos para reflejar el stock actualizado en pantalla
        self._cargar_productos()

        # Preguntar si desea imprimir automáticamente
        imprimir = messagebox.askyesno(
            "Remito Generado", 
            f"Remito N° {numero} generado correctamente.\n\n¿Querés mandarlo a imprimir ahora?",
            parent=self
        )

        if imprimir:
            try:
                # Esto le ordena a Windows que mande el archivo directamente a la impresora predeterminada
                os.startfile(ruta_txt, "print")
            except Exception as e:
                messagebox.showerror("Error de impresión", f"No se pudo enviar a imprimir automáticamente:\n{e}")

        messagebox.showinfo("Éxito", f"Remito N° {numero} generado correctamente.\n\nGuardado en:\n{ruta_txt}")
        
        self._limpiar_remito()

    def _exportar_remito_txt(self, numero, cliente, fecha, items):
        os.makedirs(REMITOS_DIR, exist_ok=True)
        ruta = os.path.join(REMITOS_DIR, f"remito_{numero}.txt")
        total = sum(it["cantidad"] * it["precio"] for it in items)

        with open(ruta, "w", encoding="utf-8") as f:
            f.write("=" * 42 + "\n")
            f.write(f"       FERRETERÍA - REMITO X\n")
            f.write("=" * 42 + "\n")
            f.write(f"Remito N°: {numero:06d}\n")
            f.write(f"Fecha:     {fecha}\n")
            f.write(f"Cliente:   {cliente}\n")
            f.write("-" * 42 + "\n")
            f.write(f"{'Producto':<18}{'Cant':>6}{'P.Unit':>9}{'Subt':>9}\n")
            f.write("-" * 42 + "\n")
            for it in items:
                subt = it["cantidad"] * it["precio"]
                f.write(f"{it['nombre'][:18]:<18}{it['cantidad']:>6}{it['precio']:>9.2f}{subt:>9.2f}\n")
            f.write("-" * 42 + "\n")
            f.write(f"{'TOTAL:':<33} ${total:>8.2f}\n")
            f.write("=" * 42 + "\n")
        return ruta

    def _abrir_editar_producto(self):
        selected_item = self.tree_productos.selection()
        if not selected_item:
            messagebox.showwarning("Atención", "Por favor, seleccioná un producto de la lista para editar.")
            return

        pid = int(selected_item[0])  

        cursor = self.db.conn.cursor()
        cursor.execute("SELECT codigo, nombre, precio, stock FROM productos WHERE id = ?", (pid,))
        prod = cursor.fetchone()

        if not prod:
            messagebox.showerror("Error", "No se encontró el producto en la base de datos.")
            return

        codigo, nombre, precio, stock = prod

        datos_actuales = {
            "codigo": codigo if codigo else "",
            "nombre": nombre,
            "precio": precio,
            "stock": stock
        }

        dialogo = DialogoProducto(self, titulo="Editar Producto", datos=datos_actuales)
        self.wait_window(dialogo)

        if dialogo.resultado:
            novo_codigo, novo_nombre, novo_precio, novo_stock = dialogo.resultado
            try:
                self.db.editar_producto(pid, novo_codigo, novo_nombre, novo_precio, novo_stock)
                self._cargar_productos()
                messagebox.showinfo("Éxito", "Producto actualizado correctamente.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo actualizar el producto:\n{e}")

    def _eliminar_producto(self):
        selected_item = self.tree_productos.selection()
        if not selected_item:
            messagebox.showwarning("Atención", "Por favor, seleccioná un producto de la lista para eliminar.")
            return

        pid = int(selected_item[0])

        item_data = self.tree_productos.item(selected_item)
        codigo, nombre, precio, stock = item_data["values"]

        confirmar = messagebox.askyesno("Confirmar Eliminación", f"¿Estás seguro de que querés eliminar el producto '{nombre}'?")
        if confirmar:
            try:
                self.db.eliminar_producto(pid)
                self._cargar_productos()
                messagebox.showinfo("Éxito", "Producto eliminado correctamente.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo eliminar el producto:\n{e}")

    def _abrir_nuevo_producto(self):
        dialogo = DialogoProducto(self)
        self.wait_window(dialogo)  # Espera a que la ventana se cierre

        if dialogo.resultado:
            codigo, nombre, precio, stock = dialogo.resultado
            try:
                self.db.agregar_producto(codigo, nombre, precio, stock)
                self._cargar_productos()  # Recarga la tabla para ver el nuevo producto
                messagebox.showinfo("Éxito", "Producto agregado correctamente.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar el producto:\n{e}")



    def _abrir_reporte_caja(self):
        VentanaReporteCaja(self, self.db)