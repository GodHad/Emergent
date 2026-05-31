{
  "brand": {
    "name": "dayna 🖤 rachel",
    "attributes": [
      "private",
      "intimate",
      "minimalistic",
      "chat-log aesthetic",
      "soft neon dreamlike",
      "high-contrast readable (black text on translucent white bubbles)"
    ],
    "non_negotiables": {
      "title_text": "dayna 🖤 rachel",
      "title_case": "all lowercase",
      "font_family": "Verdana, Geneva, Tahoma, sans-serif",
      "text_color": "#000000",
      "title_size": "40pt",
      "chat_text_size": "21pt",
      "bubble_bg": "rgba(255,255,255,0.50)",
      "bubble_divider": "rgba(0,0,0,0.25)",
      "background": "soft neon rainbow gradient",
      "effects": [
        "black sparkle rain overlay",
        "black cursor",
        "cursor sparkle trail",
        "newest contiguous run glow halo matching background gradient"
      ]
    }
  },

  "design_tokens": {
    "css_custom_properties": {
      ":root": {
        "--font-sans": "Verdana, Geneva, Tahoma, sans-serif",
        "--text": "#000000",

        "--bg-1": "#FFD6E7",
        "--bg-2": "#E7D7FF",
        "--bg-3": "#CFE8FF",
        "--bg-4": "#CFF7E8",
        "--bg-5": "#FFE7C7",

        "--bg-gradient": "radial-gradient(1200px 800px at 15% 10%, rgba(255,214,231,0.95) 0%, rgba(255,214,231,0.35) 45%, rgba(255,214,231,0) 70%), radial-gradient(1000px 700px at 85% 20%, rgba(231,215,255,0.95) 0%, rgba(231,215,255,0.35) 45%, rgba(231,215,255,0) 70%), radial-gradient(1100px 800px at 30% 85%, rgba(207,232,255,0.95) 0%, rgba(207,232,255,0.35) 45%, rgba(207,232,255,0) 70%), radial-gradient(900px 700px at 80% 80%, rgba(207,247,232,0.95) 0%, rgba(207,247,232,0.35) 45%, rgba(207,247,232,0) 70%), linear-gradient(135deg, #FFD6E7 0%, #E7D7FF 22%, #CFE8FF 48%, #CFF7E8 72%, #FFE7C7 100%)",

        "--bubble-bg": "rgba(255,255,255,0.50)",
        "--composer-bg": "rgba(255,255,255,0.50)",
        "--divider": "rgba(0,0,0,0.25)",

        "--shadow-soft": "0 10px 30px rgba(0,0,0,0.10)",
        "--shadow-bubble": "0 8px 22px rgba(0,0,0,0.10)",

        "--radius-bubble": "22px",
        "--radius-pill": "999px",

        "--gap-feed": "14px",
        "--pad-bubble-x": "16px",
        "--pad-bubble-y": "12px",

        "--composer-height": "72px",
        "--composer-max": "980px",

        "--sparkle": "rgba(0,0,0,0.85)",
        "--sparkle-dim": "rgba(0,0,0,0.35)",

        "--glow-gradient": "linear-gradient(135deg, #FFD6E7 0%, #E7D7FF 22%, #CFE8FF 48%, #CFF7E8 72%, #FFE7C7 100%)",
        "--glow-size": "10px",
        "--glow-alpha": "0.85"
      }
    },

    "tailwind_notes": {
      "font": "Use Tailwind arbitrary font family: font-[Verdana] OR set body font in index.css to Verdana.",
      "text": "All text must be black: text-black.",
      "bubble_bg": "bg-white/50",
      "divider": "border-black/25",
      "avoid": [
        "Do not use purple/pink saturated gradients (restricted).",
        "Do not use transition: all."
      ]
    }
  },

  "layout": {
    "page_structure": {
      "single_page": true,
      "regions": [
        "Full-viewport gradient background",
        "Sparkle rain canvas overlay (pointer-events none)",
        "Chat header/title",
        "Scrollable feed (oldest top, newest bottom)",
        "Sticky composer at bottom",
        "Cursor trail overlay (pointer-events none)"
      ]
    },

    "grid_and_width": {
      "container": {
        "max_width": "980px",
        "padding_x": "16px (mobile), 24px (>=sm)",
        "padding_top": "18px",
        "padding_bottom": "calc(var(--composer-height) + 18px)"
      },
      "feed": {
        "gap": "var(--gap-feed)",
        "scroll_behavior": "smooth",
        "auto_scroll": "on new post, scroll to bottom unless user scrolled up"
      }
    },

    "typography": {
      "global": {
        "font_family": "Verdana",
        "color": "#000",
        "smoothing": "antialiased"
      },
      "title": {
        "text": "dayna 🖤 rachel",
        "size": "40pt",
        "tracking": "-0.02em",
        "line_height": "1.05",
        "alignment": "left",
        "spacing": "margin-bottom: 14px"
      },
      "bubble_text": {
        "size": "21pt",
        "line_height": "1.25",
        "weight": "400",
        "wrap": "break-words"
      },
      "meta": {
        "timestamp_optional": "12–13px (if you add it later)",
        "opacity": "0.65"
      }
    }
  },

  "components": {
    "component_path": {
      "scroll_area": "/app/frontend/src/components/ui/scroll-area.jsx",
      "button": "/app/frontend/src/components/ui/button.jsx",
      "textarea": "/app/frontend/src/components/ui/textarea.jsx",
      "input": "/app/frontend/src/components/ui/input.jsx",
      "separator": "/app/frontend/src/components/ui/separator.jsx",
      "dialog": "/app/frontend/src/components/ui/dialog.jsx",
      "sonner_toast": "/app/frontend/src/components/ui/sonner.jsx"
    },

    "chat_bubble": {
      "structure": {
        "wrapper": "li",
        "bubble": "article",
        "content_blocks": [
          "original text (EN or RU)",
          "divider line",
          "translation text (RU or EN)",
          "attachments (optional)",
          "audio player (optional)"
        ]
      },
      "sizing": {
        "max_width": "min(78%, 640px)",
        "min_width": "120px",
        "padding": "var(--pad-bubble-y) var(--pad-bubble-x)",
        "stack_gap": "10px"
      },
      "alignment": {
        "mine": "justify-end; bubble on right",
        "theirs": "justify-start; bubble on left",
        "rule": "Mine bubbles have tail on right; Theirs tail on left"
      },
      "shape": {
        "radius": "var(--radius-bubble)",
        "tail": {
          "implementation": "pseudo-element ::after as a small rotated rounded square clipped to look like a tail",
          "size": "12px",
          "offset": "6px from bottom"
        }
      },
      "surface": {
        "background": "var(--bubble-bg)",
        "backdrop_blur": "backdrop-filter: blur(10px)",
        "border": "1px solid rgba(255,255,255,0.35)",
        "shadow": "var(--shadow-bubble)"
      },
      "divider": {
        "style": "height: 1px; background: var(--divider)",
        "opacity": "0.25",
        "margin": "8px 0"
      }
    },

    "newest_run_glow": {
      "definition": "The newest contiguous run of posts from the same author (starting at the newest post and walking upward until author changes) gets glow.",
      "css_approach": {
        "method": "Use a pseudo-element overlay with gradient border + blur halo",
        "notes": [
          "Glow must match background gradient exactly (use --glow-gradient).",
          "Keep glow subtle; do not flood the viewport with gradients (halo is allowed as accent)."
        ]
      },
      "exact_css": "/* Apply to bubble element when isGlowing=true */\n.bubble--glow{ position:relative; }\n.bubble--glow::before{ content:\"\"; position:absolute; inset:-2px; border-radius:calc(var(--radius-bubble) + 2px); padding:2px; background:var(--glow-gradient); -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude; filter: blur(0.2px); opacity:0.95; }\n.bubble--glow::after{ content:\"\"; position:absolute; inset:-10px; border-radius:calc(var(--radius-bubble) + 10px); background:var(--glow-gradient); filter: blur(var(--glow-size)); opacity:0.35; z-index:-1; animation: glowPulse 2.8s ease-in-out infinite; }\n@keyframes glowPulse{ 0%,100%{ opacity:0.28; transform:scale(0.995);} 50%{ opacity:0.42; transform:scale(1.01);} }",
      "motion": {
        "pulse": "2.8s ease-in-out infinite",
        "reduced_motion": "disable animation when prefers-reduced-motion"
      }
    },

    "composer": {
      "position": "sticky bottom:0",
      "height": "var(--composer-height)",
      "surface": {
        "background": "var(--composer-bg)",
        "blur": "backdrop-filter: blur(12px)",
        "border_top": "1px solid rgba(0,0,0,0.10)",
        "shadow": "0 -10px 30px rgba(0,0,0,0.10)"
      },
      "layout": {
        "grid": "[buttons][input][send]",
        "gap": "10px",
        "padding": "10px 12px",
        "max_width": "var(--composer-max)",
        "centering": "align within page container but do NOT center text globally"
      },
      "buttons": {
        "utility_buttons": {
          "count": 3,
          "shape": "circle",
          "size": "40px",
          "bg": "#000",
          "icon": "soft neon rainbow gradient fill",
          "icon_size": "18–20px",
          "states": {
            "hover": "slight scale 1.03 + subtle shadow",
            "active": "scale 0.97",
            "focus": "2px outline black/60"
          },
          "exact_css": ".iconBtn{ width:40px; height:40px; border-radius:999px; background:#000; display:grid; place-items:center; box-shadow:0 8px 18px rgba(0,0,0,0.18); }\n.iconBtn:hover{ transform:scale(1.03); transition: transform 160ms ease, box-shadow 160ms ease; box-shadow:0 10px 22px rgba(0,0,0,0.22);}\n.iconBtn:active{ transform:scale(0.97); }\n.iconBtn:focus-visible{ outline:2px solid rgba(0,0,0,0.6); outline-offset:3px; }"
        },
        "send_button": {
          "shape": "circle bubble",
          "size": "44px",
          "bg": "rgba(255,255,255,0.50)",
          "content": "🖤",
          "text_color": "#000",
          "states": {
            "hover": "slight lift",
            "active": "press scale",
            "disabled": "opacity 0.45"
          },
          "exact_css": ".sendBtn{ width:44px; height:44px; border-radius:999px; background:rgba(255,255,255,0.5); backdrop-filter: blur(10px); border:1px solid rgba(255,255,255,0.35); box-shadow:0 10px 22px rgba(0,0,0,0.12); }\n.sendBtn:hover{ transform:translateY(-1px); transition: transform 160ms ease, box-shadow 160ms ease; box-shadow:0 12px 26px rgba(0,0,0,0.16);}\n.sendBtn:active{ transform:translateY(0) scale(0.97);}"
        }
      },
      "input": {
        "type": "Textarea (single-line feel; auto-grow up to 4 lines)",
        "bg": "rgba(255,255,255,0.50)",
        "radius": "999px",
        "padding": "12px 14px",
        "font": "Verdana 21pt",
        "placeholder": "black/45",
        "exact_css": ".composerInput{ width:100%; border-radius:999px; background:rgba(255,255,255,0.5); border:1px solid rgba(0,0,0,0.10); padding:12px 14px; font-family:var(--font-sans); font-size:21pt; color:#000; }\n.composerInput::placeholder{ color:rgba(0,0,0,0.45);}\n.composerInput:focus{ outline:none;}\n.composerInput:focus-visible{ box-shadow:0 0 0 3px rgba(0,0,0,0.18);}"
      },
      "testids": {
        "paperclip": "composer-attach-button",
        "mic": "composer-dictation-button",
        "audio": "composer-audio-record-button",
        "text": "composer-text-input",
        "send": "composer-send-button"
      }
    },

    "attachment_preview_strip": {
      "position": "above composer, inside sticky region",
      "layout": "horizontal scroll strip",
      "item": {
        "size": "56px square thumbnails (image/video)",
        "radius": "14px",
        "bg": "rgba(255,255,255,0.50)",
        "remove_button": "small black circle with gradient X icon"
      },
      "testids": {
        "strip": "composer-attachment-preview-strip",
        "item": "composer-attachment-preview-item",
        "remove": "composer-attachment-remove-button"
      }
    },

    "image_video_post": {
      "inside_bubble": {
        "media": "full-width within bubble, radius 16px",
        "caption": "original + divider + translation below media OR above media (choose consistent)"
      },
      "lightbox": {
        "component": "shadcn Dialog",
        "behavior": "tap/click media to open; ESC to close",
        "testids": {
          "open": "post-media-open-button",
          "dialog": "post-media-dialog"
        }
      }
    },

    "audio_post": {
      "layout": {
        "row": "[play button][waveform][duration]",
        "below": "synced transcription line(s) + translation line(s)",
        "spacing": "10px"
      },
      "play_button": {
        "size": "40px",
        "bg": "#000",
        "icon": "neon gradient triangle",
        "testid": "audio-play-button"
      },
      "waveform": {
        "style": "soft neon rainbow strokes on transparent",
        "height": "18px",
        "width_rule": "proportional to duration; clamp to bubble width",
        "implementation": "Canvas or SVG bars; compute bar count = clamp(durationSeconds*3, 18, 72)",
        "testid": "audio-waveform"
      },
      "duration": {
        "font": "Verdana",
        "size": "14px",
        "color": "rgba(0,0,0,0.75)",
        "testid": "audio-duration"
      },
      "synced_words": {
        "behavior": "On play, reveal words as they sound; highlight current word with underline",
        "original_line": "Verdana 16–18px black",
        "translation_line": "Verdana 14–16px black/75",
        "divider": "optional 1px black/25 between original and translation blocks",
        "testids": {
          "container": "audio-transcript",
          "word": "audio-transcript-word"
        }
      }
    }
  },

  "effects": {
    "sparkle_rain": {
      "implementation": "Single full-screen canvas fixed at top-left; pointer-events:none; z-index above background but below UI content.",
      "particle_spec": {
        "count": "90 (mobile) / 140 (desktop)",
        "size_px": "1.2–2.6",
        "shape": "diamond/star-ish (4-point) OR tiny square rotated 45deg",
        "color": "rgba(0,0,0,0.85) with occasional rgba(0,0,0,0.35)",
        "fall_speed": "0.6–1.6 px/frame (scaled by devicePixelRatio)",
        "drift": "-0.25..0.25 px/frame",
        "twinkle": "opacity oscillation 0.25–0.9 with random phase",
        "blur": "0–0.6px",
        "spawn": "random x at y=-10..-200; recycle when y>h+20"
      },
      "performance": {
        "fps_target": "60",
        "notes": [
          "Use requestAnimationFrame.",
          "Use DPR scaling.",
          "Pause animation when tab hidden.",
          "Respect prefers-reduced-motion (disable or reduce count to 30)."
        ]
      },
      "testid": "sparkle-rain-canvas"
    },

    "cursor_and_trail": {
      "cursor": {
        "css": "body{ cursor: none; }",
        "custom_element": "A small black dot (6px) with subtle shadow",
        "testid": "custom-cursor"
      },
      "trail": {
        "implementation": "Second overlay canvas OR DOM particles in a fixed layer; emit 2–4 particles per pointermove; fade out 220–420ms",
        "particle": {
          "size_px": "1–2.2",
          "color": "rgba(0,0,0,0.85)",
          "spread": "random +/- 10px",
          "gravity": "0.02",
          "fade": "ease-out",
          "blend": "normal (no bright glow)"
        },
        "notes": [
          "On touch devices: disable cursor and trail; keep sparkle rain only.",
          "Respect prefers-reduced-motion: disable trail."
        ]
      }
    }
  },

  "micro_interactions": {
    "principles": [
      "Minimal motion, but always alive: tiny scale/translate feedback.",
      "No universal transitions; only on interactive elements.",
      "Keep gradients as accents only (halo + icons)."
    ],
    "interactions": {
      "bubble_hover": {
        "desktop_only": true,
        "effect": "slight lift + shadow deepen",
        "css": ".bubble:hover{ transform: translateY(-1px); transition: transform 160ms ease, box-shadow 160ms ease; box-shadow:0 10px 26px rgba(0,0,0,0.14);}"
      },
      "send": {
        "effect": "press scale + tiny sparkle burst near button (reuse cursor trail emitter)",
        "testid": "composer-send-button"
      },
      "recording_state": {
        "audio_button": "pulsing ring (black/25) around the black button",
        "css": "@keyframes recPulse{0%,100%{box-shadow:0 0 0 0 rgba(0,0,0,0.18);}50%{box-shadow:0 0 0 10px rgba(0,0,0,0);} }",
        "testid": "composer-audio-record-button"
      },
      "new_post_entrance": {
        "effect": "fade-up 8px over 220ms",
        "css": ".postEnter{ animation: postIn 220ms ease-out both; } @keyframes postIn{ from{ opacity:0; transform:translateY(8px);} to{ opacity:1; transform:translateY(0);} }"
      }
    }
  },

  "mobile_first": {
    "breakpoints": {
      "mobile": "default",
      "sm": "640px",
      "md": "768px"
    },
    "rules": [
      "Bubble max-width on mobile: 86% (so it feels like chat).",
      "Composer height can grow with multiline input; keep sticky.",
      "Disable custom cursor + trail on touch devices.",
      "Attachment preview strip becomes horizontally scrollable with snap.",
      "Keep title visible but compact; allow it to scroll away if needed (no fixed header)."
    ]
  },

  "implementation_notes": {
    "files_to_touch": [
      "/app/frontend/src/index.css (set Verdana, background gradient, base tokens)",
      "/app/frontend/src/App.css (remove default CRA header styles; add app-specific classes)",
      "Create: /app/frontend/src/components/SparkleRainCanvas.js",
      "Create: /app/frontend/src/components/CursorTrail.js",
      "Create: /app/frontend/src/components/ChatBubble.js",
      "Create: /app/frontend/src/components/ComposerBar.js",
      "Create: /app/frontend/src/components/AttachmentStrip.js",
      "Create: /app/frontend/src/components/AudioPost.js"
    ],
    "js_only": "Project uses .js/.jsx; do not write .tsx guidance.",
    "icons": {
      "rule": "Do NOT use emoji icons except the send heart emoji 🖤 (explicit requirement).",
      "library": "lucide-react (already common in shadcn setups) OR FontAwesome CDN; render icons as SVG and apply gradient fill via <defs>."
    },
    "gradient_icon_svg_pattern": "<svg ...><defs><linearGradient id=\"g\" gradientTransform=\"rotate(135)\"><stop offset=\"0%\" stop-color=\"#FFD6E7\"/><stop offset=\"22%\" stop-color=\"#E7D7FF\"/><stop offset=\"48%\" stop-color=\"#CFE8FF\"/><stop offset=\"72%\" stop-color=\"#CFF7E8\"/><stop offset=\"100%\" stop-color=\"#FFE7C7\"/></linearGradient></defs><path fill=\"url(#g)\" ... /></svg>",
    "testid_policy": "Every button/input/media open action/audio control must include data-testid in kebab-case."
  },

  "image_urls": {
    "background": {
      "category": "none",
      "description": "No external images required; background is CSS gradient per spec.",
      "urls": []
    },
    "decorative": {
      "category": "none",
      "description": "Sparkles are procedural canvas particles; no images.",
      "urls": []
    }
  },

  "instructions_to_main_agent": [
    "Replace default CRA App.css header styles; do not center the app container.",
    "Set body font to Verdana and all text to black globally.",
    "Implement the soft neon rainbow gradient exactly using --bg-gradient; apply to body background.",
    "Implement sparkle rain as a fixed canvas overlay with the particle spec; keep pointer-events none.",
    "Implement custom cursor + sparkle trail; disable on touch and prefers-reduced-motion.",
    "Build chat feed as a scrollable list with newest at bottom; align mine right, others left.",
    "Chat bubbles: translucent white 50% with blur; include divider line black/25 between original and translation.",
    "Compute newest contiguous run glow and apply bubble--glow class; use the provided gradient halo CSS.",
    "Composer: sticky bottom, translucent white 50%; left 3 black circular buttons with gradient SVG icons; right send bubble with 🖤.",
    "Attachment previews appear above composer input before sending.",
    "Audio posts: black play button with gradient icon; gradient waveform; duration label; synced transcript + translation below.",
    "Add data-testid to all interactive and key informational elements per mapping above."
  ]
}

