// Run from the root of the unmodified checkout. Only a disposable local stub is written.
import {execFileSync,spawnSync} from "node:child_process";
import {tmpdir} from "node:os";
import {join,delimiter} from "node:path";
import {mkdtempSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const dir=mkdtempSync(join(tmpdir(),"jp56-lookup-"));
const fixture=join(dir,"forge");
writeFileSync(fixture,'#!/usr/bin/env node\nconsole.log("forge Version: 0.0.0-fixture");\n',{mode:0o755});
const toolURL=pathToFileURL(join(process.cwd(),"conformance","check.mjs")).href;
const runner='import {foundry} from '+JSON.stringify(toolURL)+'; import {execFileSync} from "node:child_process"; const cmd=foundry("forge"); console.log(JSON.stringify({kind:cmd==="forge"?"PATH":"home",version:execFileSync(cmd,["--version"],{encoding:"utf8"}).split(/\\r?\\n/)[0]}));';
const result={os:process.platform,node:process.version,delimiter,foundry:execFileSync("forge",["--version"],{encoding:"utf8"}).split(/\r?\n/)[0]};
for (const [label,sep] of [["original",":"],["platform",delimiter]]) {
  const run=spawnSync(process.execPath,["--input-type=module","--eval",runner],{encoding:"utf8",env:{...process.env,PATH:dir+sep+process.env.PATH}});
  result[label]=run.status===0?JSON.parse(run.stdout):{kind:"not found",status:run.status};
}
console.log(JSON.stringify(result));

