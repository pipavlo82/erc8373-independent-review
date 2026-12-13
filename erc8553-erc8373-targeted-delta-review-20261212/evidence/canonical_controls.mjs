import { createHash } from 'node:crypto';

const base = {
  account: '0x000000000000000000000000000000000000000c',
  chainId: 31337,
  key0: '0x015d4aaed536db991f157e008c4d104d80601d630d0c20b6fa3defb7073e42ae',
  schema: 'chained_wots.v1',
  verifier: '0x000000000000000000000000000000000000000b',
};

function jcs(value) {
  if (value === null) return 'null';
  if (value === true) return 'true';
  if (value === false) return 'false';
  if (typeof value === 'string') return JSON.stringify(value);
  if (typeof value === 'number') return Number.isInteger(value) ? String(value) : JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(jcs).join(',')}]`;
  return `{${Object.keys(value).sort().map(k => `${JSON.stringify(k)}:${jcs(value[k])}`).join(',')}}`;
}

const canonical_json = jcs(base);
const sha256 = createHash('sha256').update(Buffer.from(canonical_json, 'utf8')).digest('hex');
console.log(JSON.stringify({canonical_json, sha256, bytes_hex: Buffer.from(canonical_json, 'utf8').toString('hex')}));
