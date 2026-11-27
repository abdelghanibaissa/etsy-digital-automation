use std::io::{Cursor, Write};

use zip::write::SimpleFileOptions;
use zip::{CompressionMethod, ZipWriter};

use crate::models::ProductBrief;

fn xml_escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
}

/// Generates a genuine OpenXML `.xlsx` workbook compatible with Microsoft Excel and Google Sheets,
/// featuring live `SUM` and profit formulas across Dashboard and Transactions tabs.
pub fn build_spreadsheet_workbook(brief: &ProductBrief) -> Result<Vec<u8>, String> {
    let mut cursor = Cursor::new(Vec::<u8>::new());
    {
        let mut zip = ZipWriter::new(&mut cursor);
        let opts = SimpleFileOptions::default().compression_method(CompressionMethod::Deflated);

        let entries: Vec<(&str, String)> = vec![
            ("[Content_Types].xml", content_types_xml()),
            ("_rels/.rels", root_rels_xml()),
            ("xl/workbook.xml", workbook_xml()),
            ("xl/_rels/workbook.xml.rels", workbook_rels_xml()),
            ("xl/styles.xml", styles_xml()),
            ("xl/worksheets/sheet1.xml", dashboard_sheet_xml(brief)),
            ("xl/worksheets/sheet2.xml", transactions_sheet_xml()),
            ("xl/worksheets/sheet3.xml", guide_sheet_xml(brief)),
        ];

        for (name, xml) in entries {
            zip.start_file(name, opts)
                .map_err(|e| format!("XLSX zip start {name}: {e}"))?;
            zip.write_all(xml.as_bytes())
                .map_err(|e| format!("XLSX zip write {name}: {e}"))?;
        }
        zip.finish().map_err(|e| format!("XLSX zip finish: {e}"))?;
    }
    Ok(cursor.into_inner())
}

fn content_types_xml() -> String {
    r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>"#
        .to_string()
}

fn root_rels_xml() -> String {
    r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"#
        .to_string()
}

fn workbook_xml() -> String {
    r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Dashboard" sheetId="1" r:id="rId1"/>
    <sheet name="Transactions" sheetId="2" r:id="rId2"/>
    <sheet name="Setup_Guide" sheetId="3" r:id="rId3"/>
  </sheets>
</workbook>"#
        .to_string()
}

fn workbook_rels_xml() -> String {
    r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet3.xml"/>
  <Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"#
        .to_string()
}

fn styles_xml() -> String {
    r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="3">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="14"/><color rgb="FF1E1D1A"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF2F5D46"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF6F2EA"/></patternFill></fill>
  </fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="4">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="0" fontId="2" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="44" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
  </cellXfs>
</styleSheet>"#
        .to_string()
}

fn str_cell(cell_ref: &str, text: &str, style: u32) -> String {
    format!(
        r#"<c r="{cell_ref}" t="inlineStr" s="{style}"><is><t>{}</t></is></c>"#,
        xml_escape(text)
    )
}

