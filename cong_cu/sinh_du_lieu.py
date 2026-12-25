"""Sinh dữ liệu MÔ PHỎNG theo đúng biểu mẫu của trường.

Tên lớp và sĩ số lấy theo danh sách trường; họ tên, mã học sinh, ngày sinh và điểm
đều do máy sinh ngẫu nhiên, không phải học sinh thật. Mã giả luôn bắt đầu bằng 99.

Chạy:  python cong_cu/sinh_du_lieu.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))
from modules.phathien import lam_tron, tinh_dtb, xep_muc  # noqa: E402

SI_SO = {"10A1": 44, "10B7": 49, "10B8": 48, "11A1": 45, "11B1": 44, "11B3": 45, "12A1": 40, "12B3": 41, "12B8": 35}

HO = "Nguyễn Trần Lê Phạm Huỳnh Võ Đặng Bùi Đỗ Hồ Ngô Dương Lý Phan Trương Đinh Mai Cao Lương Tạ".split()
DEM_NAM = "Văn Hữu Minh Quốc Gia Đức Thành Anh Hoàng Tuấn".split()
DEM_NU = "Thị Ngọc Thanh Kim Thùy Bảo Khánh Mỹ Phương Hồng".split()
TEN_NAM = "An Bảo Cường Dũng Đạt Hải Hiếu Huy Khang Khoa Long Nam Nghĩa Phát Phúc Quân Sơn Tâm Thịnh Trí Tuấn Vinh".split()
TEN_NU = "Anh Châu Chi Dung Hà Hân Hiền Lan Linh Ly Mai My Ngân Nhi Như Oanh Quyên Thảo Thư Trang Trâm Vy Yến".split()

# (điểm trung bình, độ lệch giữa các em, độ lệch trong một em, bước điểm TX, đã có điểm cuối kỳ)
MON = {
    "Tin học": (8.6, 0.75, 1.0, 1.0, False),
    "Toán": (6.6, 1.35, 0.85, 0.5, True),
    "Ngữ văn": (6.9, 0.90, 0.70, 0.5, True),
    "Tiếng Anh": (6.7, 1.30, 0.80, 0.5, True),
}

LOAI_LOI = {
    "mat_dau_phay": "Gõ mất dấu phẩy (7,5 thành 75)",
    "o_chu": "Ô điểm chứa chữ hoặc gõ sai số",
    "hai_so_le": "Điểm có 2 chữ số thập phân",
    "sai_dtb": "ĐTB sai công thức",
    "trung_ma": "Trùng mã học sinh",
    "thieu_diem": "Thiếu một cột điểm",
    "diem_0": "Điểm 0",
    "nham_so": "Gõ nhầm chữ số (lệch từ 4 điểm)",
    "tx_cao_dk_thap": "Thường xuyên cao, định kỳ thấp hẳn",
}


def sinh_ten(rng) -> tuple[str, str]:
    nam = rng.random() < 0.48
    dem = rng.choice(DEM_NAM if nam else DEM_NU, 1 if rng.random() < 0.6 else 2, replace=False)
    return f"{rng.choice(HO)} {' '.join(dem)}", str(rng.choice(TEN_NAM if nam else TEN_NU))


def sinh_hoc_sinh(rng, lop: str, si_so: int) -> list[dict]:
    khoi = int(lop[:2])
    ds, da_co = [], set()
    while len(ds) < si_so:
        ho, ten = sinh_ten(rng)
        if (ho, ten) in da_co:
            continue
        da_co.add((ho, ten))
        ds.append({
            "Lop": lop, "MaHS": f"99{rng.integers(10**7, 10**8)}", "HoDem": ho, "Ten": ten,
            "NgaySinh": f"{rng.integers(1, 29):02d}/{rng.integers(1, 13):02d}/{2026 - khoi - 5}",
        })
    ds.sort(key=lambda h: (h["Ten"], h["HoDem"]))
    return ds


def cham_diem(rng, ds: list[dict], mon: str) -> list[dict]:
    tb, lech_hs, lech_trong, buoc, co_ck = MON[mon]
    tb += rng.normal(0, 0.25)
    kq = []
    for hs in ds:
        nl = float(np.clip(rng.normal(tb, lech_hs), 2.0, 9.6))
        d = dict(hs)
        for c in ("TX1", "TX2", "TX3"):
            d[c] = float(np.clip(round((nl + rng.normal(0.1, lech_trong)) / buoc) * buoc, 1, 10))
        d["GK"] = lam_tron(float(np.clip(nl + rng.normal(0, lech_trong * 0.85), 1, 10)))
        d["CK"] = lam_tron(float(np.clip(nl + rng.normal(-0.1, lech_trong * 0.85), 1, 10))) if co_ck else None
        kq.append(tinh_lai(d))
    return kq


def tinh_lai(d: dict) -> dict:
    tx = [d[c] for c in ("TX1", "TX2", "TX3") if isinstance(d[c], float)]
    gk, ck = (d[c] if isinstance(d[c], float) else np.nan for c in ("GK", "CK"))
    d["DTB"] = tinh_dtb(tx, gk, ck)
    return d


def cai_loi(rng, bang: list[dict], loai: str, i: int) -> str:
    """Sửa tại chỗ học sinh thứ i, trả về tên cột bị cài lỗi."""
    d = bang[i]
    cots = ["TX1", "TX2", "TX3", "GK"] + (["CK"] if d["CK"] is not None else [])
    c = str(rng.choice(cots))
    if loai == "mat_dau_phay":
        d["GK"] = lam_tron(min(d["GK"], 9.8))
        if d["GK"] == int(d["GK"]):
            d["GK"] += 0.5
        tinh_lai(d)
        d["GK"] = round(d["GK"] * 10, 1)
        return "GK"
    if loai == "o_chu":
        d[c] = str(rng.choice(["v", f"{int(d[c])}..5", "vắng"]))
    elif loai == "hai_so_le":
        d["GK"] = min(9.0, float(int(d["GK"]))) + float(rng.choice([0.25, 0.75]))
        tinh_lai(d)
        return "GK"
    elif loai == "sai_dtb":
        d["DTB"] = lam_tron(d["DTB"] - 0.7 if d["DTB"] > 5 else d["DTB"] + 0.7)
        return "ĐTB"
    elif loai == "trung_ma":
        j = i - 1 if i else i + 1
        d["MaHS"] = bang[j]["MaHS"]
        return "Mã HS"
    elif loai == "thieu_diem":
        d[c] = None
        tinh_lai(d)
    elif loai == "diem_0":
        d[c] = 0.0
        tinh_lai(d)
    elif loai == "nham_so":
        lech = float(rng.choice([4.0, 4.5, 5.0, 6.0]))
        d[c] = d[c] - lech if d[c] - lech >= 1 else min(10.0, d[c] + lech)
        tinh_lai(d)
    elif loai == "tx_cao_dk_thap":
        for k in ("TX1", "TX2", "TX3"):
            d[k] = float(rng.choice([9.0, 9.5, 10.0]))
        for k in ("GK", "CK"):
            if d[k] is not None:
                d[k] = lam_tron(rng.uniform(4.0, 5.5))
        tinh_lai(d)
        return "TX – GK/CK"
    return c


# ---------------------------------------------------------------- ghi Excel
VIEN = Border(*[Side(style="thin", color="9AA5B1")] * 4)


def ghi_sheet(ws, mon: str, lop: str, bang: list[dict]):
    giua = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws["A1"], ws["A2"] = "SỞ GIÁO DỤC VÀ ĐÀO TẠO LÂM ĐỒNG", "TRƯỜNG TRUNG HỌC PHỔ THÔNG LA GI"
    ws["A3"] = f"BẢNG ĐIỂM CHI TIẾT - MÔN {mon.upper()} - HỌC KỲ 1 - NĂM HỌC 2026-2027"
    ws["A4"] = f"Khối {lop[:2]} - Lớp {lop}"
    ws["A5"] = "Dữ liệu mô phỏng: họ tên, mã học sinh và điểm do máy sinh" if bang else "Biểu mẫu trống"
    for r in (1, 2, 3, 4, 5):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=12)
        ws.cell(r, 1).font = Font(name="Times New Roman", size=14 if r == 3 else 11, bold=r < 5, italic=r == 5)
        ws.cell(r, 1).alignment = Alignment(horizontal="center" if r > 2 else "left")
    for c, v in enumerate(["STT", "Mã học sinh", "Họ và tên", "", "Ngày sinh", "ĐĐGtx", "", "ĐĐGtx", "ĐĐGgk", "ĐĐGck", "ĐTB \nmhk", "Nhận xét"], 1):
        ws.cell(6, c, v)
    for c, v in zip(range(6, 11), ["TX1", "TX2", "TX3", "GK1", "CK1"]):
        ws.cell(7, c, v)
    ws.merge_cells("C6:D7")
    for c in "ABEKL":
        ws.merge_cells(f"{c}6:{c}7")
    for r in (6, 7):
        for c in range(1, 13):
            o = ws.cell(r, c)
            o.font, o.alignment, o.border = Font(name="Times New Roman", size=11, bold=True), giua, VIEN
            o.fill = PatternFill("solid", fgColor="DCE8F5")
    for i, d in enumerate(bang or [{}] * 45):
        gt = [i + 1, d.get("MaHS"), d.get("HoDem"), d.get("Ten"), d.get("NgaySinh"), d.get("TX1"), d.get("TX2"), d.get("TX3"),
              d.get("GK"), d.get("CK"), d.get("DTB"), None]
        for c, v in enumerate(gt, 1):
            o = ws.cell(8 + i, c, v)
            o.font, o.border = Font(name="Times New Roman", size=11), VIEN
            if c not in (3, 4):
                o.alignment = Alignment(horizontal="center")
    if bang:
        r = 8 + len(bang) + 2
        ws.cell(r, 1, "THỐNG KÊ HỌC KỲ 1").font = Font(name="Times New Roman", bold=True)
        muc = pd.Series([xep_muc(d["DTB"]) for d in bang]).value_counts()
        for k, m in enumerate(["Tốt", "Khá", "Đạt", "Chưa đạt"], 1):
            ws.cell(r + k, 4, m)
            ws.cell(r + k, 6, int(muc.get(m, 0)))
    for c, w in enumerate([6, 14, 24, 10, 13, 8, 8, 8, 8, 8, 8, 18], 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    for c in "BE":  # tệp của trường ẩn sẵn cột mã học sinh và ngày sinh
        ws.column_dimensions[c].hidden = True
    ws.freeze_panes = "E8"


def main():
    rng = np.random.default_rng(2026)
    out = GOC / "data_mau"
    truong = {l: sinh_hoc_sinh(rng, l, n) for l, n in SI_SO.items()}
    phan_cong = {
        "Tin học": ["10B7", "10B8", "12B3", "12B8"],
        "Toán": ["10A1", "11A1", "12A1"],
        "Ngữ văn": ["10B7", "11B1", "12B3"],
        "Tiếng Anh": ["10A1", "11B3", "12A1"],
    }
    ten_tep = {"Tin học": "TinHoc", "Toán": "Toan", "Ngữ văn": "NguVan", "Tiếng Anh": "TiengAnh"}
    dap_an = []
    for mon, lops in phan_cong.items():
        wb = Workbook()
        wb.remove(wb.active)
        loai = list(LOAI_LOI)
        rng.shuffle(loai)
        bangs = {l: cham_diem(rng, truong[l], mon) for l in lops}
        for k, ma_loi in enumerate(loai):
            l = lops[k % len(lops)]
            da_dung = {(a["Lop"], a["STT"]) for a in dap_an if a["Mon"] == mon}
            i = int(rng.choice([x for x in range(1, len(bangs[l])) if all((l, x + 1 + e) not in da_dung for e in (-1, 0, 1))]))
            cot = cai_loi(rng, bangs[l], ma_loi, i)
            dap_an.append({"Mon": mon, "Lop": l, "STT": i + 1, "Cot": cot, "LoiCaiDat": LOAI_LOI[ma_loi]})
        for l in lops:
            ghi_sheet(wb.create_sheet(f"{ten_tep[mon]}_{l}"), mon, l, bangs[l])
        wb.save(out / f"Mau_{ten_tep[mon]}_HK1.xlsx")

    wb = Workbook()
    ws = wb.active
    ws.title = "TenMon_10A1"
    ghi_sheet(ws, "Tên môn", "10A1", [])
    wb.save(out / "Bieu_mau_trong.xlsx")

    wb = Workbook()
    ws = wb.active
    ws.append(["SỞ GIÁO DỤC VÀ ĐÀO TẠO LÂM ĐỒNG"])
    ws.append(["TRƯỜNG TRUNG HỌC PHỔ THÔNG LA GI"])
    ws.append(["Danh sách mô phỏng: họ tên và mã học sinh do máy sinh"])
    ws.append([])
    ws.append(["STT", "Lớp học", "Mã học sinh", "Họ và tên"])
    for n, hs in enumerate((h for l in truong.values() for h in l), 1):
        ws.append([n, hs["Lop"], hs["MaHS"], f"{hs['HoDem']} {hs['Ten']}"])
    for c, w in zip("ABCD", (7, 10, 15, 30)):
        ws.column_dimensions[c].width = w
    wb.save(out / "Danh_sach_truong_mau.xlsx")
    pd.DataFrame(dap_an).to_csv(out / "loi_da_cai_dat.csv", index=False, encoding="utf-8-sig")
    print(f"Đã ghi {len(list(out.iterdir()))} tệp vào {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
