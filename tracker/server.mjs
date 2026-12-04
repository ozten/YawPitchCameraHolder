// Face-tracker server. Run on a computer on the same LAN as the mount and
// the iPhone:
//
//   node tracker/server.mjs
//
// Then open the printed https:// URL in Safari on the iPhone.
//
// Why a server at all: Safari only grants camera access to HTTPS pages, and
// an HTTPS page is not allowed to call the mount's plain-HTTP API directly.
// So this serves the page over HTTPS (self-signed certificate) and relays
// /api/yaw, /api/pitch and /api/status to the mount.
//
// Environment: MOUNT_HOST (default 192.168.7.40), PORT (default 8443).

import https from "node:https";
import os from "node:os";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const MOUNT_HOST = process.env.MOUNT_HOST || "192.168.7.40";
const PORT = Number(process.env.PORT || 8443);
const MOUNT_TIMEOUT_MS = 2000;

const here = path.dirname(fileURLToPath(import.meta.url));
const certDir = path.join(here, ".cert");
const pagePath = path.join(here, "index.html");

function lanAddresses() {
  const out = [];
  for (const list of Object.values(os.networkInterfaces())) {
    for (const a of list || []) {
      if (a.family === "IPv4" && !a.internal) out.push(a.address);
    }
  }
  return out;
}

// Makes a self-signed certificate naming every current LAN address, and
// remakes it when the addresses change.
function loadCertificate(addresses) {
  const keyFile = path.join(certDir, "key.pem");
  const certFile = path.join(certDir, "cert.pem");
  const sanFile = path.join(certDir, "san.txt");
  const san = ["DNS:localhost", "IP:127.0.0.1", ...addresses.map((a) => "IP:" + a)].join(",");
  const current = fs.existsSync(sanFile) ? fs.readFileSync(sanFile, "utf8") : "";
  if (current !== san || !fs.existsSync(keyFile) || !fs.existsSync(certFile)) {
    fs.mkdirSync(certDir, { recursive: true });
    execFileSync("openssl", [
      "req", "-x509", "-newkey", "rsa:2048", "-nodes",
      "-keyout", keyFile, "-out", certFile, "-days", "365",
      "-subj", "/CN=camera-mount-tracker",
      "-addext", "subjectAltName=" + san,
    ], { stdio: "ignore" });
    fs.writeFileSync(sanFile, san);
  }
  return { key: fs.readFileSync(keyFile), cert: fs.readFileSync(certFile) };
}

function sendJson(res, code, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(code, { "Content-Type": "application/json", "Cache-Control": "no-store" });
  res.end(body);
}

async function relay(res, mountPath) {
  try {
    const r = await fetch("http://" + MOUNT_HOST + mountPath, {
      signal: AbortSignal.timeout(MOUNT_TIMEOUT_MS),
    });
    const text = await r.text();
    res.writeHead(r.status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
    res.end(text);
  } catch (err) {
    sendJson(res, 502, { ok: false, error: "mount unreachable: " + (err.cause?.code || err.name) });
  }
}

const addresses = lanAddresses();
const server = https.createServer(loadCertificate(addresses), (req, res) => {
  const url = new URL(req.url, "https://x");
  if (req.method !== "GET") return sendJson(res, 405, { ok: false, error: "GET only" });

  if (url.pathname === "/" || url.pathname === "/index.html") {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
    return res.end(fs.readFileSync(pagePath));
  }
  if (url.pathname === "/api/status") return relay(res, "/status");
  if (url.pathname === "/api/yaw" || url.pathname === "/api/pitch") {
    const deg = url.searchParams.get("deg") || "";
    if (!/^\d{1,3}$/.test(deg) || Number(deg) > 180) {
      return sendJson(res, 400, { ok: false, error: "deg must be an integer 0-180" });
    }
    return relay(res, url.pathname.slice(4) + "?deg=" + deg);
  }
  sendJson(res, 404, { ok: false, error: "not found" });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log("Mount: http://" + MOUNT_HOST);
  console.log("Open one of these in Safari on the iPhone:");
  for (const a of addresses) console.log("  https://" + a + ":" + PORT + "/");
  console.log("Safari will warn about the certificate: tap Show Details, then 'visit this website'.");
});
