use std::fmt::Write as _;

use crate::models::{ProductBrief, ProductType};

#[derive(Debug, Clone, Copy)]
pub enum PageSize {
    UsLetter,  // 612 x 792 pt (8.5 x 11 in)
    A4,        // 595 x 842 pt (210 x 297 mm)
    Poster2x3, // 720 x 1080 pt (scales cleanly to 24 x 36 in at 300 DPI)
}

impl PageSize {
    fn dims(self) -> (f64, f64, &'static str) {
        match self {
            PageSize::UsLetter => (612.0, 792.0, "US LETTER  8.5 x 11 IN"),
            PageSize::A4 => (595.28, 841.89, "ISO A4  210 x 297 MM"),
            PageSize::Poster2x3 => (720.0, 1080.0, "RATIO 2:3  UP TO 24 x 36 IN"),
        }
    }
}

fn hex_to_rgb(hex: &str) -> (f64, f64, f64) {
    let clean = hex.trim_start_matches('#');
    if clean.len() != 6 {
        return (0.12, 0.12, 0.12);
    }
    let r = u8::from_str_radix(&clean[0..2], 16).unwrap_or(30) as f64 / 255.0;
    let g = u8::from_str_radix(&clean[2..4], 16).unwrap_or(30) as f64 / 255.0;
    let b = u8::from_str_radix(&clean[4..6], 16).unwrap_or(30) as f64 / 255.0;
    (r, g, b)
}

fn pdf_escape(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    for ch in text.chars() {
        let ascii = match ch {
            '—' | '–' => '-',
            '•' | '·' => '-',
            '×' => 'x',
            '‘' | '’' => '\'',
            '“' | '”' => '"',
            c if c.is_ascii() => c,
            _ => ' ',
        };
        match ascii {
            '(' => out.push_str("\\("),
            ')' => out.push_str("\\)"),
            '\\' => out.push_str("\\\\"),
            c => out.push(c),
        }
    }
    out
}

/// Renders a crisp, multi-page pure-vector PDF 1.4 document with Swiss editorial layout.
pub fn render_product_pdf(brief: &ProductBrief, page_size: PageSize) -> Vec<u8> {
    let (w, h, size_label) = page_size.dims();
    let pages: Vec<String> = match brief.product_type {
        ProductType::PrintablePlanner => vec![
            render_planner_daily_page(brief, w, h, size_label),
            render_planner_weekly_page(brief, w, h, size_label),
        ],
        ProductType::WallArt => vec![
            render_wall_art_plate_one(brief, w, h),
            render_wall_art_plate_two(brief, w, h),
        ],
        ProductType::Spreadsheet => vec![render_spreadsheet_guide_page(brief, w, h, size_label)],
        ProductType::CanvaTemplate => vec![
            render_canva_signage_proof_page(brief, w, h),
            render_canva_access_guide_page(brief, w, h, size_label),
        ],
    };

    assemble_pdf(&pages, w, h)
}

