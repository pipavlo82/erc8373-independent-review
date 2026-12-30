// Standalone local controls for Judge Protocol 57d5a636. Run in the clean checkout.
// No external chain, endpoint, wallet or pre-existing account is used.
import {execFile, execFileSync, spawn} from "node:child_process";
import {mkdirSync, mkdtempSync, readFileSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {createServer} from "node:http";
import {once} from "node:events";
import assert from "node:assert/strict";
import {setTimeout as pause} from "node:timers/promises";
const rev=execFileSync("git",["rev-parse","HEAD"],{encoding:"utf8"}).trim();
assert.equal(rev,"57d5a636a10228b69bf2a7b8f7d9e2833f92d079");
assert.equal(execFileSync("git",["status","--porcelain"],{encoding:"utf8"}).trim(),"");
const forge=execFileSync("forge",["--version"],{encoding:"utf8"}).split(/\r?\n/)[0];
const root=process.cwd();
const tmp=mkdtempSync(join(tmpdir(),"one-read-"));
const host="127.0.0.1";
const listen=async(server)=>{server.listen(0,host);await once(server,"listening");return server.address().port};
const allocation=createServer();
const port=await listen(allocation);
await new Promise(r=>allocation.close(r));
const local="http://"+host+":"+port;
const anvil=spawn("anvil",["--host",host,"--port",String(port),"--chain-id","31337","--silent"],{stdio:"ignore"});
const send=async(body)=>(await fetch(local,{method:"POST",headers:{"content-type":"application/json"},body,signal:AbortSignal.timeout(12000)})).text();
const rpc=async method=>JSON.parse(await send(JSON.stringify({jsonrpc:"2.0",id:1,method,params:[]}))).result;
const rows=[];
try {
  for(let i=0;i<100;i++){try{if(await rpc("eth_chainId")==="0x7a69")break;}catch{}await pause(100)}
  assert.equal(await rpc("eth_chainId"),"0x7a69");
  assert.equal(await rpc("eth_blockNumber"),"0x0");
  const account=(await rpc("eth_accounts"))[0];
  const deploy=execFileSync("forge",["script","test/conformance/helpers/DeployLocalTargets.s.sol","--rpc-url",local,"--broadcast","--slow","--unlocked","--sender",account,"--json"],{cwd:join(root,"contracts"),env:{...process.env,FOUNDRY_BROADCAST:join(tmp,"deploy")},encoding:"utf8",maxBuffer:1<<26,timeout:110000});
  const addresses=Object.fromEntries(JSON.parse(deploy.split("\n").find(x=>x.startsWith("{")&&x.includes('"logs"'))).logs.map(t=>t.split("=")));
  const block=Number(await rpc("eth_blockNumber"));
  for(const [scenario,target,exit] of [["clean","spec",0],["difference","published",1],["deaf","deafToHooks",0],["refusedHook","spec",2],["one500","spec",2],["oneNull","spec",2],["oneBusy","spec",0],["one500OnDifference","published",2]]) {
    let changed=0,storage=0;
    const server=createServer(async(req,res)=>{
      try {
        let body="";for await(const part of req)body+=part;
        const q=JSON.parse(body);
        res.setHeader("content-type","application/json");
        if(q.method==="eth_getStorageAt" && ++storage===2 && scenario.startsWith("one")){
          changed++;
          if(scenario==="oneNull")return res.end(JSON.stringify({jsonrpc:"2.0",id:q.id,result:null}));
          res.statusCode=scenario==="oneBusy"?429:500;
          return res.end("local test condition");
        }
        res.end(await send(body));
      } catch {res.destroy()}
    });
    try {
      const url="http://"+host+":"+await listen(server);
      const args=["conformance/check.mjs","--rpc",url,"--block",String(block),"--escrow",addresses[target],"--json"];
      if(["deaf","refusedHook"].includes(scenario))args.push("--hooks");
      const call=await new Promise(done=>execFile(process.execPath,args,{env:{...process.env,FOUNDRY_NO_STORAGE_CACHING:"true",GITHUB_STEP_SUMMARY:"",GITHUB_OUTPUT:""},encoding:"utf8",timeout:90000},(e,out,err)=>done({code:e?.code??0,out,err})));
      const a=JSON.parse(call.out);
      const r={scenario,exit:call.code,measured:a.measured,changed,shall:a.shall??null,hook:a.hooks?.why??null,rpcReason:a.why??null};
      rows.push(r);
      assert.equal(call.code,exit,JSON.stringify(r));
      assert.equal(changed,Number(scenario.startsWith("one")));
      if(["one500","oneNull","one500OnDifference"].includes(scenario)){
        assert.equal(a.measured,false);assert.match(a.why,/RPC failed during the run.*eth_getStorageAt/);assert.equal(a.rules,undefined);
      }else{
        assert.equal(a.measured,true);assert.deepEqual(a.shall,{passed:scenario==="difference"?25:29,of:29});
      }
      if(scenario==="deaf")assert.match(a.hooks.why,/never called/);
      if(scenario==="refusedHook")assert.match(a.hooks.why,/not measured: createJob refuses/);
    }finally{server.close();server.closeAllConnections()}
  }
  assert.equal(Number(await rpc("eth_blockNumber")),block);
  console.log(JSON.stringify({rev,forge,node:process.version,platform:process.platform,block,rows},null,2));
}finally{anvil.kill()}