fn num_cell(cell_ref: &str, val: f64, style: u32) -> String {
    format!(r#"<c r="{cell_ref}" s="{style}"><v>{val:.2}</v></c>"#)
}

fn formula_cell(cell_ref: &str, formula: &str, style: u32) -> String {
    format!(
        r#"<c r="{cell_ref}" s="{style}"><f>{}</f></c>"#,
        xml_escape(formula)
    )
}

fn dashboard_sheet_xml(brief: &ProductBrief) -> String {
    let title = format!("{} — Executive Dashboard", brief.title_concept);
    format!(
        r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <cols>
    <col min="1" max="1" width="32" customWidth="1"/>
    <col min="2" max="2" width="20" customWidth="1"/>
    <col min="3" max="3" width="38" customWidth="1"/>
  </cols>
  <sheetData>
    <row r="1">{}</row>
    <row r="3">{}{}{}</row>
    <row r="4">{}{}{}</row>
    <row r="5">{}{}{}</row>
    <row r="6">{}{}{}</row>
    <row r="7">{}{}{}</row>
  </sheetData>
</worksheet>"#,
        str_cell("A1", &title, 1),
        str_cell("A3", "Metric", 2),
        str_cell("B3", "Amount (USD)", 2),
        str_cell("C3", "Calculation Notes", 2),
        str_cell("A4", "Total Revenue", 0),
        formula_cell("B4", "SUM(Transactions!D2:D200)", 3),
        str_cell("C4", "Live sum from Transactions tab", 0),
        str_cell("A5", "Total Operating Expenses", 0),
        formula_cell("B5", "SUM(Transactions!E2:E200)", 3),
        str_cell("C5", "Live sum of deductible expenses", 0),
        str_cell("A6", "Net Operating Profit", 0),
        formula_cell("B6", "B4-B5", 3),
        str_cell("C6", "Revenue minus total expenses", 0),
        str_cell("A7", "Estimated Tax Reserve (25%)", 0),
        formula_cell("B7", "MAX(0,B6*0.25)", 3),
        str_cell("C7", "Suggested quarterly set-aside", 0),
    )
}

fn transactions_sheet_xml() -> String {
    let sample_rows = [
        ("2026-01-04", "Etsy Digital Sales Payout", "Product Sales", 420.00, 0.00),
        ("2026-01-08", "Canva Pro Subscription", "Software", 0.00, 15.00),
        ("2026-01-12", "Etsy Listing & Ad Fees", "Marketing", 0.00, 38.50),
        ("2026-01-19", "Digital Bundle Sales Payout", "Product Sales", 685.00, 0.00),
        ("2026-01-25", "Font License (Commercial)", "Design Assets", 0.00, 29.00),
    ];

    let mut rows_xml = format!(
        "<row r=\"1\">{}{}{}{}{}</row>",
        str_cell("A1", "Date", 2),
        str_cell("B1", "Description", 2),
        str_cell("C1", "Category", 2),
        str_cell("D1", "Income (USD)", 2),
        str_cell("E1", "Expense (USD)", 2),
    );

    for (idx, (date, desc, cat, inc, exp)) in sample_rows.iter().enumerate() {
        let r = idx + 2;
        rows_xml.push_str(&format!(
            "<row r=\"{r}\">{}{}{}{}{}</row>",
            str_cell(&format!("A{r}"), date, 0),
            str_cell(&format!("B{r}"), desc, 0),
            str_cell(&format!("C{r}"), cat, 0),
            num_cell(&format!("D{r}"), *inc, 3),
            num_cell(&format!("E{r}"), *exp, 3),
        ));
    }

    format!(
        r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <cols>
    <col min="1" max="1" width="14" customWidth="1"/>
    <col min="2" max="2" width="34" customWidth="1"/>
    <col min="3" max="3" width="20" customWidth="1"/>
    <col min="4" max="5" width="16" customWidth="1"/>
  </cols>
  <sheetData>{rows_xml}</sheetData>
</worksheet>"#
    )
}

fn guide_sheet_xml(brief: &ProductBrief) -> String {
    format!(
        r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <cols><col min="1" max="1" width="76" customWidth="1"/></cols>
  <sheetData>
    <row r="1">{}</row>
    <row r="3">{}</row>
    <row r="4">{}</row>
    <row r="5">{}</row>
  </sheetData>
</worksheet>"#,
        str_cell("A1", &format!("{} — Setup Guide", brief.title_concept), 1),
        str_cell("A3", "1. Replace the sample rows in the Transactions tab with your own business records.", 0),
        str_cell("A4", "2. Do not overwrite formulas in Dashboard cells B4:B7; they recalculate automatically.", 0),
        str_cell("A5", "3. To use in Google Sheets, upload this .xlsx file to Google Drive and click Open with Google Sheets.", 0),
    )
}
