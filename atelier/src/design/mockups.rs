use std::fs;
use std::path::Path;

use crate::models::{GeneratedAsset, ProductBrief, ProductType};

fn esc(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
}

pub fn render_studio_mockups(
    brief: &ProductBrief,
    mockups_dir: &Path,
    bundle_slug: &str,
) -> Result<Vec<GeneratedAsset>, String> {
    let slides: Vec<(String, String)> = vec![
        (
            format!("{}-01-hero-mockup.svg", brief.slug),
            render_hero_mockup(brief),
        ),
        (
            format!("{}-02-formats-guide.svg", brief.slug),
            render_formats_slide(brief),
        ),
        (
            format!("{}-03-how-it-works.svg", brief.slug),
            render_how_it_works_slide(brief),
        ),
    ];

    let mut assets = Vec::new();
    for (filename, svg) in slides {
        let path = mockups_dir.join(&filename);
        fs::write(&path, svg.as_bytes()).map_err(|e| format!("Write mockup {filename}: {e}"))?;
        assets.push(GeneratedAsset {
            name: filename.clone(),
            kind: "mockup".into(),
            mime_type: "image/svg+xml".into(),
            relative_path: format!("{bundle_slug}/mockups/{filename}"),
            bytes: svg.len() as u64,
        });
    }
    Ok(assets)
}

fn render_hero_mockup(brief: &ProductBrief) -> String {
    match brief.product_type {
        ProductType::WallArt => render_gallery_frame_mockup(brief),
        ProductType::Spreadsheet => render_spreadsheet_desk_mockup(brief),
        ProductType::CanvaTemplate => render_signage_card_mockup(brief),
        ProductType::PrintablePlanner => render_linen_flatlay_mockup(brief),
    }
}

