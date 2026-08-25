from copy import copy
from typing import Any
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.cell.cell import Cell

def copy_style(src_cell: Cell, dst_cell: Cell) -> None:
    dst_cell.font = copy(src_cell.font)
    dst_cell.fill = copy(src_cell.fill)
    dst_cell.border = copy(src_cell.border)
    dst_cell.alignment = copy(src_cell.alignment)
    dst_cell.number_format = src_cell.number_format


def find_template_in_column(worksheet: Worksheet, row: int, col: int) -> Cell | None:
    for r in range(row - 1, 0, -1):
        cell = worksheet.cell(row=r, column=col)
        if cell.has_style and getattr(cell, "style_id", 0) != 0:
            return cell
    return None


def write_cell(worksheet: Worksheet, row: int, col: int, value: Any) -> Cell:
    cell = worksheet.cell(row=row, column=col)
    template = find_template_in_column(worksheet, row, col)
    cell.value = value
    copy_style(template, cell)
    return cell
