import sqlite3
import os
from pathlib import Path
import sys
import traceback


if getattr(sys, "frozen", False):
  BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
  BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, "ferreteria.db")

class DB:
    def __init__(self, path=DB_PATH):
        self.conn = sqlite3.connect(path)
        # Activamos las foreign keys para mantener la integridad
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._crear_tablas()

    def _crear_tablas(self):
        cursor = self.conn.cursor()
        
        # Tabla de Productos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT UNIQUE,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL DEFAULT 0,
                stock INTEGER NOT NULL DEFAULT 0
            )
        """)

        # Tabla de Clientes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                telefono TEXT,
                direccion TEXT,
                saldo_deudor REAL DEFAULT 0.0
            )
        """)
        
        # Tabla de Remitos (Encabezado)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS remitos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                numero INTEGER UNIQUE,
                cliente_id INTEGER,
                fecha TEXT,
                FOREIGN KEY(cliente_id) REFERENCES clientes(id) 
            )
        """)
        
        # Tabla de Ítems del Remito (Detalle)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS remito_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                remito_id INTEGER NOT NULL,
                nombre TEXT,
                cantidad REAL,
                precio_unit REAL,
                FOREIGN KEY(remito_id) REFERENCES remitos(id) ON DELETE CASCADE
            )
        """)
        
        self.conn.commit()

    def listar_productos(self, filtro=""):
        cursor = self.conn.cursor()
        if filtro:
            like = f"%{filtro}%"
            cursor.execute(
                "SELECT id, codigo, nombre, precio, stock FROM productos "
                "WHERE codigo LIKE ? OR nombre LIKE ? ORDER BY nombre",
                (like, like)
            )
        else:
            cursor.execute("SELECT id, codigo, nombre, precio, stock FROM productos ORDER BY nombre")
        return cursor.fetchall()

    def agregar_producto(self, codigo, nombre, precio, stock):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO productos (codigo, nombre, precio, stock) VALUES (?, ?, ?, ?)",
            (codigo, nombre, precio, stock)
        )
        self.conn.commit()

    def editar_producto(self, pid, codigo, nombre, precio, stock):
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE productos SET codigo=?, nombre=?, precio=?, stock=? WHERE id=?",
            (codigo, nombre, precio, stock, pid)
        )
        self.conn.commit()

    def eliminar_producto(self, pid):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM productos WHERE id=?", (pid,))
        self.conn.commit()