/// Editorial Scandinavian linen flatlay mockup with layered US Letter & A4 sheets.
fn render_linen_flatlay_mockup(brief: &ProductBrief) -> String {
    let p = brief.palette.colors();
    let title = esc(&brief.title_concept);
    let edition = esc(&brief.edition_code);

    format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
  <defs>
    <filter id="paperShadow" x="-12%" y="-12%" width="130%" height="130%">
      <feDropShadow dx="0" dy="22" stdDeviation="24" flood-color="#1E1B16" flood-opacity="0.14"/>
    </filter>
    <filter id="softShadow" x="-10%" y="-10%" width="125%" height="125%">
      <feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#1E1B16" flood-opacity="0.09"/>
    </filter>
    <linearGradient id="deskGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#EAE3D6"/>
      <stop offset="100%" stop-color="#DCD3C3"/>
    </linearGradient>
  </defs>

  <!-- Architectural warm stone desk backdrop -->
  <rect width="1600" height="1200" fill="url(#deskGrad)"/>
  <line x1="0" y1="1040" x2="1600" y2="1040" stroke="#CEC4B2" stroke-width="1"/>

  <!-- Left Editorial Spec Column -->
  <g transform="translate(88, 128)">
    <text x="0" y="0" font-family="Georgia, 'Times New Roman', serif" font-size="18" letter-spacing="4" fill="{accent}">{edition}  /  INSTANT DOWNLOAD</text>
    <line x1="0" y1="24" x2="72" y2="24" stroke="{accent}" stroke-width="2"/>
    <text x="0" y="96" font-family="Georgia, 'Times New Roman', serif" font-size="50" fill="{ink}">Minimalist</text>
    <text x="0" y="156" font-family="Georgia, 'Times New Roman', serif" font-size="50" fill="{ink}">Print Edition</text>
    <text x="0" y="218" font-family="'Helvetica Neue', Arial, sans-serif" font-size="22" fill="{muted}">{title}</text>

    <g transform="translate(0, 290)" font-family="'Helvetica Neue', Arial, sans-serif" font-size="18" fill="{ink}">
      <rect x="0" y="0" width="380" height="1" fill="{rule}"/>
      <text x="0" y="40" font-weight="600" letter-spacing="1.5" font-size="13" fill="{accent}">FORMATS INCLUDED</text>
      <text x="0" y="74">US Letter (8.5 × 11 in) Vector PDF</text>
      <text x="0" y="106">ISO A4 (210 × 297 mm) Vector PDF</text>
      <text x="0" y="138">Daily Focus + Weekly Reset Sheets</text>
      <rect x="0" y="168" width="380" height="1" fill="{rule}"/>
    </g>

    <!-- Studio edition seal -->
    <g transform="translate(0, 520)">
      <rect x="0" y="0" width="236" height="46" rx="2" fill="{ink}"/>
      <text x="118" y="29" text-anchor="middle" font-family="'Helvetica Neue', Arial, sans-serif" font-size="13" letter-spacing="2.4" fill="#FFFFFF">PRINT-READY VECTOR PDF</text>
    </g>
  </g>

  <!-- Secondary Sheet (Weekly Overview, tilted slightly underneath) -->
  <g transform="translate(910, 175) rotate(5)" filter="url(#softShadow)">
    <rect x="0" y="0" width="520" height="690" fill="{paper}" stroke="{rule}" stroke-width="1"/>
    <rect x="0" y="0" width="520" height="72" fill="#FFFFFF"/>
    <text x="34" y="44" font-family="Georgia, serif" font-size="22" fill="{ink}">Weekly Overview</text>
    <line x1="34" y1="72" x2="486" y2="72" stroke="{accent}" stroke-width="1.5"/>
    <rect x="34" y="96" width="214" height="122" fill="#FFFFFF" stroke="{rule}"/>
    <rect x="272" y="96" width="214" height="122" fill="#FFFFFF" stroke="{rule}"/>
    <rect x="34" y="236" width="214" height="122" fill="#FFFFFF" stroke="{rule}"/>
    <rect x="272" y="236" width="214" height="122" fill="#FFFFFF" stroke="{rule}"/>
    <rect x="34" y="376" width="214" height="122" fill="#FFFFFF" stroke="{rule}"/>
    <rect x="272" y="376" width="214" height="122" fill="#FFFFFF" stroke="{rule}"/>
    <text x="48" y="122" font-family="Arial, sans-serif" font-size="10" letter-spacing="1.5" fill="{accent}">MONDAY</text>
    <text x="286" y="122" font-family="Arial, sans-serif" font-size="10" letter-spacing="1.5" fill="{accent}">TUESDAY</text>
    <text x="48" y="262" font-family="Arial, sans-serif" font-size="10" letter-spacing="1.5" fill="{accent}">WEDNESDAY</text>
    <text x="286" y="262" font-family="Arial, sans-serif" font-size="10" letter-spacing="1.5" fill="{accent}">THURSDAY</text>
  </g>

  <!-- Primary Hero Sheet (Daily Focus Sheet) -->
  <g transform="translate(565, 118)" filter="url(#paperShadow)">
    <rect x="0" y="0" width="590" height="780" fill="#FFFFFF"/>
    <rect x="0" y="0" width="590" height="106" fill="{paper}"/>
    <text x="42" y="40" font-family="Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="2" fill="{accent}">{edition}  /  DAILY FOCUS SHEET</text>
    <text x="42" y="76" font-family="Georgia, serif" font-size="25" fill="{ink}">{title}</text>
    <line x1="42" y1="106" x2="548" y2="106" stroke="{accent}" stroke-width="1.5"/>

    <!-- Brass paper clip accent -->
    <rect x="268" y="-14" width="54" height="28" rx="3" fill="#B5925B"/>
    <rect x="276" y="-8" width="38" height="16" rx="2" fill="#C9A872"/>

    <!-- Left time-block column -->
    <text x="42" y="142" font-family="Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="1.5" fill="{accent}">01  TIME BLOCKS</text>
    <g stroke="{rule}" stroke-width="1">
      <line x1="88" y1="176" x2="278" y2="176"/><line x1="88" y1="214" x2="278" y2="214"/>
      <line x1="88" y1="252" x2="278" y2="252"/><line x1="88" y1="290" x2="278" y2="290"/>
      <line x1="88" y1="328" x2="278" y2="328"/><line x1="88" y1="366" x2="278" y2="366"/>
      <line x1="88" y1="404" x2="278" y2="404"/><line x1="88" y1="442" x2="278" y2="442"/>
      <line x1="88" y1="480" x2="278" y2="480"/><line x1="88" y1="518" x2="278" y2="518"/>
      <line x1="88" y1="556" x2="278" y2="556"/><line x1="88" y1="594" x2="278" y2="594"/>
      <line x1="88" y1="632" x2="278" y2="632"/><line x1="88" y1="670" x2="278" y2="670"/>
    </g>
    <g font-family="monospace" font-size="11" fill="{muted}">
      <text x="42" y="179">07:00</text><text x="42" y="217">08:00</text><text x="42" y="255">09:00</text>
      <text x="42" y="293">10:00</text><text x="42" y="331">11:00</text><text x="42" y="369">12:00</text>
      <text x="42" y="407">13:00</text><text x="42" y="445">14:00</text><text x="42" y="483">15:00</text>
      <text x="42" y="521">16:00</text><text x="42" y="559">17:00</text><text x="42" y="597">18:00</text>
    </g>

    <!-- Right priority & notes column -->
    <text x="312" y="142" font-family="Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="1.5" fill="{accent}">02  TOP THREE PRIORITIES</text>
    <g stroke="{accent}" fill="none" stroke-width="1.2">
      <rect x="312" y="162" width="14" height="14"/><rect x="312" y="204" width="14" height="14"/><rect x="312" y="246" width="14" height="14"/>
    </g>
    <g stroke="{rule}" stroke-width="1">
      <line x1="336" y1="176" x2="548" y2="176"/><line x1="336" y1="218" x2="548" y2="218"/><line x1="336" y1="260" x2="548" y2="260"/>
    </g>

    <text x="312" y="316" font-family="Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="1.5" fill="{accent}">03  TASK QUEUE</text>
    <g stroke="{muted}" fill="none" stroke-width="1">
      <rect x="312" y="336" width="12" height="12"/><rect x="312" y="368" width="12" height="12"/>
      <rect x="312" y="400" width="12" height="12"/><rect x="312" y="432" width="12" height="12"/>
      <rect x="312" y="464" width="12" height="12"/>
    </g>
    <g stroke="{rule}" stroke-width="1">
      <line x1="334" y1="348" x2="548" y2="348"/><line x1="334" y1="380" x2="548" y2="380"/>
      <line x1="334" y1="412" x2="548" y2="412"/><line x1="334" y1="444" x2="548" y2="444"/>
      <line x1="334" y1="476" x2="548" y2="476"/>
    </g>

    <text x="312" y="532" font-family="Arial, sans-serif" font-size="10" font-weight="700" letter-spacing="1.5" fill="{accent}">04  NOTES</text>
    <rect x="312" y="548" width="236" height="172" fill="{paper}" stroke="{rule}"/>
  </g>

  <!-- Quiet bottom studio caption -->
  <text x="88" y="1115" font-family="monospace" font-size="15" letter-spacing="2" fill="{muted}">ATELIER DIGITAL EDITION   ·   CRISP VECTOR PDF   ·   NO PHYSICAL ITEM SHIPPED</text>
</svg>"##,
        paper = p.paper,
        ink = p.ink,
        muted = p.muted,
        accent = p.accent,
        rule = p.rule,
    )
}

