pub mod mockups;
pub mod pdf;
pub mod xlsx;

use std::fs::{self, File};
use std::io::Write;
use std::path::Path;

use zip::write::SimpleFileOptions;
use zip::{CompressionMethod, ZipWriter};

use crate::models::{GeneratedAsset, NicheIdea, PaletteId, ProductBrief, ProductType};

pub fn slugify(input: &str) -> String {
    let mut out = String::new();
    let mut prev_dash = false;
    for ch in input.chars() {
        if ch.is_ascii_alphanumeric() {
            out.push(ch.to_ascii_lowercase());
            prev_dash = false;
        } else if !prev_dash && !out.is_empty() {
            out.push('-');
            prev_dash = true;
        }
    }
    let trimmed = out.trim_matches('-').to_string();
    if trimmed.is_empty() {
        "studio-edition".to_string()
    } else {
        trimmed
    }
}

pub fn title_case(input: &str) -> String {
    input
        .split_whitespace()
        .map(|word| {
            if word.eq_ignore_ascii_case("adhd")
                || word.eq_ignore_ascii_case("pdf")
                || word.eq_ignore_ascii_case("diy")
                || word.eq_ignore_ascii_case("us")
                || word.eq_ignore_ascii_case("a4")
            {
                word.to_uppercase()
            } else {
                let mut chars = word.chars();
                match chars.next() {
                    Some(first) => format!("{}{}", first.to_uppercase(), chars.as_str().to_lowercase()),
                    None => String::new(),
                }
            }
        })
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn build_brief(niche: &NicheIdea, palette: PaletteId, custom_title: Option<&str>) -> ProductBrief {
    let title_concept = custom_title
        .filter(|s| !s.trim().is_empty())
        .map(|s| s.trim().to_string())
        .unwrap_or_else(|| title_case(&niche.keyword));

    let (subtitle, dimensions, sections) = match niche.product_type {
        ProductType::PrintablePlanner => (
            "Swiss-Grid Print Edition".to_string(),
            vec![
                "US Letter (8.5 × 11 in) — Print-Ready Vector PDF".into(),
                "ISO A4 (210 × 297 mm) — Print-Ready Vector PDF".into(),
                "3-Page Complete Focus, Schedule & Weekly Reset Pack".into(),
            ],
            vec![
                "Daily Focus & Top 3 Priorities".into(),
                "Half-Hour Time Block Schedule (07:00 – 20:00)".into(),
                "Brain Dump & Low-Friction Task Queue".into(),
                "Weekly Reflection & Habit Cadence Grid".into(),
            ],
        ),
        ProductType::WallArt => (
            "Archival Geometric Print Series".to_string(),
            vec![
                "2:3 Ratio (up to 24 × 36 in) — Vector PDF".into(),
                "3:4 Ratio (up to 18 × 24 in) — Vector PDF".into(),
                "ISO A4 / A3 Archival Print PDF + Printing Guide".into(),
            ],
            vec![
                "Plate I — Primary Architectural Composition".into(),
                "Plate II — Counter-Balance Study".into(),
                "Archival Paper & Frame Matting Guide".into(),
            ],
        ),
        ProductType::Spreadsheet => (
            "Automated Financial Ledger Workbook".to_string(),
            vec![
                "Microsoft Excel (.xlsx) — Live Formula Workbook".into(),
                "Google Sheets Compatible (File -> Import)".into(),
                "Illustrated Quick-Start PDF Guide (US Letter)".into(),
            ],
            vec![
                "Executive Dashboard with Live SUM/Net Formulas".into(),
                "Monthly Income & Expense Ledger Tab".into(),
                "Tax Category & Quarterly Reserve Summary".into(),
                "3-Minute Setup & Customization Guide".into(),
            ],
        ),
        ProductType::CanvaTemplate => (
            "Editable Editorial Template Suite".to_string(),
            vec![
                "18 × 24 in & 24 × 36 in Print Signage Layout".into(),
                "Print-Ready Editorial Proof PDF (US Letter + A4)".into(),
                "Canva Access & Typography Guide PDF".into(),
            ],
            vec![
                "Editorial Serif Layout & Proportion Spec".into(),
                "Editable Canva Link Instruction Sheet".into(),
                "Paper Stock & Local Print Shop Checklist".into(),
            ],
        ),
    };

    let slug = slugify(&title_concept);
    let edition_code = format!(
        "AT-{}",
        slug.chars()
            .filter(|c| c.is_ascii_alphanumeric())
            .take(4)
            .collect::<String>()
            .to_uppercase()
    );

    ProductBrief {
        slug,
        title_concept,
        subtitle,
        product_type: niche.product_type,
        palette,
        target_audience: niche.target_audience.clone(),
        dimensions,
        sections,
        suggested_price_usd: niche.avg_price_usd,
        edition_code,
    }
}

pub fn generate_bundle_assets(
    brief: &ProductBrief,
    output_root: &Path,
    bundle_slug: &str,
) -> Result<Vec<GeneratedAsset>, String> {
    let bundle_dir = output_root.join(bundle_slug);
    let files_dir = bundle_dir.join("files");
    let mockups_dir = bundle_dir.join("mockups");
    fs::create_dir_all(&files_dir).map_err(|e| format!("Create files dir error: {e}"))?;
    fs::create_dir_all(&mockups_dir).map_err(|e| format!("Create mockups dir error: {e}"))?;

    let mut assets = Vec::new();

    // 1. Primary Print-Ready Vector PDFs (US Letter + A4)
    let us_letter_name = format!("{}-us-letter.pdf", brief.slug);
    let us_letter_path = files_dir.join(&us_letter_name);
    let us_pdf_bytes = pdf::render_product_pdf(brief, pdf::PageSize::UsLetter);
    fs::write(&us_letter_path, &us_pdf_bytes).map_err(|e| format!("Write US Letter PDF: {e}"))?;
    assets.push(GeneratedAsset {
        name: us_letter_name.clone(),
        kind: "product_file".into(),
        mime_type: "application/pdf".into(),
        relative_path: format!("{bundle_slug}/files/{us_letter_name}"),
        bytes: us_pdf_bytes.len() as u64,
    });

    let a4_name = format!("{}-a4.pdf", brief.slug);
    let a4_path = files_dir.join(&a4_name);
    let a4_pdf_bytes = pdf::render_product_pdf(brief, pdf::PageSize::A4);
    fs::write(&a4_path, &a4_pdf_bytes).map_err(|e| format!("Write A4 PDF: {e}"))?;
    assets.push(GeneratedAsset {
        name: a4_name.clone(),
        kind: "product_file".into(),
        mime_type: "application/pdf".into(),
        relative_path: format!("{bundle_slug}/files/{a4_name}"),
        bytes: a4_pdf_bytes.len() as u64,
    });

    // 2. Product-type extra deliverables
    if brief.product_type == ProductType::Spreadsheet {
        let xlsx_name = format!("{}-workbook.xlsx", brief.slug);
        let xlsx_path = files_dir.join(&xlsx_name);
        let xlsx_bytes = xlsx::build_spreadsheet_workbook(brief)?;
        fs::write(&xlsx_path, &xlsx_bytes).map_err(|e| format!("Write XLSX: {e}"))?;
        assets.push(GeneratedAsset {
            name: xlsx_name.clone(),
            kind: "product_file".into(),
            mime_type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet".into(),
            relative_path: format!("{bundle_slug}/files/{xlsx_name}"),
            bytes: xlsx_bytes.len() as u64,
        });
    } else if brief.product_type == ProductType::WallArt {
        let ratio_name = format!("{}-24x36-ratio-2x3.pdf", brief.slug);
        let ratio_path = files_dir.join(&ratio_name);
        let ratio_bytes = pdf::render_product_pdf(brief, pdf::PageSize::Poster2x3);
        fs::write(&ratio_path, &ratio_bytes).map_err(|e| format!("Write 2:3 Poster PDF: {e}"))?;
        assets.push(GeneratedAsset {
            name: ratio_name.clone(),
            kind: "product_file".into(),
            mime_type: "application/pdf".into(),
            relative_path: format!("{bundle_slug}/files/{ratio_name}"),
            bytes: ratio_bytes.len() as u64,
        });
    }

    // 3. Studio Listing Mockups (3 high-craft SVG listing slides)
    let mockup_files = mockups::render_studio_mockups(brief, &mockups_dir, bundle_slug)?;
    assets.extend(mockup_files);

    // 4. Customer-Ready ZIP Archive (for direct Etsy digital file upload)
    let zip_name = format!("{}-customer-download.zip", brief.slug);
    let zip_path = bundle_dir.join(&zip_name);
    create_customer_zip(&files_dir, &zip_path)?;
    let zip_size = fs::metadata(&zip_path).map(|m| m.len()).unwrap_or(0);
    assets.push(GeneratedAsset {
        name: zip_name.clone(),
        kind: "bundle_zip".into(),
        mime_type: "application/zip".into(),
        relative_path: format!("{bundle_slug}/{zip_name}"),
        bytes: zip_size,
    });

    Ok(assets)
}

fn create_customer_zip(files_dir: &Path, zip_path: &Path) -> Result<(), String> {
    let file = File::create(zip_path).map_err(|e| format!("Create zip failed: {e}"))?;
    let mut zip = ZipWriter::new(file);
    let options = SimpleFileOptions::default().compression_method(CompressionMethod::Deflated);

    let entries = fs::read_dir(files_dir).map_err(|e| format!("Read files dir failed: {e}"))?;
    for entry in entries.flatten() {
        let path = entry.path();
        if path.is_file() {
            let name = entry.file_name().to_string_lossy().to_string();
            let bytes = fs::read(&path).map_err(|e| format!("Read {name} failed: {e}"))?;
            zip.start_file(&name, options)
                .map_err(|e| format!("Zip start_file failed: {e}"))?;
            zip.write_all(&bytes)
                .map_err(|e| format!("Zip write failed: {e}"))?;
        }
    }
    zip.finish().map_err(|e| format!("Zip finish failed: {e}"))?;
    Ok(())
}
