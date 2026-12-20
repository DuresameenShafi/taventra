import { delay, readTable, writeTable } from './db';
import { ORDER_STATUSES } from '../../config/constants';

export async function getOrders(businessId) {
  await delay(250);
  return readTable('orders').filter((o) => o.businessId === businessId).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}

// Used by the storefront checkout. The client sends ONLY productId + quantity;
// names and prices are re-read from the catalogue here, as a real backend must do.
export async function createOrder(businessId, { customer, items, notes = '' }) {
  await delay(600);
  if (!items?.length) throw new Error('Your cart is empty.');
  // A real backend must enforce this too: draft stores never accept orders.
  const biz = readTable('businesses').find((b) => b.id === businessId);
  if (!biz) throw new Error('This store could not be found.');
  if (!biz.storeSettings?.published) {
    const closed = new Error('This store is not open for orders right now.');
    closed.code = 'STORE_CLOSED';
    throw closed;
  }
  const products = readTable('products');
  const lines = items.map((it) => {
    const p = products.find((x) => x.id === it.productId && x.businessId === businessId && x.status === 'active');
    const qty = Math.floor(Number(it.quantity));
    if (!p) throw new Error('An item in your cart is no longer available.');
    if (!(qty >= 1)) throw new Error('Invalid quantity.');
    if (p.stock < qty) throw new Error(p.stock <= 0 ? `${p.name} is out of stock.` : `Only ${p.stock} of ${p.name} left in stock.`);
    return { productId: p.id, name: p.name, price: p.price, quantity: qty };
  });
  const updated = products.map((p) => {
    const l = lines.find((x) => x.productId === p.id);
    return l ? { ...p, stock: p.stock - l.quantity } : p;
  });
  const orders = readTable('orders');
  const mine = orders.filter((o) => o.businessId === businessId);
  const order = {
    id: `${businessId}_o${Date.now().toString(36)}`, businessId,
    number: `ORD-${1001 + mine.length}`,
    customer: { name: customer.name.trim(), phone: customer.phone.trim(), email: customer.email.trim(), address: customer.address.trim() },
    items: lines, notes: notes.trim(), total: lines.reduce((s, l) => s + l.price * l.quantity, 0),
    status: 'Pending', createdAt: new Date().toISOString(),
  };
  writeTable('products', updated);
  writeTable('orders', [...orders, order]);
  return order;
}

// Cancelling restores stock. A cancelled order is final in this prototype.
export async function updateOrderStatus(orderId, status) {
  await delay(300);
  if (!ORDER_STATUSES.includes(status)) throw new Error('Unknown order status.');
  const orders = readTable('orders');
  const i = orders.findIndex((o) => o.id === orderId);
  if (i < 0) throw new Error('Order not found.');
  if (orders[i].status === 'Cancelled') throw new Error('Cancelled orders cannot be changed.');
  if (status === 'Cancelled') {
    writeTable('products', readTable('products').map((p) => {
      const it = orders[i].items.find((x) => x.productId === p.id);
      return it ? { ...p, stock: p.stock + it.quantity } : p;
    }));
  }
  orders[i] = { ...orders[i], status };
  writeTable('orders', orders);
  return orders[i];
}
