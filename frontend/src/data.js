export function normalizeItems(payload) {
  const items = Array.isArray(payload) ? payload : payload?.items;
  if (!Array.isArray(items)) return [];
  return items.filter((item) => item && (typeof item.id === 'string' || typeof item.id === 'number') && typeof item.title === 'string');
}

export function getDashboardSummary(payload) {
  const data = payload && typeof payload === 'object' ? payload : {};
  const user = data.user && typeof data.user === 'object' ? data.user : data;
  const listings = Array.isArray(data.listings) ? data.listings : Array.isArray(data.items) ? data.items : [];
  const requests = Array.isArray(data.requests) ? data.requests : [];
  return { user, listings, requests, listingCount: listings.length, requestCount: requests.length };
}
