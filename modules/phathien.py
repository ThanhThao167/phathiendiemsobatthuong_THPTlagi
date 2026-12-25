"""Các tiêu chí phát hiện bất thường trong bảng điểm một môn học.

Mục đích chính: giúp giáo viên sớm nhận ra em có kết quả thay đổi khác thường để hỏi thăm, hỗ trợ kịp thời.
Nhóm A - điểm khác lạ: dựa vào thống kê, chỉ là dấu hiệu gợi ý, không phải kết luận về học lực hay tâm lí của em.
Nhóm B - dữ liệu     : ô trống, điểm 0, ĐTB không khớp công thức... để bảng điểm đủ và đúng trước khi nhận xét.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .docfile import bo_dau, cot_diem

QUAN_TAM, THEO_DOI, CAN_SUA = "Cần quan tâm", "Theo dõi", "Sửa dữ liệu"
MUC_DO = [QUAN_TAM, THEO_DOI, CAN_SUA]

NGOAI_THANG = "Điểm ngoài thang 0–10"
O_CHU = "Ô điểm không phải số"
LE_HAI = "Điểm lẻ quá 1 chữ số thập phân"
SAI_DTB = "ĐTB không khớp công thức"
TRUNG_MA = "Trùng mã học sinh"
LECH_DS = "Không khớp danh sách trường"
THIEU = "Thiếu điểm"
DIEM_0 = "Điểm 0"
KHAC_LOP = "Khác xa mặt bằng lớp"
KHAC_MINH = "Khác các điểm còn lại của em"
TX_DK = "Thường xuyên và định kỳ chênh nhau"
NHOM_B = [NGOAI_THANG, O_CHU, LE_HAI, SAI_DTB, TRUNG_MA, LECH_DS, THIEU, DIEM_0]
NHOM_A = [KHAC_LOP, KHAC_MINH, TX_DK]

HOI_THAM = "Xem lại bài; nếu nhập nhầm thì sửa điểm, nếu điểm đúng thì hỏi thăm em, tìm hiểu lý do và hỗ trợ."
KHEN = "Xem lại bài; nếu nhập nhầm thì sửa điểm, nếu điểm đúng thì ghi nhận, động viên em."

COT_KQ = ["idx", "Mon", "Lop", "STT", "MaHS", "HoTen", "Cot", "GiaTri", "Loai", "MucDo", "GiaiThich", "GoiY"]


@dataclass(frozen=True)
class Nguong:
    z: float = 3.0          # số độ lệch chuẩn so với lớp
    lech: float = 3.0       # điểm lệch so với các điểm còn lại của chính học sinh
    tx_dk: float = 2.5      # chênh giữa TB thường xuyên và TB định kỳ
    lech_toi_thieu: float = 1.5  # lớp điểm rất đều thì lệch < 1,5 điểm không cảnh báo
    si_so_toi_thieu: int = 10


def lam_tron(x: float) -> float:
    """Làm tròn 1 chữ số thập phân, 0,05 làm tròn lên (khác round() của Python)."""
    return math.floor(x * 10 + 0.5 + 1e-9) / 10


def tinh_dtb(tx: list[float], gk: float = np.nan, ck: float = np.nan) -> float:
    """ĐTBmhk = (tổng TX + 2·GK + 3·CK) / (số TX + 5). Cột chưa có điểm thì chưa tính."""
    tong, he_so = sum(tx), len(tx)
    for v, h in ((gk, 2), (ck, 3)):
        if not pd.isna(v):
            tong, he_so = tong + h * v, he_so + h
    return lam_tron(tong / he_so) if he_so else np.nan


def so(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _hop_le(v) -> bool:
    return not pd.isna(v) and 0 <= v <= 10


class _Dong(dict):
    """Một dòng bảng điểm, truy cập được cả r["TX1"] lẫn r.TX1 (nhanh hơn iterrows nhiều lần)."""
    __getattr__ = dict.__getitem__


def _cac_dong(df: pd.DataFrame):
    for i, d in zip(df.index, df.to_dict("records")):
        yield _Dong(d, idx=i)


def chuan_bi(df: pd.DataFrame) -> pd.DataFrame:
    """Thêm các cột tính sẵn: ĐTB tính lại, TB thường xuyên, TB định kỳ."""
    df = df.copy()
    tx = [c for c in cot_diem(df) if c.startswith("TX")]

    kq = []
    for r in _cac_dong(df):
        txs = [r[c] for c in tx if _hop_le(r[c])]
        gk, ck = (r[c] if c in r and _hop_le(r[c]) else np.nan for c in ("GK", "CK"))
        dk = [(v, h) for v, h in ((gk, 2), (ck, 3)) if not pd.isna(v)]
        kq.append((
            tinh_dtb(txs, gk, ck),
            sum(txs) / len(txs) if txs else np.nan,
            sum(v * h for v, h in dk) / sum(h for _, h in dk) if dk else np.nan,
        ))
    df[["DTB_tinh", "TB_TX", "TB_DK"]] = np.array(kq, dtype=float).reshape(len(df), 3)
    return df


def phat_hien(df: pd.DataFrame, ng: Nguong = Nguong(), danh_sach: pd.DataFrame | None = None) -> pd.DataFrame:
    """`df` phải qua chuan_bi(). Trả về mỗi dòng là một dấu hiệu."""
    kq: list[dict] = []

    def them(r, cot, gia_tri, loai, muc, giai_thich, goi_y):
        kq.append(dict(idx=r.idx, Mon=r.Mon, Lop=r.Lop, STT=r.STT, MaHS=r.MaHS, HoTen=r.HoTen,
                       Cot=cot, GiaTri=gia_tri, Loai=loai, MucDo=muc, GiaiThich=giai_thich, GoiY=goi_y))

    for (_, _), lop in df.groupby(["Mon", "Lop"], sort=False):
        cots = [c for c in cot_diem(df) if (lop[c].notna() | (lop[f"{c}__goc"] != "")).any()]
        # Cột được coi là "đã nhập" khi từ nửa lớp trở lên có điểm
        da_nhap = [c for c in cots if lop[c].notna().mean() >= 0.5]

        # Thống kê lớp, chỉ dùng các điểm hợp lệ để một ô sai không kéo lệch cả lớp
        tk = {}
        for c in cots + ["DTB_tinh"]:
            v = lop[c][lop[c].between(0, 10)]
            if len(v) >= ng.si_so_toi_thieu and v.std(ddof=0) > 0:
                tk[c] = (v.mean(), v.std(ddof=0))

        ma_trung = set(lop.MaHS[(lop.MaHS != "") & lop.MaHS.duplicated(keep=False)])

        for r in _cac_dong(lop):
            o_hong = False
            hop_le, thieu, ghi_chu = {}, [], []
            for c in cots:
                v, goc, loi = r[c], r[f"{c}__goc"], r[f"{c}__loi"]
                if loi and not any(k.isdigit() for k in goc):  # "v", "vắng", "kp": có ghi chú nhưng chưa có điểm
                    thieu.append(c)
                    ghi_chu.append(f"{c} ghi “{goc}”")
                elif loi:
                    o_hong = True
                    them(r, c, goc, O_CHU, CAN_SUA, f"{c} ghi “{goc}”. {loi}.", "Nhập lại điểm bằng số.")
                elif pd.isna(v):
                    if c in da_nhap:
                        thieu.append(c)
                elif not 0 <= v <= 10:
                    o_hong = True
                    them(r, c, so(v), NGOAI_THANG, CAN_SUA, f"{c} = {so(v)}, nằm ngoài thang điểm 10.", "Nhập lại điểm.")
                else:
                    hop_le[c] = v
                    if abs(v * 10 - round(v * 10)) > 1e-6:
                        them(r, c, so(v), LE_HAI, CAN_SUA,
                             f"{c} = {so(v)}, có hơn một chữ số thập phân.",
                             f"Làm tròn thành {so(lam_tron(v))} nếu đúng là điểm của em.")
                    if v == 0:
                        them(r, c, "0", DIEM_0, QUAN_TAM, f"Điểm {c} bằng 0.",
                             "Tìm hiểu vì sao em bị điểm 0; nếu em vắng thì cho kiểm tra bù.")

            if thieu:
                them(r, ", ".join(thieu), "(trống)", THIEU, QUAN_TAM,
                     f"Chưa có điểm {', '.join(thieu)} trong khi phần lớn học sinh trong lớp đã có."
                     + (f" ({'; '.join(ghi_chu)})" if ghi_chu else ""),
                     "Hỏi lý do em chưa có điểm, sắp xếp kiểm tra bù hoặc bổ sung điểm.")

            # ĐTB trên biểu mẫu so với công thức
            if "DTB" in r and not pd.isna(r["DTB"]) and not o_hong and not pd.isna(r.DTB_tinh):
                if abs(r["DTB"] - r.DTB_tinh) > 0.05:
                    them(r, "ĐTB", so(r["DTB"]), SAI_DTB, CAN_SUA,
                         f"ĐTB ghi {so(r['DTB'])}, tính lại theo công thức được {so(r.DTB_tinh)}.",
                         "Kiểm tra công thức ở ô ĐTB hoặc các điểm thành phần.")

            if r.MaHS in ma_trung:
                them(r, "Mã HS", r.MaHS, TRUNG_MA, CAN_SUA,
                     "Mã học sinh này xuất hiện nhiều lần trong cùng một lớp.", "Đối chiếu mã với danh sách lớp.")

            # So với mặt bằng lớp
            # (thiếu điểm hoặc có ô sai thì ĐTB chưa đủ căn cứ để so)
            du = [] if thieu or o_hong else [("DTB_tinh", r.DTB_tinh)]
            for c, v in [*hop_le.items(), *du]:
                if c not in tk or pd.isna(v) or v == 0:
                    continue
                tb, dl = tk[c]
                z = (v - tb) / dl
                if abs(z) > ng.z and abs(v - tb) >= ng.lech_toi_thieu:
                    ten = "ĐTB" if c == "DTB_tinh" else c
                    them(r, ten, so(v), KHAC_LOP, QUAN_TAM if z < -ng.z - 0.5 else THEO_DOI,
                         f"{ten} = {so(v)}, trong khi trung bình lớp là {so(round(tb, 1))} (Z = {f'{z:+.1f}'.replace('.', ',')}).",
                         HOI_THAM if z < 0 else KHEN)

            # So với chính học sinh: chỉ báo cột lệch nhiều nhất
            da_bao = None
            if len(hop_le) >= 3:
                tong, n = sum(hop_le.values()), len(hop_le) - 1
                lech = {c: v - (tong - v) / n for c, v in hop_le.items()}
                c = max(lech, key=lambda k: abs(lech[k]))
                if abs(lech[c]) >= ng.lech and hop_le[c] != 0:
                    da_bao = c
                    huong = "cao" if lech[c] > 0 else "thấp"
                    con_lai = hop_le[c] - lech[c]
                    them(r, c, so(hop_le[c]), KHAC_MINH, QUAN_TAM if lech[c] <= -ng.lech - 1 else THEO_DOI,
                         f"{c} = {so(hop_le[c])}, {huong} hơn {so(round(abs(lech[c]), 1))} điểm so với trung bình "
                         f"các điểm còn lại của em ({so(round(con_lai, 1))}).",
                         HOI_THAM if lech[c] < 0 else KHEN)

            # Thường xuyên so với định kỳ
            n_tx = sum(k.startswith("TX") for k in hop_le)
            if n_tx >= 2 and not pd.isna(r.TB_DK) and da_bao not in ("GK", "CK"):
                d = r.TB_TX - r.TB_DK
                if abs(d) >= ng.tx_dk:
                    them(r, "TX – GK/CK", f"{so(round(r.TB_TX, 1))} / {so(round(r.TB_DK, 1))}", TX_DK,
                         QUAN_TAM if d >= ng.tx_dk + 1 else THEO_DOI,
                         f"Trung bình thường xuyên {so(round(r.TB_TX, 1))}, trung bình định kỳ {so(round(r.TB_DK, 1))}, "
                         f"chênh {so(round(abs(d), 1))} điểm.",
                         "Bài định kỳ thấp hơn hẳn: hỏi thăm em có gặp khó khăn gì không, ôn tập thêm cho em." if d > 0
                         else "Bài định kỳ cao hơn hẳn: ghi nhận, động viên em; xem lại các cột thường xuyên.")

    # Đối chiếu danh sách toàn trường
    if danh_sach is not None and len(danh_sach):
        tra = danh_sach.drop_duplicates("MaHS").set_index("MaHS")
        lop_ds = danh_sach.groupby("MaHS").Lop.agg(set)
        ten_lop = {(l, bo_dau(t)) for l, t in zip(danh_sach.Lop, danh_sach.HoTen)}
        for r in _cac_dong(df):
            if not r.MaHS:  # bảng điểm không có mã: đối chiếu bằng họ tên trong lớp
                if (r.Lop, bo_dau(r.HoTen)) not in ten_lop:
                    them(r, "Họ tên", r.HoTen, LECH_DS, CAN_SUA,
                         f"Danh sách trường không có em nào tên này ở lớp {r.Lop}.", "Kiểm tra lại họ tên và lớp.")
            elif r.MaHS not in tra.index:
                them(r, "Mã HS", r.MaHS, LECH_DS, CAN_SUA,
                     "Mã học sinh không có trong danh sách toàn trường.", "Kiểm tra lại mã học sinh.")
            elif r.Lop not in lop_ds[r.MaHS]:
                them(r, "Lớp", r.Lop, LECH_DS, CAN_SUA,
                     f"Danh sách trường ghi em học lớp {', '.join(sorted(lop_ds[r.MaHS]))}.", "Kiểm tra em có chuyển lớp không.")
            elif bo_dau(tra.HoTen[r.MaHS]) != bo_dau(r.HoTen):
                them(r, "Họ tên", r.HoTen, LECH_DS, CAN_SUA,
                     f"Danh sách trường ghi tên là “{tra.HoTen[r.MaHS]}”.", "Có thể nhập lệch dòng, kiểm tra cả các điểm.")

    out = pd.DataFrame(kq, columns=COT_KQ)
    out["MucDo"] = pd.Categorical(out.MucDo, MUC_DO, ordered=True)
    return out


def vang_trong_bang(df: pd.DataFrame, danh_sach: pd.DataFrame) -> pd.DataFrame:
    """Học sinh có trong danh sách trường nhưng không có trong bảng điểm của lớp đó."""
    lop = set(df.Lop)
    ds = danh_sach[danh_sach.Lop.isin(lop)]
    co_ma = set(df.MaHS) - {""}
    co_ten = {(l, bo_dau(t)) for l, t, m in zip(df.Lop, df.HoTen, df.MaHS) if not m}
    co = [m in co_ma or (l, bo_dau(t)) in co_ten for l, t, m in zip(ds.Lop, ds.HoTen, ds.MaHS)]
    return ds[~np.array(co, dtype=bool)].reset_index(drop=True)


def theo_hoc_sinh(dh: pd.DataFrame) -> pd.DataFrame:
    """Gộp dấu hiệu theo học sinh, xếp em cần xem trước lên đầu."""
    if dh.empty:
        return pd.DataFrame(columns=["idx", "Mon", "Lop", "STT", "MaHS", "HoTen", "MucDo", "SoDauHieu", "NoiDung", "GoiY"])
    d = dh.assign(_m=dh.MucDo.cat.codes).sort_values("_m")
    g = d.groupby("idx", sort=False).agg(
        Mon=("Mon", "first"), Lop=("Lop", "first"), STT=("STT", "first"), MaHS=("MaHS", "first"),
        HoTen=("HoTen", "first"), _m=("_m", "min"), SoDauHieu=("Loai", "size"),
        NoiDung=("GiaiThich", " ".join), GoiY=("GoiY", "first"),
    ).reset_index()
    g["MucDo"] = pd.Categorical([MUC_DO[i] for i in g._m], MUC_DO, ordered=True)
    return g.sort_values(["_m", "SoDauHieu", "Mon", "Lop", "STT"], ascending=[True, False, True, True, True]).drop(columns="_m").reset_index(drop=True)


def con_thieu(df: pd.DataFrame, dh: pd.DataFrame) -> pd.DataFrame:
    """Các em chưa có điểm (ô trống hoặc ghi "vắng") ở cột mà từ nửa lớp trở lên đã có, xếp theo lớp."""
    t = dh[dh.Loai == THIEU].sort_values(["Mon", "Lop", "STT"])
    si_so = df.groupby(["Mon", "Lop"]).size()
    kq = []
    for r in t.itertuples():
        g = df[(df.Mon == r.Mon) & (df.Lop == r.Lop)]
        cots = r.Cot.split(", ")
        kq.append({
            "idx": r.idx, "Mon": r.Mon, "Lop": r.Lop, "STT": r.STT, "MaHS": r.MaHS, "HoTen": r.HoTen,
            "CotThieu": r.Cot, "SoCot": len(cots),
            "LopDaCo": "; ".join(f"{c}: {int(g[c].notna().sum())}/{si_so[(r.Mon, r.Lop)]} em" for c in cots),
        })
    return pd.DataFrame(kq, columns=["idx", "Mon", "Lop", "STT", "MaHS", "HoTen", "CotThieu", "SoCot", "LopDaCo"])


def khoi_cua(lop: str) -> str:
    """Khối lấy từ tên lớp: 10B7 → "10", 6A1 → "6". Không nhận ra thì trả về chuỗi rỗng."""
    m = re.search(r"(?<!\d)(1[0-2]|[6-9])(?!\d)", str(lop))
    return m.group(1) if m else ""


def gom_khoi(cac_lop: list[str]) -> dict[str, list[str]]:
    """Gom lớp theo khối, khối nhỏ trước, giữ thứ tự lớp trong tệp. Chỉ so sánh các lớp cùng khối với nhau."""
    kq: dict[str, list[str]] = {}
    for l in sorted(cac_lop, key=lambda l: int(khoi_cua(l) or 99)):
        kq.setdefault(khoi_cua(l), []).append(l)
    return kq


def tinh_hinh_lop(df: pd.DataFrame, dh: pd.DataFrame) -> pd.DataFrame:
    """Mỗi lớp một dòng: sĩ số, số em theo mức độ, số em còn thiếu điểm."""
    hs, thieu = theo_hoc_sinh(dh), con_thieu(df, dh)
    kq = []
    for (mon, lop), g in df.groupby(["Mon", "Lop"], sort=False):
        h, t = hs[hs.idx.isin(g.index)], thieu[thieu.idx.isin(g.index)]
        kq.append({"Mon": mon, "Lop": lop, "SiSo": len(g), "TB": g.DTB_tinh.mean(), "CanXem": len(h),
                   **{m: int((h.MucDo == m).sum()) for m in MUC_DO}, "Thieu": len(t),
                   "GhiChuThieu": "; ".join(f"STT {r.STT} {r.HoTen} ({r.CotThieu})" for r in t.itertuples())})
    return pd.DataFrame(kq)


def nhan_xet_lop(df: pd.DataFrame) -> list[str]:
    """Nhận xét ở mức cả cột điểm: gần như cả lớp cùng một điểm, hoặc cột nhập dở."""
    out = []
    for (mon, lop), g in df.groupby(["Mon", "Lop"], sort=False):
        for c in cot_diem(df):
            v = g[c].dropna()
            if len(v) >= 10 and v.value_counts(normalize=True).iloc[0] >= 0.8:
                out.append(f"{mon} – {lop}: {v.value_counts(normalize=True).iloc[0]:.0%} học sinh có cùng điểm "
                           f"{c} = {so(v.mode().iloc[0])}. Cột này khó phân biệt mức độ học tập của các em.")
            if 0 < len(v) < 0.5 * len(g):
                out.append(f"{mon} – {lop}: cột {c} mới nhập {len(v)}/{len(g)} học sinh.")
    return out


def xep_muc(dtb: float) -> str | None:
    """Bốn mức như phần thống kê cuối biểu mẫu của trường."""
    if pd.isna(dtb):
        return None
    return "Tốt" if dtb >= 8 else "Khá" if dtb >= 6.5 else "Đạt" if dtb >= 5 else "Chưa đạt"
