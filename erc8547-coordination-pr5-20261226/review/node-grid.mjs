// Runs only the repository's offline evaluation entry point. No chain reader.
import {readFileSync} from 'node:fs'
import {evaluate} from '../pins/head/assets/eip-8547/coordinations/check.mjs'
const file = new URL('../pins/head/assets/eip-8547/coordinations/coordination-vectors.json',import.meta.url)
const {cases} = JSON.parse(readFileSync(file,'utf8'))
const index = new Map(cases.map(c=>[c.id,c]))
const tasks = JSON.parse(readFileSync(0,'utf8'))
const answers = tasks.map(([id,key,k,value])=>{
  const {day,entries,signedWallets,source,evidence} = structuredClone(index.get(id))
  if (!Object.hasOwn(evidence.preimages,key)) throw Error('Unexpected record')
  if (k === 17) delete evidence.preimages[key]
  else evidence.preimages[key] = value
  return evaluate(day,entries,signedWallets,source,evidence)
})
process.stdout.write(JSON.stringify(answers))
