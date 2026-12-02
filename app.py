import altair as alt
import pandas as pd
import streamlit as st
from src.db_queries import (
    get_active_backend,
    get_cleaning_comparison,
    get_delivery_sla,
    get_filter_options,
    get_monthly_sales,
    get_payment_distribution,
    get_sales_kpis,
    get_seller_performance,
    get_top_categories,
    get_warehouse_inventory,
    load_dbt_test_summary,
    preview_layer_table,
)

st.set_page_config(
    page_title="Olist Data Platform",
    page_icon=":material/database:",
    layout="wide",
)


@st.cache_data(ttl=120)
def cached_filter_options() -> tuple[list[int], list[str]]:
    return get_filter_options()


@st.cache_data(ttl=120)
def cached_sales_kpis(years: tuple[int, ...], states: tuple[str, ...]) -> pd.DataFrame:
    return get_sales_kpis(list(years), list(states))


@st.cache_data(ttl=120)
def cached_monthly_sales(years: tuple[int, ...], states: tuple[str, ...]) -> pd.DataFrame:
    return get_monthly_sales(list(years), list(states))


@st.cache_data(ttl=120)
def cached_top_categories(years: tuple[int, ...], states: tuple[str, ...]) -> pd.DataFrame:
    return get_top_categories(list(years), list(states), limit=10)


@st.cache_data(ttl=120)
def cached_payments(years: tuple[int, ...], states: tuple[str, ...]) -> pd.DataFrame:
    return get_payment_distribution(list(years), list(states))


@st.cache_data(ttl=120)
def cached_delivery_sla(states: tuple[str, ...]) -> pd.DataFrame:
    return get_delivery_sla(list(states))


@st.cache_data(ttl=120)
def cached_sellers(min_orders: int) -> pd.DataFrame:
    return get_seller_performance(min_orders)


@st.cache_data(ttl=60)
def cached_inventory() -> pd.DataFrame:
    return get_warehouse_inventory()


@st.cache_data(ttl=60)
def cached_cleaning() -> pd.DataFrame:
    return get_cleaning_comparison()


@st.cache_data(ttl=60)
def cached_preview(layer: str, table_name: str, limit: int) -> pd.DataFrame:
    return preview_layer_table(layer, table_name, limit)


st.title("Olist e-commerce data platform")
st.caption("PostgreSQL 18 · Medallion architecture (Bronze → Silver → Gold) · dbt Core")

try:
    active_backend = get_active_backend()
    all_years, all_states = cached_filter_options()
except Exception as exc:
    st.error(
        f"Gagal memuat data platform. Pastikan PostgreSQL aktif atau file snapshot tersedia. Detail: {exc}",
        title="Sumber data tidak tersedia",
    )
    st.stop()

with st.sidebar:
    st.subheader("Filter data")
    selected_years = st.pills(
        "Tahun transaksi",
        options=all_years,
        default=all_years,
        selection_mode="multi",
        key="filter_years",
    )
    selected_states = st.multiselect(
        "Negara bagian (customer state)",
        options=all_states,
        default=all_states,
        key="filter_states",
    )
    if st.button("Segarkan data dari database", icon=":material/refresh:", width="stretch"):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    if active_backend == "postgres":
        st.caption("Mode aktif: **PostgreSQL 18 (Live)** (`olist_dw`)")
    else:
        st.caption("Mode aktif: **Cloud Snapshot** (diekspor dari PostgreSQL 18 `olist_dw`)")

if not selected_years or not selected_states:
    st.warning("Pilih minimal satu tahun dan satu negara bagian pada filter di sidebar.")
    st.stop()

years_key = tuple(sorted(selected_years))
states_key = tuple(sorted(selected_states))

SECTION_OPTIONS = {
    "business": ":material/monitoring: Ringkasan bisnis",
    "sla": ":material/local_shipping: SLA pengiriman",
    "sellers": ":material/storefront: Performa seller",
    "platform": ":material/database: Monitor data platform",
}

active_section = st.segmented_control(
    "Pilih halaman",
    options=list(SECTION_OPTIONS.keys()),
    format_func=lambda k: SECTION_OPTIONS[k],
    default="business",
    label_visibility="collapsed",
    key="active_section",
)
if active_section is None:
    active_section = "business"

