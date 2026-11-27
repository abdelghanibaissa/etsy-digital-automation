use std::process::Stdio;
use tokio::process::Command;

#[derive(Debug, Clone)]
pub struct HttpResponse {
    pub status: u16,
    pub body: String,
}

fn curl_binary() -> &'static str {
    if cfg!(windows) {
        "curl.exe"
    } else {
        "curl"
    }
}

/// Lightweight async HTTP client backed by the system `curl` binary.
/// Uses the OS native TLS trust store and avoids C/OpenSSL/ring native build steps.
pub async fn http_request(
    method: &str,
    url: &str,
    headers: &[(&str, String)],
    json_body: Option<&str>,
    timeout_secs: u64,
) -> Result<HttpResponse, String> {
    let mut cmd = Command::new(curl_binary());
    cmd.arg("-sS")
        .arg("-L")
        .arg("--max-time")
        .arg(timeout_secs.to_string())
        .arg("-X")
        .arg(method)
        .arg("-w")
        .arg("\n__ATELIER_STATUS__:%{http_code}");

    for (name, value) in headers {
        cmd.arg("-H").arg(format!("{name}: {value}"));
    }

    if let Some(body) = json_body {
        cmd.arg("-H")
            .arg("Content-Type: application/json")
            .arg("--data-raw")
            .arg(body);
    }

    cmd.arg(url)
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());

    let output = cmd
        .output()
        .await
        .map_err(|e| format!("Failed invoking curl: {e}"))?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("HTTP transport failed: {}", stderr.trim()));
    }

    let full = String::from_utf8_lossy(&output.stdout).to_string();
    let marker = "\n__ATELIER_STATUS__:";
    if let Some(pos) = full.rfind(marker) {
        let body = full[..pos].to_string();
        let status_str = full[pos + marker.len()..].trim();
        let status = status_str.parse::<u16>().unwrap_or(0);
        Ok(HttpResponse { status, body })
    } else {
        Ok(HttpResponse {
            status: 200,
            body: full,
        })
    }
}

pub fn url_encode(input: &str) -> String {
    let mut out = String::with_capacity(input.len() * 3);
    for b in input.bytes() {
        match b {
            b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'_' | b'.' | b'~' => {
                out.push(b as char);
            }
            b' ' => out.push_str("%20"),
            _ => out.push_str(&format!("%{:02X}", b)),
        }
    }
    out
}