/// Gallery oak-framed diptych wall mockup on warm plaster backdrop.
fn render_gallery_frame_mockup(brief: &ProductBrief) -> String {
    let p = brief.palette.colors();
    let title = esc(&brief.title_concept);
    let edition = esc(&brief.edition_code);

    format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
  <defs>
    <filter id="frameShadow" x="-15%" y="-15%" width="140%" height="140%">
      <feDropShadow dx="14" dy="26" stdDeviation="24" flood-color="#1E1914" flood-opacity="0.22"/>
    </filter>
    <linearGradient id="plaster" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F2ECE2"/>
      <stop offset="100%" stop-color="#E4DBCC"/>
    </linearGradient>
  </defs>

  <rect width="1600" height="1200" fill="url(#plaster)"/>
  <!-- Architectural wainscot shelf at bottom -->
  <rect x="0" y="995" width="1600" height="205" fill="#DDD3C2"/>
  <line x1="0" y1="995" x2="1600" y2="995" stroke="#C5B9A5" stroke-width="2"/>

  <!-- Left Oak Frame: Plate I -->
  <g transform="translate(240, 145)" filter="url(#frameShadow)">
    <rect x="0" y="0" width="510" height="690" fill="#B99164"/>
    <rect x="20" y="20" width="470" height="650" fill="#FAF7F2"/>
    <rect x="64" y="64" width="382" height="530" fill="{paper}" stroke="{rule}"/>
    <!-- Art composition -->
    <rect x="96" y="138" width="188" height="332" fill="{ink}"/>
    <circle cx="314" cy="240" r="88" fill="{accent}"/>
    <rect x="196" y="382" width="214" height="62" fill="{paper}"/>
    <text x="64" y="628" font-family="Georgia, serif" font-size="14" fill="{ink}">PLATE I  —  {edition}</text>
  </g>

  <!-- Right Oak Frame: Plate II -->
  <g transform="translate(850, 145)" filter="url(#frameShadow)">
    <rect x="0" y="0" width="510" height="690" fill="#B99164"/>
    <rect x="20" y="20" width="470" height="650" fill="#FAF7F2"/>
    <rect x="64" y="64" width="382" height="530" fill="{paper}" stroke="{rule}"/>
    <!-- Monolith bars -->
    <rect x="108" y="156" width="52" height="350" fill="{ink}"/>
    <rect x="184" y="246" width="52" height="260" fill="{accent}"/>
    <rect x="260" y="196" width="52" height="310" fill="{ink}"/>
    <rect x="336" y="316" width="52" height="190" fill="{ink}"/>
    <line x1="88" y1="506" x2="422" y2="506" stroke="{ink}" stroke-width="2"/>
    <text x="64" y="628" font-family="Georgia, serif" font-size="14" fill="{ink}">PLATE II  —  {edition}</text>
  </g>

  <!-- Editorial gallery placard -->
  <text x="240" y="1068" font-family="Georgia, serif" font-size="34" fill="{ink}">{title}</text>
  <text x="240" y="1114" font-family="'Helvetica Neue', Arial, sans-serif" font-size="17" letter-spacing="2" fill="{muted}">SET OF 2 ARCHIVAL VECTOR PRINTS   ·   2:3  /  US LETTER  /  ISO A4   ·   INSTANT DOWNLOAD</text>
</svg>"##,
        paper = p.paper,
        ink = p.ink,
        muted = p.muted,
        accent = p.accent,
        rule = p.rule,
    )
}