fn render_planner_daily_page(brief: &ProductBrief, w: f64, h: f64, size_label: &str) -> String {
    let p = brief.palette.colors();
    let (pr, pg, pb) = hex_to_rgb(p.paper);
    let (ir, ig, ib) = hex_to_rgb(p.ink);
    let (mr, mg, mb) = hex_to_rgb(p.muted);
    let (ar, ag, ab) = hex_to_rgb(p.accent);
    let (rr, rg, rb) = hex_to_rgb(p.rule);

    let m = 44.0;
    let content_w = w - m * 2.0;
    let mut s = String::new();

    // Subtle warm paper margin band at top
    let _ = writeln!(s, "{pr:.3} {pg:.3} {pb:.3} rg 0 {:.2} {w:.2} 96 re f", h - 96.0);

    // Edition folio & date field
    let _ = writeln!(
        s,
        "BT /F2 8 Tf {ar:.3} {ag:.3} {ab:.3} rg {m:.2} {:.2} Td ({}) Tj ET",
        h - 36.0,
        pdf_escape(&format!("{}   /   DAILY FOCUS SHEET", brief.edition_code))
    );
    let _ = writeln!(
        s,
        "BT /F1 8 Tf {mr:.3} {mg:.3} {mb:.3} rg {:.2} {:.2} Td (DATE: _______________________) Tj ET",
        w - m - 148.0,
        h - 36.0
    );

    // Main Title (Editorial Serif)
    let _ = writeln!(
        s,
        "BT /F3 22 Tf {ir:.3} {ig:.3} {ib:.3} rg {m:.2} {:.2} Td ({}) Tj ET",
        h - 68.0,
        pdf_escape(&brief.title_concept)
    );
    let _ = writeln!(
        s,
        "BT /F1 8.5 Tf {mr:.3} {mg:.3} {mb:.3} rg {m:.2} {:.2} Td (M   T   W   T   F   S   S) Tj ET",
        h - 84.0
    );

    // Accent hairline divider
    let _ = writeln!(
        s,
        "{ar:.3} {ag:.3} {ab:.3} RG 1.1 w {m:.2} {:.2} m {:.2} {:.2} l S",
        h - 96.0,
        w - m,
        h - 96.0
    );

    // Two-column Swiss grid
    let gutter = 22.0;
    let left_w = content_w * 0.48;
    let right_x = m + left_w + gutter;
    let right_w = content_w - left_w - gutter;
    let top_y = h - 122.0;

    // LEFT COLUMN: Time-Blocked Schedule (07:00 - 20:00)
    let _ = writeln!(
        s,
        "BT /F2 8.5 Tf {ar:.3} {ag:.3} {ab:.3} rg {m:.2} {top_y:.2} Td (01  TIME BLOCKS) Tj ET"
    );
    let mut y = top_y - 22.0;
    let row_h = 28.0;
    for hour in 7..=20 {
        let label = format!("{hour:02}:00");
        let _ = writeln!(
            s,
            "BT /F4 8 Tf {mr:.3} {mg:.3} {mb:.3} rg {m:.2} {:.2} Td ({label}) Tj ET",
            y + 5.0
        );
        let _ = writeln!(
            s,
            "{rr:.3} {rg:.3} {rb:.3} RG 0.5 w {:.2} {y:.2} m {:.2} {y:.2} l S",
            m + 34.0,
            m + left_w
        );
        y -= row_h;
    }

    // RIGHT COLUMN TOP: Top 3 Non-Negotiables
    let _ = writeln!(
        s,
        "BT /F2 8.5 Tf {ar:.3} {ag:.3} {ab:.3} rg {right_x:.2} {top_y:.2} Td (02  TOP THREE PRIORITIES) Tj ET"
    );
    let mut ry = top_y - 24.0;
    for i in 1..=3 {
        // Crisp square checkbox
        let _ = writeln!(
            s,
            "{ar:.3} {ag:.3} {ab:.3} RG 0.8 w {right_x:.2} {:.2} 10 10 re S",
            ry + 2.0
        );
        let _ = writeln!(
            s,
            "BT /F4 7.5 Tf {mr:.3} {mg:.3} {mb:.3} rg {:.2} {:.2} Td (0{i}) Tj ET",
            right_x + 16.0,
            ry + 4.0
        );
        let _ = writeln!(
            s,
            "{rr:.3} {rg:.3} {rb:.3} RG 0.6 w {:.2} {ry:.2} m {:.2} {ry:.2} l S",
            right_x + 32.0,
            right_x + right_w
        );
        ry -= 32.0;
    }

    // RIGHT COLUMN MIDDLE: Low-Friction Task Queue
    ry -= 14.0;
    let _ = writeln!(
        s,
        "BT /F2 8.5 Tf {ar:.3} {ag:.3} {ab:.3} rg {right_x:.2} {ry:.2} Td (03  TASK QUEUE) Tj ET"
    );
    ry -= 22.0;
    for _ in 0..8 {
        let _ = writeln!(
            s,
            "{mr:.3} {mg:.3} {mb:.3} RG 0.6 w {right_x:.2} {:.2} 8.5 8.5 re S",
            ry + 2.0
        );
        let _ = writeln!(
            s,
            "{rr:.3} {rg:.3} {rb:.3} RG 0.45 w {:.2} {ry:.2} m {:.2} {ry:.2} l S",
            right_x + 15.0,
            right_x + right_w
        );
        ry -= 24.0;
    }

    // RIGHT COLUMN BOTTOM: Dot-Grid Brain Dump Box
    ry -= 12.0;
    let _ = writeln!(
        s,
        "BT /F2 8.5 Tf {ar:.3} {ag:.3} {ab:.3} rg {right_x:.2} {ry:.2} Td (04  NOTES & BRAIN DUMP) Tj ET"
    );
    let box_top = ry - 10.0;
    let box_bottom = 66.0;
    let box_h = (box_top - box_bottom).max(90.0);
    let _ = writeln!(
        s,
        "{pr:.3} {pg:.3} {pb:.3} rg {right_x:.2} {box_bottom:.2} {right_w:.2} {box_h:.2} re f"
    );
    let _ = writeln!(
        s,
        "{rr:.3} {rg:.3} {rb:.3} RG 0.6 w {right_x:.2} {box_bottom:.2} {right_w:.2} {box_h:.2} re S"
    );
    // Subtle dot grid inside notes box
    let mut dy = box_bottom + 14.0;
    while dy < box_top - 8.0 {
        let mut dx = right_x + 14.0;
        while dx < right_x + right_w - 8.0 {
            let _ = writeln!(s, "{rr:.3} {rg:.3} {rb:.3} rg {dx:.1} {dy:.1} 1.1 1.1 re f");
            dx += 16.0;
        }
        dy += 16.0;
    }

    // Footer colophon
    let _ = writeln!(
        s,
        "{rr:.3} {rg:.3} {rb:.3} RG 0.5 w {m:.2} 44 m {:.2} 44 l S",
        w - m
    );
    let _ = writeln!(
        s,
        "BT /F4 7 Tf {mr:.3} {mg:.3} {mb:.3} rg {m:.2} 30 Td ({}) Tj ET",
        pdf_escape(&format!("{}   |   {size_label}   |   PAGE 01", brief.edition_code))
    );

    s
}

