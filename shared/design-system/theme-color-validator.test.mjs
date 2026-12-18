import { readFileSync } from 'node:fs';
import { validateCandidate, validateTypography, contrastRatio, editableColorFields } from './theme-color-validator.mjs';
const factory=JSON.parse(readFileSync(new URL('./factory-tokens.json', import.meta.url),'utf8'));
function testExpanded(factory,validate,ratio,editable){
 const results=[];function test(name,fn){try{if(!fn())throw Error("assertion failed");results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}}
 test("black/white contrast",()=>ratio("#000","#fff")===21);
 test("identical contrast",()=>ratio("#abcdef","#abcdef")===1);
 test("ui-kit factory",()=>validate(factory,"ui-kit",{}).ok);
 test("valid normalizes and retains",()=>{const r=validate(factory,"ui-kit",{"button-primary":"#112233"});return r.ok&&r.colors["button-primary"]==="#112233"&&r.colors["button-primary-hover"]==="#345d8f"});
 test("uppercase normalized",()=>validate(factory,"ui-kit",{"button-primary":"#ABCDEF","button-primary-text":"#000000","button-primary-hover":"#ABCDEF"}).colors["button-primary"]==="#abcdef");
 for(const [name,value] of [["css injection","#ffffff; color:red"],["short","#abc"],["alpha","#ffffff00"],["url","url(https://example.org)"],["numeric",123456],["space"," #112233"]])test("reject "+name,()=>validate(factory,"ui-kit",{"button-primary":value}).errors[0].code==="INVALID_COLOR");
 test("reject layout token",()=>validate(factory,"v10",{"sidebar-width":"#ffffff"}).errors[0].code==="TOKEN_NOT_EDITABLE");
 test("reject unknown scope",()=>validate(factory,"__proto__",{}).errors[0].code==="UNKNOWN_SCOPE");
 test("reject prototype",()=>validate(factory,"v10",JSON.parse('{"__proto__":"#112233"}')).errors[0].code==="TOKEN_NOT_EDITABLE");
 test("reject constructor",()=>validate(factory,"v10",{"constructor":"#112233"}).errors[0].code==="TOKEN_NOT_EDITABLE");
 test("reject array",()=>validate(factory,"v10",[]).errors[0].code==="INVALID_OVERRIDES");
 test("reject getter",()=>{let called=false;const v={get text(){called=true;return "#112233"}};return validate(factory,"v10",v).errors[0].code==="INVALID_OVERRIDE"&&!called});
 test("low contrast blocks",()=>!validate(factory,"ui-kit",{"button-primary":"#ffffff"}).ok);
 test("never grants publish",()=>!validate(factory,"ui-kit",{}).eligibleForPublish);
 test("factory unchanged",()=>{const before=JSON.stringify(factory);validate(factory,"ui-kit",{"button-primary":"#112233"});return before===JSON.stringify(factory)});
 test("login protected",()=>validate(factory,"login",{}).errors[0].code==="UNKNOWN_SCOPE");
 test("invalid factory blocked",()=>validate({scopes:{}},"ui-kit",{}).errors[0].code==="INVALID_FACTORY_TOKEN");
 test("new notice contrast check",()=>validate(factory,"update-notice",{"notice-text":"#eef1f5"}).errors.some(e=>e.code==="LOW_CONTRAST"));
 test("new table contrast check",()=>validate(factory,"people-table",{"table-header-color":"#ffffff"}).errors.some(e=>e.code==="LOW_CONTRAST"));
 for(const [scope,keys] of Object.entries(editable()))for(const key of keys){
   test("editable "+scope+"/"+key,()=>{const r=validate(factory,scope,{[key]:"#112233"});return r.colors?.[key]==="#112233"&&r.eligibleForPublish===false});
   test("reject invalid "+scope+"/"+key,()=>validate(factory,scope,{[key]:"var(--unsafe)"}).errors[0].code==="INVALID_COLOR");
 }
 return results;
}
const results=testExpanded(factory,validateCandidate,contrastRatio,editableColorFields);
// KAR-018 K2/K3
const policy=JSON.parse(readFileSync(new URL('./typography-menu-policy.json', import.meta.url),'utf8'));
for(const [name,fn] of [
 ["below target warns, not blocks",()=>{const r=validateCandidate(factory,"ui-kit",{"button-primary":"#315f97","button-primary-hover":"#315f97"});return r.ok&&r.warnings.some(w=>w.code==="BELOW_TARGET")&&!r.eligibleForPublish}],
 ["fail result has empty warnings",()=>Array.isArray(validateCandidate(factory,"nope",{}).warnings)],
 ["typography factory valid",()=>{const r=validateTypography(policy,{});return r.ok&&r.values.base_size_px===14&&r.values.line_height===1.4286&&!r.eligibleForPublish}],
 ["typography 11px blocks",()=>validateTypography(policy,{base_size_px:11}).errors[0].code==="BELOW_MIN_FONT_SIZE"],
 ["typography 12px allowed",()=>validateTypography(policy,{base_size_px:12}).ok],
 ["typography css injection",()=>validateTypography(policy,{font_family:"x;}body{color:red"}).errors[0].code==="INVALID_FONT_FAMILY"],
 ["typography unknown field",()=>validateTypography(policy,{letter_spacing:1}).errors[0].code==="FIELD_NOT_EDITABLE"],
 ["typography string number",()=>validateTypography(policy,{base_size_px:"14"}).errors[0].code==="INVALID_NUMBER"],
 ["portal-night accent-text factory #4596ea passes AA on page-bg and surface",()=>{const r=validateCandidate(factory,"portal-night",{});return r.ok&&r.colors["accent-text"]==="#4596ea"&&["page-bg","surface"].every(bg=>r.checks.some(c=>c.foreground==="accent-text"&&c.background===bg&&c.pass))}],
 ["portal-night accent-text low contrast blocks",()=>validateCandidate(factory,"portal-night",{"accent-text":"#1876d9"}).errors.some(e=>e.code==="LOW_CONTRAST"&&e.foreground==="accent-text")],
 ["ui-kit focus factory #3c6da8 is at least 3:1 on white and #f3f5f7",()=>factory.scopes["ui-kit"].focus.value==="#3c6da8"&&contrastRatio("#3c6da8","#ffffff")>=3&&contrastRatio("#3c6da8","#f3f5f7")>=3],
 ["typography factory 14px / 20px",()=>policy.typography.factory.base_size_px===14&&policy.typography.factory.line_height_px===20],
 ["typography prototype",()=>validateTypography(policy,JSON.parse('{"__proto__":1}')).errors[0].code==="FIELD_NOT_EDITABLE"],
]){try{results.push({name,pass:!!fn()})}catch(e){results.push({name,pass:false,error:String(e)})}}
for(const t of results) console.log((t.pass?'PASS ':'FAIL ')+t.name+(t.error?' — '+t.error:''));
console.log(`${results.filter(t=>t.pass).length}/${results.length} passed`);
if(results.some(t=>!t.pass)) process.exitCode=1;