/// Matte aluminum desktop spreadsheet mockup for Excel & Google Sheets templates.
fn render_spreadsheet_desk_mockup(brief: &ProductBrief) -> String {
    let p = brief.palette.colors();
    let title = esc(&brief.title_concept);
    let edition = esc(&brief.edition_code);

    format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
  <defs>
    <filter id="screenShadow" x="-10%" y="-10%" width="125%" height="130%">
      <feDropShadow dx="0" dy="26" stdDeviation="28" flood-color="#1A1917" flood-opacity="0.18"/>
    </filter>
  </defs>

  <rect width="1600" height="1200" fill="#EAE5DC"/>
  <text x="110" y="112" font-family="Arial, sans-serif" font-size="14" font-weight="700" letter-spacing="3" fill="{accent}">{edition}  /  EXCEL &amp; GOOGLE SHEETS WORKBOOK</text>
  <text x="110" y="168" font-family="Georgia, serif" font-size="44" fill="{ink}">{title}</text>

  <!-- Minimalist desktop monitor frame -->
  <g transform="translate(110, 224)" filter="url(#screenShadow)">
    <rect x="0" y="0" width="1380" height="820" rx="18" fill="#1C1C1A"/>
    <rect x="24" y="24" width="1332" height="752" rx="6" fill="#FFFFFF"/>

    <!-- Spreadsheet Top Header -->
    <rect x="24" y="24" width="1332" height="68" fill="{paper}"/>
    <text x="58" y="66" font-family="Georgia, serif" font-size="22" fill="{ink}">Executive Financial Dashboard</text>
    <text x="1140" y="64" font-family="monospace" font-size="14" fill="{accent}">LIVE FORMULAS  ·  .XLSX</text>
    <line x1="24" y1="92" x2="1356" y2="92" stroke="{rule}" stroke-width="1"/>

    <!-- Summary Ledger Cards -->
    <g transform="translate(58, 128)">
      <rect x="0" y="0" width="290" height="122" fill="{paper}" stroke="{rule}"/>
      <text x="22" y="34" font-family="Arial, sans-serif" font-size="12" letter-spacing="1.5" fill="{muted}">TOTAL REVENUE</text>
      <text x="22" y="88" font-family="monospace" font-size="34" font-weight="700" fill="{ink}">$14,820.00</text>

      <rect x="318" y="0" width="290" height="122" fill="{paper}" stroke="{rule}"/>
      <text x="340" y="34" font-family="Arial, sans-serif" font-size="12" letter-spacing="1.5" fill="{muted}">OPERATING EXPENSES</text>
      <text x="340" y="88" font-family="monospace" font-size="34" font-weight="700" fill="{ink}">$3,190.50</text>

      <rect x="636" y="0" width="290" height="122" fill="{paper}" stroke="{rule}"/>
      <text x="658" y="34" font-family="Arial, sans-serif" font-size="12" letter-spacing="1.5" fill="{accent}">NET PROFIT</text>
      <text x="658" y="88" font-family="monospace" font-size="34" font-weight="700" fill="{accent}">$11,629.50</text>

      <rect x="954" y="0" width="310" height="122" fill="{paper}" stroke="{rule}"/>
      <text x="976" y="34" font-family="Arial, sans-serif" font-size="12" letter-spacing="1.5" fill="{muted}">TAX RESERVE (25%)</text>
      <text x="976" y="88" font-family="monospace" font-size="34" font-weight="700" fill="{ink}">$2,907.38</text>
    </g>

    <!-- Crisp Transaction Ledger Table -->
    <g transform="translate(58, 290)" font-family="Arial, sans-serif">
      <rect x="0" y="0" width="1264" height="44" fill="{accent}"/>
      <text x="20" y="27" font-size="13" font-weight="700" fill="#FFFFFF">DATE</text>
      <text x="190" y="27" font-size="13" font-weight="700" fill="#FFFFFF">DESCRIPTION</text>
      <text x="660" y="27" font-size="13" font-weight="700" fill="#FFFFFF">CATEGORY</text>
      <text x="930" y="27" font-size="13" font-weight="700" fill="#FFFFFF">INCOME</text>
      <text x="1110" y="27" font-size="13" font-weight="700" fill="#FFFFFF">EXPENSE</text>

      <g font-size="15" fill="{ink}">
        <rect x="0" y="44" width="1264" height="54" fill="#FFFFFF" stroke="{rule}"/>
        <text x="20" y="77" font-family="monospace">2026-01-04</text><text x="190" y="77">Etsy Digital Sales Payout</text><text x="660" y="77">Product Sales</text><text x="930" y="77" font-family="monospace">$420.00</text><text x="1110" y="77" font-family="monospace">$0.00</text>

        <rect x="0" y="98" width="1264" height="54" fill="{paper}" stroke="{rule}"/>
        <text x="20" y="131" font-family="monospace">2026-01-08</text><text x="190" y="131">Canva Pro Subscription</text><text x="660" y="131">Software</text><text x="930" y="131" font-family="monospace">$0.00</text><text x="1110" y="131" font-family="monospace">$15.00</text>

        <rect x="0" y="152" width="1264" height="54" fill="#FFFFFF" stroke="{rule}"/>
        <text x="20" y="185" font-family="monospace">2026-01-19</text><text x="190" y="185">Digital Bundle Payout</text><text x="660" y="185">Product Sales</text><text x="930" y="185" font-family="monospace">$685.00</text><text x="1110" y="185" font-family="monospace">$0.00</text>

        <rect x="0" y="206" width="1264" height="54" fill="{paper}" stroke="{rule}"/>
        <text x="20" y="239" font-family="monospace">2026-01-25</text><text x="190" y="239">Commercial Font License</text><text x="660" y="239">Design Assets</text><text x="930" y="239" font-family="monospace">$0.00</text><text x="1110" y="239" font-family="monospace">$29.00</text>
      </g>
    </g>

    <!-- Bottom Excel Tabs -->
    <g transform="translate(58, 718)" font-family="Arial, sans-serif" font-size="13">
      <rect x="0" y="0" width="140" height="36" fill="{accent}"/>
      <text x="70" y="23" text-anchor="middle" fill="#FFFFFF" font-weight="700">Dashboard</text>
      <rect x="148" y="0" width="150" height="36" fill="{paper}" stroke="{rule}"/>
      <text x="223" y="23" text-anchor="middle" fill="{ink}">Transactions</text>
      <rect x="306" y="0" width="140" height="36" fill="{paper}" stroke="{rule}"/>
      <text x="376" y="23" text-anchor="middle" fill="{ink}">Setup_Guide</text>
    </g>
  </g>
</svg>"##,
        paper = p.paper,
        ink = p.ink,
        muted = p.muted,
        accent = p.accent,
        rule = p.rule,
    )
}