fn render_planner_weekly_page(brief: &ProductBrief, w: f64, h: f64, size_label: &str) -> String {
    let p = brief.palette.colors();
    let (pr, pg, pb) = hex_to_rgb(p.paper);
    let (ir, ig, ib) = hex_to_rgb(p.ink);
    let (mr, mg, mb) = hex_to_rgb(p.muted);
    let (ar, ag, ab) = hex_to_rgb(p.accent);
    let (rr, rg, rb) = hex_to_rgb(p.rule);

    let m = 44.0;
    let content_w = w - m * 2.0;
    let mut s = String::new();

    let _ = writeln!(s, "{pr:.3} {pg:.3} {pb:.3} rg 0 {:.2} {w:.2} 84 re f", h - 84.0);
    let _ = writeln!(
        s,
        "BT /F2 8 Tf {ar:.3} {ag:.3} {ab:.3} rg {m:.2} {:.2} Td ({}) Tj ET",
        h - 32.0,
        pdf_escape(&format!("{}   /   WEEKLY RESET & HABIT CADENCE", brief.edition_code))
    );
    let _ = writeln!(
        s,
        "BT /F3 20 Tf {ir:.3} {ig:.3} {ib:.3} rg {m:.2} {:.2} Td (Weekly Overview) Tj ET",
        h - 62.0
    );
    let _ = writeln!(
        s,
        "BT /F1 8 Tf {mr:.3} {mg:.3} {mb:.3} rg {:.2} {:.2} Td (WEEK OF: ____________________) Tj ET",
        w - m - 142.0,
        h - 60.0
    );
    let _ = writeln!(
        s,
        "{ar:.3} {ag:.3} {ab:.3} RG 1.0 w {m:.2} {:.2} m {:.2} {:.2} l S",
        h - 84.0,
        w - m,
        h - 84.0
    );

    // 7-day horizontal editorial cards (2 columns x 4 rows, 8th cell = Weekly Intention)
    let days = [
        "MONDAY",
        "TUESDAY",
        "WEDNESDAY",
        "THURSDAY",
        "FRIDAY",
        "SATURDAY",
        "SUNDAY",
        "NEXT WEEK",
    ];
    let gap = 14.0;
    let cell_w = (content_w - gap) / 2.0;
    let cell_h = 112.0;
    let start_y = h - 102.0;

    for (idx, day) in days.iter().enumerate() {
        let col = (idx % 2) as f64;
        let row = (idx / 2) as f64;
        let x = m + col * (cell_w + gap);
        let y_top = start_y - row * (cell_h + gap);
        let y_bot = y_top - cell_h;

        let _ = writeln!(
            s,
            "{rr:.3} {rg:.3} {rb:.3} RG 0.6 w {x:.2} {y_bot:.2} {cell_w:.2} {cell_h:.2} re S"
        );
        let _ = writeln!(
            s,
            "BT /F2 8 Tf {ar:.3} {ag:.3} {ab:.3} rg {:.2} {:.2} Td ({day}) Tj ET",
            x + 10.0,
            y_top - 16.0
        );
        for line in 1..=4 {
            let ly = y_top - 18.0 - (line as f64) * 20.0;
            let _ = writeln!(
                s,
                "{rr:.3} {rg:.3} {rb:.3} RG 0.35 w {:.2} {ly:.2} m {:.2} {ly:.2} l S",
                x + 10.0,
                x + cell_w - 10.0
            );
        }
    }

    // Bottom Habit Cadence Matrix
    let matrix_top = 186.0;
    let _ = writeln!(
        s,
        "BT /F2 8.5 Tf {ar:.3} {ag:.3} {ab:.3} rg {m:.2} {matrix_top:.2} Td (HABIT CADENCE TRACKER) Tj ET"
    );
    let days_short = ["M", "T", "W", "T", "F", "S", "S"];
    let grid_x = w - m - 175.0;
    for (i, d) in days_short.iter().enumerate() {
        let dx = grid_x + (i as f64) * 25.0 + 6.0;
        let _ = writeln!(
            s,
            "BT /F4 7.5 Tf {mr:.3} {mg:.3} {mb:.3} rg {dx:.2} {matrix_top:.2} Td ({d}) Tj ET"
        );
    }
    let mut hy = matrix_top - 22.0;
    for _ in 0..5 {
        let _ = writeln!(
            s,
            "{rr:.3} {rg:.3} {rb:.3} RG 0.5 w {m:.2} {hy:.2} m {:.2} {hy:.2} l S",
            grid_x - 16.0
        );
        for i in 0..7 {
            let cx = grid_x + (i as f64) * 25.0 + 3.0;
            let _ = writeln!(
                s,
                "{mr:.3} {mg:.3} {mb:.3} RG 0.6 w {cx:.2} {:.2} 10 10 re S",
                hy + 1.0
            );
        }
        hy -= 22.0;
    }

    let _ = writeln!(
        s,
        "{rr:.3} {rg:.3} {rb:.3} RG 0.5 w {m:.2} 44 m {:.2} 44 l S",
        w - m
    );
    let _ = writeln!(
        s,
        "BT /F4 7 Tf {mr:.3} {mg:.3} {mb:.3} rg {m:.2} 30 Td ({}) Tj ET",
        pdf_escape(&format!("{}   |   {size_label}   |   PAGE 02", brief.edition_code))
    );

    s
}

