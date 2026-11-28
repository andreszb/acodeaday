#!/bin/bash
set -e

# Runtime environment variable injection
# Replaces placeholder values with actual env vars in compiled JS files

echo "Injecting runtime environment variables..."

# Replace placeholders with actual runtime env vars in all JS files
find /app/.output -type f \( -name "*.js" -o -name "*.mjs" \) | while read file; do
  sed -i "s|__VITE_API_URL_PLACEHOLDER__|${VITE_API_URL:-http://localhost:8000}|g" "$file"
  sed -i "s|__VITE_SUPABASE_URL_PLACEHOLDER__|${VITE_SUPABASE_URL:-}|g" "$file"
  sed -i "s|__VITE_SUPABASE_KEY_PLACEHOLDER__|${VITE_SUPABASE_KEY:-}|g" "$file"
done

# Nitro serves static files from a manifest in server/index.mjs that records
# each file's size and etag at build time. The replacements above change file
# sizes, so the stale Content-Length truncates scripts in the browser
# ("Unexpected end of input") and the app never hydrates. Recompute both.
node - "${OUTPUT_DIR:-/app/.output}" <<'EOF'
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const server = path.join(process.argv[2], "server");
const index = path.join(server, "index.mjs");
const src = fs.readFileSync(index, "utf8");
const entry = /"etag": "(?:[^"\\]|\\.)*",(\s*"mtime": "[^"]*",)?\s*"size": \d+,\s*"path": "([^"]+)"/g;
let fixed = 0;
const out = src.replace(entry, (match, _mtime, rel) => {
  const file = path.resolve(server, rel);
  if (!fs.existsSync(file)) return match;
  const buf = fs.readFileSync(file);
  const hash = crypto.createHash("sha1").update(buf).digest("base64").slice(0, 27);
  const etag = `\\"${buf.length.toString(16)}-${hash}\\"`;
  fixed++;
  return match
    .replace(/"etag": "(?:[^"\\]|\\.)*"/, () => `"etag": "${etag}"`)
    .replace(/"size": \d+/, `"size": ${buf.length}`);
});
if (out !== src) fs.writeFileSync(index, out);
console.log(`Refreshed size/etag for ${fixed} static assets`);
EOF

echo "Environment variables injected successfully"
echo "  VITE_API_URL: ${VITE_API_URL:-http://localhost:8000}"
echo "  VITE_SUPABASE_URL: ${VITE_SUPABASE_URL:-(not set)}"

# Execute the main command
exec "$@"
