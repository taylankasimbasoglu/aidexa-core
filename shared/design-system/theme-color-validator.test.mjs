import { readFileSync } from 'node:fs';
import { validateCandidate, validateTypography, contrastRatio, editableColorFields, focusContrastChecks, FOCUS_NON_TEXT_MINIMUM, K7_FOCUS } from './theme-color-validator.mjs';
const factory=JSON.parse(readFileSync(new URL('./factory-tokens.json', import.meta.url),'utf8'));
function testExpanded(factory,validate,ratio,editable){
 const results=[];function test(name,fn){try{if(!fn())throw Error("assertion failed");results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:String(e)})}}
 test("black/white contrast",()=>ratio("#000","#fff")===21);
 test("identical contrast",()=>ratio("#abcdef","#abcdef")===1);
 // EXA-59 karar 1 (18.12.2026 23:44): odak 3:1 yayin engeli. PR #69 ile ui-kit fabrika odagi #3c6da8 oldu; fabrika adayi odak denetiminden de gecer.
 test("ui-kit factory is valid under focus enforcement",()=>{const r=validate(factory,"ui-kit",{});return r.ok&&r.errors.length===0&&r.focusChecks.length===2&&r.focusChecks.every(c=>c.pass)});
 test("ui-kit factory with K7 default focus is valid",()=>validate(factory,"ui-kit",{"focus":"#3c6da8"}).ok);
 test("valid normalizes and retains",()=>{const r=validate(factory,"ui-kit",{"button-primary":"#112233","focus":"#3c6da8"});return r.ok&&r.colors["button-primary"]==="#112233"&&r.colors["button-primary-hover"]==="#345d8f"});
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
 ["below target warns, not blocks",()=>{const r=validateCandidate(factory,"ui-kit",{"button-primary":"#315f97","button-primary-hover":"#315f97","focus":"#3c6da8"});return r.ok&&r.warnings.some(w=>w.code==="BELOW_TARGET")&&!r.eligibleForPublish}],
 ["fail result has empty warnings",()=>Array.isArray(validateCandidate(factory,"nope",{}).warnings)],
 ["typography factory valid",()=>{const r=validateTypography(policy,{});return r.ok&&r.values.base_size_px===14&&r.values.line_height===1.4286&&!r.eligibleForPublish}],
 ["typography 11px blocks",()=>validateTypography(policy,{base_size_px:11}).errors[0].code==="BELOW_MIN_FONT_SIZE"],
 ["typography 12px allowed",()=>validateTypography(policy,{base_size_px:12}).ok],
 ["typography css injection",()=>validateTypography(policy,{font_family:"x;}body{color:red"}).errors[0].code==="INVALID_FONT_FAMILY"],
 // EXA-59 / K-7: odak non-text kontrast >= 3:1 (metin kullaniminda 4,5:1)
 ["focus min is 3",()=>FOCUS_NON_TEXT_MINIMUM===3],
 ["focus K7 default passes 3:1 on ui-kit light backgrounds",()=>focusContrastChecks(K7_FOCUS.default,["#ffffff","#f0f5fc"]).every(c=>c.pass&&c.required===3)],
 ["focus K7 selectable measured below 3:1 on white (finding)",()=>{const c=focusContrastChecks(K7_FOCUS.selectable,["#ffffff"])[0];return !c.pass&&c.ratio<3&&c.ratio>2}],
 ["focus text usage needs 4.5:1",()=>{const a=focusContrastChecks("#087bff",["#ffffff"],true)[0];return a.required===4.5&&!a.pass&&a.usage==="text"}],
 ["focus default is enforce: low focus blocks (ok=false, LOW_FOCUS_CONTRAST, eligibleForPublish stays false)",()=>{const r=validateCandidate(factory,"ui-kit",{"focus":"#8ab4ec"});return !r.ok&&r.errors.some(e=>e.code==="LOW_FOCUS_CONTRAST")&&r.focusChecks.length===2&&!r.eligibleForPublish}],
 ["focus default: ui-kit factory focus passes, old #8ab4ec override blocked",()=>validateCandidate(factory,"ui-kit",{}).ok&&!validateCandidate(factory,"ui-kit",{"focus":"#8ab4ec"}).ok],
 ["focus default passes K7 default on ui-kit",()=>{const r=validateCandidate(factory,"ui-kit",{"focus":K7_FOCUS.default});return r.ok&&r.errors.length===0&&r.focusChecks.every(c=>c.pass)}],
 ["focus report mode lists checks, does not block",()=>{const r=validateCandidate(factory,"ui-kit",{"focus":"#8ab4ec"},{focus:"report"});return r.ok&&r.focusChecks.length===2&&r.focusChecks.every(c=>!c.pass)&&r.errors.length===0&&!r.eligibleForPublish}],
 ["focus enforce mode blocks low focus",()=>{const r=validateCandidate(factory,"ui-kit",{"focus":"#8ab4ec"},{focus:"enforce"});return !r.ok&&r.errors.some(e=>e.code==="LOW_FOCUS_CONTRAST")&&!r.eligibleForPublish}],
 ["focus enforce mode passes K7 default",()=>{const r=validateCandidate(factory,"ui-kit",{"focus":K7_FOCUS.default},{focus:"enforce"});return r.ok&&r.focusChecks.every(c=>c.pass)}],
 ["focus portal factories pass 3:1 by default",()=>["portal-blue","portal-fluent-gray","portal-night","portal-violet"].every(s=>{const r=validateCandidate(factory,s,{});return r.ok&&r.focusChecks.length===2&&r.focusChecks.every(c=>c.pass)})],
 ["focus portal low candidate blocked by default",()=>{const r=validateCandidate(factory,"portal-blue",{"focus":"#cfe3f7"});return !r.ok&&r.errors.some(e=>e.code==="LOW_FOCUS_CONTRAST")}],
 ["focus failure is independent of text contrast failure (both codes reported)",()=>{const r=validateCandidate(factory,"ui-kit",{"focus":"#8ab4ec","button-primary":"#cfe3f7"});return r.errors.some(e=>e.code==="LOW_CONTRAST")&&r.errors.some(e=>e.code==="LOW_FOCUS_CONTRAST")}],
 ["focus scope without focus token has empty focusChecks and no focus error",()=>{const r=validateCandidate(factory,"v10",{});return r.focusChecks.length===0&&!r.errors.some(e=>e.code==="LOW_FOCUS_CONTRAST")}],
 ["focus options cannot be spoofed by non-record (falls back to enforce)",()=>!validateCandidate(factory,"ui-kit",{"focus":"#8ab4ec"},[["focus","report"]]).ok],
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
