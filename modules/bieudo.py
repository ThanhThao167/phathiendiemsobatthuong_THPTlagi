"""Biểu đồ Plotly dùng trong ứng dụng."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .phathien import CAN_SUA, MUC_DO, NEN_KT, THEO_DOI, Nguong, so, xep_muc

MAU_MUC = {CAN_SUA: "#dc3c3d", NEN_KT: "#f18a59", THEO_DOI: "#fbb315"}
HINH_MUC = {CAN_SUA: "x", NEN_KT: "diamond", THEO_DOI: "triangle-up"}
XANH, XAM, CHU, CHU_NHAT, LUOI = "#257de0", "#b9c0c9", "#1f2937", "#5b6673", "#e8ebef"
MUC_HT = ["Tốt", "Khá", "Đạt", "Chưa đạt"]
MAU_HT = {"Tốt": "#0f4a96", "Khá": "#338ced", "Đạt": "#9dc8f7", "Chưa đạt": "#f47230"}
CAU_HINH = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}


def _khung(fig: go.Figure, cao: int, **kw) -> go.Figure:
    fig.update_layout(
        height=cao, margin=dict(l=10, r=20, t=10, b=10), paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Source Sans Pro, Segoe UI, sans-serif", size=14, color=CHU),
        legend=dict(traceorder="normal", orientation="h", y=1.02, yanchor="bottom", x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_size=14), separators=",.", bargap=0.35,
    )
    fig.update_layout(**kw)
    fig.update_xaxes(gridcolor=LUOI, zeroline=False, linecolor=LUOI, automargin=True)
    fig.update_yaxes(gridcolor=LUOI, zeroline=False, linecolor=LUOI, automargin=True)
    return fig


def theo_lop(hs: pd.DataFrame, cac_lop: list[str]) -> go.Figure:
    """Số học sinh cần xem theo lớp, chia theo mức độ."""
    dem = hs.groupby(["Lop", "MucDo"], observed=False).size().unstack(fill_value=0).reindex(cac_lop, fill_value=0)
    fig = go.Figure()
    for m in MUC_DO:
        v = dem[m] if m in dem else pd.Series(0, index=cac_lop)
        fig.add_bar(y=cac_lop, x=v, name=m, orientation="h", marker=dict(color=MAU_MUC[m], line=dict(color="white", width=2)),
                    text=[n if n else "" for n in v], textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont=dict(color="white" if m == CAN_SUA else CHU),
                    hovertemplate="Lớp %{y}<br>" + m + ": %{x} học sinh<extra></extra>")
    _khung(fig, 110 + 44 * len(cac_lop), barmode="stack")
    fig.update_xaxes(title="Số học sinh", rangemode="tozero", tickformat="d", dtick=max(1, int(dem.sum(axis=1).max() // 8) or 1))
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
    return fig


def theo_loai(dh: pd.DataFrame) -> go.Figure:
    v = dh.Loai.value_counts().sort_values()
    fig = go.Figure(go.Bar(y=v.index, x=v.values, orientation="h", marker_color=XANH, text=v.values, textposition="outside",
                           cliponaxis=False, hovertemplate="%{y}: %{x}<extra></extra>"))
    _khung(fig, 80 + 38 * len(v), showlegend=False)
    fig.update_xaxes(visible=False, range=[0, v.max() * 1.15])
    fig.update_yaxes(showgrid=False)
    return fig


def _nhom_diem(df, hs, x, y, hover) -> go.Figure:
    """Đám mây điểm: học sinh bình thường màu xám, học sinh có dấu hiệu tô theo mức độ."""
    muc = hs.set_index("idx").MucDo.astype(str) if len(hs) else pd.Series(dtype=str)
    m = df.index.map(lambda i: muc.get(i, ""))
    fig = go.Figure()
    for ten, mau, hinh, co in [("Bình thường", XAM, "circle", 9)] + [(k, MAU_MUC[k], HINH_MUC[k], 13) for k in reversed(MUC_DO)]:
        g = df[m == ("" if ten == "Bình thường" else ten)]
        if g.empty:
            continue
        fig.add_scatter(x=g[x], y=g[y], mode="markers", name=ten, text=[hover(r) for _, r in g.iterrows()],
                        marker=dict(color=mau, symbol=hinh, size=co, opacity=0.65 if ten == "Bình thường" else 1,
                                    line=dict(color="white", width=1.5)),
                        hovertemplate="%{text}<extra></extra>")
    return fig


def tx_va_dinh_ky(df: pd.DataFrame, hs: pd.DataFrame, ng: Nguong) -> go.Figure:
    d = df.dropna(subset=["TB_TX", "TB_DK"])
    fig = _nhom_diem(d, hs, "TB_TX", "TB_DK", lambda r: (
        f"<b>{r.HoTen}</b> – {r.Lop}<br>TB thường xuyên: {so(round(r.TB_TX, 1))}<br>TB định kỳ: {so(round(r.TB_DK, 1))}"))
    k = ng.tx_dk
    dai = go.Scatter(x=[0, 10 - k, 10, 10, k, 0], y=[k, 10, 10, 10 - k, 0, 0], fill="toself", mode="lines", line_width=0,
                     fillcolor="rgba(37,125,224,0.08)", name=f"Vùng chênh dưới {so(k)} điểm", hoverinfo="skip")
    fig.add_trace(dai)
    fig.data = (fig.data[-1], *fig.data[:-1])
    _khung(fig, 520)
    lo = 0 if d.empty else max(0, float(np.floor(min(d.TB_TX.min(), d.TB_DK.min()) - 0.5)))
    fig.update_xaxes(title="Trung bình điểm thường xuyên", range=[lo, 10.2], dtick=1)
    fig.update_yaxes(title="Trung bình điểm định kỳ (GK, CK)", range=[lo, 10.2], dtick=1)
    return fig


def phan_bo(g: pd.DataFrame, cot: str, ng: Nguong) -> go.Figure:
    """Phân bố điểm một cột của một lớp; vùng tô là các điểm quá xa trung bình."""
    v = g[cot][g[cot].between(0, 10)]
    fig = go.Figure(go.Histogram(x=v, xbins=dict(start=-0.25, end=10.25, size=0.5), marker=dict(color=XANH, line=dict(color="white", width=2)),
                                 hovertemplate="Điểm khoảng %{x}: %{y} học sinh<extra></extra>"))
    if len(v) >= 2:
        tb, dl = v.mean(), v.std(ddof=0)
        kc = max(ng.z * dl, ng.lech_toi_thieu)
        if tb - kc > 0:
            fig.add_vrect(x0=-0.25, x1=tb - kc, fillcolor=MAU_MUC[NEN_KT], opacity=0.15, line_width=0,
                          annotation_text="Thấp khác thường", annotation_position="top left")
        if tb + kc < 10:
            fig.add_vrect(x0=tb + kc, x1=10.25, fillcolor=MAU_MUC[NEN_KT], opacity=0.15, line_width=0,
                          annotation_text="Cao khác thường", annotation_position="top right")
        fig.add_vline(x=tb, line=dict(color=CHU, width=2), annotation_text=f"Trung bình {so(round(tb, 1))}", annotation_position="top")
    _khung(fig, 340, showlegend=False, bargap=0.05, margin=dict(l=10, r=20, t=30, b=10))
    fig.update_xaxes(title=f"Điểm {'ĐTB' if cot == 'DTB_tinh' else cot}", range=[-0.25, 10.25], dtick=1, showgrid=False)
    fig.update_yaxes(title="Số học sinh", tickformat="d")
    return fig


def xep_loai_lop(df: pd.DataFrame, cac_lop: list[str]) -> go.Figure:
    t = df.assign(x=df.DTB_tinh.map(xep_muc)).dropna(subset=["x"]).groupby(["Lop", "x"]).size().unstack(fill_value=0)
    t = t.reindex(index=cac_lop, columns=MUC_HT, fill_value=0)
    pt = t.div(t.sum(axis=1).replace(0, 1), axis=0) * 100
    fig = go.Figure()
    for m in MUC_HT:
        fig.add_bar(y=cac_lop, x=pt[m], name=m, orientation="h", marker=dict(color=MAU_HT[m], line=dict(color="white", width=2)),
                    text=[f"{p:.0f}%" if p >= 6 else "" for p in pt[m]], textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont=dict(color="white" if m in ("Tốt",) else CHU), customdata=t[m],
                    hovertemplate="Lớp %{y}<br>" + m + ": %{customdata} học sinh (%{x:.1f}%)<extra></extra>")
    _khung(fig, 110 + 44 * len(cac_lop), barmode="stack")
    fig.update_xaxes(title="Tỉ lệ học sinh (%)", range=[0, 100])
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
    return fig


def hop_theo_lop(df: pd.DataFrame, cot: str, cac_lop: list[str]) -> go.Figure:
    fig = go.Figure()
    for l in cac_lop:
        g = df[(df.Lop == l) & df[cot].between(0, 10)]
        fig.add_box(x=g[cot], name=l, orientation="h", boxpoints="all", jitter=0.5, pointpos=0, boxmean=True, showlegend=False,
                    fillcolor="rgba(37,125,224,0.12)", line=dict(color=XANH, width=2), marker=dict(color=XANH, size=6, opacity=0.45),
                    text=g.HoTen, hovertemplate="%{text}: %{x}<extra></extra>", hoveron="points")
    _khung(fig, 110 + 74 * len(cac_lop))
    v = df[cot][df[cot].between(0, 10)]
    thap = max(0, np.floor(v.min()) - 1) if len(v) else 0
    fig.update_xaxes(title=f"Điểm {'ĐTB' if cot == 'DTB_tinh' else cot}", range=[thap - 0.2, 10.3], dtick=1)
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
    return fig


def ho_so_hoc_sinh(r: pd.Series, lop: pd.DataFrame, cots: list[str], cot_bao: set[str]) -> go.Figure:
    """Điểm từng cột của một em so với trung bình lớp."""
    ten = [c for c in cots if lop[c].notna().any()]
    tb = [lop[c][lop[c].between(0, 10)].mean() for c in ten]
    fig = go.Figure()
    fig.add_scatter(x=ten, y=tb, mode="markers", name="Trung bình lớp", marker=dict(symbol="line-ew", size=38, line=dict(width=3, color="#7b8794")),
                    hovertemplate="Trung bình lớp %{x}: %{y:.1f}<extra></extra>")
    for nhan, chon, mau, hinh in [("Điểm của em", False, XANH, "circle"), ("Điểm cần xem lại", True, MAU_MUC[CAN_SUA], "diamond")]:
        x = [c for c in ten if (c in cot_bao) == chon and 0 <= r[c] <= 10]
        if x:
            fig.add_scatter(x=x, y=[r[c] for c in x], mode="markers+text", name=nhan, text=[so(r[c]) for c in x], textposition="middle right",
                            marker=dict(color=mau, size=15, symbol=hinh, line=dict(color="white", width=2)),
                            hovertemplate="%{x}: %{y}<extra></extra>", cliponaxis=False)
    _khung(fig, 300)
    fig.update_yaxes(range=[-0.3, 10.6], dtick=2, title="Điểm")
    fig.update_xaxes(showgrid=False, categoryorder="array", categoryarray=ten, type="category", range=[-0.5, len(ten) - 0.5])
    return fig
