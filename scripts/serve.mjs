import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";

const root = path.resolve(process.env.SITE_DIRECTORY || "dist");
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".bin": "application/octet-stream" };
http.createServer(async (request, response) => {
  try {
    const pathname = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
    if (!pathname.startsWith("/mmwave-demo/")) throw new Error("not found");
    const relative = pathname.slice("/mmwave-demo/".length);
    const file = path.resolve(root, relative || "index.html");
    if (!file.startsWith(root + path.sep)) throw new Error("not found");
    const content = await readFile(file);
    response.writeHead(200, { "Content-Type": types[path.extname(file)] || "text/plain" });
    response.end(content);
  } catch {
    if (!response.headersSent) response.writeHead(404);
    response.end("Not found");
  }
}).listen(4173, "127.0.0.1", () => console.log("Preview: http://127.0.0.1:4173/mmwave-demo/"));
