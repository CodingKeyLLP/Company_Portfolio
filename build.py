#!/usr/bin/env python3
"""
Coding Key LLP — static site builder (Python standard library only).

    python build.py            -> builds the site into ./dist
    python build.py --zip      -> also creates ./codingkey-site.zip (upload to Hostinger)

Source layout
  src/partials/head.html     <head> contents shared by every page
  src/partials/header.html   top navigation
  src/partials/footer.html   footer
  src/pages/*.html           one file per page; starts with a front-matter comment
  src/static/                copied as-is into dist/ (css, js, images, .htaccess, contact.php ...)

Placeholders available in pages and partials
  {{title}} {{description}} {{canonical}} {{year}} {{version}}
  {{icon:NAME}}              inline SVG icon (see ICONS below)
  {{active:NAV}}             -> aria-current="page" when the page's `nav` matches NAV
"""
import datetime
import re
import shutil
import sys
import zipfile
from pathlib import Path

SITE_URL = "https://www.codingkeyllp.com"
ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"

# Lucide-style icons (ISC licence), 24x24, stroke based.
ICONS = {
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2"/>',
    "sparkles": '<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.14-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.14a.5.5 0 0 1 .96 0l1.58 6.14a2 2 0 0 0 1.44 1.44l6.14 1.58a.5.5 0 0 1 0 .96l-6.14 1.58a2 2 0 0 0-1.44 1.44l-1.58 6.14a.5.5 0 0 1-.96 0z"/><path d="M20 3v4M22 5h-4M4 17v2M5 18H3"/>',
    "code": '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
    "server": '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><path d="M6 6h.01M6 18h.01"/>',
    "graduation": '<path d="M21.42 10.92a1 1 0 0 0-.02-1.84L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.83l8.57 3.91a2 2 0 0 0 1.66 0z"/><path d="M22 10v6M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
    "arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "pin": '<path d="M20 10c0 5-5.54 10.19-7.4 11.8a1 1 0 0 1-1.2 0C9.54 20.19 4 15 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "cloud": '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "eye": '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
    "bug": '<path d="m8 2 1.88 1.88M14.12 3.88 16 2M9 7.13v-1a3 3 0 1 1 6 0v1"/><path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6M12 20v-9M6.53 9C4.6 8.8 3 7.1 3 5M6 13H2M3 21c0-2.1 1.7-3.9 3.8-4M20.97 5c0 2.1-1.6 3.8-3.5 4M22 13h-4M17.2 17c2.1.1 3.8 1.9 3.8 4"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "layers": '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65M22 12.65l-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.48 12.89 17 22l-5-3-5 3 1.52-9.11"/>',
    "rocket": '<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09zM12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z"/><path d="M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/>',
    "briefcase": '<path d="M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/><rect width="20" height="14" x="2" y="6" rx="2"/>',
    "headset": '<path d="M3 11h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5Zm0 0a9 9 0 1 1 18 0m0 0v5a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3Z"/><path d="M21 16v2a4 4 0 0 1-4 4h-5"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2zM22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "phone-app": '<rect width="14" height="20" x="5" y="2" rx="2"/><path d="M12 18h.01"/>',
    "branch": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="6" r="3"/><path d="M18 9a9 9 0 0 1-9 9M6 9v6"/>',
    "file-check": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4M9 15l2 2 4-4"/>',
    "monitor": '<rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "building": '<rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
    "message": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "key": '<path d="m15.5 7.5 2.3 2.3a1 1 0 0 0 1.4 0l2.1-2.1a1 1 0 0 0 0-1.4L19 4M21 2l-9.6 9.6"/><circle cx="7.5" cy="15.5" r="5.5"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "refresh": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    "check-circle": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "presentation": '<path d="M2 3h20M21 3v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V3M7 21l5-5 5 5"/>',
}


# ---------------------------------------------------------------------------
# Custom figures: blueprint-style line drawings. Styled by .fig rules in styles.css
# (s = ink stroke, t = hairline, acc = accent, dash/flow = dashed/animated, node = box).
# ---------------------------------------------------------------------------
def _node(x, y, w, h, title, sub, cls="node"):
    cx = x + w / 2
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{cls}"/>'
            f'<text x="{cx}" y="{y + h / 2 - 2}" class="lbl" text-anchor="middle">{title}</text>'
            f'<text x="{cx}" y="{y + h / 2 + 12}" class="sm" text-anchor="middle">{sub}</text>')


