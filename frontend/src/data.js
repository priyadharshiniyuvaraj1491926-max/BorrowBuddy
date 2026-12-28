export function normalizeItems(payload) {
  const items = Array.isArray(payload) ? payload : payload?.items;
  if (!Array.isArray(items)) return [];
  return items.filter((item) => item && (typeof item.id === 'string' || typeof item.id === 'number') && typeof item.title === 'string');
}

export function getDashboardSummary(payload) {
  const data = payload && typeof payload === 'object' ? payload : {};
  const user = data.user && typeof data.user === 'object' ? data.user : data;
  const listings = Array.isArray(data.listings) ? data.listings : Array.isArray(data.items) ? data.items : [];
  const requests = Array.isArray(data.requests) ? data.requests : Array.isArray(data.borrow_requests) ? data.borrow_requests : [];

  return { user, listings, requests, listingCount: listings.length, requestCount: requests.length };
}

export function getRequestDisplay(request) {
  const itemTitle = request?.item?.title || request?.item_title || request?.title;
  return {
    title: typeof itemTitle === 'string' && itemTitle.trim() ? itemTitle : 'Borrow request',
    status: typeof request?.status === 'string' && request.status.trim() ? request.status : 'Pending'
  };
}