fn render_signage_card_mockup(brief: &ProductBrief) -> String {
    let p = brief.palette.colors();
    let title = esc(&brief.title_concept);
    let edition = esc(&brief.edition_code);

    format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
  <defs>
    <filter id="cardShadow" x="-15%" y="-15%" width="140%" height="140%">
      <feDropShadow dx="0" dy="24" stdDeviation="24" flood-color="#1E1B16" flood-opacity="0.18"/>
    </filter>
  </defs>
  <rect width="1600" height="1200" fill="#E8E1D5"/>
  <g transform="translate(460, 120)" filter="url(#cardShadow)">
    <rect x="0" y="0" width="680" height="920" fill="{paper}"/>
    <rect x="44" y="44" width="592" height="832" fill="none" stroke="{rule}" stroke-width="1.5"/>
    <rect x="56" y="56" width="568" height="808" fill="none" stroke="{accent}" stroke-width="0.8"/>
    <text x="340" y="290" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" letter-spacing="6" fill="{accent}">W E L C O M E</text>
    <text x="340" y="420" text-anchor="middle" font-family="Georgia, serif" font-size="38" fill="{ink}">{title}</text>
    <line x1="250" y1="470" x2="430" y2="470" stroke="{accent}" stroke-width="1.5"/>
    <text x="340" y="545" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" letter-spacing="3" fill="{muted}">EDITABLE IN CANVA  ·  18×24 &amp; 24×36 IN</text>
    <text x="340" y="790" text-anchor="middle" font-family="monospace" font-size="13" letter-spacing="2" fill="{muted}">EDITION {edition}</text>
  </g>
</svg>"##,
        paper = p.paper,
        ink = p.ink,
        muted = p.muted,
        accent = p.accent,
        rule = p.rule,
    )
}

