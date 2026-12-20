import { delay, readTable, writeTable } from './db';

const clean = (d) => ({
  name: d.name.trim(), description: d.description.trim(), category: d.category.trim(),
  price: Number(d.price), stock: parseInt(d.stock, 10), status: d.status, featured: !!d.featured, image: d.image || '',
});

export async function getProducts(businessId) {
  await delay(250);
  return readTable('products').filter((p) => p.businessId === businessId);
}
export async function getProductById(businessId, id) {
  await delay(200);
  return readTable('products').find((p) => p.id === id && p.businessId === businessId) || null;
}
export async function createProduct(businessId, data) {
  await delay(400);
  const product = { id: `${businessId}_p${Date.now().toString(36)}`, businessId, createdAt: new Date().toISOString(), ...clean(data) };
  writeTable('products', [...readTable('products'), product]);
  return product;
}
export async function updateProduct(id, data) {
  await delay(400);
  const all = readTable('products');
  const i = all.findIndex((p) => p.id === id);
  if (i < 0) throw new Error('Product not found. It may have been deleted.');
  all[i] = { ...all[i], ...clean({ ...all[i], ...data }) };
  writeTable('products', all);
  return all[i];
}
export async function deleteProduct(id) {
  await delay(300);
  writeTable('products', readTable('products').filter((p) => p.id !== id));
  return true;
}

// ---- Customer-facing reads (public storefront). Only ACTIVE products are visible. ----
export async function getStoreProducts(businessId) {
  await delay(200);
  return readTable('products').filter((p) => p.businessId === businessId && p.status === 'active');
}
export async function getStoreProduct(businessId, id) {
  await delay(200);
  return readTable('products').find((p) => p.id === id && p.businessId === businessId && p.status === 'active') || null;
}
// A real backend should expose this as an aggregated endpoint that never returns order or customer data.
export async function getBestSellers(businessId, limit = 4) {
  await delay(200);
  const units = {};
  readTable('orders').filter((o) => o.businessId === businessId && o.status !== 'Cancelled')
    .forEach((o) => o.items.forEach((it) => { units[it.productId] = (units[it.productId] || 0) + it.quantity; }));
  return readTable('products')
    .filter((p) => p.businessId === businessId && p.status === 'active' && units[p.id])
    .sort((a, b) => units[b.id] - units[a.id]).slice(0, limit);
}
