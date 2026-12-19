const {readFileSync,writeFileSync,mkdtempSync,rmSync}=require("node:fs");
const os=require("node:os");
const path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const {spawnSync}=require("node:child_process");
const root=path.resolve(__dirname,"../..");
const html=readFileSync(path.join(__dirname,"index.html"),"utf8");
const els=new Map;const document={documentElement:{},querySelector(){return {content:"fake"}},getElementById(id){if(!els.has(id))els.set(id,{on:{},addEventListener(e,fn){this.on[e]=fn}});return els.get(id)}};
const c=vm.createContext({document});vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],c);
assert(els.get("explain").hidden);
const pin=readFileSync(path.join(root,"fixtures/DEMO-REFERENCE.sha256"),"utf8").split(/\s+/)[0];
function cli(mode,file,fingerprint=pin,lang="en") {
 const p=spawnSync("python3",["-IB","bosai_verify.py",mode,"--approved","fixtures/approved.json","--approved-sha256",fingerprint,"--proposed",file,...(mode==="explain"?["--lang",lang]:[])],{cwd:root,encoding:"utf8"});
 return {code:p.status,result:JSON.parse(p.stdout)};
}
const d=mkdtempSync(path.join(os.tmpdir(),"bosai-explanation-"));
try {
 const match="fixtures/proposed-match.json", mismatch="fixtures/proposed-mismatch.json";
 const changed=path.join(d,"changed.json"), malformed=path.join(d,"malformed.json");
 const proposed=JSON.parse(readFileSync(path.join(root,mismatch),"utf8"));
 writeFileSync(changed,JSON.stringify({...proposed,operation:"different-operation"}));
 writeFileSync(malformed,"{}");
 const cases=[
  [match,pin,0,"MATCH_NO_AUTHORIZATION"],
  [mismatch,pin,2,"TARGET_CHANGED"],
  [changed,pin,2,"ACTION_CHANGED"],
  [mismatch,"0".repeat(64),3,"UNVERIFIED_REFERENCE"],
  [malformed,pin,3,"UNVERIFIED_INPUT"],
 ];
 for(const [file,fingerprint,exit,rule] of cases){
  const comparison=cli("compare",file,fingerprint);
  assert.equal(comparison.code,exit);
  const input=exit===3?{...comparison.result,decision:comparison.result.verification}:comparison.result;
  c.input=input;const bytes=JSON.stringify(input);const n=vm.runInContext("output=input;render();explainResult(output)",c);
  assert.equal(n.rule,rule);assert.equal(n.execution_authorized,false);assert.equal(JSON.stringify(input),bytes);assert(!els.get("explain").hidden);
  if(exit===3)assert.equal(n.approval_fingerprint,null);
  for(const lang of ["fr","en"]){
   const out=cli("explain",file,fingerprint,lang);
   assert.equal(out.code,exit);
   assert.deepEqual(out.result.review_note,JSON.parse(JSON.stringify(n)));
   assert.equal(out.result.language,lang);
   c.testLocale=lang;vm.runInContext("locale=testLocale;render()",c);
   assert.equal(out.result.explanation,els.get("reasonValue").textContent);
   assert.equal(out.result.recommendation,els.get("nextValue").textContent);
  }
  vm.runInContext('locale="fr";render()',c);
 }
} finally { rmSync(d,{recursive:true,force:true}); }
els.get("lang").on.click();assert.equal(els.get("explainTitle").textContent,"Why this verdict?");
vm.runInContext("clear();render()",c);assert(els.get("explain").hidden);
console.log("PASS five explanation rules, FR/EN, receipt immutability and clearing stale results");
