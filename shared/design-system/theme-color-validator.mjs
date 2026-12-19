// DS-02/DS-07: candidate validation only; trusted factory manifest, never grants publish.
const RULES = {
  "v10": {
    "editable": [
      "page-bg",
      "surface",
      "border",
      "text",
      "text-muted",
      "accent",
      "accent-subtle",
      "accent-gold",
      "sidebar-bg",
      "menu-active-bg",
      "menu-active-text"
    ],
    "pairs": [
      [
        "text",
        "page-bg"
      ],
      [
        "text",
        "surface"
      ],
      [
        "text-muted",
        "surface"
      ],
      [
        "text-muted",
        "page-bg"
      ],
      [
        "menu-active-text",
        "menu-active-bg"
      ],
      [
        "#364459",
        "sidebar-bg"
      ],
      [
        "accent",
        "surface"
      ],
      [
        "accent",
        "page-bg"
      ]
    ]
  },
  "ui-kit": {
    "editable": [
      "button-primary",
      "button-primary-hover",
      "border",
      "text",
      "focus",
      "button-primary-text"
    ],
    "pairs": [
      [
        "button-primary-text",
        "button-primary"
      ],
      [
        "button-primary-text",
        "button-primary-hover"
      ],
      [
        "text",
        "#ffffff"
      ],
      [
        "text",
        "#f0f5fc"
      ]
    ]
  },
  "people-management": {
    "editable": [
      "page-bg",
      "text"
    ],
    "pairs": [
      [
        "text",
        "page-bg"
      ]
    ]
  },
  "portal-blue": {
    "editable": [
      "page-bg",
      "surface",
      "sidebar-bg",
      "sidebar-gradient-end",
      "text",
      "text-muted",
      "accent",
      "accent-secondary",
      "border",
      "focus"
    ],
    "pairs": [
      [
        "text",
        "page-bg"
      ],
      [
        "text",
        "surface"
      ],
      [
        "text-muted",
        "surface"
      ],
      [
        "text-muted",
        "page-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-gradient-end"
      ],
      [
        "#ffffff",
        "accent"
      ],
      [
        "#ffffff",
        "accent-secondary"
      ]
    ]
  },
  "portal-fluent-gray": {
    "editable": [
      "page-bg",
      "surface",
      "sidebar-bg",
      "sidebar-gradient-end",
      "text",
      "text-muted",
      "accent",
      "accent-secondary",
      "border",
      "focus"
    ],
    "pairs": [
      [
        "text",
        "page-bg"
      ],
      [
        "text",
        "surface"
      ],
      [
        "text-muted",
        "surface"
      ],
      [
        "text-muted",
        "page-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-gradient-end"
      ],
      [
        "#ffffff",
        "accent"
      ],
      [
        "#ffffff",
        "accent-secondary"
      ]
    ]
  },
  "portal-night": {
    "editable": [
      "page-bg",
      "surface",
      "sidebar-bg",
      "sidebar-gradient-end",
      "text",
      "text-muted",
      "accent",
      "accent-secondary",
      "accent-text",
      "border",
      "focus"
    ],
    "pairs": [
      [
        "text",
        "page-bg"
      ],
      [
        "text",
        "surface"
      ],
      [
        "text-muted",
        "surface"
      ],
      [
        "text-muted",
        "page-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-gradient-end"
      ],
      [
        "#ffffff",
        "accent"
      ],
      [
        "#ffffff",
        "accent-secondary"
      ],
      [
        "accent-text",
        "page-bg"
      ],
      [
        "accent-text",
        "surface"
      ]
    ]
  },
  "portal-violet": {
    "editable": [
      "page-bg",
      "surface",
      "sidebar-bg",
      "sidebar-gradient-end",
      "text",
      "text-muted",
      "accent",
      "accent-secondary",
      "border",
      "focus"
    ],
    "pairs": [
      [
        "text",
        "page-bg"
      ],
      [
        "text",
        "surface"
      ],
      [
        "text-muted",
        "surface"
      ],
      [
        "text-muted",
        "page-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-bg"
      ],
      [
        "#f2f7ff",
        "sidebar-gradient-end"
      ],
      [
        "#ffffff",
        "accent"
      ],
      [
        "#ffffff",
        "accent-secondary"
      ]
    ]
  },
  "people-table": {
    "editable": [
      "table-header-color"
    ],
    "pairs": [
      [
        "table-header-color",
        "#ffffff"
      ],
      [
        "table-header-color",
        "#f3f5f7"
      ]
    ]
  },
  "update-notice": {
    "editable": [
      "notice-bg",
      "notice-text",
      "notice-title",
      "notice-muted",
      "notice-more",
      "notice-link",
      "notice-button-bg",
      "notice-button-text",
      "notice-primary-bg",
      "notice-primary-border",
      "notice-primary-text",
      "notice-primary-hover-bg",
      "notice-primary-hover-border"
    ],
    "pairs": [
      [
        "notice-text",
        "notice-bg"
      ],
      [
        "notice-title",
        "notice-bg"
      ],
      [
        "notice-muted",
        "notice-bg"
      ],
      [
        "notice-more",
        "notice-bg"
      ],
      [
        "notice-link",
        "notice-bg"
      ],
      [
        "notice-button-text",
        "notice-button-bg"
      ],
      [
        "notice-primary-text",
        "notice-primary-bg"
      ],
      [
        "notice-primary-text",
        "notice-primary-hover-bg"
      ]
    ]
  }
};