# --- Métodos para Remitos ---
    def proximo_numero_remito(self):

        cursor = self.conn.cursor()
        cursor.execute("SELECT COALESCE(MAX(numero), 0) + 1 FROM remitos")
        return cursor.fetchone()[0]

    def guardar_remito(self, numero, cliente_id, fecha, items, total_remito):
        cursor = self.conn.cursor()
        # 1. Guardar el encabezado del remito
        cursor.execute(
            "INSERT INTO remitos (numero, cliente_id, fecha) VALUES (?, ?, ?)",
            (numero, cliente_id, fecha)
        )
        remito_id = cursor.lastrowid

        # 2. Guardar los ítems del remito y descontar stock de productos
        for it in items:
            cursor.execute(
                "INSERT INTO remito_items (remito_id, nombre, cantidad, precio_unit) VALUES (?, ?, ?, ?)",
                (remito_id, it["nombre"], it["cantidad"], it["precio"])
            )
            # Descontar stock automáticamente
            cursor.execute(
                "UPDATE productos SET stock = stock - ? WHERE id = ?",
                (it["cantidad"], it["producto_id"])
            )

            if cliente_id:
                cursor.execute(
                "UPDATE clientes SET saldo_deudor = saldo_deudor + ? WHERE id = ?",
                (total_remito, cliente_id)
            )

        self.conn.commit()
        return remito_id


    def listar_clientes(self, filtro=""):
        cursor = self.conn.cursor()
        if filtro:
            cursor.execute("SELECT id, nombre, telefono, direccion, saldo_deudor FROM clientes WHERE nombre LIKE ?", (f"%{filtro}%",))
        else:
            cursor.execute("SELECT id, nombre, telefono, direccion, saldo_deudor FROM clientes")
        return cursor.fetchall()

    def agregar_cliente(self, nombre, telefono, direccion):
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO clientes (nombre, telefono, direccion, saldo_deudor) VALUES (?, ?, ?, 0.0)",
            (nombre, telefono, direccion)
        )
        self.conn.commit()

    def guardar_remito_con_cuenta(self, numero, cliente_id, fecha, items, total_remito):
        cursor = self.conn.cursor()
        # 1. Guardar el remito vinculado al cliente
        cursor.execute(
            "INSERT INTO remitos (numero, cliente_id, fecha) VALUES (?, ?, ?)",
            (numero, cliente_id, fecha)
        )
        remito_id = cursor.lastrowid

        # 2. Guardar ítems y descontar stock
        for it in items:
            cursor.execute(
                "INSERT INTO remito_items (remito_id, nombre, cantidad, precio_unit) VALUES (?, ?, ?, ?)",
                (remito_id, it["nombre"], it["cantidad"], it["precio"])
            )
            cursor.execute(
                "UPDATE productos SET stock = stock - ? WHERE id = ?",
                (it["cantidad"], it["producto_id"])
            )

        # 3. Sumar la deuda al saldo del cliente
        if cliente_id:
            cursor.execute(
                "UPDATE clientes SET saldo_deudor = saldo_deudor + ? WHERE id = ?",
                (total_remito, cliente_id)
            )

        self.conn.commit()
        return remito_id
    
    def listar_remitos_por_cliente(self, cliente_id):
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, numero, fecha FROM remitos WHERE cliente_id = ? ORDER BY id DESC",
            (cliente_id,)
        )
        return cursor.fetchall()

    def listar_items_remito(self, remito_id):
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT nombre, cantidad, precio_unit FROM remito_items WHERE remito_id = ?",
            (remito_id,)
        )
        return cursor.fetchall()

    def registrar_pago_cliente(self, cliente_id, monto):
        cursor = self.conn.cursor()
        # Restamos el monto pagado al saldo deudor actual
        cursor.execute(
            "UPDATE clientes SET saldo_deudor = MAX(0, saldo_deudor - ?) WHERE id = ?",
            (monto, cliente_id)
        )
        self.conn.commit()



    @staticmethod
    def _sql_fecha_ddmmyyyy_a_iso(col="r.fecha"):
        
        return (
            f"substr(trim({col}), 7, 4) || '-' || substr(trim({col}), 4, 2) ||"
            f" '-' || substr(trim({col}), 1, 2)"
        )

    def obtener_reporte_caja(self, fecha_desde=None, fecha_hasta=None):
        """Retorna un resumen financiero entre fechas"""
        cursor = self.conn.cursor()

        expr_fecha = self._sql_fecha_ddmmyyyy_a_iso("r.fecha")
        condiciones = []
        params = []

        if fecha_desde:
            condiciones.append(f"{expr_fecha} >= ?")
            params.append(fecha_desde)

        if fecha_hasta:
            condiciones.append(f"{expr_fecha} <= ?")
            params.append(fecha_hasta)

        where_clause = (" WHERE " + " AND ".join(condiciones)) if condiciones else ""

        # 1. Remitos emitidos en el rango
        sql_remitos = f"""
                SELECT r.numero, r.fecha, c.nombre as cliente,
                    (SELECT SUM(ri.cantidad * ri.precio_unit)
                        FROM remito_items ri
                        WHERE ri.remito_id = r.id) as total_remito
                FROM remitos r
                JOIN clientes c ON r.cliente_id = c.id
                {where_clause}
                ORDER BY r.id DESC
            """
        cursor.execute(sql_remitos, params)
        remitos_detalle = cursor.fetchall()

        # 2. Total general de remitos filtrados
        total_remitos_monto = sum(r[3] for r in remitos_detalle if r[3])

        # 3. Deudores (saldo actual general)
        cursor.execute(
            "SELECT nombre, telefono, saldo_deudor FROM clientes WHERE saldo_deudor"
            " > 0"
        )
        clientes_con_deuda = cursor.fetchall()
        total_deuda_actual = sum(c[2] for c in clientes_con_deuda)

        # 4. Cantidad vendida y recaudado por producto en el rango
        sql_productos = f"""
                SELECT ri.nombre,
                    SUM(ri.cantidad) as total_vendido,
                    SUM(ri.cantidad * ri.precio_unit) as recaudado
                FROM remito_items ri
                JOIN remitos r ON ri.remito_id = r.id
                {where_clause}
                GROUP BY ri.nombre
                ORDER BY total_vendido DESC
            """
        cursor.execute(sql_productos, params)
        productos_vendidos = cursor.fetchall()

        return {
            "remitos_detalle": remitos_detalle,
            "total_remitos": total_remitos_monto or 0.0,
            "clientes_con_deuda": clientes_con_deuda,
            "total_deuda": total_deuda_actual or 0.0,
            "productos_vendidos": productos_vendidos,
        }

    def aumentar_precio_porcentaje(self, porcentaje):

        pct = float(porcentaje)
        if pct < -100.0:
            raise ValueError("El porcentaje no puede ser menor a -100%")
        
        factor = 1.0 + (pct / 100.0)
        cursor = self.conn.cursor()
        cursor.execute(
            """
            UPDATE productos
            SET precio = ROUND(precio * ?, 2)
            """,
            (factor,),
        )
        self.conn.commit()
        return cursor.rowcount  


    def calcular_subtotal_item(self, cantidad, precio_unitario, desc_pct=0.0):
        desc = max(0.0, min(100.0, float(desc_pct or 0.0)))
        bruto = float(cantidad) * float(precio_unitario)
        return round(bruto * (1.0 - desc / 100.0), 2)


    def importar_lista_precios(self, filas):
      """
        filas: lista de tuplas (codigo, nombre, precio, stock_opcional)
        Retorna (actualizados, insertados)
        """
      cursor = self.conn.cursor()
      actualizados = 0
      insertados = 0

      for fila in filas:
        if len(fila) >= 4:
          codigo = str(fila[0] or "").strip()
          nombre = str(fila[1] or "").strip()
          precio = fila[2]
          stock = fila[3]
        elif len(fila) == 3:
          codigo = ""
          nombre = str(fila[0] or "").strip()
          precio = fila[1]
          stock = fila[2]
        else:
          continue

        if not nombre:
          continue

        precio = max(0.0, round(float(precio), 2))
        stock = (
            int(float(stock))
            if stock not in (None, "")
            else None
        )


        existente = None
        if codigo:
          cursor.execute(
              "SELECT id, codigo, stock FROM productos WHERE TRIM(codigo) = ?",
              (codigo,),
          )
          existente = cursor.fetchone()

        if not existente:
          cursor.execute(
              """
                SELECT id, codigo, stock FROM productos
                WHERE LOWER(TRIM(nombre)) = LOWER(?)
                """,
              (nombre,),
          )
          existente = cursor.fetchone()

        if existente:
          prod_id, codigo_actual, stock_actual = existente
          codigo_final = codigo or (str(codigo_actual).strip() if codigo_actual else "")
          if stock is not None:
            cursor.execute(
                """
                    UPDATE productos
                    SET codigo = ?, nombre = ?, precio = ?, stock = ?
                    WHERE id = ?
                    """,
                (codigo_final or None, nombre, precio, stock, prod_id),
            )
          else:
            cursor.execute(
                """
                    UPDATE productos
                    SET codigo = ?, nombre = ?, precio = ?
                    WHERE id = ?
                    """,
                (codigo_final or None, nombre, precio, prod_id),
            )
          actualizados += 1
        else:
          stock_nuevo = stock if stock is not None else 0
          cursor.execute(
              """
                INSERT INTO productos (codigo, nombre, precio, stock)
                VALUES (?, ?, ?, ?)
                """,
              (codigo or None, nombre, precio, stock_nuevo),
          )
          insertados += 1

      self.conn.commit()
      return actualizados, insertados

if __name__ == "__main__":
    db = DB()
    