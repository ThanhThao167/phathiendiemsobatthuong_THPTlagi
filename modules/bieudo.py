"""Biểu đồ Plotly dùng trong ứng dụng."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .phathien import (CAN_SUA, DIEM_0, KHAC_LOP, KHAC_MINH, MUC_DO, QUAN_TAM, THEO_DOI, TX_DK, so,
                       xep_muc)

MAU_MUC = {CAN_SUA: "#c62828", QUAN_TAM: "#e8703a", THEO_DOI: "#f2b01e"}
XANH, CAM, CHU, LUOI = "#1f5fbf", "#b4541f", "#16243a", "#cfd9e6"
MUC_HT = ["Tốt", "Khá", "Đạt", "Chưa đạt"]
MAU_HT = {"Tốt": "#102e78", "Khá": "#2f6fc4", "Đạt": "#a9c8ee", "Chưa đạt": "#d9480f"}
CAU_HINH = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}


def _khung(fig: go.Figure, cao: int, **kw) -> go.Figure:
    fig.update_layout(
        height=cao, margin=dict(l=10, r=20, t=10, b=10), paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Be Vietnam Pro, Segoe UI, sans-serif", size=15, color=CHU),
        legend=dict(traceorder="normal", orientation="h", y=1.02, yanchor="bottom", x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_size=14), separators=",.", bargap=0.35,
    )
    fig.update_layout(**kw)
    fig.update_xaxes(gridcolor=LUOI, zeroline=False, linecolor=LUOI, automargin=True)
    fig.update_yaxes(gridcolor=LUOI, zeroline=False, linecolor=LUOI, automargin=True)
    return fig


def xep_loai_lop(df: pd.DataFrame, cac_lop: list[str]) -> go.Figure:
    t = df.assign(x=df.DTB_tinh.map(xep_muc)).dropna(subset=["x"]).groupby(["Lop", "x"]).size().unstack(fill_value=0)
    t = t.reindex(index=cac_lop, columns=MUC_HT, fill_value=0)
    pt = t.div(t.sum(axis=1).replace(0, 1), axis=0) * 100
    fig = go.Figure()
    for m in MUC_HT:
        fig.add_bar(y=cac_lop, x=pt[m], name=m, orientation="h", marker=dict(color=MAU_HT[m], line=dict(color="white", width=2)),
                    text=[f"{p:.0f}%" if p >= 6 else "" for p in pt[m]], textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont=dict(color="white" if m != "Đạt" else CHU), customdata=t[m],
                    hovertemplate="Lớp %{y}<br>" + m + ": %{customdata} học sinh (%{x:.1f}%)<extra></extra>")
    _khung(fig, 110 + 44 * len(cac_lop), barmode="stack")
    fig.update_xaxes(title="Tỉ lệ học sinh (%)", range=[0, 100])
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
    return fig


def tb_theo_lop(df: pd.DataFrame, cot: str, cac_lop: list[str]) -> go.Figure:
    """Các lớp cùng khối, mỗi lớp một cột ngang; đường đứt là trung bình của khối."""
    v = df[df[cot].between(0, 10)]
    tb = v.groupby("Lop")[cot].mean().reindex(cac_lop)
    chung = v[cot].mean() if len(v) else np.nan
    nhieu = len(cac_lop) > 1 and len(v) > 0

    def do_lech(x):
        return 0 if pd.isna(x) else round(round(x, 1) - round(chung, 1), 1)

    def chu(x):
        if pd.isna(x):
            return ""
        lech = do_lech(x)
        them = "" if not nhieu else " (bằng mức khối)" if lech == 0 else f" ({'cao' if lech > 0 else 'thấp'} hơn {so(abs(lech))})"
        return f"<b>{x:.1f}</b>".replace(".", ",") + them

    fig = go.Figure(go.Bar(
        y=cac_lop, x=tb, orientation="h", marker_color=[CAM if do_lech(x) < 0 else XANH if do_lech(x) > 0 or not nhieu else "#5d6f88" for x in tb], text=[chu(x) for x in tb],
        textposition="inside", insidetextanchor="start", textangle=0, textfont=dict(size=17, color="white"), hovertemplate="Lớp %{y}: %{x:.2f}<extra></extra>"))
    if nhieu:
        fig.add_vline(x=chung, line=dict(color=CHU, width=2.5, dash="dash"),
                      annotation=dict(text=f"<b>Trung bình khối {chung:.1f}</b>".replace(".", ","), yanchor="bottom", y=1, showarrow=False,
                                      xanchor="right" if chung > 5 else "left"))
    _khung(fig, 80 + 48 * len(cac_lop), margin=dict(l=10, r=20, t=34, b=10))
    fig.update_xaxes(range=[0, 10.6], dtick=2)
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category", tickfont_size=15)
    return fig


def _so_sanh(g: pd.DataFrame, dh: pd.DataFrame, cots: list[str]) -> list[dict]:
    """Với mỗi điểm bị nhắc: điểm đó và mức để so sánh (đúng theo lý do bị nhắc)."""
    kq, da_co = [], set()
    uu_tien = {KHAC_MINH: 0, KHAC_LOP: 1, DIEM_0: 1, TX_DK: 2}
    d = dh[dh.Loai.isin(uu_tien)]
    for r in d.assign(_u=d.Loai.map(uu_tien)).sort_values(["_u", "MucDo"]).itertuples():
        if (r.idx, r.Cot) in da_co or (r.Loai == TX_DK and r.idx in {i for i, _ in da_co}):
            continue  # mỗi điểm vẽ một lần; chênh TX – định kỳ thường chỉ là hệ quả của điểm đã vẽ
        da_co.add((r.idx, r.Cot))
        hs = g.loc[r.idx]
        if r.Loai == TX_DK:
            ten, diem, moc, ten_moc = "TB giữa kỳ, cuối kỳ" if "CK" in cots else "Giữa kỳ", hs.TB_DK, hs.TB_TX, "TB các điểm thường xuyên"
        else:
            c = "DTB_tinh" if r.Cot == "ĐTB" else r.Cot
            ten, diem = r.Cot, hs[c]
            if r.Loai == KHAC_MINH:
                moc, ten_moc = np.mean([hs[k] for k in cots if k != c and 0 <= hs[k] <= 10]), "TB các điểm khác của em"
            else:
                moc, ten_moc = g[c][g[c].between(0, 10)].mean(), f"TB của lớp ở cột {ten}"
        kq.append(dict(ten=f"{r.HoTen} ({r.STT})", muc=str(r.MucDo), cot=ten, diem=diem, moc=moc, ten_moc=ten_moc))
    return sorted(kq, key=lambda x: (MUC_DO.index(x["muc"]), -abs(x["diem"] - x["moc"])))


def diem_khac_la(g: pd.DataFrame, dh: pd.DataFrame, cots: list[str]) -> go.Figure | None:
    """Mỗi điểm bị nhắc một cặp cột: cột màu là điểm của em, cột xám là mức để so sánh."""
    ds = _so_sanh(g, dh, cots)
    if not ds:
        return None
    y = list(range(len(ds)))
    fig = go.Figure()
    chu = dict(orientation="h", insidetextanchor="start", textangle=0, constraintext="none", width=0.36,
               insidetextfont=dict(color=CHU, size=14), outsidetextfont=dict(color=CHU, size=14), cliponaxis=False)
    for m in MUC_DO:
        k = [i for i in y if ds[i]["muc"] == m]
        if k:
            fig.add_bar(y=[i - 0.19 for i in k], x=[ds[i]["diem"] for i in k], name=f"Điểm khác thường ({m.lower()})", marker_color=MAU_MUC[m],
                        text=[f"<b>{ds[i]['cot']}: {so(round(ds[i]['diem'], 1))}</b>" for i in k],
                        textposition=["inside" if ds[i]["diem"] >= 2.5 else "outside" for i in k], hoverinfo="skip", **chu)
    fig.add_bar(y=[i + 0.19 for i in y], x=[d["moc"] for d in ds], name="Mức để so sánh", marker_color="#c3ccd8",
                text=[f"{d['ten_moc']}: {so(round(d['moc'], 1))}" for d in ds],
                textposition=["inside" if d["moc"] >= 4 else "outside" for d in ds], hoverinfo="skip", **chu)
    for i, d in enumerate(ds):
        lech = round(d["diem"] - d["moc"], 1)
        fig.add_annotation(x=10.2, y=i, xanchor="left", showarrow=False, font_size=15,
                           text=f"{'▲ cao' if lech > 0 else '▼ thấp'} hơn <b>{so(abs(lech))}</b>")
    _khung(fig, 90 + 62 * len(ds), barmode="overlay")
    fig.update_xaxes(range=[0, 12.2], tickvals=list(range(0, 11, 2)))
    fig.update_yaxes(tickvals=y, ticktext=[d["ten"] for d in ds], range=[len(ds) - 0.5, -0.5], showgrid=False, tickfont_size=14)
    return fig