/// Plate I: Bauhaus / Mid-Century Architectural Composition with true gallery matting proportions.
fn render_wall_art_plate_one(brief: &ProductBrief, w: f64, h: f64) -> String {
    let p = brief.palette.colors();
    let (pr, pg, pb) = hex_to_rgb(p.paper);
    let (ir, ig, ib) = hex_to_rgb(p.ink);
    let (mr, mg, mb) = hex_to_rgb(p.muted);
    let (ar, ag, ab) = hex_to_rgb(p.accent);
    let (rr, rg, rb) = hex_to_rgb(p.rule);

    let mut s = String::new();
    // Archival warm paper full bleed
    let _ = writeln!(s, "{pr:.3} {pg:.3} {pb:.3} rg 0 0 {w:.2} {h:.2} re f");

    let pad_x = w * 0.13;
    let pad_top = h * 0.12;
    let pad_bot = h * 0.18;
    let fw = w - pad_x * 2.0;
    let fh = h - pad_top - pad_bot;

    // Fine framing hairline
    let _ = writeln!(
        s,
        "{rr:.3} {rg:.3} {rb:.3} RG 0.7 w {pad_x:.2} {pad_bot:.2} {fw:.2} {fh:.2} re S"
    );

    // Architectural block composition (asymmetric Swiss golden ratio)
    let block_x = pad_x + fw * 0.08;
    let block_y = pad_bot + fh * 0.12;
    let block_w = fw * 0.54;
    let block_h = fh * 0.68;
    let _ = writeln!(
        s,
        "{ir:.3} {ig:.3} {ib:.3} rg {block_x:.2} {block_y:.2} {block_w:.2} {block_h:.2} re f"
    );

    // Terracotta / Accent sun circle (approximated with 4 cubic Beziers)
    let cx = pad_x + fw * 0.64;
    let cy = pad_bot + fh * 0.62;
    let r = fw * 0.24;
    let k = r * 0.55228475;
    let _ = writeln!(
        s,
        "{ar:.3} {ag:.3} {ab:.3} rg \
         {:.2} {:.2} m \
         {:.2} {:.2} {:.2} {:.2} {:.2} {:.2} c \
         {:.2} {:.2} {:.2} {:.2} {:.2} {:.2} c \
         {:.2} {:.2} {:.2} {:.2} {:.2} {:.2} c \
         {:.2} {:.2} {:.2} {:.2} {:.2} {:.2} c f",
        cx + r, cy,
        cx + r, cy + k, cx + k, cy + r, cx, cy + r,
        cx - k, cy + r, cx - r, cy + k, cx - r, cy,
        cx - r, cy - k, cx - k, cy - r, cx, cy - r,
        cx + k, cy - r, cx + r, cy - k, cx + r, cy
    );

    // Warm negative-space arch bar cutting cleanly across lower right
    let bar_x = pad_x + fw * 0.36;
    let bar_y = pad_bot + fh * 0.22;
    let bar_w = fw * 0.54;
    let bar_h = fh * 0.14;
    let _ = writeln!(
        s,
        "{pr:.3} {pg:.3} {pb:.3} rg {bar_x:.2} {bar_y:.2} {bar_w:.2} {bar_h:.2} re f"
    );

    // Precision hairline crossbars
    let _ = writeln!(
        s,
        "{ir:.3} {ig:.3} {ib:.3} RG 1.2 w {:.2} {:.2} m {:.2} {:.2} l S",
        pad_x + fw * 0.08,
        pad_bot + fh * 0.86,
        pad_x + fw * 0.92,
        pad_bot + fh * 0.86
    );

    // Museum exhibition typography underneath mat
    let _ = writeln!(
        s,
        "BT /F3 15 Tf {ir:.3} {ig:.3} {ib:.3} rg {pad_x:.2} {:.2} Td ({}) Tj ET",
        pad_bot - 30.0,
        pdf_escape(&brief.title_concept)
    );
    let _ = writeln!(
        s,
        "BT /F4 8 Tf {mr:.3} {mg:.3} {mb:.3} rg {pad_x:.2} {:.2} Td (PLATE I   /   ARCHIVAL VECTOR EDITION   /   {}) Tj ET",
        pad_bot - 46.0,
        pdf_escape(&brief.edition_code)
    );

    s
}