const CONTRAST_MINIMUM=4.5,CONTRAST_TARGET=7;

// EXA-59 / K-7 + 18.12.2026 23:44 karari: odak gostergesi (focus ring) non-text kontrast >= 3:1; odak rengi metin olarak
// kullanilan yerde 4,5:1. Tema adayi odak 3:1 esigini saglamazsa YAYINLANAMAZ: varsayilan davranis "enforce"dur
// (LOW_FOCUS_CONTRAST hata uretir, ok=false). Opsiyonel 4. parametre {focus:"report"} yalniz focusChecks bilgisi verir (engellemez).
const FOCUS_NON_TEXT_MINIMUM=3;
// K-7 referans degerleri (kullanici karari): varsayilan ve secilebilir odak rengi.
const K7_FOCUS={default:"#3c6da8",selectable:"#8ab4ec"};
// backgrounds: token adi ya da #RRGGBB sabiti. textOn: odak renginin METIN olarak kullanildigi zeminler (su an kullanim yok).
// JSON bicimlidir: Python sunucu dogrulayicisi (aidexa_people/theme_validation.py) bu nesneyi RULES gibi ayristirir.
const FOCUS_RULES = {
  "ui-kit": {"key": "focus", "backgrounds": ["#ffffff", "#f0f5fc"], "textOn": []},
  "portal-blue": {"key": "focus", "backgrounds": ["page-bg", "surface"], "textOn": []},
  "portal-fluent-gray": {"key": "focus", "backgrounds": ["page-bg", "surface"], "textOn": []},
  "portal-night": {"key": "focus", "backgrounds": ["page-bg", "surface"], "textOn": []},
  "portal-violet": {"key": "focus", "backgrounds": ["page-bg", "surface"], "textOn": []}
};
function focusContrastChecks(focus,backgrounds,asText=false){
  const required=asText?CONTRAST_MINIMUM:FOCUS_NON_TEXT_MINIMUM;
  return backgrounds.map(background=>{const ratio=contrastRatio(focus,background);return {foreground:focus,background,usage:asText?"text":"non-text",required,ratio:Number(ratio.toFixed(4)),pass:ratio>=required}});
}

function plainRecord(v){if(v===null||typeof v!=="object"||Array.isArray(v))return false;const p=Object.getPrototypeOf(v);return p===Object.prototype||p===null}

