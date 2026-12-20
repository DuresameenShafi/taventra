import { delay, readTable } from './db';
import { LOW_STOCK_THRESHOLD } from '../../config/constants';

const startOfDay = (t) => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d; };
const dayKey = (d) => `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;

// Everything is computed from this business's own products and orders, so
// dashboards change when products or orders change. A backend would do this in SQL.
export async function getAnalytics(businessId, { days = 30 } = {}) {
  await delay(250);
  const products = readTable('products').filter((p) => p.businessId === businessId);
  const allOrders = readTable('orders').filter((o) => o.businessId === businessId).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  const since = startOfDay(Date.now() - (days - 1) * 864e5);
  const orders = allOrders.filter((o) => new Date(o.createdAt) >= since);
  const valid = orders.filter((o) => o.status !== 'Cancelled');
  const revenue = valid.reduce((s, o) => s + o.total, 0);

  const buckets = {};
  valid.forEach((o) => { const k = dayKey(new Date(o.createdAt)); (buckets[k] ||= { revenue: 0, orders: 0 }); buckets[k].revenue += o.total; buckets[k].orders += 1; });
  const series = Array.from({ length: days }, (_, i) => {
    const d = new Date(since.getTime() + i * 864e5);
    const b = buckets[dayKey(d)] || { revenue: 0, orders: 0 };
    return { date: d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }), ...b };
  });

  const statusCounts = {};
  orders.forEach((o) => { statusCounts[o.status] = (statusCounts[o.status] || 0) + 1; });

  const byId = Object.fromEntries(products.map((p) => [p.id, p]));
  const sold = {}, cats = {};
  valid.forEach((o) => o.items.forEach((it) => {
    const s = (sold[it.productId] ||= { productId: it.productId, name: it.name, units: 0, revenue: 0 });
    s.units += it.quantity; s.revenue += it.price * it.quantity;
    const cat = byId[it.productId]?.category || 'Other';
    cats[cat] = (cats[cat] || 0) + it.price * it.quantity;
  }));

  const emails = (list) => new Set(list.map((o) => o.customer.email.toLowerCase()));
  const customers = emails(orders);
  const returning = [...customers].filter((e) => allOrders.filter((o) => o.customer.email.toLowerCase() === e).length > 1).length;

  return {
    days, revenue, orderCount: orders.length, productCount: products.length, customerCount: customers.size,
    returningCustomers: returning, newCustomers: customers.size - returning,
    avgOrderValue: valid.length ? Math.round(revenue / valid.length) : 0,
    lowStockCount: products.filter((p) => p.stock > 0 && p.stock <= LOW_STOCK_THRESHOLD).length,
    outOfStockCount: products.filter((p) => p.stock <= 0).length,
    lowStockProducts: products.filter((p) => p.stock <= LOW_STOCK_THRESHOLD).sort((a, b) => a.stock - b.stock).slice(0, 6),
    series, statusCounts,
    bestSellers: Object.values(sold).sort((a, b) => b.units - a.units).slice(0, 5),
    categoryPerformance: Object.entries(cats).map(([category, rev]) => ({ category, revenue: rev })).sort((a, b) => b.revenue - a.revenue),
    recentOrders: allOrders.slice(0, 5),
  };
}