/// Plate II: Counter-balance minimalist line & form study for matching diptych/triptych sets.
fn render_wall_art_plate_two(brief: &ProductBrief, w: f64, h: f64) -> String {
    let p = brief.palette.colors();
    let (pr, pg, pb) = hex_to_rgb(p.paper);
    let (ir, ig, ib) = hex_to_rgb(p.ink);
    let (mr, mg, mb) = hex_to_rgb(p.muted);
    let (ar, ag, ab) = hex_to_rgb(p.accent);
    let (rr, rg, rb) = hex_to_rgb(p.rule);

    let mut s = String::new();
    let _ = writeln!(s, "{pr:.3} {pg:.3} {pb:.3} rg 0 0 {w:.2} {h:.2} re f");

    let pad_x = w * 0.13;
    let pad_top = h * 0.12;
    let pad_bot = h * 0.18;
    let fw = w - pad_x * 2.0;
    let fh = h - pad_top - pad_bot;

    let _ = writeln!(
        s,
        "{rr:.3} {rg:.3} {rb:.3} RG 0.7 w {pad_x:.2} {pad_bot:.2} {fw:.2} {fh:.2} re S"
    );

    // Rhythm of architectural vertical monoliths
    let col_w = fw * 0.14;
    let heights = [0.74, 0.52, 0.64, 0.38];
    for (idx, frac) in heights.iter().enumerate() {
        let x = pad_x + fw * (0.12 + (idx as f64) * 0.20);
        let bh = fh * frac;
        let y = pad_bot + fh * 0.12;
        if idx == 1 {
            let _ = writeln!(s, "{ar:.3} {ag:.3} {ab:.3} rg {x:.2} {y:.2} {col_w:.2} {bh:.2} re f");
        } else {
            let _ = writeln!(s, "{ir:.3} {ig:.3} {ib:.3} rg {x:.2} {y:.2} {col_w:.2} {bh:.2} re f");
        }
    }

    // Minimalist horizon line
    let hy = pad_bot + fh * 0.12;
    let _ = writeln!(
        s,
        "{ir:.3} {ig:.3} {ib:.3} RG 1.5 w {:.2} {hy:.2} m {:.2} {hy:.2} l S",
        pad_x + fw * 0.06,
        pad_x + fw * 0.94
    );

    let _ = writeln!(
        s,
        "BT /F3 15 Tf {ir:.3} {ig:.3} {ib:.3} rg {pad_x:.2} {:.2} Td ({}) Tj ET",
        pad_bot - 30.0,
        pdf_escape(&brief.title_concept)
    );
    let _ = writeln!(
        s,
        "BT /F4 8 Tf {mr:.3} {mg:.3} {mb:.3} rg {pad_x:.2} {:.2} Td (PLATE II   /   COUNTER-BALANCE STUDY   /   {}) Tj ET",
        pad_bot - 46.0,
        pdf_escape(&brief.edition_code)
    );

    s
}

