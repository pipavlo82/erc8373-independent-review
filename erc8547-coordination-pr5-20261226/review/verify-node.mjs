// Public-key verification only, with an empty ML-DSA context.
import { readFileSync } from 'node:fs'
import { verify, createPublicKey } from 'node:crypto'
const hex = s => Buffer.from(s, 'hex')
const cases = JSON.parse(readFileSync(0,'utf8'))
const verdicts = cases.map(([label, variation, key, message, signature]) => {
  const pk = createPublicKey({format:'jwk',key:{kty:'AKP',alg:'ML-DSA-65',pub:hex(key).toString('base64url')}})
  if (pk.asymmetricKeyType !== 'ml-dsa-65') throw Error('Unexpected key type')
  return [label, variation, verify(null,hex(message),pk,hex(signature))]
})
process.stdout.write(JSON.stringify(verdicts))