_ops_items = ["monitoring", "patching", "backup / dr", "helpdesk", "incident resp.", "audit logs"]
FIG_HERO = (
    '<svg class="fig fig-hero" viewBox="0 0 560 480" role="img" '
    'aria-label="Reference architecture diagram: clients connect through a gateway to application and AI services '
    'and encrypted data, all inside a security perimeter, with managed operations monitoring every layer.">'
    '<defs>'
    '<pattern id="fh-dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" class="dot"/></pattern>'
    '<marker id="fh-a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 8 4 0 8z" class="arrowhead"/></marker>'
    '<marker id="fh-aa" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 8 4 0 8z" class="arrowhead-acc"/></marker>'
    '</defs>'
    '<rect x=".5" y=".5" width="559" height="479" class="bg"/>'
    '<rect x=".5" y=".5" width="559" height="479" fill="url(#fh-dots)"/>'
    '<rect x=".5" y=".5" width="559" height="479" class="frame" fill="none"/>'
    # layer scale
    '<path d="M22 98V348" class="t"/><path d="M17 118h10M17 210h10M17 324h10" class="s"/>'
    '<text x="4" y="114" class="sm">L1</text><text x="4" y="206" class="sm">L2</text><text x="4" y="320" class="sm">L3</text>'
    # perimeter
    '<rect x="40" y="76" width="330" height="328" class="acc dash" fill="none"/>'
    '<text x="40" y="68" class="acc-t sm">SECURITY PERIMETER</text>'
    # nodes
    + _node(145, 14, 120, 38, "CLIENTS", "web · mobile · iot")
    + _node(135, 98, 140, 40, "GATEWAY", "auth · waf · tls 1.3", "node-acc")
    + _node(62, 186, 136, 48, "APPLICATION", "web · api · mobile")
    + _node(212, 186, 136, 48, "AI SERVICES", "models · rag · agents")
    + _node(135, 300, 140, 48, "DATA", "encrypted · backed up")
    # request path
    + '<path d="M205 52V96" class="acc flow" marker-end="url(#fh-aa)"/>'
    '<path d="M205 138V162" class="s"/><path d="M205 162H130V184" class="s" marker-end="url(#fh-a)"/><path d="M205 162H280V184" class="s" marker-end="url(#fh-a)"/>'
    '<path d="M130 234V266H205M280 234V266H205" class="s"/><path d="M205 266V298" class="s" marker-end="url(#fh-a)"/>'
    '<circle cx="205" cy="162" r="2.6" class="fill-ink"/><circle cx="205" cy="266" r="2.6" class="fill-ink"/>'
    '<path d="M198 210H212" class="t dash"/>'
    '<g class="packets">'
    '<circle r="3" class="fill-acc"><animateMotion dur="3.6s" repeatCount="indefinite" path="M205 52V162H130V266H205V300" keyTimes="0;1" calcMode="linear"/></circle>'
    '<circle r="3" class="fill-acc"><animateMotion dur="3.6s" begin="1.8s" repeatCount="indefinite" path="M205 52V162H280V266H205V300"/></circle>'
    '</g>'
    # operations column
    '<rect x="410" y="98" width="124" height="250" class="node"/>'
    '<text x="472" y="118" class="lbl" text-anchor="middle">OPERATIONS</text><path d="M410 128H534" class="t"/>'
    + "".join(f'<rect x="424" y="{146 + 30 * i}" width="6" height="6" class="s" fill="none"/>'
              f'<rect x="425.5" y="{147.5 + 30 * i}" width="3" height="3" class="fill-acc blink b{i % 3 + 1}"/>'
              f'<text x="438" y="{152 + 30 * i}">{item}</text>' for i, item in enumerate(_ops_items))
    # telemetry
    + '<path d="M275 118H408M348 210H408M275 324H408" class="t flow" marker-end="url(#fh-a)"/>'
    '<text x="318" y="112" class="sm" text-anchor="middle">telemetry</text>'
    # legend
    '<path d="M40 434H64" class="acc"/><text x="72" y="437">request path</text>'
    '<path d="M40 451H64" class="t dash"/><text x="72" y="454">telemetry</text>'
    '<rect x="40" y="463" width="24" height="9" class="node"/><text x="72" y="471">component</text>'
    # title block
    '<rect x="360" y="414" width="186" height="54" class="s" fill="none"/>'
    '<path d="M360 432H546M360 450H546M460 414V432" class="s"/>'
    '<text x="368" y="427" class="sm">FIG. 01</text><text x="468" y="427" class="sm">REV. A</text>'
    '<text x="368" y="445" class="lbl">REFERENCE ARCHITECTURE</text>'
    '<text x="368" y="463" class="sm">CODING KEY LLP · MANGALURU</text>'
    '</svg>'
)