fn render_spreadsheet_guide_page(brief: &ProductBrief, w: f64, h: f64, size_label: &str) -> String {
    let p = brief.palette.colors();
    let (pr, pg, pb) = hex_to_rgb(p.paper);
    let (ir, ig, ib) = hex_to_rgb(p.ink);
    let (mr, mg, mb) = hex_to_rgb(p.muted);
    let (ar, ag, ab) = hex_to_rgb(p.accent);
    let (rr, rg, rb) = hex_to_rgb(p.rule);

    let m = 52.0;
    let mut s = String::new();
    let _ = writeln!(s, "{pr:.3} {pg:.3} {pb:.3} rg 0 {:.2} {w:.2} 120 re f", h - 120.0);
    let _ = writeln!(
        s,
        "BT /F2 8.5 Tf {ar:.3} {ag:.3} {ab:.3} rg {m:.2} {:.2} Td (QUICK-START SETUP GUIDE  /  {}) Tj ET",
        h - 46.0,
        pdf_escape(&brief.edition_code)
    );
    let _ = writeln!(
        s,
        "BT /F3 22 Tf {ir:.3} {ig:.3} {ib:.3} rg {m:.2} {:.2} Td ({}) Tj ET",
        h - 80.0,
        pdf_escape(&brief.title_concept)
    );
    let _ = writeln!(
        s,
        "BT /F1 10 Tf {mr:.3} {mg:.3} {mb:.3} rg {m:.2} {:.2} Td (Compatible with Microsoft Excel & Google Sheets) Tj ET",
        h - 102.0
    );

    let steps = [
        ("01  OPEN YOUR WORKBOOK", "Open the included .xlsx file directly in Microsoft Excel, or upload to Google Drive -> File -> Open with Google Sheets."),
        ("02  CUSTOMIZE CATEGORIES", "Review the Budget_Guide tab to match your business income streams and deductible expense categories."),
        ("03  LOG TRANSACTIONS", "Enter dates, descriptions, and dollar amounts in the Transactions tab. All Dashboard totals update automatically via SUM formulas."),
        ("04  REVIEW MONTHLY P&L", "Check the Dashboard tab at month-end for Total Revenue, Total Expenses, Net Profit, and Estimated Tax Reserve."),
    ];

    let mut y = h - 170.0;
    for (heading, body) in steps {
        let _ = writeln!(
            s,
            "BT /F2 10 Tf {ar:.3} {ag:.3} {ab:.3} rg {m:.2} {y:.2} Td ({}) Tj ET",
            pdf_escape(heading)
        );
        let _ = writeln!(
            s,
            "BT /F1 9.5 Tf {ir:.3} {ig:.3} {ib:.3} rg {m:.2} {:.2} Td ({}) Tj ET",
            y - 18.0,
            pdf_escape(body)
        );
        let _ = writeln!(
            s,
            "{rr:.3} {rg:.3} {rb:.3} RG 0.5 w {m:.2} {:.2} m {:.2} {:.2} l S",
            y - 36.0,
            w - m,
            y - 36.0
        );
        y -= 76.0;
    }

    let _ = writeln!(
        s,
        "BT /F4 7.5 Tf {mr:.3} {mg:.3} {mb:.3} rg {m:.2} 36 Td ({}) Tj ET",
        pdf_escape(&format!("{}   |   {size_label}   |   SETUP GUIDE", brief.edition_code))
    );
    s
}

