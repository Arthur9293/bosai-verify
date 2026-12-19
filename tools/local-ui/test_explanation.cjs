const {readFileSync}=require("node:fs");
const path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const {spawnSync}=require("node:child_process");
const root=path.resolve(__dirname,"../..");
const html=readFileSync(path.join(__dirname,"index.html"),"utf8");
const els=new Map;const document={documentElement:{},querySelector(){return {content:"fake"}},getElementById(id){if(!els.has(id))els.set(id,{on:{},addEventListener(e,fn){this.on[e]=fn}});return els.get(id)}};
const c=vm.createContext({document});vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],c);
assert(els.get("explain").hidden);
const pin=readFileSync(path.join(root,"fixtures/DEMO-REFERENCE.sha256"),"utf8").split(/\s+/)[0];
function compare(file,fingerprint=pin) {
 const p=spawnSync("python3",["-IB","bosai_verify.py","compare","--approved","fixtures/approved.json","--approved-sha256",fingerprint,"--proposed","fixtures/"+file],{cwd:root,encoding:"utf8"});
 return {code:p.status,result:JSON.parse(p.stdout)};
}
const match=compare("proposed-match.json"),mismatch=compare("proposed-mismatch.json"),bad=compare("proposed-mismatch.json","0".repeat(64));
assert.deepEqual([match.code,mismatch.code,bad.code],[0,2,3]);
const cases=[
 [match.result,"MATCH_NO_AUTHORIZATION"],
 [mismatch.result,"TARGET_CHANGED"],
 [{...mismatch.result,differences:[{field:"target"},{field:"artifact"}]},"ACTION_CHANGED"],
 [{...bad.result,decision:bad.result.verification},"UNVERIFIED_REFERENCE"],
 [{decision:"UNVERIFIED",reason:"ACTION_SCHEMA",execution_authorized:false},"UNVERIFIED_INPUT"],
];
for(const [input,rule] of cases){
 c.input=input;const bytes=JSON.stringify(input);const n=vm.runInContext("output=input;render();explainResult(output)",c);
 assert.equal(n.rule,rule);assert.equal(n.execution_authorized,false);assert.equal(JSON.stringify(input),bytes);assert(!els.get("explain").hidden);
 if(input.decision==="UNVERIFIED")assert.equal(n.approval_fingerprint,null);
}
els.get("lang").on.click();assert.equal(els.get("explainTitle").textContent,"Why this verdict?");
vm.runInContext("clear();render()",c);assert(els.get("explain").hidden);
console.log("PASS five explanation rules, FR/EN, receipt immutability and clearing stale results");