FIG_AI = (
    '<svg class="fig fig-ai" viewBox="0 0 520 300" role="img" '
    'aria-label="Secure AI pipeline: input passes an injection filter, the model with retrieval from a knowledge base, '
    'and an output validator for PII and policy before the response, with every step written to an audit log.">'
    '<defs><marker id="fa-a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 8 4 0 8z" class="arrowhead"/></marker></defs>'
    '<rect x=".5" y=".5" width="519" height="299" class="bg frame"/>'
    '<text x="16" y="26" class="sm">FIG. 02 — SECURE AI PIPELINE</text><path d="M16 36H504" class="t"/>'
    '<rect x="107" y="94" width="316" height="100" class="acc dash" fill="none"/>'
    '<text x="107" y="88" class="acc-t sm">GUARDRAIL LAYER</text>'
    + _node(16, 120, 84, 52, "INPUT", "user · system")
    + _node(117, 120, 84, 52, "GUARD", "input filter", "node-acc")
    + _node(218, 120, 84, 52, "MODEL", "llm · ml")
    + _node(319, 120, 84, 52, "VALIDATE", "pii · policy", "node-acc")
    + _node(420, 120, 84, 52, "OUTPUT", "response")
    + '<path d="M100 146H115M201 146H216M302 146H317M403 146H418" class="s" marker-end="url(#fa-a)"/>'
    + _node(210, 222, 100, 42, "KNOWLEDGE", "retrieval · rag")
    + '<path d="M260 222V174" class="s" marker-end="url(#fa-a)"/>'
    + _node(400, 222, 104, 42, "AUDIT LOG", "every request")
    + '<path d="M361 172V243H398" class="t dash" marker-end="url(#fa-a)"/>'
    '<path d="M159 172V282H452V266" class="t dash" marker-end="url(#fa-a)"/>'
    '</svg>'
)

# Service figures: 120 x 80 line drawings
FIG_SVC = {
    "security": (
        '<path d="M8 16V8h8M104 8h8v8M112 64v8h-8M16 72H8v-8" class="t"/>'
        '<path d="M60 10 88 20v20c0 16-12 26-28 32-16-6-28-16-28-32V20Z" class="s"/>'
        '<path d="M60 21 78 27.5V40c0 10.5-7.5 17-18 21-10.5-4-18-10.5-18-21V27.5Z" class="t"/>'
        '<circle cx="60" cy="37" r="4" class="s"/><path d="M58.2 40.5 57 49h6l-1.2-8.5" class="s"/>'
        '<path d="M14 44h92" class="acc flow"/><path d="M14 40v8M106 40v8" class="acc"/>'
    ),
    "ai": (
        '<path d="M24 20 60 14M24 20 60 32M24 20 60 48M24 20 60 66M24 40 60 14M24 40 60 48M24 40 60 66'
        'M24 60 60 14M24 60 60 32M24 60 60 48M24 60 60 66M60 14 96 30M60 14 96 50M60 48 96 30M60 48 96 50'
        'M60 66 96 30M60 66 96 50M60 32 96 50" class="t"/>'
        '<path d="M24 40 60 32 96 30" class="acc"/>'
        + "".join(f'<circle cx="{x}" cy="{y}" r="3.6" class="node"/>' for x, y in
                  [(24, 20), (24, 60), (60, 14), (60, 48), (60, 66), (96, 50)])
        + '<circle cx="24" cy="40" r="3.6" class="node-acc"/><circle cx="60" cy="32" r="3.6" class="node-acc"/><circle cx="96" cy="30" r="3.6" class="node-acc"/>'
        '<path d="M108 30h6M108 50h6" class="t"/>'
    ),
    "software": (
        '<rect x="14" y="10" width="92" height="60" rx="2" class="s"/><path d="M14 21h92" class="s"/>'
        '<circle cx="21" cy="15.5" r="1.4" class="fill-ink"/><circle cx="26" cy="15.5" r="1.4" class="fill-ink"/><circle cx="31" cy="15.5" r="1.4" class="fill-ink"/>'
        '<path d="M28 34l-6 6 6 6M92 34l6 6-6 6" class="s"/>'
        '<path d="M36 32h22M42 40h36M42 48h26M36 56h16" class="t"/><path d="M42 40h36" class="acc"/>'
        '<rect x="62" y="52" width="26" height="10" class="t" fill="none"/>'
    ),
    "managed-it": (
        '<rect x="34" y="8" width="52" height="64" rx="1" class="s"/><path d="M34 24h52M34 40h52M34 56h52" class="s"/>'
        '<circle cx="41" cy="16" r="1.6" class="fill-acc"/><circle cx="41" cy="32" r="1.6" class="fill-acc"/>'
        '<circle cx="41" cy="48" r="1.6" class="fill-ink"/><circle cx="41" cy="64" r="1.6" class="fill-acc"/>'
        '<path d="M48 16h30M48 32h30M48 48h30M48 64h30" class="t"/>'
        '<path d="M4 44h10l4-10 5 20 4-10h5" class="acc"/><path d="M86 28h12v24h12" class="t dash"/>'
        '<rect x="108" y="48" width="8" height="8" class="s" fill="none"/>'
    ),
    "training": (
        '<path d="M10 70h100" class="t"/><path d="M14 66H40V50H66V34H92V18H108" class="s"/>'
        '<path d="M14 66 92 18" class="acc dash"/>'
        '<circle cx="40" cy="50" r="3" class="node"/><circle cx="66" cy="34" r="3" class="node"/><circle cx="92" cy="18" r="3" class="node-acc"/>'
        '<path d="M100 18V5l9 3.5-9 3.5" class="s"/>'
        '<text x="22" y="62" class="sm">01</text><text x="48" y="46" class="sm">02</text><text x="74" y="30" class="sm">03</text>'
    ),
}


