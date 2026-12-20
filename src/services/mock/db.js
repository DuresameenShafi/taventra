// Temporary demo persistence behind the service layer. localStorage is NOT secure storage.
import { SEED_USERS, SEED_BUSINESSES, SEED_CHATBOT } from '../../data/seed';
import { SEED_PRODUCTS, SEED_ORDERS } from '../../data/seedCatalog';

const PREFIX = 'taventra.db.';
const seeds = { users: SEED_USERS, businesses: SEED_BUSINESSES, products: SEED_PRODUCTS, orders: SEED_ORDERS };

export const delay = (ms = 350) => new Promise((r) => setTimeout(r, ms));

// One-time upgrade: gives the two demo businesses their FAQs without wiping stored data.
function migrateBusinesses(list) {
  let changed = false;
  const next = list.map((b) => {
    const seed = SEED_CHATBOT[b.id];
    if (seed && b.chatbotConfig && !b.chatbotConfig.seeded) {
      changed = true;
      return { ...b, chatbotConfig: { ...b.chatbotConfig, ...seed, seeded: true } };
    }
    return b;
  });
  if (changed) writeTable('businesses', next);
  return next;
}

export function readTable(name) {
  let data;
  try {
    const raw = localStorage.getItem(PREFIX + name);
    if (raw) data = JSON.parse(raw);
  } catch { /* fall through to seed */ }
  if (!data) { data = seeds[name] ?? []; writeTable(name, data); }
  return name === 'businesses' ? migrateBusinesses(data) : data;
}
export function writeTable(name, data) {
  localStorage.setItem(PREFIX + name, JSON.stringify(data));
}
