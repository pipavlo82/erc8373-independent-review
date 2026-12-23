// Read raw event words. No Python output, allocation table or expected answers as input.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const doc = JSON.parse(readFileSync(new URL('data/capture.json', import.meta.url), 'utf8'));
const T = doc.payment;
const transfer = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
const recorded = '0x72fb285fb8d733fbe354b22c403afea41be640f5833da7dde848f78d143b71e1';
const addr = a => '0x' + a.slice(2).toLowerCase().padStart(64, '0');
const words = (d, n) => '0x' + d.slice(2 + n * 64, 66 + n * 64);
const byHash = new Map(Object.entries(doc.invoices).map(([name, inv]) => [inv.invoiceHash, name]));
const terms = doc.invoices.A.message;
const compare = (x, y) => x[0] - y[0] || x[1] - y[1] || x[2] - y[2];
const valid = new Map();
if (T.status === 1) {
  T.logs.forEach((entry, n) => {
    if (entry.address !== terms.paymentToken || entry.topics.length !== 3) return;
    const [topic, from, to] = entry.topics;
    if (topic === transfer && from === addr(terms.recipient) && to === addr(terms.issuer)
        && entry.data.length === 66 && BigInt(entry.data) === BigInt(terms.paymentAmount)) {
      valid.set(n, BigInt(entry.data));
    }
  });
}

function decode(event) {
  const [topic, hash, issuer, recipient] = event.topics;
  assert.equal(event.registrar, doc.registrar);
  assert.equal(event.topics.length, 4);
  assert.equal(topic, recorded);
  assert.equal(issuer, addr(terms.issuer));
  assert.equal(recipient, addr(terms.recipient));
  assert.ok(byHash.has(hash));
  assert.ok(compare(event.order.slice(0, 2).concat(0), [T.block, T.txIndex, 0]) > 0);
  return { name: byHash.get(hash), at: event.order, tx: words(event.data, 0),
           pos: BigInt(words(event.data, 1)) };
}

function result(events, missing) {
  // For this exercise the no-index case is declared explicitly. A missing log elsewhere is an error.
  assert.ok(missing ? events.length === 0 : events.length >= 2);
  const rows = events.map(decode);
  const reason = missing ? {A: 'NO_INDEX', B: 'NO_INDEX'} : {};
  const credited = {};
  for (const row of rows) {
    assert.ok(!Object.hasOwn(reason, row.name));
    const previous = rows.some(other => other.tx === row.tx && other.pos === row.pos
                             && compare(other.at, row.at) < 0);
    if (row.tx !== T.hash) reason[row.name] = 'OTHER_TRANSACTION';
    else if (row.pos >= BigInt(T.logs.length)) reason[row.name] = 'OUT_OF_RANGE';
    else if (!valid.has(Number(row.pos))) reason[row.name] = 'NOT_MATCHING';
    else if (previous) reason[row.name] = 'EARLIER_COMMITMENT';
    else {
      reason[row.name] = 'CREDITED';
      credited[row.name] = Number(row.pos);
    }
  }
  const total = [...valid.values()].reduce((s, x) => s + x, 0n);
  assert.ok(total <= BigInt(Number.MAX_SAFE_INTEGER));
  return { matches: [...valid.keys()], matching_units: Number(total),
           recorded: rows.length, credited, reason,
           free: [...valid.keys()].filter(n => !Object.values(credited).includes(n)) };
}

const out = {};
for (const [name, logs] of Object.entries(doc.events)) {
  out[name] = result(logs, name === 'missing');
  assert.deepEqual(result([...logs].reverse(), name === 'missing'), out[name]);
}
console.log(JSON.stringify(out, null, 2));