def fig(name: str) -> str:
    if name == "hero":
        return FIG_HERO
    if name == "ai-pipeline":
        return FIG_AI
    body = FIG_SVC.get(name)
    if body is None:
        raise SystemExit(f"Unknown figure: {name}")
    return f'<svg class="fig fig-svc" viewBox="0 0 120 80" aria-hidden="true">{body}</svg>'


def icon(name: str) -> str:
    body = ICONS.get(name)
    if body is None:
        raise SystemExit(f"Unknown icon: {name}")
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>')


FRONT = re.compile(r"^\s*<!--\s*---(.*?)---\s*-->\s*", re.S)


def parse_page(text: str):
    m = FRONT.match(text)
    if not m:
        raise SystemExit("Page is missing its front-matter comment")
    meta = {}
    for line in m.group(1).strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def render(tpl: str, meta: dict, version: str) -> str:
    nav = meta.get("nav", "")
    out = tpl
    out = re.sub(r"\{\{icon:([a-z0-9-]+)\}\}", lambda m: icon(m.group(1)), out)
    out = re.sub(r"\{\{fig:([a-z0-9-]+)\}\}", lambda m: fig(m.group(1)), out)
    out = re.sub(r"\{\{active:([a-z0-9-]+)\}\}",
                 lambda m: ' aria-current="page"' if m.group(1) == nav else "", out)
    path = meta.get("path", "/")
    repl = {
        "title": meta["title"],
        "description": meta["description"],
        "canonical": SITE_URL + path,
        "year": str(datetime.date.today().year),
        "version": version,
        "robots": meta.get("robots", "index, follow"),
        "base": f'<base href="{meta["base"]}">' if meta.get("base") else "",
    }
    for k, v in repl.items():
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[^}]+\}\}", out)
    if left:
        raise SystemExit(f"Unresolved placeholders: {sorted(set(left))}")
    return out


def main():
    version = datetime.datetime.now().strftime("%Y%m%d%H%M")
    head = (SRC / "partials/head.html").read_text(encoding="utf-8")
    header = (SRC / "partials/header.html").read_text(encoding="utf-8")
    footer = (SRC / "partials/footer.html").read_text(encoding="utf-8")

    # Empty dist/ (but keep the folder itself, so a running preview server isn't disturbed)
    DIST.mkdir(exist_ok=True)
    for child in DIST.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    shutil.copytree(SRC / "static", DIST, dirs_exist_ok=True)

    sitemap = []
    for page in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse_page(page.read_text(encoding="utf-8"))
        html = (
            "<!doctype html>\n<html lang=\"en\" class=\"no-js\">\n<head>\n" + head + "</head>\n"
            f"<body class=\"{meta.get('body_class', '')}\">\n"
            "<a class=\"skip-link\" href=\"#main\">Skip to content</a>\n"
            + header + "<main id=\"main\">\n" + body + "</main>\n" + footer + "</body>\n</html>\n"
        )
        (DIST / page.name).write_text(render(html, meta, version), encoding="utf-8")
        if meta.get("sitemap", "yes") != "no":
            sitemap.append((meta.get("path", "/"), meta.get("priority", "0.7")))
        print("built", page.name)

    today = datetime.date.today().isoformat()
    urls = "".join(
        f"  <url><loc>{SITE_URL}{p}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>\n"
        for p, pr in sitemap)
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
        encoding="utf-8")

    if "--zip" in sys.argv:
        zpath = ROOT / "codingkey-site.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for f in DIST.rglob("*"):
                if f.is_file():
                    z.write(f, f.relative_to(DIST).as_posix())
        print("zipped", zpath.name)
    print("done ->", DIST)


if __name__ == "__main__":
    main()
