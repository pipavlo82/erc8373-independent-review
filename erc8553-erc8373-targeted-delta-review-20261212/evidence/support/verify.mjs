import {ml_dsa65} from './vendor/node_modules/@noble/post-quantum/ml-dsa.js';
import {createInterface} from 'node:readline';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const {keys,signatures}=JSON.parse(readFileSync('COMPANIONS.json'));
const raw=b=>Uint8Array.from(Buffer.from(b,'base64'));
const sha=x=>createHash('sha256').update(x).digest('hex');
let ordinal=0;
for await (const s of createInterface({input:process.stdin})){
 const {key,id,body,event}=JSON.parse(s);
 const pk=raw(keys[key]),sig=raw(signatures[id]);
 if(pk.length!==1952||sig.length!==3309||sha(sig)!==id)throw Error('object identity');
 const digest=sha(Buffer.from(body,'hex'));
 const valid=ml_dsa65.verify(sig,Uint8Array.from(Buffer.from(digest,'hex')),pk);
 console.log(JSON.stringify({event,key,public_key_sha256:sha(pk),valid,ordinal:++ordinal,digest,signature_sha256:id}));
}
