-- 1. Tren penjualan bulanan (GMV, jumlah order, rating, % telat)
SELECT *
FROM gold.mart_sales_monthly
ORDER BY year_month;

-- 2. Negara bagian dengan tingkat keterlambatan pengiriman tertinggi
SELECT *
FROM gold.mart_delivery_sla
ORDER BY late_rate_pct DESC
LIMIT 10;

-- 3. Top 10 seller berdasarkan pendapatan produk
SELECT *
FROM gold.mart_seller_performance
ORDER BY total_product_revenue DESC
LIMIT 10;

-- 4. Top 10 kategori produk (Bahasa Inggris) berdasarkan total penjualan
SELECT
    p.category_name_en,
    COUNT(DISTINCT fi.order_id) AS total_orders,
    SUM(fi.price) AS total_revenue
FROM gold.fct_order_items fi
JOIN gold.dim_products p ON fi.product_id = p.product_id
WHERE fi.order_status NOT IN ('canceled', 'unavailable')
GROUP BY p.category_name_en
ORDER BY total_revenue DESC
LIMIT 10;

-- 5. Proporsi pelanggan baru vs repeat customer
SELECT
    is_repeat_customer,
    COUNT(DISTINCT customer_unique_id) AS unique_customers
FROM gold.dim_customers
GROUP BY is_repeat_customer;
