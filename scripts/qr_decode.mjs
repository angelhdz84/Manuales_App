#!/usr/bin/env node
// Decodifica un PNG de codigo QR sin dependencias externas.
// Uso: node qr_decode.mjs <archivo.png>
// Salida: JSON { ok, data, error } por stdout. Exit 0 si decodifica.
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const jsQR = require(path.join(here, '_vendor', 'qr', 'jsQR.js'));
const { PNG } = require(path.join(here, '_vendor', 'qr', 'pngjs', 'png.js'));

const file = process.argv[2];
if (!file) {
  console.log(JSON.stringify({ ok: false, error: 'Falta la ruta del PNG' }));
  process.exit(2);
}

try {
  const png = PNG.sync.read(readFileSync(file));
  const result = jsQR(new Uint8ClampedArray(png.data), png.width, png.height);
  if (!result || !result.data) {
    console.log(JSON.stringify({ ok: false, error: 'Sin codigo QR legible' }));
    process.exit(1);
  }
  console.log(JSON.stringify({ ok: true, data: result.data, width: png.width, height: png.height }));
} catch (err) {
  console.log(JSON.stringify({ ok: false, error: String(err && err.message ? err.message : err) }));
  process.exit(1);
}