fn render_canva_signage_proof_page(brief: &ProductBrief, w: f64, h: f64) -> String {
    let p = brief.palette.colors();
    let (pr, pg, pb) = hex_to_rgb(p.paper);
    let (ir, ig, ib) = hex_to_rgb(p.ink);
    let (mr, mg, mb) = hex_to_rgb(p.muted);
    let (ar, ag, ab) = hex_to_rgb(p.accent);
    let (rr, rg, rb) = hex_to_rgb(p.rule);

    let m = 56.0;
    let mut s = String::new();
    let _ = writeln!(s, "{pr:.3} {pg:.3} {pb:.3} rg 0 0 {w:.2} {h:.2} re f");
    let _ = writeln!(
        s,
        "{rr:.3} {rg:.3} {rb:.3} RG 0.8 w {m:.2} {m:.2} {:.2} {:.2} re S",
        w - m * 2.0,
        h - m * 2.0
    );
    let _ = writeln!(
        s,
        "{ar:.3} {ag:.3} {ab:.3} RG 0.4 w {:.2} {:.2} {:.2} {:.2} re S",
        m + 8.0,
        m + 8.0,
        w - (m + 8.0) * 2.0,
        h - (m + 8.0) * 2.0
    );
    let _ = writeln!(
        s,
        "BT /F2 9 Tf {ar:.3} {ag:.3} {ab:.3} rg {:.2} {:.2} Td (W E L C O M E   T O) Tj ET",
        w * 0.37,
        h * 0.64
    );
    let _ = writeln!(
        s,
        "BT /F3 28 Tf {ir:.3} {ig:.3} {ib:.3} rg {:.2} {:.2} Td ({}) Tj ET",
        m + 34.0,
        h * 0.54,
        pdf_escape(&brief.title_concept)
    );
    let _ = writeln!(
        s,
        "{ar:.3} {ag:.3} {ab:.3} RG 0.8 w {:.2} {:.2} m {:.2} {:.2} l S",
        w * 0.35,
        h * 0.49,
        w * 0.65,
        h * 0.49
    );
    let _ = writeln!(
        s,
        "BT /F1 10 Tf {mr:.3} {mg:.3} {mb:.3} rg {:.2} {:.2} Td (EDITABLE IN CANVA  -  18x24 & 24x36 IN) Tj ET",
        w * 0.25,
        h * 0.43
    );
    s
}