if active_section == "business":
    kpis = cached_sales_kpis(years_key, states_key).iloc[0]
    monthly_df = cached_monthly_sales(years_key, states_key)
    top_cat_df = cached_top_categories(years_key, states_key)
    pay_df = cached_payments(years_key, states_key)

    repeat_pct = (
        100.0 * kpis["repeat_customers"] / kpis["unique_customers"]
        if kpis["unique_customers"] > 0
        else 0.0
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total GMV", f"R$ {kpis['total_gmv']:,.0f}", border=True)
    c2.metric("Total order", f"{int(kpis['total_orders']):,}", border=True)
    c3.metric(
        "Pelanggan unik",
        f"{int(kpis['unique_customers']):,}",
        f"{repeat_pct:.2f}% repeat",
        border=True,
    )
    c4.metric(
        "Skor review rata-rata",
        f"{kpis['avg_review_score']:.2f} / 5",
        f"{kpis['late_rate_pct']:.2f}% terlambat",
        delta_color="inverse",
        border=True,
    )

    with st.container(border=True):
        st.subheader("Tren GMV dan jumlah order bulanan")
        if monthly_df.empty:
            st.info("Tidak ada data untuk kombinasi filter yang dipilih.")
        else:
            gmv_chart = (
                alt.Chart(monthly_df)
                .mark_area(line={"color": "#2563EB"}, color="#BFDBFE", opacity=0.5)
                .encode(
                    x=alt.X("year_month:O", title="Bulan"),
                    y=alt.Y("total_gmv:Q", title="Total GMV (R$)"),
                    tooltip=[
                        alt.Tooltip("year_month:O", title="Bulan"),
                        alt.Tooltip("total_orders:Q", title="Total order", format=","),
                        alt.Tooltip("total_gmv:Q", title="GMV (R$)", format=",.2f"),
                        alt.Tooltip("avg_review_score:Q", title="Review rata-rata", format=".2f"),
                        alt.Tooltip("late_rate_pct:Q", title="Terlambat (%)", format=".2f"),
                    ],
                )
                .properties(height=320)
            )
            st.altair_chart(gmv_chart, width="stretch", alt="Grafik area tren GMV bulanan")

    left_col, right_col = st.columns(2)
    with left_col:
        with st.container(border=True):
            st.subheader("Top 10 kategori produk (revenue)")
            cat_chart = (
                alt.Chart(top_cat_df)
                .mark_bar(color="#2563EB", cornerRadiusEnd=4)
                .encode(
                    x=alt.X("total_revenue:Q", title="Total revenue (R$)"),
                    y=alt.Y("category_name_en:N", sort="-x", title="Kategori (Inggris)"),
                    tooltip=[
                        alt.Tooltip("category_name_en:N", title="Kategori"),
                        alt.Tooltip("total_orders:Q", title="Order", format=","),
                        alt.Tooltip("total_revenue:Q", title="Revenue (R$)", format=",.2f"),
                    ],
                )
                .properties(height=340)
            )
            st.altair_chart(cat_chart, width="stretch", alt="Grafik batang top 10 kategori produk")

    with right_col:
        with st.container(border=True):
            st.subheader("Distribusi metode pembayaran")
            pay_chart = (
                alt.Chart(pay_df)
                .mark_arc(innerRadius=60)
                .encode(
                    theta=alt.Theta("total_value:Q", title="Total nilai"),
                    color=alt.Color("payment_type:N", title="Metode"),
                    tooltip=[
                        alt.Tooltip("payment_type:N", title="Metode"),
                        alt.Tooltip("tx_count:Q", title="Jumlah transaksi", format=","),
                        alt.Tooltip("total_value:Q", title="Total nilai (R$)", format=",.2f"),
                    ],
                )
                .properties(height=340)
            )
            st.altair_chart(pay_chart, width="stretch", alt="Diagram donat distribusi metode pembayaran")

elif active_section == "sla":
    sla_df = cached_delivery_sla(states_key)
    total_deliv = int(sla_df["delivered_orders"].sum())
    total_late = int(sla_df["late_orders"].sum())
    overall_late_pct = 100.0 * total_late / total_deliv if total_deliv else 0.0
    avg_days = (
        (sla_df["avg_delivery_days"] * sla_df["delivered_orders"]).sum() / total_deliv
        if total_deliv
        else 0.0
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Order terkirim", f"{total_deliv:,}", border=True)
    c2.metric("Order terlambat", f"{total_late:,}", border=True)
    c3.metric("Tingkat keterlambatan", f"{overall_late_pct:.2f}%", border=True)
    c4.metric("Rata-rata lama kirim", f"{avg_days:.1f} hari", border=True)

    col_a, col_b = st.columns(2)
    with col_a:
        with st.container(border=True):
            st.subheader("Keterlambatan pengiriman per negara bagian")
            late_bar = (
                alt.Chart(sla_df.sort_values("late_rate_pct", ascending=False).head(15))
                .mark_bar(color="#DC2626", cornerRadiusEnd=4)
                .encode(
                    x=alt.X("late_rate_pct:Q", title="Tingkat keterlambatan (%)"),
                    y=alt.Y("customer_state:N", sort="-x", title="State"),
                    tooltip=[
                        alt.Tooltip("customer_state:N", title="State"),
                        alt.Tooltip("delivered_orders:Q", title="Order terkirim", format=","),
                        alt.Tooltip("late_orders:Q", title="Terlambat", format=","),
                        alt.Tooltip("late_rate_pct:Q", title="Late rate (%)", format=".2f"),
                    ],
                )
                .properties(height=360)
            )
            st.altair_chart(late_bar, width="stretch", alt="Grafik tingkat keterlambatan per negara bagian")

    with col_b:
        with st.container(border=True):
            st.subheader("Dampak keterlambatan terhadap skor review")
            scatter = (
                alt.Chart(sla_df)
                .mark_circle(opacity=0.8)
                .encode(
                    x=alt.X("late_rate_pct:Q", title="Tingkat keterlambatan (%)"),
                    y=alt.Y("avg_review_score:Q", title="Skor review rata-rata", scale=alt.Scale(zero=False)),
                    size=alt.Size("delivered_orders:Q", title="Jumlah order"),
                    color=alt.Color("avg_delivery_days:Q", title="Rata-rata hari kirim", scale=alt.Scale(scheme="blues")),
                    tooltip=[
                        alt.Tooltip("customer_state:N", title="State"),
                        alt.Tooltip("delivered_orders:Q", title="Order terkirim", format=","),
                        alt.Tooltip("late_rate_pct:Q", title="Late rate (%)", format=".2f"),
                        alt.Tooltip("avg_review_score:Q", title="Review rata-rata", format=".2f"),
                        alt.Tooltip("avg_delivery_days:Q", title="Rata-rata hari", format=".1f"),
                    ],
                )
                .properties(height=360)
            )
            st.altair_chart(scatter, width="stretch", alt="Scatter plot keterlambatan vs skor review")

    with st.container(border=True):
        st.subheader("Detail mart SLA pengiriman (`gold.mart_delivery_sla`)")
        st.dataframe(sla_df, hide_index=True, width="stretch", alt="Tabel SLA pengiriman per negara bagian")

elif active_section == "sellers":
    with st.container(horizontal=True, vertical_alignment="bottom"):
        min_orders = st.slider(
            "Minimal jumlah order seller",
            min_value=1,
            max_value=200,
            value=20,
            key="seller_min_orders",
        )
    sellers_df = cached_sellers(min_orders)

    c1, c2, c3 = st.columns(3)
    c1.metric("Jumlah seller memenuhi filter", f"{len(sellers_df):,}", border=True)
    c2.metric(
        "Total pendapatan seller",
        f"R$ {sellers_df['total_product_revenue'].sum():,.0f}" if not sellers_df.empty else "R$ 0",
        border=True,
    )
    c3.metric(
        "Rata-rata skor review seller",
        f"{sellers_df['avg_review_score'].mean():.2f} / 5" if not sellers_df.empty else "-",
        border=True,
    )

    with st.container(border=True):
        st.subheader("Top 15 seller berdasarkan pendapatan produk")
        top_sellers = sellers_df.head(15).copy()
        top_sellers["seller_label"] = (
            top_sellers["seller_id"].str.slice(0, 8)
            + " ("
            + top_sellers["seller_state"]
            + ")"
        )
        seller_chart = (
            alt.Chart(top_sellers)
            .mark_bar(color="#0F766E", cornerRadiusEnd=4)
            .encode(
                x=alt.X("total_product_revenue:Q", title="Pendapatan produk (R$)"),
                y=alt.Y("seller_label:N", sort="-x", title="Seller ID (State)"),
                tooltip=[
                    alt.Tooltip("seller_id:N", title="Seller ID"),
                    alt.Tooltip("seller_city:N", title="Kota"),
                    alt.Tooltip("seller_state:N", title="State"),
                    alt.Tooltip("total_orders:Q", title="Order", format=","),
                    alt.Tooltip("total_product_revenue:Q", title="Revenue (R$)", format=",.2f"),
                    alt.Tooltip("avg_review_score:Q", title="Skor review", format=".2f"),
                    alt.Tooltip("late_delivery_rate_pct:Q", title="Telat (%)", format=".2f"),
                ],
            )
            .properties(height=380)
        )
        st.altair_chart(seller_chart, width="stretch", alt="Grafik batang top 15 seller")

    with st.container(border=True):
        st.subheader("Tabel performa seller (`gold.mart_seller_performance`)")
        st.dataframe(sellers_df, hide_index=True, width="stretch", alt="Tabel performa seller")

elif active_section == "platform":
    inv_df = cached_inventory()
    clean_df = cached_cleaning()
    test_summary = load_dbt_test_summary()

    layer_summary = (
        inv_df.groupby("layer", as_index=False)
        .agg(table_count=("table_name", "count"), total_rows=("row_count", "sum"))
    )
    layer_map = {row["layer"]: row for _, row in layer_summary.iterrows()}

    c1, c2, c3, c4 = st.columns(4)
    for col, layer_name, label in [
        (c1, "bronze", "Layer Bronze (raw)"),
        (c2, "silver", "Layer Silver (clean)"),
        (c3, "gold", "Layer Gold (mart & star)"),
    ]:
        info = layer_map.get(layer_name, {"table_count": 0, "total_rows": 0})
        col.metric(
            label,
            f"{int(info['table_count'])} tabel",
            f"{int(info['total_rows']):,} baris",
            delta_color="off",
            border=True,
        )

    if test_summary:
        c4.metric(
            "Uji kualitas data (dbt test)",
            f"{test_summary['passed']} / {test_summary['total']} PASS",
            f"{test_summary['failed']} gagal",
            delta_color="inverse" if test_summary["failed"] > 0 else "normal",
            border=True,
        )
    else:
        c4.metric("Uji kualitas data (dbt test)", "Belum dijalankan", border=True)

    col_left, col_right = st.columns([1.2, 1])
    with col_left:
        with st.container(border=True):
            st.subheader("Bukti pembersihan data (Bronze vs Silver/Gold)")
            st.dataframe(clean_df, hide_index=True, width="stretch", alt="Perbandingan data sebelum dan sesudah pembersihan")

    with col_right:
        with st.container(border=True):
            st.subheader("Inventaris tabel Data Warehouse")
            st.dataframe(inv_df, hide_index=True, width="stretch", height=240, alt="Daftar seluruh tabel di PostgreSQL")

    with st.container(border=True):
        st.subheader("Eksplorasi isi tabel tanpa menulis SQL")
        ctrl1, ctrl2, ctrl3 = st.columns([1, 2, 1])
        chosen_layer = ctrl1.segmented_control(
            "Layer",
            options=["bronze", "silver", "gold"],
            default="gold",
            key="explorer_layer",
        ) or "gold"
        layer_tables = inv_df.loc[inv_df["layer"] == chosen_layer, "table_name"].tolist()
        chosen_table = ctrl2.selectbox("Nama tabel", options=layer_tables, key="explorer_table")
        preview_rows = ctrl3.number_input("Jumlah baris", min_value=5, max_value=200, value=20, step=5, key="explorer_limit")

        if chosen_table:
            preview_df = cached_preview(chosen_layer, chosen_table, int(preview_rows))
            st.caption(f"Menampilkan {len(preview_df)} baris pertama dari `{chosen_layer}.{chosen_table}`")
            st.dataframe(preview_df, hide_index=True, width="stretch", alt=f"Preview tabel {chosen_layer}.{chosen_table}")

    if test_summary:
        with st.expander("Lihat detail 50 hasil automated data quality test (`dbt test`)"):
            st.caption(f"Terakhir dijalankan: {test_summary['generated_at']}")
            st.dataframe(
                test_summary["details"],
                hide_index=True,
                width="stretch",
                alt="Detail hasil automated data quality tests dbt",
            )
