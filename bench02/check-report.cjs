// Exercise the offline controls against the embedded study, without making network requests.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const html=fs.readFileSync(__dirname+"/report.html","utf8");
class Element{
 constructor(type){this.type=type;this.children=[];this.textContent="";this.value="";this.style={setProperty(){}}}
 append(...items){if(this.type==="select"&&!this.children.length)this.value=items[0].value;this.children.push(...items)}
 replaceChildren(...items){this.children=items}
 setAttribute(k,v){this[k]=v}
 scrollIntoView(){}
}
const elements={};
for(const [_,tag,id] of html.matchAll(/<(\w+) id="([^"]+)"/g))elements[id]=new Element(tag);
class Option{constructor(text,value){this.text=text;this.value=value}}
const document={createElement:type=>new Element(type),getElementById:id=>elements[id]};
const el=elements;
el.base.value="structured";el.panel.value="new";
const ctx=vm.createContext({document,Option});
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
const data=vm.runInContext("study",ctx);
const change=(k,v)=>{el[k].value=v;el[k].onchange()};
assert.equal(el.grid.children.length,120);
assert.equal(el.model.children.length,6);
assert.equal(el.old.children.length,7);
assert.equal(el.levels.children.length,7);
for(const m of el.model.children){
 change("model",m.value);
 const s=data.models[m.value].summary;
 change("panel","new");change("filter","strict");assert.equal(el.grid.children.length,s.new.strict);
 change("filter","fault");assert.equal(el.grid.children.length,38);
 change("filter","");change("group","W");assert.equal(el.grid.children.length,24);el.grid.children[5].onclick();
 assert.match(el.detail.children[0].textContent,/^N/);
 change("group","");change("panel","paired");
 for(const mode of data.modes){
  change("base",mode);
  for(const k of ["lost","gained"]){change("filter",k);assert.equal(el.grid.children.length,s.previous[mode][k])}
 }
 change("filter","");assert.equal(el.grid.children.length,30);
 assert.equal(el.probes.children.length,15);
}
console.log("All six models, three comparison modes, panel and case filters verified");
