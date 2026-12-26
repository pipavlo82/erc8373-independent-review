// Offline replay. Only public, saved inputs are used here.
import { readFileSync } from 'node:fs'
import { preimages } from '../pins/head/assets/eip-8547/coordinations/read.mjs'
import { evaluate, integrity, report } from '../pins/head/assets/eip-8547/coordinations/check.mjs'
const {source,evidence,proposalInputs} = JSON.parse(readFileSync(0,'utf8'))
const {attestation:a} = JSON.parse(readFileSync(new URL('../pins/head/assets/eip-8547/coordinations/runs/base-sepolia.json',import.meta.url)))
if (!integrity(a)) throw new Error('Base Sepolia attestation rejected')
const derived = Object.fromEntries(Object.entries(proposalInputs).map(([h,input])=>[h,preimages(input)]))
const observations = evaluate(a.day,a.entries,a.wallets,source,{transactions:evidence.transactions,preimages:derived})
process.stdout.write(JSON.stringify({derived,report:report(a,source,observations)}))