function opaqueHex(v,short=false){if(typeof v!=="string")return null;if(/^#[0-9a-f]{6}$/i.test(v))return v.toLowerCase();if(short&&/^#[0-9a-f]{3}$/i.test(v))return "#"+[...v.slice(1)].map(x=>x.repeat(2)).join("").toLowerCase();return null}

function luminance(v){const h=opaqueHex(v,true);if(!h)throw new TypeError("INVALID_RGB");const channels=[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4);return channels[0]*0.2126+channels[1]*0.7152+channels[2]*0.0722}

function contrastRatio(fg,bg){const a=luminance(fg),b=luminance(bg);return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05)}

function validateCandidate(factory,scope,overrides,options){
  const fail=(code)=>({ok:false,eligibleForPublish:false,errors:[{code}],warnings:[],colors:null,checks:[]});
  if(typeof scope!=="string"||!Object.hasOwn(RULES,scope))return fail("UNKNOWN_SCOPE");
  if(!plainRecord(overrides))return fail("INVALID_OVERRIDES");
  const rules=RULES[scope],keys=Reflect.ownKeys(overrides);
  if(keys.length>rules.editable.length)return fail("TOO_MANY_OVERRIDES");
  const colors=Object.create(null);
  for(const key of rules.editable){
    const baseline=factory?.scopes?.[scope]?.[key]?.value;
    const value=opaqueHex(baseline,true);
    if(value===null)return fail("INVALID_FACTORY_TOKEN");
    colors[key]=value;
  }
  for(const key of keys){
    if(typeof key!=="string"||!rules.editable.includes(key))return fail("TOKEN_NOT_EDITABLE");
    const descriptor=Object.getOwnPropertyDescriptor(overrides,key);
    if(!descriptor||!Object.hasOwn(descriptor,"value"))return fail("INVALID_OVERRIDE");
    const value=opaqueHex(descriptor.value);
    if(value===null)return fail("INVALID_COLOR");
    colors[key]=value;
  }
  const resolve=(key)=>key.startsWith("#")?key:colors[key];
  const checks=rules.pairs.map(([foreground,background])=>{
    const ratio=contrastRatio(resolve(foreground),resolve(background));
    return {foreground,background,ratio:Number(ratio.toFixed(4)),pass:ratio>=CONTRAST_MINIMUM,meetsTarget:ratio>=CONTRAST_TARGET};
  });
  const errors=checks.filter(c=>!c.pass).map(c=>({code:"LOW_CONTRAST",foreground:c.foreground,background:c.background}));
  // Odak denetimi her zaman calisir. Varsayilan "enforce": LOW_FOCUS_CONTRAST hata uretir (yayin engeli). Yalniz acikca
  // options.focus="report" verilirse sadece focusChecks doner. Gecersiz/sahte secenek varsayilana (enforce) duser.
  const focusMode=plainRecord(options)&&options.focus==="report"?"report":"enforce";
  const focusChecks=[];const fr=FOCUS_RULES[scope];
  if(focusMode&&fr&&Object.hasOwn(colors,fr.key)){
    const f=colors[fr.key];
    focusChecks.push(...focusContrastChecks(f,fr.backgrounds.map(resolve)),...focusContrastChecks(f,fr.textOn.map(resolve),true));
    if(focusMode==="enforce")errors.push(...focusChecks.filter(c=>!c.pass).map(c=>({code:"LOW_FOCUS_CONTRAST",foreground:c.foreground,background:c.background,usage:c.usage,required:c.required,ratio:c.ratio})));
  }
  // KAR-018 K2: 4,5 ile 7 arasi yayini engellemez, ayri uyari olarak gosterilir.
  const warnings=checks.filter(c=>c.pass&&!c.meetsTarget).map(c=>({code:"BELOW_TARGET",foreground:c.foreground,background:c.background,ratio:c.ratio}));
  const result={ok:errors.length===0,eligibleForPublish:false,errors,warnings,colors:{...colors},checks};
  if(focusMode)result.focusChecks=focusChecks;
  return result;
}

// KAR-018 K3: rol bazli tipografi adayi; gecerli aday da yayin yetkisi vermez.
const TYPOGRAPHY_FIELDS=["font_family","base_size_px","line_height","role_scale"];
function validateTypography(policy,overrides){
  const fail=(code)=>({ok:false,eligibleForPublish:false,errors:[{code}],values:null});
  const factory=policy?.typography?.factory,min=policy?.typography?.publish_blocks?.body_min_px;
  if(!plainRecord(factory)||!Number.isFinite(min))return fail("INVALID_POLICY");
  if(!plainRecord(overrides))return fail("INVALID_OVERRIDES");
  const values={font_family:factory.font_family,base_size_px:factory.base_size_px,line_height:factory.line_height,role_scale:1};
  for(const key of Reflect.ownKeys(overrides)){
    if(typeof key!=="string"||!TYPOGRAPHY_FIELDS.includes(key))return fail("FIELD_NOT_EDITABLE");
    const d=Object.getOwnPropertyDescriptor(overrides,key);
    if(!d||!Object.hasOwn(d,"value"))return fail("INVALID_OVERRIDE");
    values[key]=d.value;
  }
  if(typeof values.font_family!=="string"||!/^[A-Za-z0-9 ',-]{1,120}$/.test(values.font_family))return fail("INVALID_FONT_FAMILY");
  for(const key of ["base_size_px","line_height","role_scale"])if(typeof values[key]!=="number"||!Number.isFinite(values[key])||values[key]<=0)return fail("INVALID_NUMBER");
  const errors=values.base_size_px<min?[{code:"BELOW_MIN_FONT_SIZE",minimum:min}]:[];
  return {ok:errors.length===0,eligibleForPublish:false,errors,values};
}

function editableColorFields(){return Object.fromEntries(Object.entries(RULES).map(([scope,r])=>[scope,[...r.editable]]))}

export { validateCandidate, validateTypography, contrastRatio, editableColorFields, focusContrastChecks, CONTRAST_MINIMUM, CONTRAST_TARGET, FOCUS_NON_TEXT_MINIMUM, K7_FOCUS };