/// Slide 2: Architectural scale diagram showing exact included formats & specs.
fn render_formats_slide(brief: &ProductBrief) -> String {
    let p = brief.palette.colors();
    let title = esc(&brief.title_concept);
    let mut rows = String::new();
    for (i, dim) in brief.dimensions.iter().enumerate() {
        let y = 360 + (i as i32) * 116;
        let num = format!("0{}", i + 1);
        rows.push_str(&format!(
            r##"<g transform="translate(120, {y})">
              <text x="0" y="0" font-family="monospace" font-size="18" fill="{accent}">{num}</text>
              <text x="72" y="0" font-family="Georgia, serif" font-size="30" fill="{ink}">{dim}</text>
              <line x1="0" y1="36" x2="1360" y2="36" stroke="{rule}" stroke-width="1.2"/>
            </g>"##,
            accent = p.accent,
            ink = p.ink,
            rule = p.rule,
            dim = esc(dim),
        ));
    }

    format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
  <rect width="1600" height="1200" fill="{paper}"/>
  <rect x="56" y="56" width="1488" height="1088" fill="#FFFFFF" stroke="{rule}" stroke-width="1.5"/>
  <text x="120" y="156" font-family="Arial, sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{accent}">SPECIFICATIONS &amp; INCLUDED FILES</text>
  <text x="120" y="230" font-family="Georgia, serif" font-size="48" fill="{ink}">What's Inside Your Download</text>
  <text x="120" y="278" font-family="Arial, sans-serif" font-size="20" fill="{muted}">{title}</text>
  {rows}
  <text x="120" y="1060" font-family="monospace" font-size="15" letter-spacing="2" fill="{muted}">INSTANT DIGITAL DOWNLOAD  ·  PRINT AT 100% SCALE FOR EXACT MARGINS</text>
</svg>"##,
        paper = p.paper,
        ink = p.ink,
        muted = p.muted,
        accent = p.accent,
        rule = p.rule,
    )
}

