"""Đọc bảng điểm giáo viên tải lên (.xls, .xlsx, .csv).

Nhận đúng biểu mẫu "BẢNG ĐIỂM CHI TIẾT" của trường: mỗi lớp một sheet, vài dòng
tiêu đề, dòng "STT | Mã học sinh | Họ và tên...", dòng "TX1 TX2 TX3 GK1 CK1".
Tệp được xử lý trong bộ nhớ, không ghi ra đĩa.
"""
from __future__ import annotations

import datetime as dt
import io
import os
import re
import unicodedata

import numpy as np
import pandas as pd


class LoiDocTep(Exception):
    """Lỗi có thông báo dễ hiểu để hiện cho giáo viên."""


def bo_dau(s) -> str:
    s = str(s or "").replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


# ---------------------------------------------------------------- đọc thô
def _doc_xls(data: bytes) -> dict[str, list[list]]:
    import xlrd

    # ignore_workbook_corruption: tệp .xls xuất từ phần mềm quản lí điểm thường
    # có bảng chỉ mục hơi lệch; Excel vẫn mở được nhưng xlrd mặc định báo lỗi.
    wb = xlrd.open_workbook(
        file_contents=data, ignore_workbook_corruption=True, logfile=io.StringIO()
    )
    out = {}
    for sh in wb.sheets():
        rows = []
        for r in range(sh.nrows):
            row = []
            for c in range(sh.ncols):
                v, t = sh.cell_value(r, c), sh.cell_type(r, c)
                if t == xlrd.XL_CELL_DATE:
                    try:
                        v = xlrd.xldate_as_datetime(v, wb.datemode)
                    except Exception:
                        pass
                elif t == xlrd.XL_CELL_ERROR:
                    v = "#LỖI"
                row.append(v)
            rows.append(row)
        out[sh.name] = rows
    return out


