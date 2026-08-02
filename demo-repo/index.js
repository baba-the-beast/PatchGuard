const mkdirp = require("mkdirp");
const meow = require("meow");
const stripAnsi = require("strip-ansi");

const parsed = meow("Usage: patchguard-demo");
const clean = stripAnsi("\u001b[31mready\u001b[39m");

if (!mkdirp || !parsed || clean !== "ready") {
  process.exit(1);
}

console.log("demo-ok");
