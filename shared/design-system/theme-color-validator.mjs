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

function plainRecord(v){if(v===null||typeof v!=="object"||Array.isArray(v))return false;const p=Object.getPrototypeOf(v);return p===Object.prototype||p===null}

function opaqueHex(v,short=false){if(typeof v!=="string")return null;if(/^#[0-9a-f]{6}$/i.test(v))return v.toLowerCase();if(short&&/^#[0-9a-f]{3}$/i.test(v))return "#"+[...v.slice(1)].map(x=>x.repeat(2)).join("").toLowerCase();return null}

function luminance(v){const h=opaqueHex(v,true);if(!h)throw new TypeError("INVALID_RGB");const channels=[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4);return channels[0]*0.2126+channels[1]*0.7152+channels[2]*0.0722}

function contrastRatio(fg,bg){const a=luminance(fg),b=luminance(bg);return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05)}

function validateCandidate(factory,scope,overrides){
  const fail=(code)=>({ok:false,eligibleForPublish:false,errors:[{code}],colors:null,checks:[]});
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
    return {foreground,background,ratio:Number(ratio.toFixed(4)),pass:ratio>=4.5};
  });
  const errors=checks.filter(c=>!c.pass).map(c=>({code:"LOW_CONTRAST",foreground:c.foreground,background:c.background}));
  return {ok:errors.length===0,eligibleForPublish:false,errors,colors:{...colors},checks};
}

function editableColorFields(){return Object.fromEntries(Object.entries(RULES).map(([scope,r])=>[scope,[...r.editable]]))}

export { validateCandidate, contrastRatio, editableColorFields };
