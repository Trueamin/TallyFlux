// Optional Node smoke test. Stub only the DOM methods consumed by the renderers.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const elements = new Map();
const handlers = {};
const storage = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id,{
    dataset:{},style:{},value:"",innerHTML:"",setAttribute(){},removeAttribute(){},
    close(){this.open=false;},showModal(){this.open=true;},focus(){},querySelector:element
  });
  return elements.get(id);
}
const document = {
  documentElement:element("root"),getElementById:element,querySelector:element,
  addEventListener:(name,fn)=>handlers[name]=fn
};
const example = {rows:[
  {date:"2026-03-03",category:"food",id:2,rev:1,kind:"expense",amount:800,note:"<test>"},
  {date:"2026-03-02",category:"salary",id:1,rev:1,kind:"income",amount:2000,note:"Salary"}
],today:"2026-03-12",limits:{all:1000}};
const window = {sampleLedger:{read:()=>example},addEventListener(){}};
const localStorage = {getItem:key=>storage.get(key),setItem:(k,v)=>storage.set(k,v)};
const context = vm.createContext({document,window,localStorage,console,setTimeout,clearTimeout});
const run = code => vm.runInContext(code,context);
const click = action => handlers.click({target:{closest:()=>({dataset:{action}})}});
const source = fs.readFileSync(path.join(__dirname,"../web/app.js"),"utf8");
run(source);
run('month="2026-03";render()');
assert.match(element("view").innerHTML,/1,200/);
assert.match(element("view").innerHTML,/80%/);
assert.match(element("chart").innerHTML,/polyline/);
click("ledger");
assert.match(element("results").innerHTML,/&lt;test&gt;/);
element("search").value="salary";
element("search").oninput();
assert.doesNotMatch(element("results").innerHTML,/food/i);
click("budgets");
element("lang").onclick();
assert.equal(document.documentElement.dir,"rtl");
assert.match(element("view").innerHTML,/کل ماه/);
element("theme").onchange({target:{value:"amber"}});
assert.equal(storage.get("tallyflux.theme"),"amber");
click("telegram");
assert.match(element("view").innerHTML,/\/report 2026-03/);
click("new");
assert.equal(element("dialog").open,true);
element("amount").value="۱۲۵٬۰۰۰";
assert.equal(run("readAmount()"),125000);
element("amount").value="12,01";
assert.throws(()=>run("readAmount()"));
click("close");
assert.equal(element("dialog").open,false);
console.log("Dashboard logic passed (stub DOM).");
