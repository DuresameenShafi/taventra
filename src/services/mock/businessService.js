import { delay, readTable, writeTable } from './db';
import { uniqueSlug } from '../../utils/slugify';
import { buildBusinessDefaults } from '../../data/seed';

export async function getBusinessesByOwner(ownerId) {
  await delay(150);
  return readTable('businesses').filter((b) => b.ownerId === ownerId);
}
export async function getBusinessById(id) {
  await delay(150);
  return readTable('businesses').find((b) => b.id === id) || null;
}
export async function getBusinessBySlug(slug) {
  await delay(200);
  return readTable('businesses').find((b) => b.slug === slug) || null;
}

// Automatic workspace generation: one call creates the record, unique id and slug,
// and initialises profile, store settings, dashboard config and chatbot config.
export async function registerBusiness(ownerId, form) {
  await delay(600);
  const all = readTable('businesses');
  const name = form.name.trim();
  const business = {
    id: `b_${Date.now().toString(36)}`,
    ownerId,
    name,
    slug: uniqueSlug(name, all.map((b) => b.slug)),
    type: form.type,
    description: form.description.trim(),
    email: form.email.trim(),
    phone: form.phone.trim(),
    address: (form.address || '').trim(),
    logo: form.logo || '',
    createdAt: new Date().toISOString(),
    ...buildBusinessDefaults(name),
  };
  business.storeSettings.published = false; // new stores start as Draft
  business.storeSettings.contactEmail = business.email;
  business.storeSettings.contactPhone = business.phone;
  writeTable('businesses', [...all, business]);
  return business;
}

export async function updateStoreSettings(businessId, settings) {
  await delay(300);
  const all = readTable('businesses');
  const idx = all.findIndex((b) => b.id === businessId);
  if (idx < 0) throw new Error('Business not found.');
  all[idx] = { ...all[idx], storeSettings: { ...all[idx].storeSettings, ...settings } };
  writeTable('businesses', all);
  return all[idx];
}

export async function updateChatbotConfig(businessId, config) {
  await delay(300);
  const all = readTable('businesses');
  const idx = all.findIndex((b) => b.id === businessId);
  if (idx < 0) throw new Error('Business not found.');
  all[idx] = { ...all[idx], chatbotConfig: { ...all[idx].chatbotConfig, ...config } };
  writeTable('businesses', all);
  return all[idx];
}

// Saves the Store settings page in ONE write so profile and branding can never end up half-saved.
// `published` is deliberately not accepted here; use updateStoreSettings for publish/unpublish.
// The slug is never changed, so a store's public address stays stable when it is renamed.
export async function updateStoreBranding(businessId, { profile = {}, settings = {} }) {
  await delay(350);
  const all = readTable('businesses');
  const idx = all.findIndex((b) => b.id === businessId);
  if (idx < 0) throw new Error('Business not found.');
  const { published: _ignored, ...safeSettings } = settings;
  const { name, description, address, logo } = profile;
  if (name !== undefined && String(name).trim().length < 2) throw new Error('Business name must be at least 2 characters.');
  all[idx] = {
    ...all[idx],
    ...(name !== undefined && { name: String(name).trim() }),
    ...(description !== undefined && { description: String(description).trim() }),
    ...(address !== undefined && { address: String(address).trim() }),
    ...(logo !== undefined && { logo }),
    storeSettings: { ...all[idx].storeSettings, ...safeSettings },
  };
  writeTable('businesses', all); // throws if browser storage is full; callers show the message
  return all[idx];
}