def _doc_xlsx(data: bytes) -> dict[str, list[list]]:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    return {
        ws.title: [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
        for ws in wb.worksheets
    }


def _doc_csv(data: bytes, ten: str) -> dict[str, list[list]]:
    import csv

    for enc in ("utf-8-sig", "cp1258", "latin1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    sep = ";" if text[:2000].count(";") > text[:2000].count(",") else ","
    return {os.path.splitext(ten)[0]: list(csv.reader(io.StringIO(text), delimiter=sep))}


def doc_tho(data: bytes, ten: str) -> dict[str, list[list]]:
    try:
        if data[:4] == b"\xd0\xcf\x11\xe0":
            return _doc_xls(data)
        if data[:2] == b"PK":
            return _doc_xlsx(data)
        if ten.lower().endswith(".csv"):
            return _doc_csv(data, ten)
    except Exception as e:  # tệp hỏng, có mật khẩu...
        raise LoiDocTep(
            f"Không mở được tệp “{ten}”. Tệp có thể bị hỏng hoặc đang đặt mật khẩu. "
            "Hãy mở bằng Excel, chọn Lưu thành (Save As) dạng .xlsx rồi tải lên lại."
        ) from e
    raise LoiDocTep(f"Tệp “{ten}” không phải Excel (.xls, .xlsx) hoặc CSV.")


# ---------------------------------------------------------------- ô điểm
def doc_diem(v) -> tuple[float, str | None]:
    """Trả về (giá trị số hoặc NaN, mô tả lỗi hoặc None)."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan, None
    if isinstance(v, (dt.datetime, dt.date)):
        return np.nan, f"Excel đã tự đổi điểm thành ngày; có thể điểm đúng là {v.day}.{v.month}"
    if isinstance(v, bool):
        return np.nan, "Ô điểm chứa giá trị không phải số"
    if isinstance(v, (int, float)):
        return round(float(v), 4), None
    s = str(v).strip()
    if not s:
        return np.nan, None
    if re.fullmatch(r"[+-]?\d+([.,]\d+)?", s):
        return float(s.replace(",", ".")), None
    return np.nan, "Ô điểm chứa chữ hoặc gõ sai dạng số"


def _hien(v) -> str:
    """Giá trị nguyên văn để hiển thị lại."""
    if v is None or v == "":
        return ""
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float):
        return f"{v:g}"
    return str(v).strip()


def _ma(v) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return re.sub(r"\.0$", "", str(v or "").strip())


# ---------------------------------------------------------------- nhận dạng cột
def _loai_cot(nhan: str) -> str | None:
    n = bo_dau(nhan).replace(" ", "")
    if re.fullmatch(r"tx\d+", n):
        return n.upper()
    if re.fullmatch(r"(gk|ddggk)\d*", n):
        return "GK"
    if re.fullmatch(r"(ck|ddgck)\d*", n):
        return "CK"
    if n.startswith(("dtb", "tbm", "diemtb")):
        return "DTB"
    if n in ("mahocsinh", "mahs"):
        return "MaHS"
    if n in ("hovaten", "hoten", "hotenhocsinh"):
        return "HoTen"
    if n in ("lop", "lophoc"):
        return "Lop"
    if n in ("stt", "tt"):
        return "STT"
    return None


def _tim_tieu_de(rows: list[list]) -> tuple[int, int, dict[str, int]] | None:
    """Trả về (dòng tiêu đề, dòng dữ liệu đầu tiên, {tên cột: vị trí})."""
    for i, row in enumerate(rows[:30]):
        cot = {}
        for c, v in enumerate(row):
            k = _loai_cot(v)
            if k and k not in cot:
                cot[k] = c
        if "MaHS" not in cot and "HoTen" not in cot:  # cột mã học sinh không bắt buộc
            continue
        bat_dau = i + 1
        if i + 1 < len(rows):  # tiêu đề hai tầng
            phu = {}
            for c, v in enumerate(rows[i + 1]):
                k = _loai_cot(v)
                if k and k not in phu:
                    phu[k] = c
            if any(k.startswith("TX") or k in ("GK", "CK") for k in phu):
                cot.update(phu)
                bat_dau = i + 2
        return i, bat_dau, cot
    return None


def ten_mon(s: str) -> str:
    """"TIN HỌC" -> "Tin học", "TIẾNG ANH" -> "Tiếng Anh"."""
    s = re.sub(r"\s+", " ", s).strip().capitalize()
    return re.sub(r"^(Tiếng|Ngoại ngữ) (\w)", lambda m: f"{m.group(1)} {m.group(2).upper()}", s)


def _thong_tin_chung(rows: list[list], den: int, ten_sheet: str) -> dict:
    tt = {"Mon": "", "HocKy": "", "NamHoc": "", "Lop": ""}
    for row in rows[:den]:
        s = unicodedata.normalize("NFC", " ".join(str(v) for v in row if v not in (None, "")))
        if m := re.search(r"MÔN\s+(.+?)\s*(?:-|–|$)", s, re.I):
            tt["Mon"] = tt["Mon"] or ten_mon(m.group(1))
        if m := re.search(r"HỌC K[ỲÌ]\s*(\d|I{1,2})", s, re.I):
            tt["HocKy"] = tt["HocKy"] or m.group(1).upper().replace("II", "2").replace("I", "1")
        if m := re.search(r"(\d{4}\s*[-–]\s*\d{4})", s):
            tt["NamHoc"] = tt["NamHoc"] or m.group(1)
        if m := re.search(r"Lớp\s*:?\s*(\d{1,2}\s*[A-Z]+\s*\d*)", s, re.I):
            tt["Lop"] = tt["Lop"] or m.group(1).replace(" ", "").upper()
    if not tt["Lop"]:
        if m := re.search(r"(1[0-2]|[6-9])\s*([A-Za-z]{1,3}\d{0,2})\s*$", ten_sheet):
            tt["Lop"] = (m.group(1) + m.group(2)).upper()
    return tt


def _doc_sheet(rows: list[list], ten_sheet: str, ten_tep: str) -> pd.DataFrame | None:
    td = _tim_tieu_de(rows)
    if td is None:
        return None
    i, bat_dau, cot = td
    cot_diem = [k for k in cot if k.startswith("TX") or k in ("GK", "CK")]
    if not cot_diem:
        return None
    tt = _thong_tin_chung(rows, i, ten_sheet)

    # "Họ và tên" gộp hai cột: họ đệm + tên
    c_ten = cot.get("HoTen")
    ghep = (
        c_ten is not None
        and c_ten + 1 < len(rows[i])
        and str(rows[i][c_ten + 1] or "").strip() == ""
        and (c_ten + 1) not in cot.values()
    )

    kq = []
    for r in range(bat_dau, len(rows)):
        row = list(rows[r]) + [""] * 3
        if any(bo_dau(v).startswith("thong ke") for v in row if isinstance(v, str)):
            break

        def lay(k):
            c = cot.get(k)
            return row[c] if c is not None and c < len(row) else ""

        ten = str(lay("HoTen") or "").strip()
        if ghep:
            ten = f"{ten} {str(row[c_ten + 1] or '').strip()}".strip()
        if bo_dau(ten) in ("tot", "kha", "dat", "chua dat"):  # bảng thống kê cuối trang
            break
        ma, stt = _ma(lay("MaHS")), _ma(lay("STT"))
        if not ten and not ma:
            continue
        if not ma and not stt.isdigit() and ("STT" in cot or not any(_hien(lay(k)) for k in cot_diem)):
            continue
        d = {
            "Tep": ten_tep,
            "Mon": tt["Mon"] or "Chưa rõ môn",
            "HocKy": tt["HocKy"],
            "NamHoc": tt["NamHoc"],
            "Lop": (_ma(lay("Lop")).upper() or tt["Lop"] or ten_sheet),
            "STT": int(stt) if stt.isdigit() else len(kq) + 1,
            "MaHS": ma,
            "HoTen": re.sub(r"\s+", " ", ten) or f"HS {ma}",
        }
        for k in cot_diem + (["DTB"] if "DTB" in cot else []):
            so, loi = doc_diem(lay(k))
            d[k], d[f"{k}__goc"], d[f"{k}__loi"] = so, _hien(lay(k)), loi or ""
        kq.append(d)
    return pd.DataFrame(kq) if kq else None


def doc_bang_diem(data: bytes, ten: str) -> tuple[pd.DataFrame, list[str]]:
    """Đọc một tệp, trả về (bảng điểm gộp các sheet, danh sách lưu ý)."""
    luu_y, ds = [], []
    for ten_sheet, rows in doc_tho(data, ten).items():
        bang = _doc_sheet(rows, ten_sheet, ten)
        if bang is None:
            luu_y.append(f"Bỏ qua sheet “{ten_sheet}”: không có học sinh hoặc không có cột điểm TX, GK, CK.")
        else:
            ds.append(bang)
    if not ds:
        raise LoiDocTep(
            f"Không tìm thấy bảng điểm trong tệp “{ten}”. Tệp cần có dòng tiêu đề gồm "
            "“Họ và tên” và các cột điểm TX1, TX2, TX3, GK1, CK1 như biểu mẫu (cột “Mã học sinh” có hay không đều được)."
        )
    return pd.concat(ds, ignore_index=True), luu_y


def gop_bang(ds: list[pd.DataFrame]) -> pd.DataFrame:
    df = pd.concat(ds, ignore_index=True)
    for c in df.columns:
        if c.endswith(("__goc", "__loi")):
            df[c] = df[c].fillna("")
    return df


def cot_diem(df: pd.DataFrame) -> list[str]:
    tx = sorted((c for c in df.columns if re.fullmatch(r"TX\d+", c)), key=lambda c: int(c[2:]))
    return tx + [c for c in ("GK", "CK") if c in df.columns]


def doc_danh_sach(data: bytes, ten: str) -> pd.DataFrame:
    """Đọc danh sách học sinh toàn trường (STT, Lớp học, Mã học sinh, Họ và tên)."""
    for rows in doc_tho(data, ten).values():
        td = _tim_tieu_de(rows)
        if td is None or not {"MaHS", "HoTen", "Lop"} <= set(td[2]):
            continue
        _, bat_dau, cot = td
        kq = [
            {
                "Lop": _ma(r[cot["Lop"]]).upper(),
                "MaHS": _ma(r[cot["MaHS"]]),
                "HoTen": re.sub(r"\s+", " ", str(r[cot["HoTen"]] or "")).strip(),
            }
            for r in rows[bat_dau:]
            if len(r) > max(cot["Lop"], cot["MaHS"], cot["HoTen"]) and _ma(r[cot["MaHS"]])
        ]
        if kq:
            return pd.DataFrame(kq)
    raise LoiDocTep(f"Tệp “{ten}” không có đủ ba cột “Lớp học”, “Mã học sinh”, “Họ và tên”.")
