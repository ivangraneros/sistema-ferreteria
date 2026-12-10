import tkinter as tk
from tkinter import ttk
from datetime import date, datetime
from tkinter import messagebox


def _crear_selector_fecha(parent, fecha_inicial=None):
  if isinstance(fecha_inicial, datetime):
        fecha_inicial = fecha_inicial.date()
  elif not isinstance(fecha_inicial, date):
        fecha_inicial = date.today()

  frame = ttk.Frame(parent)
  dias = [f"{d:02d}" for d in range(1, 32)]
  meses = [f"{m:02d}" for m in range(1, 13)]
  anio_actual = date.today().year
  anios = [str(a) for a in range(anio_actual - 5, anio_actual + 2)]

  cb_dia = ttk.Combobox(frame, values=dias, width=3, state="readonly")
  cb_mes = ttk.Combobox(frame, values=meses, width=3, state="readonly")
  cb_anio = ttk.Combobox(frame, values=anios, width=5, state="readonly")

  cb_dia.set(f"{fecha_inicial.day:02d}")
  cb_mes.set(f"{fecha_inicial.month:02d}")
  cb_anio.set(str(fecha_inicial.year))

  cb_dia.pack(side="left", padx=(0, 2))
  ttk.Label(frame, text="/").pack(side="left")
  cb_mes.pack(side="left", padx=(2, 2))
  ttk.Label(frame, text="/").pack(side="left")
  cb_anio.pack(side="left", padx=(2, 0))


  def obtener_iso():
    d = int(cb_dia.get())
    m = int(cb_mes.get())
    a = int(cb_anio.get())
    return date(a, m, d).strftime("%Y-%m-%d")

  def set_fecha(fecha_obj):
    cb_dia.set(f"{fecha_obj.day:02d}")
    cb_mes.set(f"{fecha_obj.month:02d}")
    cb_anio.set(str(fecha_obj.year))

  return frame, obtener_iso, set_fecha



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

        # Barra de filtro por rango de fechas
        frame_filtro = ttk.LabelFrame(
            self, 
            text=" Filtrar Remitos y Productos Vendidos por Fecha ", 
            padding=8
        )
        frame_filtro.pack(fill="x", padx=10, pady=(0, 8))

        ttk.Label(frame_filtro, text="Desde:").pack(
            side="left", padx=(0, 4))
        (
          self.selector_desde,
          self._get_desde_iso,
          self._set_desde_fecha,
        ) = _crear_selector_fecha(frame_filtro)
        self.selector_desde.pack(side="left", padx=(0, 12))

        ttk.Label(frame_filtro, text="Hasta:").pack(
            side="left", padx=(0, 4))
        (
          self.selector_hasta,
          self._get_hasta_iso,
          self._set_hasta_fecha,
        ) = _crear_selector_fecha(frame_filtro)
        self.selector_hasta.pack(side="left", padx=(0, 10))


        ttk.Button(frame_filtro, text="Filtrar", command=self._aplicar_filtro_fechas).pack(
            side="left", padx=(0, 4)
        )

        ttk.Button(
            frame_filtro, text="Ver todo", command=self._limpiar_filtro_fechas
        ).pack(side="left", padx=3)


        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Pestaña 1: Remitos y Deudas 
        tab_general = ttk.Frame(notebook)
        notebook.add(tab_general, text="Remitos y Deudores")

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
        notebook.add(tab_productos, text="📦 Productos Vendidos")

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



    def _aplicar_filtro_fechas(self):
      try:
        fecha_desde = self._get_desde_iso()
        fecha_hasta = self._get_hasta_iso()
      except ValueError:
        messagebox.showwarning(
            "Fecha inválida",
            "Esa combinación de día y mes no existe.",
            parent=self,
        )
        return

      if fecha_desde > fecha_hasta:
        messagebox.showwarning(
            "Rango inválido",
            "La fecha 'Desde' no puede ser posterior a 'Hasta'.",
            parent=self,
        )
        return

      self._cargar_datos(fecha_desde=fecha_desde, fecha_hasta=fecha_hasta)

    def _limpiar_filtro_fechas(self):
      hoy = date.today()
      self._set_desde_fecha(hoy)
      self._set_hasta_fecha(hoy)
      self._cargar_datos(fecha_desde=None, fecha_hasta=None)



    def _cargar_datos(self, fecha_desde=None, fecha_hasta=None):
      # Limpiar tablas
      for r in self.tree_remitos.get_children():
        self.tree_remitos.delete(r)
      for c in self.tree_deudas.get_children():
        self.tree_deudas.delete(c)
      for p in self.tree_prod_vendidos.get_children():
        self.tree_prod_vendidos.delete(p)

      
      try:
        datos = self.db.obtener_reporte_caja(
            fecha_desde=fecha_desde, fecha_hasta=fecha_hasta
        )
      except TypeError:
        datos = self.db.obtener_reporte_caja()

      
      total_remitos = float(datos.get("total_remitos") or 0.0)
      total_deuda = float(datos.get("total_deuda") or 0.0)
      unidades_totales = sum(
          int(p[1] or 0) for p in datos.get("productos_vendidos", [])
      )

      etiqueta_rango = ""
      if fecha_desde or fecha_hasta:
        etiqueta_rango = (
            f" ({fecha_desde or 'inicio'} a {fecha_hasta or 'hoy'} —"
            f" {unidades_totales} u. vendidas)"
        )
      elif unidades_totales:
        etiqueta_rango = f" ({unidades_totales} u. vendidas)"

      self.lbl_total_remitos.config(
          text=(
              f"Total Facturado en Remitos: $ {total_remitos:,.2f}{etiqueta_rango}"
          )
      )
      self.lbl_total_deuda.config(
          text=f"Deuda Total Pendiente de Clientes: $ {total_deuda:,.2f}"
      )

      # Remitos emitidos
      for rem in datos.get("remitos_detalle", []):
        numero, fecha, cliente, total = rem
        total_val = float(total) if total else 0.0
        num_fmt = (
            f"N° {int(numero):06d}"
            if str(numero).isdigit()
            else str(numero)
        )
        self.tree_remitos.insert(
            "", "end", values=(num_fmt, fecha, cliente, f"$ {total_val:,.2f}")
        )

      # Deudas
      for cli in datos.get("clientes_con_deuda", []):
        nombre, tel, deuda = cli
        deuda_val = float(deuda) if deuda else 0.0
        self.tree_deudas.insert(
            "",
            "end",
            values=(nombre, tel or "Sin tel", f"$ {deuda_val:,.2f}"),
        )

      # Productos vendidos
      for prod in datos.get("productos_vendidos", []):
        nombre, cant, recaudado = prod
        rec_val = float(recaudado) if recaudado else 0.0
        self.tree_prod_vendidos.insert(
            "", "end", values=(nombre, cant, f"$ {rec_val:,.2f}")
        )




  