import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from database import DB
from clientes import VentanaClientes
from reportes import VentanaReporteCaja
import datetime
import os
from pathlib import Path
from fpdf import FPDF
import csv


def _parsear_numero_local(valor_str):
  limpio = str(valor_str or "").strip().replace("$", "").replace(" ", "")
  
  if "," in limpio and "." in limpio:
    limpio = limpio.replace(".", "").replace(",", ".")
  elif "," in limpio:
    limpio = limpio.replace(",", ".")
  return float(limpio)


def _cargar_filas_csv(ruta_archivo):
  with open(ruta_archivo, mode="r", encoding="utf-8-sig", newline="") as f:
    muestra = f.read(2048)
    f.seek(0)
    delimitador = ";" if muestra.count(";") > muestra.count(",") else ","
    lector = csv.reader(f, delimiter=delimitador, quoting=csv.QUOTE_NONE)

    filas = []
    for idx, fila in enumerate(lector):
      celdas = [c.strip() for c in fila]
      if not celdas or not any(celdas):
        continue

     
      if idx == 0 and celdas[0].lower() in ("codigo", "código", "nombre"):
        continue

      if len(celdas) < 3:
        continue

      codigo = celdas[0]
      nombre = celdas[1]
      precio = _parsear_numero_local(celdas[2])
      stock = (
          _parsear_numero_local(celdas[3])
          if len(celdas) >= 4 and celdas[3]
          else None
      )
      filas.append((codigo, nombre, precio, stock))

    return filas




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
        self.remito_items = []  

        self._construir_layout()
        self._cargar_productos()

    def _construir_layout(self):
        # Contenedor principal dividido en dos paneles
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

        ttk.Button(botones, text="Aumentar Precios (%)", command=self._aumentar_precios_porcentaje).pack(side="left", padx=6)

        ttk.Button(botones, text="Subir Lista de Precios", command=self._subir_lista_precios).pack(side="left", padx=6)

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
        columnas = ("nombre", "cantidad", "precio", "subtotal","descuento")
        self.tree_remito = ttk.Treeview(frame, columns=columnas, show="headings", selectmode="browse", height=10)
        
        encabezados_remito = {
            "nombre": ("Producto", 160),
            "cantidad": ("Cant.", 50),
            "precio": ("P. Unit.", 75),
            "subtotal": ("Subtotal", 85),
            "descuento": ("Desc.", 50)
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
        
        
        cursor = self.db.conn.cursor()
        cursor.execute("SELECT nombre, precio, stock FROM productos WHERE id = ?", (pid,))
        prod = cursor.fetchone()
        if not prod:
            return
        nombre, precio, stock = prod

        
        cantidad = simpledialog.askinteger("Cantidad", f"Cantidad para '{nombre}':", minvalue=1, initialvalue=1, parent=self)

        if not cantidad:
            return

        if cantidad > stock:
            if not messagebox.askyesno("Stock insuficiente", f"Stock disponible: {stock}. ¿Deseas agregarlo de todas formas?"):
                return

        desc_str = simpledialog.askstring(
            "Descuento (%)",
            f"Descuento para '{nombre}' (0-100):",
            initialvalue="0",
            parent=self
        )
        if desc_str is None:
            return
        try:
            desc_pct = float(desc_str.strip().replace(",", "."))
            if not (0.0 <= desc_pct <= 100.0):
                raise ValueError("El descuento debe estar entre 0 y 100.")
        except ValueError as e:
            messagebox.showerror("Error", f"Descuento inválido: {e}")
            return

        precio_num = float(precio)
        subtotal = round(cantidad * precio_num * (1.0 - desc_pct / 100.0), 2)

        
        self.remito_items.append({
            "producto_id": pid,
            "nombre": nombre,
            "cantidad": cantidad,
            "precio": precio,
            "subtotal": subtotal,
            "desc_pct": desc_pct
        })
        self._refrescar_remito_ui()

    def _refrescar_remito_ui(self):
        for row in self.tree_remito.get_children():
            self.tree_remito.delete(row)

        total = 0.0
        for i, it in enumerate(self.remito_items):
            desc_pct = float(it.get("desc_pct", 0.0))
            subtotal = it.get("subtotal")
            if subtotal is None:
                subtotal = round(it["cantidad"] * float(it["precio"]) * (1.0 - desc_pct / 100.0), 2)
                it["subtotal"] = subtotal
            total += subtotal
            desc_fmt = f"{desc_pct:g}%" if desc_pct > 0 else "0%"
            self.tree_remito.insert(
                "", 
                "end", 
                iid=str(i),
                values=(it["nombre"], 
                    it["cantidad"], 
                    f"{float(it['precio']):,.2f}", f"{subtotal:,.2f}", 
                    desc_fmt)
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

        if getattr(self, "_generando_remito", False):
            return
        self._generando_remito = True

        try:
            if not self.remito_items:
                messagebox.showwarning("Aviso", "El remito está vacío. Agregá al menos un producto.")
                return

        finally:
            self._generando_remito = False

            
        seleccion_cli = self.combo_cliente.get()
        if not seleccion_cli:
            messagebox.showwarning("Aviso", "Seleccioná un cliente para el remito.")
            return

        cliente_id = self.clientes_dict[seleccion_cli]
        nombre_cliente_str = seleccion_cli.split(" (ID:")[0]
        fecha = self.var_fecha.get().strip()
        numero = self.db.proximo_numero_remito()

        total_remito = sum(it["cantidad"] * it["precio"] for it in self.remito_items)

        
        self.db.guardar_remito(numero, cliente_id, fecha, self.remito_items, total_remito)
       
        ruta_txt = self._exportar_remito_txt(numero, nombre_cliente_str, fecha, self.remito_items)

        self._cargar_productos()


        ruta_pdf = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar remito en PDF",
            defaultextension=".pdf",
            initialfile=f"remito_{numero:06d}.pdf",
            filetypes=[("Archivo PDF", "*.pdf")],
        )

        if ruta_pdf:
            self._exportar_remito_pdf(
                numero, nombre_cliente_str, fecha, self.remito_items, ruta_pdf
            )


        messagebox.showinfo(
            "Éxito",
            f"TXT guardado en:\n{ruta_txt}"
            + (f"\nPDF guardado en:\n{ruta_pdf}" if ruta_pdf else ""),
            parent=self,
        )
        self._limpiar_remito()

        

    def _fmt_miles(self, valor, decimales=2):
            if decimales == 0:
                return f"{int(round(valor)):,}".replace(",", ".")
            
            texto = f"{valor:,.{decimales}f}"
            return texto.replace(",", "X").replace(".", ",").replace("X", ".")

    def _exportar_remito_txt(self, numero, cliente, fecha, items, min_filas=15):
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
            
            total_filas = max(len(items), min_filas)
            for i in range(total_filas):
                if i < len(items):
                    it = items[i]
                    subt = it["cantidad"] * it["precio"]
                    cant_str = self._fmt_miles(it["cantidad"], 0)
                    punit_str = self._fmt_miles(it["precio"], 2)
                    subt_str = self._fmt_miles(subt, 2)

                    f.write(
                        f"{it['nombre'][:18]:<18}{cant_str:>6}{punit_str:>11}{subt_str:>11}\n"
                    )
                else:
                    f.write(f"{'':<18}{'':>6}{'':>11}{'':>11}\n")
                    f.write("-" * 42 + "\n")
                    f.write(f"{'TOTAL:':<33} ${total:>8.2f}\n")
                    f.write("=" * 42 + "\n")
            return ruta


    def _exportar_remito_pdf(self, numero, cliente, fecha, items, ruta_pdf, min_filas=15):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "FERRETERÍA - REMITO X", ln=True, align="C")

        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 7, f"Remito N°: {numero:06d}", ln=True)
        pdf.cell(0, 7, f"Fecha: {fecha}", ln=True)
        pdf.cell(0, 7, f"Cliente: {cliente}", ln=True)
        pdf.ln(4)

        # Encabezados de tabla
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(85, 8, "Producto", border=1)
        pdf.cell(25, 8, "Cant.", border=1, align="R")
        pdf.cell(35, 8, "P. Unit.", border=1, align="R")
        pdf.cell(40, 8, "Subtotal", border=1, align="R", ln=True)
        pdf.cell(35, 8, "Desc.", border=1, align="R", ln=True)

        pdf.set_font("Helvetica", "", 10)
        total = sum(it["cantidad"] * it["precio"] for it in items)
        total_filas = max(len(items), min_filas)

        for i in range(total_filas):
            if i < len(items):
                it = items[i]
                subt = it["cantidad"] * it["precio"]
                pdf.cell(85, 8, str(it["nombre"])[:38], border=1)
                pdf.cell(25, 8, self._fmt_miles(it["cantidad"], 0), border=1, align="R")
                pdf.cell(35, 8, f"${self._fmt_miles(it['precio'], 2)}", border=1, align="R")
                desc_pct = it.get("desc_pct", 0.0)
                desc_fmt = f"{desc_pct:g}%" if desc_pct > 0 else "0%"
                pdf.cell(35, 8, desc_fmt, border=1, align="R")
                pdf.cell(40, 8, f"${self._fmt_miles(subt, 2)}", border=1, align="R", ln=True)
            else:

                pdf.cell(85, 8, "", border=1)
                pdf.cell(25, 8, "", border=1, align="R")
                pdf.cell(35, 8, "", border=1, align="R")
                pdf.cell(40, 8, "", border=1, align="R", ln=True)

        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 10, f"TOTAL: ${self._fmt_miles(total, 2)}", ln=True, align="R")

        pdf.output(str(ruta_pdf))

    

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
        self.wait_window(dialogo)

        if dialogo.resultado:
            codigo, nombre, precio, stock = dialogo.resultado
            try:
                self.db.agregar_producto(codigo, nombre, precio, stock)
                self._cargar_productos() 
                messagebox.showinfo("Éxito", "Producto agregado correctamente.")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar el producto:\n{e}")



    def _abrir_reporte_caja(self):
        VentanaReporteCaja(self, self.db)


    def _aumentar_precios_porcentaje(self):
        valor_str = simpledialog.askstring(
            "Aumento General de Precios",
            (
                "Ingrese el porcentaje de aumento (ej. 15 para +15% o -10 para -10%):"
            ),
            parent=self,
        )
        if not valor_str:
            return

        try:
            porcentaje = float(valor_str.strip().replace(",", "."))
            if porcentaje <  -100.0:
                raise ValueError()
        except ValueError:
            messagebox.showerror(
                "Error",
                "Ingresá un número válido (ej. 15 o -10).",
                parent=self,
            )
            return

        confirmar = messagebox.askyesno(
            "Confirmar actualización",
            (
                f"¿Aplicar un {porcentaje:g}% a TODOS los precios de la lista de"
                " productos?"
            ),
            parent=self,
        )
        if not confirmar:
            return

        try:
            afectados = self.db.aumentar_precio_porcentaje(porcentaje)
            self._cargar_productos()  
            messagebox.showinfo(
                "Precios actualizados",
                f"Se actualizaron {afectados} productos un {porcentaje:g}%.",
                parent=self,
            )
        except Exception as e:
            messagebox.showerror(
                "Error", f"No se pudieron actualizar los precios:\n{e}", parent=self
            )


    def _subir_lista_precios(self):
      ruta = filedialog.askopenfilename(
          title="Seleccionar lista de precios",
          filetypes=[
              ("Archivos CSV", "*.csv"),
              ("Todos los archivos", "*.*"),
          ],
          parent=self,
      )
      if not ruta:
        return

      try:
        filas = _cargar_filas_csv(ruta)
        if not filas:
          messagebox.showwarning(
              "Archivo vacío",
              "No se encontraron filas válidas de productos en el archivo.",
              parent=self,
          )
          return

        if not messagebox.askyesno(
            "Confirmar carga de precios",
            (
                f"Se procesarán {len(filas)} productos desde el archivo.\n"
                "¿Deseás continuar?"
            ),
            parent=self,
        ):
          return

        actualizados, insertados = self.db.importar_lista_precios(filas)
        self._cargar_productos()
        messagebox.showinfo(
            "Lista actualizada",
            (
                "Importación finalizada:\n"
                f"• Productos actualizados: {actualizados}\n"
                f"• Productos nuevos agregados: {insertados}"
            ),
            parent=self,
        )
      except Exception as e:
        messagebox.showerror(
            "Error al subir lista",
            f"No se pudo procesar el archivo:\n{e}",
            parent=self,
        )