import { readFileSync } from 'node:fs';
import { validateCandidate, contrastRatio } from './theme-color-validator.mjs';
const factory=JSON.parse(readFileSync(new URL('./factory-tokens.json', import.meta.url),'utf8'));
function runTests(factory,validate,ratio){
 const tests=[];function test(name,fn){try{if(!fn())throw Error("assertion failed");tests.push({name,pass:true})}catch(e){tests.push({name,pass:false,error:String(e)})}}
 test("black/white contrast 21",()=>Math.abs(ratio("#000","#ffffff")-21)<1e-10);
 test("identical colors contrast 1",()=>ratio("#abcdef","#abcdef")===1);
 test("ui-kit factory validates",()=>validate(factory,"ui-kit",{}).ok);
 test("valid color normalizes and retains factory",()=>{const r=validate(factory,"ui-kit",{"button-primary":"#112233"});return r.ok&&r.colors["button-primary"]==="#112233"&&r.colors["button-primary-hover"]==="#345d8f"});
 test("upper case normalized",()=>validate(factory,"ui-kit",{"button-primary":"#ABCDEF","button-primary-text":"#000000","button-primary-hover":"#ABCDEF"}).colors["button-primary"]==="#abcdef");
 test("reject CSS injection",()=>validate(factory,"ui-kit",{"button-primary":"#ffffff; color:red"}).errors[0].code==="INVALID_COLOR");
 test("reject short admin hex",()=>validate(factory,"ui-kit",{"button-primary":"#abc"}).errors[0].code==="INVALID_COLOR");
 test("reject alpha hex",()=>validate(factory,"ui-kit",{"button-primary":"#ffffff00"}).errors[0].code==="INVALID_COLOR");
 test("reject URL",()=>validate(factory,"ui-kit",{"button-primary":"url(https://example.org)"}).errors[0].code==="INVALID_COLOR");
 test("reject unapproved token",()=>validate(factory,"v10",{"sidebar-width":"#ffffff"}).errors[0].code==="TOKEN_NOT_EDITABLE");
 test("reject unknown scope",()=>validate(factory,"__proto__",{}).errors[0].code==="UNKNOWN_SCOPE");
 test("reject prototype key",()=>validate(factory,"v10",JSON.parse('{"__proto__":"#112233"}')).errors[0].code==="TOKEN_NOT_EDITABLE");
 test("reject constructor key",()=>validate(factory,"v10",{"constructor":"#112233"}).errors[0].code==="TOKEN_NOT_EDITABLE");
 test("reject array",()=>validate(factory,"v10",[]).errors[0].code==="INVALID_OVERRIDES");
 test("reject numeric color",()=>validate(factory,"ui-kit",{"button-primary":123456}).errors[0].code==="INVALID_COLOR");
 test("reject getter without execution",()=>{let called=false;const v={get text(){called=true;return "#112233"}};return validate(factory,"v10",v).errors[0].code==="INVALID_OVERRIDE"&&!called});
 test("low contrast blocks candidate",()=>{const r=validate(factory,"ui-kit",{"button-primary":"#ffffff"});return !r.ok&&r.errors.some(e=>e.code==="LOW_CONTRAST")&&!r.eligibleForPublish});
 test("validation never grants publish",()=>!validate(factory,"ui-kit",{}).eligibleForPublish);
 test("factory unchanged",()=>{const before=JSON.stringify(factory);validate(factory,"ui-kit",{"button-primary":"#112233"});return before===JSON.stringify(factory)});
 test("login colors not editable yet",()=>validate(factory,"login",{}).errors[0].code==="UNKNOWN_SCOPE");
 test("invalid factory blocked",()=>validate({scopes:{}},"ui-kit",{}).errors[0].code==="INVALID_FACTORY_TOKEN");
 return tests;
}
const results=runTests(factory,validateCandidate,contrastRatio);
for(const t of results) console.log((t.pass?'PASS ':'FAIL ')+t.name+(t.error?' — '+t.error:''));
console.log(`${results.filter(t=>t.pass).length}/${results.length} passed`);
if(results.some(t=>!t.pass)) process.exitCode=1;
