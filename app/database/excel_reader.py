import pandas as pd
import openpyxl
from pathlib import Path
from typing import Optional
from app.config import EXCEL_PATH, SHEET_NAMES, DATA_HEADER_ROW_START, SALARIO_SHEET
from app.database.models import Actividad, RecursoSalario


class ExcelReader:
    def __init__(self, excel_path: Optional[Path] = None):
        self.path = excel_path or EXCEL_PATH
        self._wb: Optional[openpyxl.Workbook] = None
        self._actividades: list[Actividad] = []
        self._salarios: list[RecursoSalario] = []
        self._cargado = False

    def _open(self) -> openpyxl.Workbook:
        return openpyxl.load_workbook(self.path, data_only=True)

    def cargar(self):
        self._wb = self._open()
        self._cargar_salarios()
        self._cargar_actividades()
        self._wb.close()
        self._cargado = True

    def _cargar_salarios(self):
        ws = self._wb[SALARIO_SHEET]
        for row in ws.iter_rows(min_row=7, values_only=True):
            nombre = row[7]
            if nombre and nombre != "RECURSO" and str(nombre).strip():
                try:
                    salario = RecursoSalario(
                        nombre=str(nombre).strip(),
                        incremento_smlv=float(row[8]) if row[8] is not None and row[8] != "#N/A" else 0.0,
                        salario_base=float(row[9]) if row[9] is not None and row[9] != "#N/A" else 0.0,
                        salario_prestaciones=float(row[10]) if row[10] is not None and row[10] != "#N/A" else 0.0,
                        valor_hora=float(row[11]) if row[11] is not None and row[11] != "#N/A" else 0.0,
                    )
                    self._salarios.append(salario)
                except (ValueError, TypeError, IndexError):
                    continue

    def _cargar_actividades(self):
        for key, sheet_name in SHEET_NAMES.items():
            if sheet_name == SALARIO_SHEET:
                continue
            ws = self._wb[sheet_name]
            self._extract_activities(ws, key)

    def _extract_activities(self, ws, category_key: str):
        max_row = ws.max_row
        data_start = DATA_HEADER_ROW_START

        for row_idx in range(data_start, max_row + 1):
            try:
                nombre = self._cell_value(ws, row_idx, 3)
                if not nombre or len(str(nombre).strip()) < 5:
                    continue
                nombre = str(nombre).strip()
                unidad = str(self._cell_value(ws, row_idx, 4) or "").strip()
                recurso = str(self._cell_value(ws, row_idx, 5) or "").strip()
                horas = self._safe_float(ws, row_idx, 6)
                valor_hora = self._safe_float(ws, row_idx, 7)
                subtotal = self._safe_float(ws, row_idx, 8)
                total = self._safe_float(ws, row_idx, 9)

                recursos_detalle = []
                for offset, col_recurso, col_horas in [(0, 16, 23), (0, 18, 24), (0, 20, 25)]:
                    try:
                        r = ws.cell(row=row_idx, column=col_recurso).value
                        h = ws.cell(row=row_idx + 1, column=col_horas).value if offset == 0 else ws.cell(row=row_idx, column=col_horas).value
                        if r and str(r).strip() not in ("", "0", "#N/A", "#REF!"):
                            recursos_detalle.append({
                                "recurso": str(r).strip(),
                                "horas": self._safe_float_val(h),
                            })
                    except (IndexError, TypeError):
                        continue

                actividad = Actividad(
                    nombre=nombre,
                    unidad=unidad,
                    categoria=category_key,
                    recurso=recurso,
                    horas=horas,
                    valor_hora=valor_hora,
                    subtotal=subtotal,
                    total=total,
                    recursos_detalle=recursos_detalle,
                )
                self._actividades.append(actividad)
            except (IndexError, TypeError, ValueError):
                continue

    @staticmethod
    def _cell_value(ws, row: int, col: int):
        try:
            val = ws.cell(row=row, column=col).value
            if val is not None and str(val).strip() not in ("#N/A", "#REF!", "None", ""):
                return val
        except (IndexError, TypeError):
            pass
        return None

    @staticmethod
    def _safe_float(ws, row: int, col: int) -> float:
        try:
            val = ws.cell(row=row, column=col).value
            if val is not None and str(val).strip() not in ("#N/A", "#REF!", ""):
                return float(val)
        except (ValueError, TypeError, IndexError):
            pass
        return 0.0

    @staticmethod
    def _safe_float_val(val) -> float:
        if val is not None and str(val).strip() not in ("#N/A", "#REF!", ""):
            try:
                return float(val)
            except (ValueError, TypeError):
                pass
        return 0.0

    def get_actividades(self) -> list[Actividad]:
        if not self._cargado:
            self.cargar()
        return self._actividades

    def get_salarios(self) -> list[RecursoSalario]:
        if not self._cargado:
            self.cargar()
        return self._salarios

    def get_actividades_por_categoria(self, categoria: str) -> list[Actividad]:
        return [a for a in self.get_actividades() if a.categoria == categoria]

    def get_categorias(self) -> list[str]:
        return sorted(set(a.categoria for a in self.get_actividades()))