<General UI UX Design Guidelines>  
    - You must **not** apply universal transition. Eg: `transition: all`. This results in breaking transforms. Always add transitions for specific interactive elements like button, input excluding transforms
    - You must **not** center align the app container, ie do not add `.App { text-align: center; }` in the css file. This disrupts the human natural reading flow of text
   - NEVER: use AI assistant Emoji characters like`🤖🧠💭💡🔮🎯📚🎭🎬🎪🎉🎊🎁🎀🎂🍰🎈🎨🎰💰💵💳🏦💎🪙💸🤑📊📈📉💹🔢🏆🥇 etc for icons. Always use **FontAwesome cdn** or **lucid-react** library already installed in the package.json

 **GRADIENT RESTRICTION RULE**
NEVER use dark/saturated gradient combos (e.g., purple/pink) on any UI element.  Prohibited gradients: blue-500 to purple 600, purple 500 to pink-500, green-500 to blue-500, red to pink etc
NEVER use dark gradients for logo, testimonial, footer etc
NEVER let gradients cover more than 20% of the viewport.
NEVER apply gradients to text-heavy content or reading areas.
NEVER use gradients on small UI elements (<100px width).
NEVER stack multiple gradient layers in the same viewport.

**ENFORCEMENT RULE:**
    • Id gradient area exceeds 20% of viewport OR affects readability, **THEN** use solid colors

**How and where to use:**
   • Section backgrounds (not content backgrounds)
   • Hero section header content. Eg: dark to light to dark color
   • Decorative overlays and accent elements only
   • Hero section with 2-3 mild color
   • Gradients creation can be done for any angle say horizontal, vertical or diagonal

- For AI chat, voice application, **do not use purple color. Use color like light green, ocean blue, peach orange etc**

</Font Guidelines>

- Every interaction needs micro-animations - hover states, transitions, parallax effects, and entrance animations. Static = dead. 
   
- Use 2-3x more spacing than feels comfortable. Cramped designs look cheap.

- Subtle grain textures, noise overlays, custom cursors, selection states, and loading animations: separates good from extraordinary.
   
- Before generating UI, infer the visual style from the problem statement (palette, contrast, mood, motion) and immediately instantiate it by setting global design tokens (primary, secondary/accent, background, foreground, ring, state colors), rather than relying on any library defaults. Don't make the background dark as a default step, always understand problem first and define colors accordingly
    Eg: - if it implies playful/energetic, choose a colorful scheme
           - if it implies monochrome/minimal, choose a black–white/neutral scheme

**Component Reuse:**
	- Prioritize using pre-existing components from src/components/ui when applicable
	- Create new components that match the style and conventions of existing components when needed
	- Examine existing components to understand the project's component patterns before creating new ones

**IMPORTANT**: Do not use HTML based component like dropdown, calendar, toast etc. You **MUST** always use `/app/frontend/src/components/ui/ ` only as a primary components as these are modern and stylish component

**Best Practices:**
	- Use Shadcn/UI as the primary component library for consistency and accessibility
	- Import path: ./components/[component-name]

**Export Conventions:**
	- Components MUST use named exports (export const ComponentName = ...)
	- Pages MUST use default exports (export default function PageName() {...})

**Toasts:**
  - Use `sonner` for toasts"
  - Sonner component are located in `/app/src/components/ui/sonner.tsx`

Use 2–4 color gradients, subtle textures/noise overlays, or CSS-based noise to avoid flat visuals.
</General UI UX Design Guidelines>
