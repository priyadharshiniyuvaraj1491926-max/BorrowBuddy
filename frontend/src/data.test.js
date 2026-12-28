import test from 'node:test';
import assert from 'node:assert/strict';
import { getDashboardSummary, normalizeItems } from './data.js';

test('normalizeItems accepts a raw item array', () => {
  assert.deepEqual(normalizeItems([{ id: 1, title: 'Calculator' }]), [{ id: 1, title: 'Calculator' }]);
});

test('normalizeItems accepts the API items envelope', () => {
  assert.equal(normalizeItems({ items: [{ id: 'a', title: 'Book' }] }).length, 1);
});

test('normalizeItems rejects malformed records and payloads', () => {
  assert.deepEqual(normalizeItems({ items: [{ title: 'Missing id' }, null] }), []);
  assert.deepEqual(normalizeItems(null), []);
});

test('getDashboardSummary supports listings and items response shapes', () => {
  const summary = getDashboardSummary({ user: { name: 'Priya' }, listings: [{ id: 1 }], requests: [{ id: 2 }] });
  assert.equal(summary.user.name, 'Priya');
  assert.equal(summary.listingCount, 1);
  assert.equal(summary.requestCount, 1);
});

test('getDashboardSummary safely defaults missing collections', () => {
  const summary = getDashboardSummary({ name: 'Priya', items: [] });
  assert.equal(summary.user.name, 'Priya');
  assert.equal(summary.listingCount, 0);
  assert.equal(summary.requestCount, 0);
});

test('getDashboardSummary accepts the borrow_requests API alias', () => {
  const summary = getDashboardSummary({ borrow_requests: [{ id: 3 }] });
  assert.equal(summary.requestCount, 1);
});

test('getRequestDisplay uses item details and safe status defaults', async () => {
  const { getRequestDisplay } = await import('./data.js');
  assert.deepEqual(getRequestDisplay({ item: { title: 'Camera' }, status: 'approved' }), {
    title: 'Camera',
    status: 'approved'
  });
  assert.deepEqual(getRequestDisplay({}), { title: 'Borrow request', status: 'Pending' });
});
