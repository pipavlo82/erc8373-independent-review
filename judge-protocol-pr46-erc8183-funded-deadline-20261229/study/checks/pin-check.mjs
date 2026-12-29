// Run with Node.js on the profile with the proposed patch applied.
import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import test from 'node:test';
const path = resolve(process.argv[2] || '.', 'contracts/script/conformance-matrix.mjs');
const {pinForks} = await import(pathToFileURL(path));
const rpc = {ARC_MAINNET_RPC: 'arc', BASE_RPC: 'base'};
test('each height is sampled once and the string passed to Forge equals the label', async () => {
  const seen = [];
  const {forks,blocks} = await pinForks(rpc, {}, async url => {seen.push(url); return 100 + seen.length});
  assert.deepEqual(seen, ['arc','base']);
  assert.deepEqual(blocks, {ARC_MAINNET_RPC: '101', BASE_RPC: '102'});
  for (const key in rpc) assert.equal(forks[key+'_BLOCK'],blocks[key]);
});
test('a supplied height needs no latest-block query',async () => {
  let queries = 0;
  const y = await pinForks(rpc,{BASE_RPC_BLOCK:'76803285'},async()=>++queries);
  assert.equal(queries,1);
  assert.equal(y.blocks.BASE_RPC,'76803285');
  assert.equal(y.forks.BASE_RPC_BLOCK,'76803285');
});
test('a missing block never becomes an unpinned fork',async () => {
  const {forks,blocks} = await pinForks(rpc,{},async url => {
    if (url === 'arc') throw Error('unavailable');
    return 88;
  });
  assert.equal(forks.ARC_MAINNET_RPC,'');
  assert.equal(blocks.ARC_MAINNET_RPC,'unknown');
  assert.equal(forks.BASE_RPC,'base');
  assert.equal(forks.BASE_RPC_BLOCK,'88');
});
test('invalid override values cannot select latest or round to an unintended height', async () => {
  for (const s of ['0', '1.0', '-5', '', '1e5', 'not-a-height','9007199254740993']) {
    await assert.rejects(pinForks({BASE_RPC:'base'}, {BASE_RPC_BLOCK:s}),/positive decimal/);
  }
});
test('malformed block response omits the network', async t => {
  t.mock.method(globalThis, 'fetch',async () => ({ok:true, json:async()=>({error:{code:-32000}})}));
  const {blocks,forks} = await pinForks({BASE_RPC:'base'},{});
  assert.equal(blocks.BASE_RPC,'unknown');
  assert.equal(forks.BASE_RPC,'');
});
test('JSON-RPC block numbers are converted exactly once', async t => {
  t.mock.method(globalThis, 'fetch',async () => ({ok:true, json:async()=>({result:'0x30'} )}));
  const {blocks,forks} = await pinForks({BASE_RPC:'base'},{});
  assert.equal(blocks.BASE_RPC,'48');
  assert.equal(forks.BASE_RPC_BLOCK,'48');
});