/// Slide 3: Clean 3-step editorial "How Instant Download Works" listing card.
fn render_how_it_works_slide(brief: &ProductBrief) -> String {
    let p = brief.palette.colors();
    let edition = esc(&brief.edition_code);

    format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200">
  <rect width="1600" height="1200" fill="{paper}"/>
  <rect x="56" y="56" width="1488" height="1088" fill="#FFFFFF" stroke="{rule}" stroke-width="1.5"/>
  <text x="120" y="156" font-family="Arial, sans-serif" font-size="15" font-weight="700" letter-spacing="3.5" fill="{accent}">HOW IT WORKS  /  {edition}</text>
  <text x="120" y="232" font-family="Georgia, serif" font-size="50" fill="{ink}">Three Simple Steps</text>

  <g transform="translate(120, 340)">
    <rect x="0" y="0" width="420" height="520" fill="{paper}" stroke="{rule}"/>
    <text x="40" y="76" font-family="Georgia, serif" font-size="54" fill="{accent}">01</text>
    <text x="40" y="154" font-family="Georgia, serif" font-size="30" fill="{ink}">Purchase</text>
    <text x="40" y="214" font-family="Arial, sans-serif" font-size="20" fill="{muted}">Complete checkout securely</text>
    <text x="40" y="248" font-family="Arial, sans-serif" font-size="20" fill="{muted}">through Etsy. No waiting for</text>
    <text x="40" y="282" font-family="Arial, sans-serif" font-size="20" fill="{muted}">shipping or delivery.</text>

    <rect x="470" y="0" width="420" height="520" fill="{paper}" stroke="{rule}"/>
    <text x="510" y="76" font-family="Georgia, serif" font-size="54" fill="{accent}">02</text>
    <text x="510" y="154" font-family="Georgia, serif" font-size="30" fill="{ink}">Download</text>
    <text x="510" y="214" font-family="Arial, sans-serif" font-size="20" fill="{muted}">Visit You → Purchases &amp;</text>
    <text x="510" y="248" font-family="Arial, sans-serif" font-size="20" fill="{muted}">Reviews on a desktop browser</text>
    <text x="510" y="282" font-family="Arial, sans-serif" font-size="20" fill="{muted}">to save your ZIP archive.</text>

    <rect x="940" y="0" width="420" height="520" fill="{paper}" stroke="{rule}"/>
    <text x="980" y="76" font-family="Georgia, serif" font-size="54" fill="{accent}">03</text>
    <text x="980" y="154" font-family="Georgia, serif" font-size="30" fill="{ink}">Print or Edit</text>
    <text x="980" y="214" font-family="Arial, sans-serif" font-size="20" fill="{muted}">Print crisp vector sheets at</text>
    <text x="980" y="248" font-family="Arial, sans-serif" font-size="20" fill="{muted}">home, use a local print shop,</text>
    <text x="980" y="282" font-family="Arial, sans-serif" font-size="20" fill="{muted}">or open in your digital app.</text>
  </g>

  <text x="120" y="1040" font-family="monospace" font-size="15" letter-spacing="2" fill="{muted}">DIGITAL ITEM ONLY  ·  NO PHYSICAL PRODUCT WILL BE SHIPPED</text>
</svg>"##,
        paper = p.paper,
        ink = p.ink,
        muted = p.muted,
        accent = p.accent,
        rule = p.rule,
    )
}