fn render_canva_access_guide_page(brief: &ProductBrief, w: f64, h: f64, size_label: &str) -> String {
    render_spreadsheet_guide_page(brief, w, h, size_label)
}

/// Assembles a standards-compliant PDF 1.4 byte stream with accurate xref offsets.
fn assemble_pdf(page_streams: &[String], w: f64, h: f64) -> Vec<u8> {
    // Object layout:
    // 1: Catalog
    // 2: Pages
    // 3: Font F1 (Helvetica)
    // 4: Font F2 (Helvetica-Bold)
    // 5: Font F3 (Times-Roman)
    // 6: Font F4 (Courier)
    // For each page i:
    //   page_obj    = 7 + i * 2
    //   content_obj = 8 + i * 2
    let mut objects: Vec<String> = Vec::new();
    let kids: Vec<String> = (0..page_streams.len())
        .map(|i| format!("{} 0 R", 7 + i * 2))
        .collect();

    objects.push("<< /Type /Catalog /Pages 2 0 R >>".into());
    objects.push(format!(
        "<< /Type /Pages /Kids [ {} ] /Count {} >>",
        kids.join(" "),
        page_streams.len()
    ));
    objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>".into());
    objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>".into());
    objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman >>".into());
    objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>".into());

    for (i, stream) in page_streams.iter().enumerate() {
        let content_id = 8 + i * 2;
        objects.push(format!(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w:.2} {h:.2}] \
             /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> \
             /Contents {content_id} 0 R >>"
        ));
        objects.push(format!(
            "<< /Length {} >>\nstream\n{stream}endstream",
            stream.len()
        ));
    }

    let mut out = Vec::<u8>::new();
    out.extend_from_slice(b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");

    let mut offsets: Vec<usize> = Vec::with_capacity(objects.len() + 1);
    offsets.push(0);

    for (idx, body) in objects.iter().enumerate() {
        offsets.push(out.len());
        let obj_num = idx + 1;
        let chunk = format!("{obj_num} 0 obj\n{body}\nendobj\n");
        out.extend_from_slice(chunk.as_bytes());
    }

    let xref_offset = out.len();
    let mut trailer = format!("xref\n0 {}\n0000000000 65535 f \n", objects.len() + 1);
    for offset in offsets.iter().skip(1) {
        let _ = writeln!(trailer, "{offset:010} 00000 n ");
    }
    let _ = write!(
        trailer,
        "trailer\n<< /Size {} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n",
        objects.len() + 1
    );
    out.extend_from_slice(trailer.as_bytes());
    out
}
